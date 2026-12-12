"""GeekSpot საიტის კატალოგის ექსპორტი — inventory.db → site/data/products.json

გაშვება პროექტის root-იდან:
    python scripts/export_site_catalog.py

საჯარო JSON-ში ხვდება მხოლოდ: SKU, ბრენდი, დასახელება, საცალო ფასი (RRP),
კატეგორია, ჯგუფი და მარაგის სტატუსი. მომწოდებლის ფასი/სახელი არ იწერება.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from database.database_manager import DatabaseManager  # noqa: E402
from utils.category_groups import add_group_column  # noqa: E402
from utils.sku_utils import normalize_sku  # noqa: E402

OUTPUT_PATH = ROOT / "site" / "data" / "products.json"

# საიტზე ჩანს მხოლოდ ის ჯგუფები, რომლებსაც config/category_tree.json-ში visible_on_site=true აქვს

# მომწოდებლის ბაზაში არასწორად დაკატეგორიებული საყოფაცხოვრებო ტექნიკა
EXCLUDE_NAME_PATTERN = re.compile(
    r"dishwasher|vacuum|refrigerator|washing machine|blender|air condition|microwave|"
    r"oven|kettle|iron\b|hair|toaster|coffee|fridge|freezer|cooker|hob\b|hood\b|dryer|"
    r"მაცივარ|სარეცხ|მტვერსასრუტ|ბლენდერ|კონდიციონერ|ღუმელ|ჩაიდან|უთო",
    re.IGNORECASE,
)

PER_CATEGORY_LIMIT = 120
LOW_STOCK_THRESHOLD = 3


def _clean_name(name: str) -> str:
    text = str(name or "").replace("&quot;", '"').replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def _stock_label(qty: int) -> str:
    if qty <= 0:
        return "არ არის"
    if qty <= LOW_STOCK_THRESHOLD:
        return "ბოლო ერთეულები"
    return "მარაგშია"


def build_catalog(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"generated_at": _now(), "currency": "₾", "groups": [], "products": []}

    work = add_group_column(df)
    work = work[work["რაოდენობა"] > 0]
    work = work[work["საიტზე"]]
    work = work[work["RRP ფასი"].fillna(0) > 0]
    work = work[~work["დასახელება"].astype(str).str.contains(EXCLUDE_NAME_PATTERN, na=False)]

    work = work.copy()
    work["_sku"] = work["SKU"].map(normalize_sku)
    work["_name"] = work["დასახელება"].map(_clean_name)
    work = work[work["_name"] != ""]

    # ერთი SKU რამდენიმე მომწოდებელთან — ვტოვებთ ყველაზე იაფ საცალო ფასს
    work = work.sort_values(["RRP ფასი", "რაოდენობა"], ascending=[True, False])
    with_sku = work[work["_sku"] != ""].drop_duplicates("_sku", keep="first")
    without_sku = work[work["_sku"] == ""].drop_duplicates("_name", keep="first")
    work = pd.concat([with_sku, without_sku])

    # თითო კატეგორიაში ლიმიტი — ძვირი (პრემიუმ) პროდუქტები პირველ რიგში
    work = work.sort_values("RRP ფასი", ascending=False)
    work = work.groupby("კატეგორია", group_keys=False).head(PER_CATEGORY_LIMIT)

    products: list[dict] = []
    for idx, row in enumerate(work.to_dict("records"), start=1):
        qty = int(row.get("რაოდენობა", 0) or 0)
        sku = str(row.get("_sku", "") or "")
        products.append(
            {
                "id": idx,
                "sku": sku or f"GS-{idx:05d}",
                "brand": str(row.get("ბრენდი", "") or "").strip(),
                "name": row.get("_name", ""),
                "price": round(float(row.get("RRP ფასი", 0) or 0), 2),
                "category": str(row.get("კატეგორია", "") or "").strip(),
                "group": str(row.get("ჯგუფი", "") or ""),
                "category_id": str(row.get("category_id", "") or ""),
                "group_id": str(row.get("group_id", "") or ""),
                "stock": _stock_label(qty),
                "image": "",
            }
        )

    groups_series = work["ჯგუფი"].value_counts()
    groups = [{"label": label, "count": int(count)} for label, count in groups_series.items()]

    return {
        "generated_at": _now(),
        "currency": "₾",
        "groups": groups,
        "products": products,
    }


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    db = DatabaseManager(str(ROOT / "inventory.db"))
    df = db.fetch_products_dataframe()
    catalog = build_catalog(df)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=None), encoding="utf-8")
    print(f"OK: {len(catalog['products'])} products -> {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
