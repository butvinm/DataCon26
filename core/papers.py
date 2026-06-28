"""Paper parsing — the `paper_loader` seam for the harness and the shipped system.

PDF *sourcing* is not part of the task (the system is given a PDF: the web UI
uploads one; the eval set is populated into core/cache/pdfs/ as a one-time
data-prep step — see scripts/fetch_pdfs.py). So this module assumes the PDF is
present and turns it into markdown with docling (OCR off, born-digital papers),
cached. Experiments may override parsing as part of their variation.
"""

import re
from pathlib import Path

CACHE = Path(__file__).resolve().parent / 'cache'
PDF_DIR = CACHE / 'pdfs'
MD_DIR = CACHE / 'parsed'
IMG_DIR = CACHE / 'images'


def _slug(s: str) -> str:
    return re.sub(r'[^A-Za-z0-9._-]+', '_', str(s)).strip('_')


def render_pages(article: str, dpi: int = 150, max_pages: int | None = 24) -> Path:
    """Render a cached PDF's pages to PNGs (pymupdf), cached under core/cache/images/<slug>/.
    Returns the image directory (containing page_001.png, ...). For the multimodal
    agent, which Reads these images to see structure figures / plots the text loses.
    """
    import fitz

    out = IMG_DIR / _slug(article)
    if out.exists() and any(out.glob('page_*.png')):
        return out
    out.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf_path(article)))
    n = len(doc) if max_pages is None else min(len(doc), max_pages)
    for i in range(n):
        doc[i].get_pixmap(dpi=dpi).save(str(out / f'page_{i + 1:03d}.png'))
    doc.close()
    return out


def _converter():
    """docling converter with OCR off (born-digital papers) and table structure on."""
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.base_models import InputFormat
    opts = PdfPipelineOptions(do_ocr=False, do_table_structure=True)
    return DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})


def pdf_path(article: str) -> Path:
    return PDF_DIR / f'{_slug(article)}.pdf'


def parse_pdf(pdf: Path, article: str) -> str:
    """Parse a PDF to markdown with docling (OCR off), cached. Returns the markdown."""
    MD_DIR.mkdir(parents=True, exist_ok=True)
    md_path = MD_DIR / f'{_slug(article)}.md'
    if md_path.exists() and md_path.stat().st_size > 0:
        return md_path.read_text()

    md = _converter().convert(str(pdf)).document.export_to_markdown()
    md_path.write_text(md)
    return md


def load_paper(article: str) -> str:
    """Default paper_loader body: parse the cached PDF for `article` → markdown.
    Raises with a clear message if the PDF was never provided (run scripts/fetch_pdfs.py
    or drop it into core/cache/pdfs/<slug>.pdf).
    """
    p = pdf_path(article)
    if not (p.exists() and p.read_bytes()[:4] == b'%PDF'):
        raise FileNotFoundError(f'No cached PDF for article {article!r} at {p} — provide it first.')
    return parse_pdf(p, article)


def make_loader(df_gold=None):
    """Build a harness paper_loader: article → markdown from the cached PDF.
    `df_gold` is accepted for signature compatibility but unused (PDFs are keyed
    by article slug, not looked up by DOI at eval time).
    """
    def loader(article: str) -> str:
        return load_paper(article)

    return loader
