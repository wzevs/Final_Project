"""Storera ექსელის სვეტები და აღწერის ფორმატი."""

from __future__ import annotations

import html
import json
import re
from functools import lru_cache
from pathlib import Path

from utils.spec_extractor import extract_specs

PRODUCT_CONDITION_COL = (
    "პროდუქტის მდგომარეობა(New = 1, Sale = 2, Out of stock = 3, "
    "Last item = 4, Custom one = 5, Custom second = 6, No Label = 0 ან ცარიელი)"
)

STORERA_COLUMNS = [
    "ID",
    "PID",
    "შიდა კოდი",
    "სახელი",
    "კატეგორია",
    "ფასი",
    "ძველი ფასი",
    "რაოდენობა",
    "პრიორ.",
    "აქტიური",
    "ბარკოდი",
    "კონტრ.რაოდ.",
    "წონა",
    "სიგრძე",
    "სიგანე",
    "სიმაღლე",
    PRODUCT_CONDITION_COL,
    "დაიმალოს პირველი ვარიანტი",
    "შიდა კომენტარი",
    "1C / FINA / FMG",
    "SEO Title",
    "SEO Description",
    "ვალუტა",
    "აღწერა",
    "გამოჩნდეს Facebook shop-ში",
    "გამოჩნდეს Extra.ge-ზე",
    "გამოჩნდეს Google Shopping-ში",
    "სურათის ლინკი",
]

_CATEGORY_MAP_PATH = (
    Path(__file__).resolve().parent.parent / "config" / "storera_category_map.json"
)


@lru_cache(maxsize=1)
def _load_category_map() -> dict:
    with _CATEGORY_MAP_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def resolve_storera_category(category: str, group: str = "") -> str | None:
    cfg = _load_category_map()
    by_cat = cfg.get("by_category", {})
    by_group = cfg.get("by_group", {})
    cat = str(category or "").strip()
    grp = str(group or "").strip()
    if cat in by_cat:
        return by_cat[cat]
    if grp in by_group:
        return by_group[grp]
    return cfg.get("default")


def _clean_title(name: str, brand: str, sku: str) -> str:
    text = html.unescape(str(name or "").strip())
    text = re.sub(r"\s+", " ", text)
    if brand and brand.lower() not in ("unknown", "alta") and brand.lower() not in text.lower():
        text = f"{brand} {text}"
    if sku and sku not in text:
        text = f"{text} ({sku})"
    return text[:250]


def _seo_title(title: str, sku: str) -> str:
    base = re.sub(r"\s+", " ", html.unescape(title)).strip()
    if sku and sku not in base:
        return f"{sku} {base}"[:120]
    return base[:120]


def _seo_description(description: str) -> str:
    plain = description.replace("\n", " ").strip()
    return plain[:160]


def build_description(
    brand: str,
    name: str,
    sku: str,
    category: str,
    group: str = "",
) -> str:
    """Storera-ს სტილში სტრუქტურირებული აღწერა."""
    specs = extract_specs(name, category)
    lines: list[str] = [
        "General Information",
        f"Brand:{brand or 'N/A'}",
        f"Model/PN:{sku or 'N/A'}",
        "",
    ]

    grp = str(group or "").lower()
    cat = str(category or "").lower()

    if "მონიტორ" in grp or "monitor" in cat:
        lines.extend(["Display", ""])
        if specs.get("screen_size"):
            lines.append(f"Screen Size:{specs['screen_size']}")
        if specs.get("resolution"):
            lines.append(f"Screen Resolution:{specs['resolution']}")
        if specs.get("panel"):
            lines.append(f"Screen/Panel Type:{specs['panel']}")
        if specs.get("refresh_rate"):
            lines.append(f"Refresh Rate:{specs['refresh_rate']}")
        if specs.get("response_time"):
            lines.append(f"Response Time (GTG):{specs['response_time']}")
        lines.extend(["", "Warranty", "Warranty:24 Months", ""])
    elif any(k in grp for k in ("pc კომპონენტ", "კომპონენტ")) or cat in (
        "processors", "motherboards", "video cards", "ram", "storage", "psu"
    ):
        lines.extend(["Specifications", ""])
        for key, label in (
            ("capacity", "Capacity"),
            ("memory_type", "Memory Type"),
            ("frequency", "Frequency"),
            ("interface", "Interface"),
            ("vram", "Video Memory"),
        ):
            if specs.get(key):
                lines.append(f"{label}:{specs[key]}")
        lines.extend(["", "Warranty", "Warranty:24 Months", ""])
    else:
        lines.extend([
            "Product",
            f"Name:{html.unescape(name)}",
            f"Category:{category or group or 'N/A'}",
            "",
            "Warranty",
            "Warranty:24 Months",
            "",
        ])

    return "\n".join(lines).strip() + "\n"


def build_storera_row(
    *,
    sku: str,
    brand: str,
    name: str,
    category: str,
    group: str,
    price: float,
    quantity: int,
    distributor_code: str = "",
) -> dict:
    title = _clean_title(name, brand, sku)
    description = build_description(brand, name, sku, category, group)
    active = 1 if quantity > 0 else 0

    row = {col: None for col in STORERA_COLUMNS}
    row.update({
        "შიდა კოდი": sku,
        "სახელი": title,
        "კატეგორია": resolve_storera_category(category, group),
        "ფასი": round(float(price), 2) if price > 0 else 0.0,
        "ძველი ფასი": 0.0,
        "რაოდენობა": float(quantity),
        "პრიორ.": 0.0,
        "აქტიური": float(active),
        "ბარკოდი": None,
        "კონტრ.რაოდ.": 1.0,
        "წონა": 0.0,
        "სიგრძე": 0.0,
        "სიგანე": 0.0,
        "სიმაღლე": 0.0,
        PRODUCT_CONDITION_COL: 0.0,
        "დაიმალოს პირველი ვარიანტი": 0.0,
        "შიდა კომენტარი": None,
        "1C / FINA / FMG": distributor_code or None,
        "SEO Title": _seo_title(title, sku),
        "SEO Description": _seo_description(description),
        "ვალუტა": "GEL",
        "აღწერა": description,
        "გამოჩნდეს Facebook shop-ში": 0.0,
        "გამოჩნდეს Extra.ge-ზე": 0.0,
        "გამოჩნდეს Google Shopping-ში": 0.0,
        "სურათის ლინკი": None,
    })
    return row
