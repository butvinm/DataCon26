# FAQ

## What is ChemX, and what's in its repo and HuggingFace datasets?

**ChemX** is the benchmark our task is built on — from the Center for AI in Chemistry, published at **NeurIPS 2025** (Datasets & Benchmarks track). It is a systematic benchmark for extracting structured chemical data from scientific papers, across **10 datasets / 2 tracks** (small molecules + nanomaterials). Our job is to beat its published **single-agent** baseline on at least one domain.

### The GitHub repo (`ai-chem/ChemX`)

```
datasets/        # the GOLD annotation CSVs (+ croissants/ metadata)
LLM/             # the baseline extraction pipeline + results
docs/            # mkdocs documentation site
README, LICENSE, mkdocs.yml, requirements.txt
```

- **`datasets/`** — 10 gold CSVs: the 9 scored domains plus `EyeDrops` (EyeDrops has no published baseline metric, which is why it's absent from the task's score table). Plus `croissants/` (Croissant ML-metadata JSON per dataset).
- **`LLM/`** — the baseline and how it was scored:
  - `src/` — `pdf_to_images.py`, `pdf_extraction.py`, `images_extraction.py`, `merge_suppl.py`, **`metric_calc.py`** (the scorer we ported to `core/eval.py`), **`constants.py`** (column + normalization definitions we ported).
  - `data/schemas/` — per-domain **JSON output schemas** (e.g. cocrystals' 7 fields, with `photostability_change` enumerated as `decrease` / `does not change` / `increase`).
  - `data/prompts/` — the baseline's **extraction prompts**.
  - `data/pdfs/` — **gitignored / empty**: the PDFs are NOT shipped. You supply them (this is why we source papers by DOI).
  - `result/` — **three** baseline variants, each with predictions + per-field metrics: `from_single_agent/` (the one we beat — vendored into `core/baselines/`), `from_pdf/`, `from_image/`, plus `metrics/` and an analysis notebook.
- **`docs/`** — a real mkdocs site: `methods/` (extraction_prompts, data_validation, data_extraction, benchmarking, approach), `overview/` (motivation, datasets_description), and a tutorial.

### The HuggingFace datasets (`ai-chem/<Name>`, in the `ai-chem/chemx` collection)

Each domain is a loadable HF dataset (`load_dataset("ai-chem/Co-crystals")`, `train` split) — the **same gold table** as the repo CSV. Per row (one extracted record), the columns are:

- **Paper metadata:** `pdf`, `doi`, `supplementary`, `authors`, `title`, `journal`, `year`, `page`, `access` (1 = open access).
- **The chemical fields** (the scored ones), and — importantly — **rich provenance for each field**: `<field>_origin`, `<field>_type_file` (main paper vs SI), `<field>_page`.

That provenance is what handed us a key insight: for cocrystals, every `SMILES_*_origin` is `chart` / `figure` / `scheme` — the annotators read structures off **figures**, so a text-only agent literally cannot reproduce them. That is exactly why experiment 003's name→SMILES resolution worked. **No PDFs on HuggingFace either** — only the annotations; the provenance/metadata columns are not scored.

### What's NOT in ChemX (gaps we hit)

- The actual **PDFs** (gitignored; we source them by DOI).
- The **magnetic/seltox `.npy` fixed-article lists** (referenced in `metric_calc.py` but not committed) — the reason we could only port those two domains _approximately_, and honestly so.

**In short:** ChemX gives you the gold annotations (with provenance), the scorer, the schemas, the baseline prompts, and three sets of baseline predictions + metrics — everything except the papers themselves. We ported the scorer faithfully (validated to ~1e-16 on cocrystals/nanozymes) and vendored the single-agent predictions as our baseline.
