"""Build the editable final presentation from checked-in results.

From the repository root: python slides/build_slides.py
Requires python-pptx (see requirements-slides.txt).
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "project.pptx"
FIGURE = ROOT / "report" / "comparison" / "figures" / "ler_vs_p.png"

NAVY = RGBColor(18, 37, 57)
BLUE = RGBColor(32, 91, 139)
TEAL = RGBColor(0, 126, 122)
ORANGE = RGBColor(189, 92, 44)
PAPER = RGBColor(248, 250, 251)
WHITE = RGBColor(255, 255, 255)
INK = RGBColor(27, 44, 56)
MUTED = RGBColor(82, 100, 112)
LINE = RGBColor(211, 221, 226)


def text(slide, x, y, w, h, value, size=22, color=INK, bold=False,
         align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.03)
    frame.margin_right = Inches(0.03)
    frame.margin_top = Inches(0.01)
    frame.margin_bottom = Inches(0.01)
    frame.vertical_anchor = valign
    for i, line in enumerate(value.split("\n")):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.text = line
        paragraph.alignment = align
        paragraph.space_after = Pt(3)
        for run in paragraph.runs:
            run.font.name = "Aptos"
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = color
    return box


def rect(slide, x, y, w, h, fill=WHITE, line=None, radius=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background() if line is None else None
    if line is not None:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    return shape


def base(prs, title, number, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = PAPER
    rect(slide, 0, 0, 13.333, 0.10, TEAL)
    text(slide, 0.72, 0.31, 11.8, 0.52, title, 27, NAVY, True)
    if subtitle:
        text(slide, 0.75, 0.86, 11.7, 0.37, subtitle, 13, MUTED)
    rect(slide, 0.73, 6.99, 11.87, 0.015, LINE)
    text(slide, 0.75, 7.07, 9.4, 0.18, "CSC/ECE 569  ·  Group 4", 9, MUTED)
    text(slide, 12.05, 7.06, 0.5, 0.19, str(number), 9, MUTED, align=PP_ALIGN.RIGHT)
    return slide


def block(slide, x, y, w, h, heading, body, accent=TEAL, body_size=17):
    rect(slide, x, y, w, h, WHITE, LINE)
    rect(slide, x, y, 0.07, h, accent)
    text(slide, x + 0.25, y + 0.22, w - 0.45, 0.45, heading, 21, accent, True)
    text(slide, x + 0.25, y + 0.80, w - 0.47, h - 1.02, body, body_size, INK,
         valign=MSO_ANCHOR.TOP)


def add_table(slide, data, x, y, w, h, widths=None, font_size=17):
    rows, cols = len(data), len(data[0])
    table = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h)).table
    if widths:
        for col, width in zip(table.columns, widths):
            col.width = Inches(width)
    for r in range(rows):
        for c in range(cols):
            cell = table.cell(r, c)
            cell.text = str(data[r][c])
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (WHITE if r % 2 else RGBColor(236, 243, 245))
            cell.margin_left = Inches(0.16)
            cell.margin_right = Inches(0.10)
            cell.margin_top = Inches(0.07)
            cell.margin_bottom = Inches(0.04)
            for paragraph in cell.text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
                for run in paragraph.runs:
                    run.font.name = "Aptos"
                    run.font.size = Pt(font_size)
                    run.font.bold = r == 0
                    run.font.color.rgb = WHITE if r == 0 else INK
    return table


def note(slide, value):
    slide.notes_slide.notes_text_frame.text = value


def build():
    if not FIGURE.exists():
        raise SystemExit(f"Missing comparison figure: {FIGURE}")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Logical memory under data-only Pauli noise"
    prs.core_properties.author = "CSC/ECE 569 Group 4"
    prs.core_properties.subject = "Final project presentation"

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = NAVY
    rect(slide, 0.76, 0.89, 0.12, 5.44, TEAL)
    text(slide, 1.15, 1.20, 10.9, 1.65, "Logical memory under\ndata-only Pauli noise", 38, WHITE, True)
    text(slide, 1.18, 3.40, 10.2, 0.90, "Physical qubit, Steane [[7,1,3]], and rotated surface code", 23, RGBColor(212, 231, 236))
    text(slide, 1.18, 5.79, 10.7, 0.45, "Anandteertha Rao  ·  Dimitri Montgomery  ·  Teng Wang", 17, WHITE)
    text(slide, 1.18, 6.29, 10.7, 0.30, "CSC/ECE 569  ·  Group 4  ·  November 2026", 13, RGBColor(177, 202, 211))

    slide = base(prs, "What did we compare?", 2)
    block(slide, 0.75, 1.55, 3.78, 3.62, "Physical qubit", "One data qubit\nNo error correction\nReference for storage failure", BLUE)
    block(slide, 4.77, 1.55, 3.78, 3.62, "Steane [[7,1,3]]", "Seven data qubits + one reused check qubit\nMeasured-syndrome lookup", TEAL)
    block(slide, 8.79, 1.55, 3.78, 3.62, "Rotated surface", "Nine data qubits + eight check qubits\nPyMatching logical frame", ORANGE)
    text(slide, 0.78, 5.60, 11.9, 0.76,
         "Question: how often does the final logical value fail after 1, 3, or 5 noisy storage rounds?", 21, NAVY, True)

    slide = base(prs, "The noise model and experiment grid", 3)
    block(slide, 0.75, 1.52, 5.56, 3.70, "One round", "Each data qubit independently receives\nI: 1 − p    X, Y, Z: p/3 each\nChecks, resets, gates, and readout are ideal.", TEAL, 20)
    block(slide, 6.53, 1.52, 6.02, 3.70, "Settings", "Two bases: Z and X\nRounds: 1, 3, 5\np: 0.001, 0.003, 0.01, 0.03\nCorrection: on and off for each code", BLUE, 19)
    text(slide, 0.79, 5.58, 11.80, 0.80,
         "120 settings  ·  10,000 shots each  ·  1.2 million shots total  ·  no postselection", 21, NAVY, True)

    slide = base(prs, "We checked recovery before comparing rates", 4)
    block(slide, 0.75, 1.49, 5.57, 3.86, "Steane: 21 single data faults", "X, Y, and Z on all seven data qubits\nBoth logical bases\nPost-correction stabilizers checked\nTwo faults can clear the syndrome and still fail.", TEAL, 18)
    block(slide, 6.53, 1.49, 6.02, 3.86, "Surface: 27 single data faults", "X, Y, and Z on all nine data qubits\nBoth logical bases; every round boundary\nTwo-error and logical-operator failures are tested.", ORANGE, 18)
    text(slide, 0.79, 5.72, 11.75, 0.65, "487 tests passed; independent audits recount the saved raw results.", 22, NAVY, True)
    note(slide, "Sources: tests/test_steane.py; tests/test_surface.py; data/steane/audit.json; data/surface/audit.json.")

    slide = base(prs, "Logical failure across the full grid", 5,
                 "Corrected codes are solid; correction-off controls are hollow; gray is the physical reference.")
    slide.shapes.add_picture(str(FIGURE), Inches(1.04), Inches(1.36), width=Inches(11.30), height=Inches(5.18))
    text(slide, 1.04, 6.59, 11.5, 0.26,
         "Source: saved data/ results and report/comparison/figures/ler_vs_p.png; 10,000 shots per marker.", 10, MUTED)
    note(slide, "Source: report/comparison/figures/ler_vs_p.png, generated by python -m qmem compare from checked-in data/ records.")

    slide = base(prs, "Five-round Z-basis results", 6,
                 "Failures out of 10,000 shots; all three memories use the same storage error probability.")
    add_table(slide,
              [["p", "Physical", "Steane corrected", "Surface corrected"],
               ["0.001", "37", "0", "0"], ["0.003", "101", "4", "3"],
               ["0.010", "315", "48", "44"], ["0.030", "902", "374", "322"]],
              0.82, 1.58, 11.68, 3.93, [2.06, 2.62, 3.50, 3.50], 19)
    text(slide, 0.89, 5.88, 11.42, 0.50,
         "Both corrected codes beat the physical reference in all 24 matched settings.", 20, NAVY, True)
    note(slide, "Source: report/comparison/summary.md and summary.csv, Z basis, five rounds, correction on.")

    slide = base(prs, "Steane: measured syndrome, physical recovery", 7)
    block(slide, 0.76, 1.47, 5.54, 3.97, "Anandteertha's implementation", "Qiskit Aer stabilizer circuit\nSeven data qubits; one reused ancilla\nThree X and three Z checks\nThe lookup sees check bits, not the injected error.", TEAL, 18)
    block(slide, 6.52, 1.47, 6.02, 3.97, "A test you can run", "Inject X on data qubit 4 with p = 0.\nZ-check syndrome points to qubit 4.\nCorrection on: 0/100 failures.\nCorrection off: 100/100 failures.", BLUE, 18)
    text(slide, 0.85, 5.79, 11.65, 0.58,
         "At p = 0.03 and five rounds: 374 corrected vs 3,826 uncorrected failures / 10,000.", 18, NAVY, True)
    note(slide, "Sources: notebooks/quantum_memory_demo.ipynb, section 2; data/steane/summary.md; tests/test_steane.py.")

    slide = base(prs, "Surface: local checks and a logical frame", 8)
    block(slide, 0.76, 1.47, 5.54, 3.97, "Dimitri's implementation", "Stim rotated distance-three circuit\nNine data + eight check qubits\nPyMatching decodes detector results\nCorrection changes the logical frame in software.", ORANGE, 18)
    block(slide, 6.52, 1.47, 6.02, 3.97, "A test you can run", "An X on D3 and D6 is miscorrected.\nAn X on D0, D3, and D6 produces no check result but flips the logical value.\nSingle data faults are corrected.", BLUE, 18)
    text(slide, 0.85, 5.79, 11.65, 0.58,
         "At p = 0.03 and five rounds: 322 corrected vs 2,238 uncorrected failures / 10,000.", 18, NAVY, True)
    note(slide, "Sources: notebooks/quantum_memory_demo.ipynb, sections 3 and 7; data/surface/summary.md; tests/test_surface.py.")

    slide = base(prs, "The two corrected codes are close", 9)
    block(slide, 0.76, 1.50, 5.55, 3.75, "Observed difference", "Three of 24 pointwise Fisher tests have unadjusted p < 0.05. None meets 0.05/24.\nThe current shots do not establish a code ranking.", TEAL, 19)
    block(slide, 6.53, 1.50, 6.00, 3.75, "Resources at five rounds", "Steane: 8 qubits, 129 CNOTs\nSurface: 17 qubits, 120 CNOTs\nThese are circuit counts with ideal operations, not measured hardware time.", ORANGE, 19)
    text(slide, 0.84, 5.65, 11.72, 0.68,
         "Zero failures in 10,000 shots still permits a pointwise 95% rate up to about 3.84 × 10⁻⁴.", 19, NAVY, True)
    note(slide, "Sources: report/comparison/summary.md; report/comparison/shots_advice.csv; report/comparison/summary.csv.")

    slide = base(prs, "Open problems have concrete triggers", 10)
    add_table(slide,
              [["Problem", "Trigger", "Next test"],
               ["Noisy checks", "Notebook: 89 → 288 / 20,000 when measurement flips are added", "Add gate, reset, and measurement noise to both codes"],
               ["Multiple faults", "Steane and surface two-fault counterexamples", "Test larger distance and fault pairs"],
               ["Rare events", "0/10,000 at low p", "Add shots and report intervals"],
               ["Different starts", "Steane encodes; surface first checks project", "Align preparation boundary"]],
              0.76, 1.52, 11.80, 4.94, [2.23, 5.07, 4.50], 14)
    text(slide, 0.87, 6.59, 11.6, 0.25,
         "The noisy-check run is a surface-only example, not a matched code comparison.", 10, MUTED)
    note(slide, "Sources: notebooks/quantum_memory_demo.ipynb, section 7; tests/test_steane.py; tests/test_surface.py; report3.pdf, section 7.")

    slide = base(prs, "Reproduce the result", 11)
    block(slide, 0.77, 1.48, 5.68, 4.20, "Repository", "github.com/twang48_ncstate/\nquantum-error-detection\n\nREADME: install, test, run\nnotebooks/quantum_memory_demo.ipynb\nreport3.pdf and project.pptx", TEAL, 18)
    block(slide, 6.68, 1.48, 5.86, 4.20, "Commands", "pip install -e \".[test]\" -r requirements-surface.txt -r requirements-analysis.txt -r requirements-notebook.txt\n\npython -m pytest -q\npython -m qmem compare", BLUE, 17)
    text(slide, 0.87, 6.07, 11.64, 0.47,
         "Saved data, raw counts, audit scripts, and the figure are all in the repository.", 18, NAVY, True)

    slide = base(prs, "Individual contributions", 12)
    block(slide, 0.75, 1.48, 3.79, 4.62, "Anandteertha Rao", "Steane circuit and lookup\nSweep, tests, raw-count audit\nSteane method and findings\nFinal report and presentation", TEAL, 18)
    block(slide, 4.76, 1.48, 3.79, 4.62, "Dimitri Montgomery", "Rotated surface circuit\nPyMatching decoder\nSweep, tests, audit\nDemo notebook and notes", ORANGE, 18)
    block(slide, 8.77, 1.48, 3.79, 4.62, "Teng Wang", "Physical reference\nShared analysis and statistics\nComparison checks and figures", BLUE, 18)
    text(slide, 0.81, 6.39, 11.65, 0.25,
         "Methods, complete data, and references: report3.pdf in the project repository.", 12, MUTED)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUTPUT)
    print(f"Built {OUTPUT} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build()
