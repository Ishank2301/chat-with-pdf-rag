from pathlib import Path
import shutil
base = Path(__file__).parent
pdf = base.parent / "demo/node_modules/pdfjs-dist"
for file in ("pdf.min.mjs", "pdf.worker.min.mjs"):
    shutil.copy(pdf / "build" / file, base / "web" / file)
shutil.copy(pdf / "LICENSE", base / "web/PDFJS-LICENSE.txt")
