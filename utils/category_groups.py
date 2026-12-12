"""კატეგორიების ხე UI-სთვის — config/category_tree.json (utils/categorizer.py).

add_group_column() DataFrame-ს უმატებს:
  - "მომწოდებლის კატეგორია" — ორიგინალი (ბაზაში შენახული) კატეგორია
  - "კატეგორია"  — ერთიანი ხის ფოთოლი (ქართული სახელი)
  - "ჯგუფი"      — ზედა დონის ჯგუფი (ქართული სახელი)
  - "category_id" / "group_id" — სტაბილური id-ები ბაზისა და საიტისთვის
  - "საიტზე"     — ჩანს თუ არა საიტზე (visible_on_site)
  - "კატეგორიზაცია" — როგორ დადგინდა: override / path / alias / alias+name / name / review
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from utils import categorizer

RAW_COL = "მომწოდებლის კატეგორია"


def get_group_definitions() -> list[dict]:
    """ჯგუფების სია order-ის მიხედვით (label = ქართული სახელი)."""
    out = []
    for g in categorizer.groups():
        out.append({
            **g,
            "label": g["ka"],
            "categories": [leaf["ka"] for leaf in g["leaves"]],
        })
    return out


def get_fallback_group() -> str:
    return categorizer.leaf_info(categorizer.fallback_leaf()).group_ka


@lru_cache(maxsize=1)
def _label_to_leaf() -> dict[str, str]:
    return {leaf.ka: leaf.id for leaf in categorizer.leaves().values()}


@lru_cache(maxsize=50_000)
def _categorize_cached(raw: str, name: str, distributor: str) -> tuple[str, str]:
    res = categorizer.categorize(raw, name, distributor)
    return res.leaf_id, res.method


def clear_cache() -> None:
    _categorize_cached.cache_clear()
    _label_to_leaf.cache_clear()
    categorizer.reload()


def resolve_category_group(category: str, distributor: str | None = None, name: str = "") -> str:
    """ჯგუფის სახელი — category შეიძლება იყოს ფოთლის სახელი ან მომწოდებლის კატეგორია."""
    leaf_id = _label_to_leaf().get(str(category or "").strip())
    if not leaf_id:
        leaf_id, _ = _categorize_cached(str(category or ""), str(name or ""), str(distributor or ""))
    return categorizer.leaf_info(leaf_id).group_ka


def add_group_column(
    df: pd.DataFrame,
    category_col: str = "კატეგორია",
    distributor_col: str = "მომწოდებელი",
    name_col: str = "დასახელება",
) -> pd.DataFrame:
    """ერთიანი კატეგორია + ჯგუფი. განმეორებით გამოძახება უსაფრთხოა."""
    if df.empty or category_col not in df.columns or "category_id" in df.columns:
        return df
    out = df.copy()
    out[RAW_COL] = out[category_col].fillna("").astype(str)
    names = out[name_col].fillna("").astype(str) if name_col in out.columns else pd.Series("", index=out.index)
    dists = (
        out[distributor_col].fillna("").astype(str)
        if distributor_col in out.columns
        else pd.Series("", index=out.index)
    )
    results = [
        _categorize_cached(raw, name, dist)
        for raw, name, dist in zip(out[RAW_COL], names, dists)
    ]
    leaf_ids = [r[0] for r in results]
    infos = [categorizer.leaf_info(lid) for lid in leaf_ids]
    out["category_id"] = leaf_ids
    out["group_id"] = [i.group_id for i in infos]
    out[category_col] = [i.ka for i in infos]
    out["ჯგუფი"] = [i.group_ka for i in infos]
    out["საიტზე"] = [i.visible_on_site for i in infos]
    out["კატეგორიზაცია"] = [r[1] for r in results]
    return out


def groups_for_categories(categories: list[str]) -> dict[str, list[str]]:
    """ჯგუფი → კატეგორიების სია (მხოლოდ მოცემული კატეგორიებიდან)."""
    result: dict[str, list[str]] = {}
    for cat in categories:
        group = resolve_category_group(cat)
        result.setdefault(group, []).append(cat)
    for group in result:
        result[group] = sorted(result[group])
    return result


def expand_enabled_groups(
    enabled_groups: list[str],
    available_categories: list[str],
) -> list[str]:
    """ჩართული ჯგუფები → ფილტრისთვის ბაზის კატეგორიების სია."""
    if not enabled_groups:
        return []

    grouped = groups_for_categories(available_categories)
    enabled: list[str] = []
    for group in enabled_groups:
        enabled.extend(grouped.get(group, []))
    return sorted(set(enabled))
