"""პროდუქტის კატეგორიზაცია ერთიან ხეზე — config/category_tree.json.

ყველა პროდუქტი იღებს ერთ ფოთოლ-კატეგორიას (leaf id, მაგ. ``cpu``, ``mice``).
თანმიმდევრობა:
  1. ხელით მითითებული გადაფარვა (config/category_overrides.json, review გვერდიდან)
  2. Alta-ს სახელის "გზა" (მაგ. "PC Components/ Case/ ...") → aliases
  3. მომწოდებლის კატეგორია → aliases (ზუსტი, case-insensitive)
     - თუ alias სიაა, ფოთოლს ირჩევს სახელით, მხოლოდ ამ სიიდან
  4. სახელის წესები (name_rules) თანმიმდევრობით
  5. სხვა შემთხვევაში → needs_review
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
TREE_PATH = _ROOT / "config" / "category_tree.json"
OVERRIDES_PATH = _ROOT / "config" / "category_overrides.json"

# მომწოდებლები, რომელთა სახელიც იწყება კატეგორიის გზით ("TV/ QLED/ Samsung/ ...")
PATH_DISTRIBUTORS = {"alta"}


@dataclass(frozen=True)
class Leaf:
    id: str
    ka: str
    en: str
    group_id: str
    group_ka: str
    group_en: str
    visible_on_site: bool


@dataclass(frozen=True)
class Result:
    leaf_id: str
    method: str  # override | alias | alias+name | path | name | review


@lru_cache(maxsize=1)
def _tree() -> dict:
    with TREE_PATH.open(encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def leaves() -> dict[str, Leaf]:
    out: dict[str, Leaf] = {}
    for g in _tree()["groups"]:
        for leaf in g["leaves"]:
            out[leaf["id"]] = Leaf(
                id=leaf["id"],
                ka=leaf["ka"],
                en=leaf["en"],
                group_id=g["id"],
                group_ka=g["ka"],
                group_en=g["en"],
                visible_on_site=bool(leaf.get("visible_on_site", g.get("visible_on_site", True))),
            )
    return out


def groups() -> list[dict]:
    return sorted(_tree()["groups"], key=lambda g: g.get("order", 50))


def fallback_leaf() -> str:
    return _tree().get("fallback", "needs_review")


@lru_cache(maxsize=1)
def _aliases() -> dict[str, list[str]]:
    out = {}
    for raw, val in _tree()["aliases"].items():
        out[_norm(raw)] = val if isinstance(val, list) else [val]
    return out


@lru_cache(maxsize=1)
def _generic() -> set[str]:
    return {_norm(x) for x in _tree().get("generic_categories", [])}


@lru_cache(maxsize=1)
def _weak() -> dict[str, set[str]]:
    return {
        _norm(dist): {_norm(x) for x in cats}
        for dist, cats in _tree().get("weak_categories", {}).items()
    }


@lru_cache(maxsize=1)
def _rules() -> list[tuple[str, re.Pattern, re.Pattern | None]]:
    compiled = []
    for r in _tree()["name_rules"]:
        any_re = re.compile("|".join(f"(?:{p})" for p in r["any"]), re.IGNORECASE)
        not_re = (
            re.compile("|".join(f"(?:{p})" for p in r["not"]), re.IGNORECASE)
            if r.get("not")
            else None
        )
        compiled.append((r["leaf"], any_re, not_re))
    return compiled


def load_overrides() -> dict:
    """{"by_raw": {"distributor|raw category": leaf}, "by_product": {"distributor|name": leaf}}"""
    if not OVERRIDES_PATH.exists():
        return {"by_raw": {}, "by_product": {}}
    with OVERRIDES_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("by_raw", {})
    data.setdefault("by_product", {})
    return data


def save_overrides(data: dict) -> None:
    with OVERRIDES_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
    _overrides_cached.cache_clear()


@lru_cache(maxsize=1)
def _overrides_cached() -> dict:
    return load_overrides()


def reload() -> None:
    """კონფიგის ხელახლა ჩატვირთვა (UI-დან ცვლილების შემდეგ)."""
    for fn in (_tree, leaves, _aliases, _generic, _weak, _rules, _overrides_cached):
        fn.cache_clear()


def _norm(text: str) -> str:
    text = html.unescape(str(text or "")).strip().lower()
    return re.sub(r"\s+", " ", text)


def override_key(distributor: str, text: str) -> str:
    return f"{_norm(distributor)}|{_norm(text)}"


def match_name(name: str, candidates: list[str] | None = None) -> str | None:
    text = _norm(name)
    for leaf, any_re, not_re in _rules():
        if candidates is not None and leaf not in candidates:
            continue
        if any_re.search(text) and not (not_re and not_re.search(text)):
            return leaf
    return None


def _path_segments(name: str) -> list[str]:
    """Alta: "PC Components/ Case/ Miditower/ ASUS ..." → ["miditower", "case", "pc components"]."""
    parts = [p.strip() for p in html.unescape(str(name or "")).split("/")]
    if len(parts) < 2:
        return []
    return [_norm(p) for p in reversed(parts[:-1]) if p]


def categorize(raw_category: str, name: str, distributor: str = "") -> Result:
    ov = _overrides_cached()
    if name:
        hit = ov["by_product"].get(override_key(distributor, name))
        if hit:
            return Result(hit, "override")
    raw = _norm(raw_category)
    hit = ov["by_raw"].get(override_key(distributor, raw))
    if hit:
        return Result(hit, "override")

    aliases = _aliases()
    segments = _path_segments(name) if _norm(distributor) in PATH_DISTRIBUTORS else []
    for seg in segments:
        cands = aliases.get(seg)
        if cands:
            if len(cands) == 1:
                return Result(cands[0], "path")
            leaf = match_name(name, cands)
            return Result(leaf or cands[-1], "path")

    # სუსტი კატეგორია (მაგ. Alta-ს კლიენტის keyword-ით გამოცნობილი) — სახელი უფრო სანდოა
    if raw in _weak().get(_norm(distributor), set()):
        leaf = match_name(name)
        if leaf:
            return Result(leaf, "name")

    cands = aliases.get(raw)
    if cands:
        if len(cands) == 1:
            return Result(cands[0], "alias")
        leaf = match_name(name, cands)
        if leaf:
            return Result(leaf, "alias+name")
        # კანდიდატებიდან ვერცერთი — ვცდით ზოგად წესებს, მერე ბოლო კანდიდატს
        return Result(match_name(name) or cands[-1], "alias+name")

    leaf = match_name(name)
    if leaf:
        return Result(leaf, "name")
    return Result(fallback_leaf(), "review")


def leaf_info(leaf_id: str) -> Leaf:
    return leaves().get(leaf_id) or leaves()[fallback_leaf()]
