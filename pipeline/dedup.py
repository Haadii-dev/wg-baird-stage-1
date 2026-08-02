"""
Category near-duplicate handling for messy free-text fields (Product Type,
and reusable for any similar column).
"""

import re
from difflib import SequenceMatcher
import pandas as pd


def normalize_category(s: str) -> str:
    s = str(s).lower().strip()
    s = re.sub(r"[\s/]+", " ", s)
    s = re.sub(r"[^\w\s]", "", s)
    return s.strip()


def auto_merge_by_normalization(series: pd.Series) -> pd.Series:
    
    counts = series.value_counts()
    norm_groups = {}
    for value, count in counts.items():
        key = normalize_category(value)
        norm_groups.setdefault(key, []).append((value, count))

    canonical_map = {}
    for key, variants in norm_groups.items():
        if len(variants) > 1:
            canonical = max(variants, key=lambda vc: vc[1])[0]
            for value, _ in variants:
                canonical_map[value] = canonical

    return series.replace(canonical_map)


def detect_near_duplicates(series: pd.Series, threshold: float = 0.90) -> pd.DataFrame:
    
    values = series.value_counts().index.tolist()
    candidates = []
    seen = set()
    for i, a in enumerate(values):
        for b in values[i + 1:]:
            pair_key = tuple(sorted([a, b]))
            if pair_key in seen:
                continue
            seen.add(pair_key)
            ratio = SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()
            if ratio >= threshold:
                candidates.append({"value_a": a, "value_b": b, "similarity": round(ratio, 3)})

    return pd.DataFrame(candidates).sort_values("similarity", ascending=False).reset_index(drop=True) if candidates else pd.DataFrame(columns=["value_a", "value_b", "similarity"])


import json
from pathlib import Path


def load_merge_decisions(path) -> dict:
    
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, "r") as f:
        return json.load(f)


def save_merge_decisions(decisions: dict, path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(decisions, f, indent=2)


def get_confirmed_merges(decisions: dict, field: str) -> dict:
    return decisions.get(field, {}).get("confirmed_merges", {})


def get_rejected_pairs(decisions: dict, field: str) -> set:
   
    pairs = decisions.get(field, {}).get("rejected_pairs", [])
    return {tuple(sorted(p)) for p in pairs}


def record_merge(decisions: dict, field: str, variant: str, canonical: str) -> dict:
    
    decisions.setdefault(field, {"confirmed_merges": {}, "rejected_pairs": []})
    decisions[field].setdefault("confirmed_merges", {})
    decisions[field]["confirmed_merges"][variant] = canonical
    return decisions


def record_rejection(decisions: dict, field: str, value_a: str, value_b: str) -> dict:
    
    decisions.setdefault(field, {"confirmed_merges": {}, "rejected_pairs": []})
    decisions[field].setdefault("rejected_pairs", [])
    pair = sorted([value_a, value_b])
    if pair not in decisions[field]["rejected_pairs"]:
        decisions[field]["rejected_pairs"].append(pair)
    return decisions


def filter_undecided(candidates: pd.DataFrame, field: str, decisions: dict) -> pd.DataFrame:
   
    if candidates.empty:
        return candidates

    confirmed = get_confirmed_merges(decisions, field)
    rejected = get_rejected_pairs(decisions, field)

    def is_decided(row) -> bool:
        if row["value_a"] in confirmed or row["value_b"] in confirmed:
            return True
        if tuple(sorted([row["value_a"], row["value_b"]])) in rejected:
            return True
        return False

    mask = ~candidates.apply(is_decided, axis=1)
    return candidates[mask].reset_index(drop=True)