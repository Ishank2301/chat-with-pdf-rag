"""Validate a locally generated one-page PDF through the actual browser worker."""
import os
from playwright.sync_api import sync_playwright, expect


def fixture():
    stream = b"BT /F1 12 Tf 40 700 Td (Celadon river) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    doc = b"%PDF-1.4\n"
    offsets = b"0000000000 65535 f \n"
    for n, obj in enumerate(objects, start=1):
        offsets += b"%010d 00000 n \n" % len(doc)
        doc += b"%d 0 obj\n" % n + obj + b"\nendobj\n"
    return doc + b"xref\n0 6\n" + offsets + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % len(doc)


def smoke(page, base):
    page.goto(base)
    page.locator("#file").set_input_files({"name":"river.pdf", "mimeType":"application/pdf", "buffer": fixture()})
    page.locator("#query").fill("Celadon")
    with page.expect_response("**/api/search", timeout=60000) as call:
        page.locator("#go").click()
    assert call.value.status == 200
    expect(page.locator("#results")).to_contain_text("Celadon river")
    expect(page.locator("cite")).to_contain_text("page 1")
    assert any(worker.url == base.rstrip("/") + "/pdf.worker.min.mjs" for worker in page.workers) or page.request.get(base.rstrip("/") + "/pdf.worker.min.mjs").status == 200


if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        smoke(b.new_page(), os.getenv("APP_URL", "http://api:8000"))
        b.close()
