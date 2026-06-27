"""The ONLY scorer. Faithful port of ChemX LLM/src/metric_calc.py.

Scoring is per-article, column-wise multiset string-matching, averaged over
articles — exactly as ChemX does it, so our Macro-F1 is directly comparable to
the published single-agent baseline. The matching asymmetry (gold normalized,
predictions taken raw) is intentional and replicated; see normalize_gold vs
normalize_pred. Do not change the algorithm — fidelity is validated against the
published metrics by scripts/validate_eval.py.
"""

from copy import deepcopy

import pandas as pd
from rdkit import Chem
from rdkit import RDLogger

from . import constants

RDLogger.DisableLog('rdApp.*')


def convert_comma(x) -> str:
    """Commas to periods (numeric columns), mirroring ChemX."""
    try:
        return str(x.replace(',', '.'))
    except Exception:
        return str(x)


def canon_smiles(x):
    """RDKit-canonicalize a SMILES; leave unchanged if RDKit can't parse it."""
    mol = Chem.MolFromSmiles(x)
    return Chem.MolToSmiles(mol) if mol is not None else x


def normalize_gold(dataset: str, df: pd.DataFrame) -> pd.DataFrame:
    """Apply ChemX's gold-side normalization: comma conversion, target_relation
    fix, fillna NOT_DETECTED, and SMILES canonicalization for the four datasets
    that get it. Caller is responsible for the access filter and column subset.
    """
    df = df.copy()
    for col in constants.NUMERIC_COLUMNS[dataset]:
        df[col] = df[col].apply(convert_comma)

    if dataset in ('oxazolidinone', 'benzimidazole'):
        df['target_relation'] = df['target_relation'].apply(lambda x: '=' if x == "'='" else x)

    df = df.fillna('NOT_DETECTED')

    if dataset in ('oxazolidinone', 'benzimidazole', 'cocrystals', 'complexes'):
        for col in constants.SMILES_COLS[dataset]:
            df[col] = df[col].apply(canon_smiles)

    return df


def normalize_pred(dataset: str, df: pd.DataFrame) -> pd.DataFrame:
    """Mirror ChemX's single_agent prediction handling: drop duplicates only.
    Deliberately does NOT canonicalize SMILES or convert commas — predictions are
    scored raw. This is what keeps our scores comparable to the single_agent
    baseline we must beat (and is why a SMILES-canonicalizing agent can win the
    SMILES fields the baseline scored 0.0 on).
    """
    return df.drop_duplicates()


def calc_metrics(df_true: pd.DataFrame, df_pred: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Per-column tp/fp/fn/precision/recall/f1 via multiset string matching,
    for a single article. Identical logic to ChemX calc_metrics.
    """
    metrics = {}
    for col in cols:
        true_values = list(df_true[col].astype(str).values) if col in df_true else []
        pred_values = list(df_pred[col].astype(str).values) if col in df_pred else []

        pv = deepcopy(pred_values)
        tp = 0
        for val in true_values:
            if val in pv:
                pv.pop(pv.index(val))
                tp += 1

        tv = deepcopy(true_values)
        fp = 0
        for val in pred_values:
            if val in tv:
                tv.pop(tv.index(val))
            else:
                fp += 1

        pv = deepcopy(pred_values)
        fn = 0
        for val in true_values:
            if val in pv:
                pv.pop(pv.index(val))
            else:
                fn += 1

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        metrics[col] = {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}

    return pd.DataFrame(metrics).T


def score(dataset: str, df_gold: pd.DataFrame, df_pred: pd.DataFrame, articles: list[str] | None = None) -> pd.DataFrame:
    """Aggregate per-article metrics into the ChemX per-field metrics table.

    df_gold and df_pred must already be normalized (normalize_gold / normalize_pred)
    and carry a lowercased 'pdf' column. Returns a DataFrame indexed by field with
    columns tp/fp/fn/precision/recall/f1, averaged over `articles` (defaults to the
    unique gold articles). Macro-F1 is `score(...)['f1'].mean()`.
    """
    cols = constants.EXTRACTED_COLUMNS[dataset]
    if articles is None:
        articles = list(pd.Series(df_gold['pdf'].unique()))

    total = pd.DataFrame({c: {"tp": 0, "fp": 0, "fn": 0, "precision": 0, "recall": 0, "f1": 0} for c in cols}).T
    for article in articles:
        g = df_gold.loc[df_gold['pdf'] == article][cols]
        p = df_pred.loc[df_pred['pdf'] == article][cols] if 'pdf' in df_pred else df_pred.iloc[0:0]
        total = total + calc_metrics(g, p, cols)

    return total / len(articles)


def macro_f1(metrics: pd.DataFrame) -> float:
    """Macro-F1 = unweighted mean of per-field F1 (matches ChemX README numbers)."""
    return float(metrics['f1'].mean())
