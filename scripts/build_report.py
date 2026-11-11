"""Build the editable Group 4 report as a PDF with Pandoc and XeLaTeX.

From the repository root: python scripts/build_report.py
Requires pandoc and xelatex on PATH. The existing comparison figures are inputs.
"""

from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "report" / "technical_report.md"
FIGURE = ROOT / "report" / "comparison" / "figures" / "ler_vs_p.pdf"
OUTPUT = ROOT / "report" / "technical_report.pdf"


def main() -> None:
    for name in ("pandoc", "xelatex"):
        if shutil.which(name) is None:
            raise SystemExit(f"{name} is required to build the PDF; install it and retry")
    for path in (SOURCE, FIGURE):
        if not path.is_file():
            raise SystemExit(f"required report input is missing: {path}")
    command = [
        "pandoc", str(SOURCE), "--standalone", "--from=markdown+tex_math_dollars",
        "--pdf-engine=xelatex", f"--resource-path={SOURCE.parent}",
        "--output", str(OUTPUT),
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    print(f"Built {OUTPUT}")


if __name__ == "__main__":
    main()
