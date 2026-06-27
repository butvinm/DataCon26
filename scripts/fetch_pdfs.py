"""Dev data-prep helper: populate core/cache/pdfs/ with open-access PDFs by DOI.

NOT part of the shipped system — PDF sourcing is not part of the task. This just
assembles a local eval set so we can score ourselves against the baseline.
Publishers often bot-block datacenter IPs (403); whatever can't be fetched is
listed for manual download into core/cache/pdfs/<slug>.pdf. Run:
    .venv/bin/python -m scripts.fetch_pdfs --dataset cocrystals
"""

import argparse
import os
import re
from pathlib import Path

import requests

from core import data, papers

UNPAYWALL_EMAIL = os.environ.get('UNPAYWALL_EMAIL', 'alenabelkina1018@gmail.com')
FIXTURE = {
    'cocrystals': Path('tests/fixtures/cocrystals_gold.csv'),
    'nanozymes': Path('tests/fixtures/nanozymes_gold.csv'),
    'magnetic': Path('tests/fixtures/magnetic_gold.csv'),
    'seltox': Path('tests/fixtures/seltox_gold.csv'),
}
_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
    'Accept': 'application/pdf,text/html,*/*',
}


def _oa_pdf_urls(meta: dict) -> list[str]:
    urls = []
    locs = ([meta.get('best_oa_location')] if meta.get('best_oa_location') else []) + (meta.get('oa_locations') or [])
    pmcids = []
    for loc in locs:
        if not loc:
            continue
        for key in ('url_for_pdf', 'url'):
            u = loc.get(key)
            if u and u not in urls:
                urls.append(u)
            if u and ('ncbi.nlm.nih.gov' in u or 'europepmc.org' in u):
                m = re.search(r'(?:PMC)?(\d{6,9})', u.split('/articles/')[-1])
                if m and m.group(1) not in pmcids:
                    pmcids.append(m.group(1))
    # Fallback: EuropePMC's render endpoint serves OA PDFs from datacenter IPs that
    # MDPI/Hindawi/NCBI bot-block. Tried last, after publisher-direct OA PDF links.
    for pmcid in pmcids:
        urls.append(f'https://europepmc.org/articles/PMC{pmcid}?pdf=render')
    return urls


def _download(url: str, dest: Path) -> bool:
    try:
        referer = '/'.join(url.split('/')[:3]) + '/'
        resp = requests.get(url, timeout=60, headers={**_HEADERS, 'Referer': referer})
        resp.raise_for_status()
    except Exception:
        return False
    if not resp.content.startswith(b'%PDF'):
        return False
    dest.write_bytes(resp.content)
    return True


def fetch(doi: str, article: str) -> bool:
    papers.PDF_DIR.mkdir(parents=True, exist_ok=True)
    dest = papers.pdf_path(article)
    if dest.exists() and dest.read_bytes()[:4] == b'%PDF':
        return True
    try:
        meta = requests.get(f'https://api.unpaywall.org/v2/{doi}', params={'email': UNPAYWALL_EMAIL}, timeout=30).json()
    except Exception:
        return False
    for url in _oa_pdf_urls(meta):
        if _download(url, dest):
            return True
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', default='cocrystals')
    args = ap.parse_args()
    ds = args.dataset

    df = data.prepare_gold(ds, data.load_gold(ds, local_path=str(FIXTURE[ds]) if ds in FIXTURE else None))
    rows = df[['pdf', 'doi']].dropna().drop_duplicates('pdf').sort_values('pdf')

    missing = []
    for _, r in rows.iterrows():
        ok = fetch(r['doi'], r['pdf'])
        print(f"{'OK  ' if ok else 'MISS'} {r['pdf']:16s} {r['doi']}")
        if not ok:
            missing.append((r['pdf'], r['doi']))

    if missing:
        print(f"\n{len(missing)} need manual download into core/cache/pdfs/ (save as <article>.pdf):")
        for art, doi in missing:
            print(f"  {papers._slug(art)}.pdf   https://doi.org/{doi}")


if __name__ == '__main__':
    main()
