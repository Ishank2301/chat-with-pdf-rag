"""Copy only the hosted API and its matching browser assets."""
import shutil
import sys
from pathlib import Path

target = Path(sys.argv[1])
target.mkdir(parents=True)
(target / "web").mkdir()
for name in ['main.py', 'vercel.json', 'requirements.txt', 'web/index.html', 'web/app.mjs', 'web/style.css', 'web/pdf.min.mjs', 'web/pdf.worker.min.mjs', 'web/PDFJS-LICENSE.txt']:
    source = Path("hosted") / name
    if source.is_symlink() or not source.stat().st_size:
        raise ValueError("Invalid release input")
    shutil.copyfile(source, target / name)
