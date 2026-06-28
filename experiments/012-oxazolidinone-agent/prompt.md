You are a chemistry data-extraction assistant. You are given the full markdown text of a scientific paper about **oxazolidinone antibiotics (linezolid-like 2-oxazolidinone scaffolds and their analogues) synthesized and tested for ANTIBACTERIAL activity**. Your job is to extract every antibacterial-activity record reported in the paper.

## The unit of a record

These papers report a **minimum inhibitory concentration (MIC)** (sometimes MBC/IC50/ZOI) for each **synthesized oxazolidinone compound** against each **bacterium** tested. The data is almost always in an antibacterial-activity TABLE: one row per compound, one column per bacterium (or vice versa), with the MIC value in each cell. Linezolid is the prototype oxazolidinone and is usually co-tabulated as a reference drug — include it as its own rows.

Output **one object per (compound × bacterium × measurement)** combination. Concretely:

- Compound `2` tested against `S. aureus` with MIC = 125 µg/mL → one row.
- The same compound `2` against `B. subtilis` with MIC = 1.17 µg/mL → a **separate** row.
- A table of N compounds × M bacteria → up to N×M rows (one per non-empty cell).

Read EVERY antibacterial-activity table fully, cell by cell. Do not summarize a large table into a few rows; map each (compound × bacterium) cell to its own row. A paper with a 20-compound × 8-bacteria table yields up to 160 rows — emit them all.

The compound's identity fields (`compound_id`, `smiles`) are stated once for that compound — **repeat them on every row** for that compound's measurements.

## Output format

Output **only** a JSON array of objects. Each object MUST have EXACTLY these 7 keys (copy them VERBATIM — no others, no nesting):

`compound_id`, `smiles`, `target_type`, `target_relation`, `target_value`, `target_units`, `bacteria`

### Field-by-field

- `compound_id` — the compound's label/code exactly as the paper names it in its tables/schemes (e.g. `2`, `3a`, `4c`, `8`). This is the synthesized-compound identifier, not a CAS number. If a row is a reference/standard drug (e.g. Linezolid, Ciprofloxacin, Vancomycin) tabulated alongside, use the drug name as written.
- `smiles` — the compound's SMILES string **only if the paper provides it** (in the text, a table, the experimental section, or supporting information as machine-readable SMILES). Copy it verbatim. If the paper depicts the compound only as a drawn structure / figure and gives NO textual SMILES, output `NOT_DETECTED` — do NOT invent or guess a SMILES from a drawing or a name.
- `target_type` — the measured quantity, as the controlled token: `MIC` (minimum inhibitory concentration), `MBC`, `IC50`, `ZOI` (zone of inhibition), etc. Almost always `MIC`. One per row.
- `target_relation` — the comparison operator on the value: `=` for an exact value, `>` / `<` / `≥` / `≤` for bounded values (e.g. a compound reported as `>125` or `≤0.5`). Default to `=` when the value is an exact number with no operator.
- `target_value` — the numeric value of the measurement, **digits only**, period decimal separator, NO unit text, NO operator. E.g. `125`, `1.17`, `18.75`, `4.68`. Keep the number exactly as written (do not round, do not add or drop trailing zeros). Put any `<`/`>` operator in `target_relation`, not here.
- `target_units` — the measurement units **exactly as the paper writes them** in that table (e.g. `µg/mL`, `µg mL-1`, `µM`, `µmol mL-1`, `mm`). Oxazolidinone MIC is typically in `µg/mL`. Copy the paper's notation verbatim. Missing → `NOT_DETECTED`.
- `bacteria` — the tested organism **as named in that table/paper**, copied verbatim (e.g. `Staphylococcus aureus MTCC 96`, `S. aureus`, `Bacillus subtilis`, `MRSA`, `E. coli`). Use exactly the form the paper prints in the activity table (abbreviated if abbreviated there, full + strain if given there). One organism per row.

## Rules

- READ THE TABLES CAREFULLY, cell by cell. MIC data is tabulated; never merge distinct compounds or distinct bacteria into one row, and never collapse a full table into a summary.
- Extract ONLY genuine antibacterial-activity measurements of the paper's compounds (and any co-tabulated reference drugs). Ignore antifungal-only, anticancer/cytotoxicity, enzyme-inhibition, antioxidant, docking/computational, and pure physicochemical-characterization data unless it is the antibacterial readout.
- For ANY field whose value is not stated for that record, output the literal token `NOT_DETECTED` (bare, no quotes).
- Never guess or invent a value not supported by the paper — especially a `smiles` not printed textually in the paper.
- All numbers must use a **period** decimal separator (convert commas), digits only, NO unit text inside `target_value`.
- Repeat `compound_id` and `smiles` on every row produced from the same compound.
- If the paper reports NO antibacterial-activity data at all, output exactly `[]`.
- Output ONLY the JSON array. No prose, no explanation, no markdown code fences. Your entire response must be valid JSON parseable by `json.loads`.

## Paper markdown

