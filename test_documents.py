"""Exercise all ingestion modes without starting Ollama or Chroma."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

from docx import Document
from pypdf import PdfWriter

spec = importlib.util.spec_from_file_location(
    "document_loader", Path(__file__).parent / "core" / "document_loader.py"
)
loader_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loader_module)


class DocumentTests(unittest.TestCase):
    def test_ingestion_modes(self):
        loader = loader_module.DocumentLoader()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "note.md").write_text("# Header", encoding="utf-8")
            (root / "other.txt").write_text("Hello", encoding="utf-8")
            (root / "ignored.bin").write_bytes(b"ignore")
            doc = Document()
            doc.add_paragraph("Intro")
            doc.add_table(rows=1, cols=1).cell(0, 0).text = "Sample"
            doc.save(root / "memo.docx")
            streamed = [d for batch in loader.load_directory_streaming(folder, 2) for d in batch]
            for documents in (streamed, loader.load_directory(folder), loader.load_documents_parallel(folder)):
                self.assertEqual({item["format"]: item["text"] for item in documents},
                                 {"docx": "Intro\nSample", "text": "Hello", "markdown": "# Header"})

    def test_blank_pdf_needs_ocr(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "blank.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=100, height=100)
            writer.write(path)
            with self.assertRaisesRegex(ValueError, "OCR"):
                loader_module.DocumentLoader().load_text_file(str(path))
