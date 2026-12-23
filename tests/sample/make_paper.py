"""Tạo bài báo mẫu biết trước đáp số, để hiệu chuẩn toàn hệ thống.

Dùng: uv run python tests/sample/make_paper.py <file.pdf> [--omit J]
"""

import argparse
import io
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table

J, B, K, R, L, KP, KI = 0.01, 0.1, 0.01, 1.0, 0.5, 100.0, 200.0
PARAMETERS = [("J", "Moment of inertia of the rotor", "0.01", "kg.m^2"),
              ("b", "Viscous friction constant", "0.1", "N.m.s"),
              ("K", "Torque and back-EMF constant", "0.01", "N.m/A (V.s/rad)"),
              ("R", "Armature resistance", "1", "ohm"), ("L", "Armature inductance", "0.5", "H"),
              ("Kp", "Proportional gain", "100", "V.s/rad"), ("Ki", "Integral gain", "200", "V/rad")]


def step(num, den, t):
    """Đáp ứng bước giải tích bằng khai triển phân thức (các cực đơn)."""
    poles = np.roots(den)
    y = np.full_like(t, np.polyval(num, 0) / np.polyval(den, 0), dtype=complex)
    for p in poles:
        y += np.polyval(num, p) / (p * np.polyval(np.polyder(den), p)) * np.exp(p * t)
    return y.real


def responses():
    plant = np.array([J * L, J * R + B * L, B * R + K * K])
    closed = np.polyadd(np.append(plant, 0), [K * KP, K * KI])
    t_open, t_closed = np.linspace(0, 5, 50001), np.linspace(0, 3, 30001)
    return (t_open, step([K], plant, t_open)), (t_closed, step([K * KP, K * KI], closed, t_closed))


def equation(tex):
    figure = Figure(figsize=(5.2, 0.6), dpi=250)
    FigureCanvasAgg(figure)
    figure.text(0.5, 0.5, f"${tex}$", ha="center", va="center", fontsize=14)
    return picture(figure, 130, 15)


def plot(t, y, title):
    figure = Figure(figsize=(6, 3), dpi=200, layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.add_subplot()
    axes.plot(t, y, color="#257de0", linewidth=2)
    axes.set(xlabel="Time (s)", ylabel="Speed (rad/s)", title=title)
    axes.grid(color="#e4e4e4")
    return picture(figure, 150, 75)


def picture(figure, width, height):
    data = io.BytesIO()
    figure.savefig(data, format="png")
    data.seek(0)
    return Image(data, width * mm, height * mm)


def build(path: Path, omit: str | None = None) -> None:
    styles = getSampleStyleSheet()
    body, head = styles["BodyText"], styles["Heading2"]
    (to, yo), (tc, yc) = responses()
    grid = [("GRID", (0, 0), (-1, -1), 0.5, "#999999"), ("FONTSIZE", (0, 0), (-1, -1), 9)]
    rows = [["Symbol", "Description", "Value", "Unit"], *(list(p) for p in PARAMETERS if p[0] != omit)]
    results = [["Case", "Quantity", "Value"],
               ["Open loop, 1 V step", "Steady-state speed", "0.0999 rad/s"],
               ["Open loop, 1 V step", "Settling time (2%)", "2.065 s"],
               ["Closed loop, 1 rad/s reference", "Steady-state speed", "1.000 rad/s"],
               ["Closed loop, 1 rad/s reference", "Overshoot", "30.49 %"],
               ["Closed loop, 1 rad/s reference", "Settling time (2%)", "0.774 s"]]
    with rc_context({"mathtext.fontset": "cm"}):
        story = [
            Paragraph("PI Speed Control of a DC Motor: A Reference Case", styles["Title"]),
            Paragraph("<b>Synthetic test document. Written for software testing only; not a published paper. "
                      "(Tai lieu tu soan de kiem thu.)</b>", body),
            Paragraph("1. Introduction", head),
            Paragraph("This document describes an armature-controlled DC motor and a proportional-integral (PI) "
                      "speed controller. The open-loop and closed-loop step responses are reported so that a "
                      "simulation can be compared against them.", body),
            Paragraph("2. Mathematical model", head),
            Paragraph("The rotor speed is &omega;, the armature current is i, and the armature voltage is V. "
                      "The mechanical and electrical equations are:", body),
            equation(r"J\,\frac{d\omega}{dt} + b\,\omega = K\,i \qquad (1)"),
            equation(r"L\,\frac{di}{dt} + R\,i = V - K\,\omega \qquad (2)"),
            Paragraph("The torque constant and the back-EMF constant are equal in SI units and are both written K. "
                      "The PI controller acts on the speed error:", body),
            equation(r"V = K_p\,e + K_i \int_0^t e\,d\tau, \quad e = \omega_{ref} - \omega \qquad (3)"),
            Paragraph("All initial conditions are zero. The controller output is not limited.", body),
            PageBreak(),
            Paragraph("3. Parameters", head), Paragraph("Table 1. Motor and controller parameters.", body),
            Table(rows, style=grid), Spacer(1, 8 * mm),
            Paragraph("4. Test cases", head),
            Paragraph("Case A (open loop): a 1 V step is applied to the armature at t = 0. "
                      "Case B (closed loop): the speed reference is a 1 rad/s step at t = 0.", body),
            PageBreak(),
            Paragraph("5. Results", head), Paragraph("Table 2. Step response characteristics.", body),
            Table(results, style=grid), Spacer(1, 6 * mm),
            plot(to, yo, "Figure 1. Open-loop response"), plot(tc, yc, "Figure 2. Closed-loop response"),
        ]
        path.parent.mkdir(parents=True, exist_ok=True)
        SimpleDocTemplate(str(path), pagesize=A4, title="PI Speed Control of a DC Motor: A Reference Case",
                          author="Synthetic test document").build(story)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--omit", choices=[p[0] for p in PARAMETERS])
    args = parser.parse_args()
    build(args.pdf, args.omit)
