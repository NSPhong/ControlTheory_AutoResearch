"""Tạo báo cáo .docx và bản .html cùng nội dung, chỉ dùng thư viện chuẩn. Trong chữ, **...** là in đậm."""
import base64
import struct
import zipfile
from html import escape as X

W = 9072  # bề rộng chữ, twip (A4, lề 2.5 cm)
FONT = "Times New Roman"

# ---- công thức: mỗi nút trả về (OMML, MathML)
def t(s, plain=False):
    pr = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ''
    return (f'<m:r>{pr}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr><m:t xml:space="preserve">{X(s)}</m:t></m:r>',
            "".join(f"<mo>{X(c)}</mo>" if c in "+-−=·" else f"<mi>{X(c)}</mi>" for c in s if c != " "))
def row(*n): return "".join(a for a, _ in n), "<mrow>" + "".join(b for _, b in n) + "</mrow>"
def frac(a, b): return f"<m:f><m:num>{a[0]}</m:num><m:den>{b[0]}</m:den></m:f>", f"<mfrac><mrow>{a[1]}</mrow><mrow>{b[1]}</mrow></mfrac>"
def sub(a, b): return f"<m:sSub><m:e>{a[0]}</m:e><m:sub>{b[0]}</m:sub></m:sSub>", f"<msub><mrow>{a[1]}</mrow><mrow>{b[1]}</mrow></msub>"
def integral(lo, hi, e):
    return (f'<m:nary><m:naryPr><m:chr m:val="∫"/><m:limLoc m:val="subSup"/></m:naryPr><m:sub>{lo[0]}</m:sub><m:sup>{hi[0]}</m:sup><m:e>{e[0]}</m:e></m:nary>',
            f"<msubsup><mo>∫</mo><mrow>{lo[1]}</mrow><mrow>{hi[1]}</mrow></msubsup>{e[1]}")


