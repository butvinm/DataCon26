"""SHIPPED web app: upload a paper PDF, extract structured chemical records.

User uploads a PDF and picks a domain (cocrystals supported now). The PDF is parsed
to markdown with docling (OCR off, born-digital papers — the same converter as
``core.papers``), then ``solution.extract`` runs the winning extractor and the rows
are shown as a downloadable table.

The parse -> extract path is factored into module-level helpers (``parse_upload``,
``run_extraction``) so it can be unit-/smoke-tested without launching the server.
"""

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from core import papers
from core.constants import EXTRACTED_COLUMNS
from solution import DOMAINS, extract

SUPPORTED_DOMAINS = sorted(DOMAINS)


def parse_upload(pdf_bytes: bytes) -> str:
    """Parse uploaded PDF bytes to markdown via docling (OCR off), same converter
    as ``core.papers``. Writes the bytes to a temp file and converts directly, so
    arbitrary uploads work (not just the cached eval articles).
    """
    if pdf_bytes[:4] != b'%PDF':
        raise ValueError('Uploaded file is not a valid PDF (missing %PDF header).')

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=True) as tmp:
        tmp.write(pdf_bytes)
        tmp.flush()
        md = papers._converter().convert(tmp.name).document.export_to_markdown()
    return md


def run_extraction(pdf_bytes: bytes, domain: str) -> tuple[str, list[dict]]:
    """Full app path: parse the uploaded PDF to markdown, then extract rows.
    Returns ``(markdown, rows)``.
    """
    markdown = parse_upload(pdf_bytes)
    rows = extract(markdown, domain)
    return markdown, rows


def main() -> None:
    st.set_page_config(page_title='ChemX Extractor', layout='wide')
    st.title('ChemX paper extractor')
    st.caption(
        'Upload a scientific paper PDF and extract structured chemical records. '
        'Powered by the winning DataCon\'26 recipe (cocrystals Macro-F1 0.478).'
    )

    domain = st.selectbox('Domain', SUPPORTED_DOMAINS, index=0)
    uploaded = st.file_uploader('Paper PDF', type=['pdf'])

    if uploaded is None:
        st.info('Upload a born-digital PDF to begin.')
        return

    if not st.button('Extract', type='primary'):
        return

    pdf_bytes = uploaded.getvalue()

    try:
        with st.spinner('Parsing PDF with docling…'):
            markdown = parse_upload(pdf_bytes)
    except Exception as e:
        st.error(f'Failed to parse the PDF: {e}')
        return

    try:
        with st.spinner('Extracting records with Claude + PubChem…'):
            rows = extract(markdown, domain)
    except Exception as e:
        st.error(
            f'Extraction failed: {e}\n\n'
            'If this is an auth error, check that `claude` is logged in '
            '(credentials in ~/.claude/.credentials.json).'
        )
        return

    if not rows:
        st.warning('No records were extracted from this paper.')
        return

    df = pd.DataFrame(rows, columns=EXTRACTED_COLUMNS[domain])
    st.success(f'Extracted {len(df)} record(s).')
    st.dataframe(df, use_container_width=True)

    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button(
        'Download CSV',
        data=csv,
        file_name=f'{Path(uploaded.name).stem}_{domain}.csv',
        mime='text/csv',
    )


if __name__ == '__main__':
    main()
