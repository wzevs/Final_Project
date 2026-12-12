"""ბაზიდან Storera ატვირთვის ექსელის გენერაცია."""
from __future__ import annotations

import pandas as pd

from utils.category_groups import add_group_column, resolve_category_group
from utils.logger import logger
from utils.sku_utils import normalize_sku
from utils.storera_format import STORERA_COLUMNS, build_storera_row, resolve_storera_category


class CatalogService:
    def __init__(self, supplier_df: pd.DataFrame):
        self.supplier_df = supplier_df.copy() if not supplier_df.empty else pd.DataFrame()

    @staticmethod
    def _pick_best_per_sku(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or "SKU" not in df.columns:
            return df

        work = df.copy()
        work["_sku_key"] = work["SKU"].map(normalize_sku)
        work = work[work["_sku_key"] != ""]
        work = work.sort_values(
            ["_sku_key", "რაოდენობა", "ფასი (₾)"],
            ascending=[True, False, True],
        )
        return work.drop_duplicates("_sku_key", keep="first").drop(columns="_sku_key")

    def build_candidates(
        self,
        existing_storera_df: pd.DataFrame | None = None,
        in_stock_only: bool = True,
        include_groups: list[str] | None = None,
        include_categories: list[str] | None = None,
        include_distributors: list[str] | None = None,
        exclude_groups: list[str] | None = None,
        site_only: bool = True,
    ) -> pd.DataFrame:
        if self.supplier_df.empty:
            return pd.DataFrame()

        df = add_group_column(self.supplier_df)
        if site_only and "საიტზე" in df.columns:
            # visible_on_site=false (საყოფაცხოვრებო ტექნიკა, ტელეფონები, needs_review...) Storera-ში არ მიდის
            df = df[df["საიტზე"]]
        if in_stock_only:
            df = df[df["რაოდენობა"] > 0]

        if exclude_groups:
            df = df[~df["ჯგუფი"].isin(exclude_groups)]

        if include_distributors is not None:
            if not include_distributors:
                return pd.DataFrame()
            df = df[df["მომწოდებელი"].isin(include_distributors)]

        if include_groups is not None:
            if not include_groups:
                return pd.DataFrame()
            df = df[df["ჯგუფი"].isin(include_groups)]

        if include_categories is not None:
            if not include_categories:
                return pd.DataFrame()
            df = df[df["კატეგორია"].isin(include_categories)]

        df = self._pick_best_per_sku(df)

        existing_skus: set[str] = set()
        if existing_storera_df is not None and not existing_storera_df.empty:
            if "შიდა კოდი" in existing_storera_df.columns:
                existing_skus = {
                    normalize_sku(v)
                    for v in existing_storera_df["შიდა კოდი"].tolist()
                    if normalize_sku(v)
                }

        if existing_skus:
            df = df[~df["SKU"].map(normalize_sku).isin(existing_skus)]

        return df.reset_index(drop=True)

    def generate_storera_excel(
        self,
        candidates_df: pd.DataFrame,
    ) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
        ready_rows: list[dict] = []
        blocked_rows: list[dict] = []

        for _, row in candidates_df.iterrows():
            sku = str(row.get("SKU", "")).strip()
            brand = str(row.get("ბრენდი", "")).strip()
            name = str(row.get("დასახელება", "")).strip()
            category = str(row.get("კატეგორია", "")).strip()
            group = str(row.get("ჯგუფი", "")).strip() or resolve_category_group(
                category, row.get("მომწოდებელი")
            )
            qty = int(row.get("რაოდენობა", 0) or 0)
            price = float(row.get("RRP ფასი", 0) or 0)
            if price <= 0:
                price = float(row.get("ფასი (₾)", 0) or 0)
            distributor_code = str(row.get("მომწოდებლის კოდი", "") or "").strip()
            storera_cat = resolve_storera_category(category, group)

            errors: list[str] = []
            if not sku:
                errors.append("SKU ცარიელია")
            if not name:
                errors.append("დასახელება ცარიელია")
            if price <= 0:
                errors.append("ფასი <= 0")
            if not storera_cat:
                errors.append("Storera კატეგორია არ არის მიბმული")

            if errors:
                blocked_rows.append({
                    "SKU": sku,
                    "დასახელება": name,
                    "კატეგორია": category,
                    "ჯგუფი": group,
                    "მომწოდებელი": row.get("მომწოდებელი", ""),
                    "შეცდომები": "; ".join(errors),
                })
                continue

            ready_rows.append(
                build_storera_row(
                    sku=sku,
                    brand=brand,
                    name=name,
                    category=category,
                    group=group,
                    price=price,
                    quantity=qty,
                    distributor_code=distributor_code,
                )
            )

        ready_df = (
            pd.DataFrame(ready_rows, columns=STORERA_COLUMNS)
            if ready_rows
            else pd.DataFrame(columns=STORERA_COLUMNS)
        )
        blocked_df = pd.DataFrame(blocked_rows)
        summary = {
            "candidates": len(candidates_df),
            "ready": len(ready_df),
            "blocked": len(blocked_df),
            "missing_image": len(ready_df),
        }
        logger.info(
            "CATALOG_GENERATE: candidates=%s ready=%s blocked=%s",
            summary["candidates"],
            summary["ready"],
            summary["blocked"],
        )
        return ready_df, blocked_df, summary