class Doc:
    def __init__(self, title):
        self.title, self.w, self.h, self.images = title, [], [], []

    def _run(self, s, bold=False, extra=""):
        out = []
        for i, part in enumerate(s.split("**")):  # **đậm**
            if part:
                b = "<w:b/>" if (i % 2 or bold) else ""
                out.append(f'<w:r><w:rPr>{b}{extra}</w:rPr><w:t xml:space="preserve">{X(part)}</w:t></w:r>')
        return "".join(out)

    def _html(self, s):
        return "".join(f"<b>{X(p)}</b>" if i % 2 else X(p) for i, p in enumerate(s.split("**")))

    def para(self, s, style=None, tag="p", ppr=""):
        st = f'<w:pStyle w:val="{style}"/>' if style else ""
        self.w.append(f"<w:p><w:pPr>{st}{ppr}</w:pPr>{self._run(s)}</w:p>")
        self.h.append(f'<{tag} class="{style or ""}">{self._html(s)}</{tag}>')

    def title_page(self, subtitle):
        self.para(self.title, "Title")
        self.para(subtitle, "Subtitle")

    def h1(self, s):
        self.para(s, "Heading1", "h1")

    def h2(self, s):
        self.para(s, "Heading2", "h2")

    def bullets(self, items):
        for s in items:
            self.para(s, "ListBullet", "li")

    def steps(self, items):
        for i, s in enumerate(items, 1):
            self.w.append(f'<w:p><w:pPr><w:pStyle w:val="ListNumber"/></w:pPr>{self._run(s)}</w:p>')
            self.h.append(f"<p class=step>{i}. {self._html(s)}</p>")

    def equation(self, node, number):
        self.w.append(f'<w:p><w:pPr><w:pStyle w:val="Equation"/></w:pPr><w:r><w:tab/></w:r><m:oMath>{node[0]}</m:oMath><w:r><w:tab/><w:t>({number})</w:t></w:r></w:p>')
        self.h.append(f'<p class=eq><math display="inline" displaystyle="true">{node[1]}</math><span>({number})</span></p>')

    def table(self, header, rows, widths, right=()):
        widths = [round(x * W / sum(widths)) for x in widths]; widths[-1] += W - sum(widths)
        def tr(cells, head):
            tcs = ""
            for i, c in enumerate(cells):
                jc = '<w:jc w:val="right"/>' if i in right else ""
                shade = '<w:shd w:val="clear" w:color="auto" w:fill="E8EEF5"/>' if head else ""
                keep = "<w:keepNext/>" if head else ""
                tcs += (f'<w:tc><w:tcPr><w:tcW w:w="{widths[i]}" w:type="dxa"/>{shade}</w:tcPr>'
                        f'<w:p><w:pPr><w:pStyle w:val="TableText"/>{keep}{jc}</w:pPr>{self._run(c, head)}</w:p></w:tc>')
            return f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if head else ""}</w:trPr>{tcs}</w:tr>'
        edge = "".join(f'<w:{e} w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>' for e in ("top", "left", "bottom", "right", "insideH", "insideV"))
        self.w.append(f'<w:tbl><w:tblPr><w:tblW w:w="{W}" w:type="dxa"/><w:tblBorders>{edge}</w:tblBorders><w:tblLayout w:type="fixed"/>'
                      '<w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'
                      f'<w:tblGrid>{"".join(f"<w:gridCol w:w=\"{x}\"/>" for x in widths)}</w:tblGrid>{tr(header, True)}{"".join(tr(r, False) for r in rows)}</w:tbl>'
                      '<w:p><w:pPr><w:pStyle w:val="AfterTable"/></w:pPr></w:p>')
        td = lambda cs, g: "<tr>" + "".join(f'<{g} style="width:{widths[i]/W*100:.1f}%;text-align:{"right" if i in right else "left"}">{self._html(c)}</{g}>' for i, c in enumerate(cs)) + "</tr>"
        self.h.append(f"<table><thead>{td(header, 'th')}</thead>{''.join(td(r, 'td') for r in rows)}</table>")

    def image(self, path, caption, alt, cm=15.5):
        data = open(path, "rb").read()
        px, py = struct.unpack(">II", data[16:24])
        self.images.append(data); n = len(self.images)
        cx, cy = int(cm * 360000), int(cm * 360000 * py / px)
        self.w.append(f'''<w:p><w:pPr><w:pStyle w:val="Figure"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="Hinh{n}" descr="{X(alt)}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="image{n}.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rImg{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>''')
        self.h.append(f'<p class=Figure><img style="width:{cm}cm" src="data:image/png;base64,{base64.b64encode(data).decode()}"></p>')
        self.para(caption, "Caption")

    def save(self, docx, html):
        ns = ' '.join(f'xmlns:{k}="{v}"' for k, v in {
            "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main", "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
            "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships", "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
            "a": "http://schemas.openxmlformats.org/drawingml/2006/main", "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture"}.items())
        head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        doc = f'''{head}<w:document {ns}><w:body>{"".join(self.w)}<w:sectPr><w:footerReference w:type="default" r:id="rFoot"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>'''
        def style(i, name, ppr="", rpr="", based="Normal", nxt=""):
            b = f'<w:basedOn w:val="{based}"/>' if based else ""
            d = ' w:default="1"' if i == "Normal" else ""
            return f'<w:style w:type="paragraph"{d} w:styleId="{i}"><w:name w:val="{name}"/>{b}{nxt and f"<w:next w:val=\"{nxt}\"/>"}<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>'
        sz = lambda n: f'<w:sz w:val="{n}"/><w:szCs w:val="{n}"/>'
        lst = lambda n: f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{n}"/></w:numPr><w:spacing w:after="80"/>'
        styles = f'''{head}<w:styles {ns}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{FONT}" w:eastAsia="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}"/>{sz(24)}<w:lang w:val="vi-VN"/></w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>''' + "".join([
            style("Normal", "Normal", '<w:spacing w:after="120" w:line="276" w:lineRule="auto"/>', based=""),
            style("Title", "Title", '<w:keepNext/><w:spacing w:before="0" w:after="60"/>', "<w:b/>" + sz(32), nxt="Normal"),
            style("Subtitle", "Subtitle", '<w:spacing w:after="240"/>', '<w:color w:val="595959"/>' + sz(24)),
            style("Heading1", "heading 1", '<w:keepNext/><w:keepLines/><w:spacing w:before="320" w:after="120"/><w:outlineLvl w:val="0"/>', '<w:b/><w:color w:val="1F3864"/>' + sz(30), nxt="Normal"),
            style("Heading2", "heading 2", '<w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="1"/>', '<w:b/><w:color w:val="1F3864"/>' + sz(26), nxt="Normal"),
            style("ListBullet", "List Bullet", lst(1)), style("ListNumber", "List Number", lst(2)),
            style("Equation", "Equation", f'<w:tabs><w:tab w:val="center" w:pos="{W // 2}"/><w:tab w:val="right" w:pos="{W}"/></w:tabs><w:spacing w:before="60" w:after="120"/>'),
            style("TableText", "Table Text", '<w:spacing w:before="40" w:after="40" w:line="240" w:lineRule="auto"/>', sz(21)),
            style("AfterTable", "After Table", '<w:spacing w:after="0" w:line="160" w:lineRule="exact"/>'),
            style("Figure", "Figure", '<w:keepNext/><w:spacing w:before="120" w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/>'),
            style("Caption", "caption", '<w:spacing w:after="200"/><w:jc w:val="center"/>', "<w:i/>" + sz(22))]) + "</w:styles>"
        num = f'''{head}<w:numbering {ns}>''' + "".join(
            f'<w:abstractNum w:abstractNumId="{i}"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{f}"/><w:lvlText w:val="{s}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="454" w:hanging="284"/></w:pPr></w:lvl></w:abstractNum>'
            for i, f, s in ((1, "bullet", "•"), (2, "decimal", "%1."))) + "".join(f'<w:num w:numId="{i}"><w:abstractNumId w:val="{i}"/></w:num>' for i in (1, 2)) + "</w:numbering>"
        foot = f'{head}<w:ftr {ns}><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t xml:space="preserve">Trang </w:t></w:r><w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>'
        R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        rel = lambda items: f'{head}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="{i}" Type="{ty}" Target="{ta}"/>' for i, ty, ta in items) + "</Relationships>"
        ct = "application/vnd.openxmlformats-officedocument.wordprocessingml."
        types = f'{head}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>' + "".join(f'<Override PartName="/word/{p}.xml" ContentType="{ct}{k}+xml"/>' for p, k in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"), ("footer1", "footer"))) + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>'
        core = f'{head}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{X(self.title)}</dc:title><dc:language>vi-VN</dc:language></cp:coreProperties>'
        with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", types)
            z.writestr("_rels/.rels", rel([("r1", R + "/officeDocument", "word/document.xml"), ("r2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml")]))
            z.writestr("docProps/core.xml", core)
            for n, s in (("document", doc), ("styles", styles), ("numbering", num), ("footer1", foot)): z.writestr(f"word/{n}.xml", s)
            z.writestr("word/_rels/document.xml.rels", rel([("rSty", R + "/styles", "styles.xml"), ("rNum", R + "/numbering", "numbering.xml"), ("rFoot", R + "/footer", "footer1.xml")] + [(f"rImg{i}", R + "/image", f"media/image{i}.png") for i in range(1, len(self.images) + 1)]))
            for i, d in enumerate(self.images, 1): z.writestr(f"word/media/image{i}.png", d)
        css = f'''@page{{size:A4;margin:2.5cm}}body{{font:12pt/1.38 "{FONT}";margin:0}}p{{margin:0 0 6pt}}h1,h2{{color:#1F3864;break-after:avoid}}h1{{font-size:15pt;margin:16pt 0 6pt}}h2{{font-size:13pt;margin:10pt 0 4pt}}.Title{{font-size:16pt;font-weight:bold;margin-bottom:3pt}}.Subtitle{{color:#595959;margin-bottom:12pt}}li,.step{{margin:0 0 4pt 16pt}}.eq{{display:flex;justify-content:center;position:relative}}.eq span{{position:absolute;right:0}}table{{border-collapse:collapse;width:100%;table-layout:fixed;font-size:10.5pt;line-height:1.2;margin-bottom:8pt}}td,th{{border:.5pt solid #A6A6A6;padding:2pt 5pt;vertical-align:top}}th{{background:#E8EEF5}}tr{{break-inside:avoid}}.Figure{{text-align:center;break-after:avoid}}.Caption{{text-align:center;font-style:italic;font-size:11pt;margin-bottom:10pt}}'''
        open(html, "w", encoding="utf-8").write(f'<!doctype html><html lang=vi><meta charset=utf-8><title>{X(self.title)}</title><style>{css}</style><body>{"".join(self.h)}')
