"""Build the Group 4 report PDFs with Pandoc and XeLaTeX.

From the repository root: python scripts/build_report.py report3
Use ``report2`` to rebuild the earlier HW5 report.
Requires pandoc and xelatex on PATH. The existing comparison figures are inputs.
"""

import argparse
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
FIGURE = ROOT / "report" / "comparison" / "figures" / "ler_vs_p.pdf"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", choices=("report2", "report3"), nargs="?", default="report3")
    args = parser.parse_args()
    source_name = "technical_report.md" if args.report == "report2" else "report3.md"
    source = ROOT / "report" / source_name
    output = ROOT / f"{args.report}.pdf"
    for name in ("pandoc", "xelatex"):
        if shutil.which(name) is None:
            raise SystemExit(f"{name} is required to build the PDF; install it and retry")
    for path in (source, FIGURE):
        if not path.is_file():
            raise SystemExit(f"required report input is missing: {path}")
    command = [
        "pandoc", str(source), "--standalone", "--from=markdown+tex_math_dollars",
        "--pdf-engine=xelatex", f"--resource-path={source.parent}",
        "--output", str(output),
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    print(f"Built {output}")


if __name__ == "__main__":
    main()
