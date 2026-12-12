import pandas as pd

from database.database_manager import DatabaseManager
from utils.logger import logger
from utils.sku_utils import (
    STORERA_ALT_CODE_COLUMN,
    STORERA_CODE_COLUMN,
    is_empty_code,
    normalize_distributor_code,
    normalize_sku,
)

ACTIVE_COLUMN = "აქტიური"
PC_BUILD_CATEGORIES = frozenset({"სათამაშო/სარენდერო", "პრემიალური", "საოფისე"})
VRTX_DISTRIBUTOR = "VRTX"
ALTA_DISTRIBUTOR = "ALTA"


def _parse_int(value, default: int = 0) -> int:
    if pd.isna(value):
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _active_from_quantity(qty: int) -> int:
    """Storera: მარაგი 0 → საიტზე არ ჩანს (აქტიური=0), ადმინში რჩება."""
    return 1 if qty > 0 else 0


class StoreraService:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def _build_sku_index(self, supplier_df: pd.DataFrame) -> dict[str, list]:
        """SKU → მომწოდებლის ჩანაწერების სია."""
        index: dict[str, list] = {}
        for _, row in supplier_df.iterrows():
            key = normalize_sku(row.get("SKU", ""))
            if not key:
                continue
            index.setdefault(key, []).append(row)
        for key in index:
            index[key].sort(key=lambda r: (r["ფასი (₾)"], -int(r["რაოდენობა"])))
        return index

    def _build_distributor_code_index(
        self, supplier_df: pd.DataFrame, distributor: str
    ) -> dict[str, list]:
        """მომწოდებლის შიდა კოდი → ჩანაწერები (VRTX, Alta)."""
        index: dict[str, list] = {}
        dist_rows = supplier_df[supplier_df["მომწოდებელი"] == distributor]
        for _, row in dist_rows.iterrows():
            key = normalize_distributor_code(row.get("მომწოდებლის კოდი", ""))
            if not key:
                continue
            index.setdefault(key, []).append(row)
        for key in index:
            index[key].sort(key=lambda r: (r["ფასი (₾)"], -int(r["რაოდენობა"])))
        return index

    def _pick_best_supplier_row(self, rows: list) -> pd.Series:
        in_stock = [r for r in rows if int(r["რაოდენობა"]) > 0]
        return in_stock[0] if in_stock else rows[0]

    def find_by_sku(self, storera_sku: str, sku_index: dict[str, list]) -> pd.Series | None:
        key = normalize_sku(storera_sku)
        if not key or key not in sku_index:
            return None
        return self._pick_best_supplier_row(sku_index[key])

    def find_by_distributor_code(
        self, code: str, code_index: dict[str, list]
    ) -> pd.Series | None:
        key = normalize_distributor_code(code)
        if not key or key not in code_index:
            return None
        return self._pick_best_supplier_row(code_index[key])

    def _find_supplier_match(
        self,
        storera_sku,
        alt_code,
        sku_index: dict[str, list],
        vrtx_code_index: dict[str, list],
        alta_code_index: dict[str, list],
    ) -> tuple[pd.Series | None, str | None]:
        """1C ↔ VRTX, შემდეგ შიდა კოდი ↔ SKU, შემდეგ 1C ↔ Alta item (fallback)."""
        if not is_empty_code(alt_code):
            vrtx_match = self.find_by_distributor_code(alt_code, vrtx_code_index)
            if vrtx_match is not None:
                return vrtx_match, "VRTX კოდი"

        if not is_empty_code(storera_sku):
            match = self.find_by_sku(storera_sku, sku_index)
            if match is not None:
                return match, "SKU"

        if not is_empty_code(alt_code):
            alta_match = self.find_by_distributor_code(alt_code, alta_code_index)
            if alta_match is not None:
                return alta_match, "Alta კოდი"

        return None, None

    def _prepare_storera_df(self, storera_df: pd.DataFrame) -> pd.DataFrame:
        df = storera_df.copy()
        if ACTIVE_COLUMN not in df.columns:
            df[ACTIVE_COLUMN] = 1
        df[ACTIVE_COLUMN] = df[ACTIVE_COLUMN].map(lambda v: _parse_int(v, 1))
        return df

    def _sync_active_with_quantity(self, df: pd.DataFrame) -> pd.DataFrame:
        """მარაგი ↔ აქტიური: 0 → გამორთული, >0 → ჩართული (PC build-ის გარდა)."""
        for index, row in df.iterrows():
            category = str(row.get("კატეგორია", "")).strip()
            if category in PC_BUILD_CATEGORIES:
                continue
            qty = _parse_int(row.get("რაოდენობა"), 0)
            df.at[index, ACTIVE_COLUMN] = _active_from_quantity(qty)
        return df

    @staticmethod
    def build_sync_summary(
        total_rows: int,
        matched_count: int,
        pc_build_skipped: int,
        changes_df: pd.DataFrame,
        unmatched_df: pd.DataFrame,
    ) -> dict:
        """Storera სინქრონიზაციის მოკლე შეჯამება UI-სთვის."""
        changed = len(changes_df)
        unmatched = len(unmatched_df)
        processed = total_rows - pc_build_skipped
        matched_unchanged = max(matched_count - changed, 0)

        turned_on = turned_off = qty_updated = 0
        deactivated_unmatched = 0
        if not changes_df.empty:
            turned_on = int(
                ((changes_df["ძველი აქტიური"] == 0) & (changes_df["ახალი აქტიური"] == 1)).sum()
            )
            turned_off = int(
                ((changes_df["ძველი აქტიური"] == 1) & (changes_df["ახალი აქტიური"] == 0)).sum()
            )
            qty_updated = int(
                (changes_df["ძველი მარაგი"] != changes_df["ახალი მარაგი"]).sum()
            )
            if "მეჩინგი" in changes_df.columns:
                deactivated_unmatched = int(
                    changes_df["მეჩინგი"].isin(
                        ("დაუსმეჩებელი", "მომწოდებლებში აღარაა")
                    ).sum()
                )

        return {
            "total": total_rows,
            "processed": processed,
            "pc_build_skipped": pc_build_skipped,
            "matched": matched_count,
            "matched_unchanged": matched_unchanged,
            "changed": changed,
            "unmatched": unmatched,
            "turned_on": turned_on,
            "turned_off": turned_off,
            "qty_updated": qty_updated,
            "deactivated_unmatched": deactivated_unmatched,
        }

    @staticmethod
    def _change_status(orig_qty: int, new_qty: int, orig_active: int, new_active: int) -> str:
        if new_qty == 0 and (orig_qty > 0 or orig_active == 1):
            return "❌ გათიშა (მარაგი 0)"
        if new_qty > 0 and orig_qty == 0:
            return "✅ ჩაირთო (მარაგი დაემატა)"
        if orig_active != new_active:
            return "🔄 აქტიურობა შეიცვალა"
        return "🔄 განახლდა"

    @staticmethod
    def _deactivate_row(
        updated_storera: pd.DataFrame,
        index,
        *,
        product_name: str,
        storera_sku,
        alt_code,
        current_category: str,
        orig_qty: int,
        orig_active: int,
        reason: str,
        match_label: str,
        change_logs: list,
    ) -> None:
        """პროდუქტის გამორთვა: მარაგი 0, აქტიური 0."""
        updated_storera.at[index, "რაოდენობა"] = 0
        updated_storera.at[index, ACTIVE_COLUMN] = 0

        if orig_qty > 0 or orig_active == 1:
            change_logs.append({
                "პროდუქტი": product_name,
                "შიდა კოდი": str(storera_sku).strip() if not is_empty_code(storera_sku) else "",
                "1C / FINA / FMG": str(alt_code).strip() if not is_empty_code(alt_code) else "",
                "მეჩინგი": match_label,
                "კატეგორია": current_category,
                "მომწოდებელი": "—",
                "ძველი მარაგი": orig_qty,
                "ახალი მარაგი": 0,
                "ძველი აქტიური": orig_active,
                "ახალი აქტიური": 0,
                "სტატუსი": f"❌ გამოირთა ({reason})",
            })

    def process_storera_feed(
        self,
        storera_df: pd.DataFrame,
        deactivate_missing_from_supplier: bool = True,
        deactivate_empty_codes: bool = False,
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
        """მარაგის განახლება: 1C↔VRTX, შიდა კოდი↔SKU, 1C↔Alta fallback."""
        total_rows = len(storera_df)
        logger.info(
            "STORERA_SYNC_START: ხაზები=%s, deactivate_missing=%s, deactivate_empty=%s",
            total_rows,
            deactivate_missing_from_supplier,
            deactivate_empty_codes,
        )
        db_df = self.db_manager.fetch_products_dataframe()
        if db_df.empty:
            logger.warning("STORERA_SYNC_DONE: ბაზა ცარიელია, განახლება ვერ განხორციელდა")
            empty_summary = self.build_sync_summary(total_rows, 0, 0, pd.DataFrame(), pd.DataFrame())
            return (
                self._sync_active_with_quantity(self._prepare_storera_df(storera_df)),
                pd.DataFrame(),
                pd.DataFrame(),
                empty_summary,
            )

        sku_index = self._build_sku_index(db_df)
        vrtx_code_index = self._build_distributor_code_index(db_df, VRTX_DISTRIBUTOR)
        alta_code_index = self._build_distributor_code_index(db_df, ALTA_DISTRIBUTOR)
        updated_storera = self._prepare_storera_df(storera_df)
        change_logs = []
        unmatched_logs = []
        matched_count = 0
        pc_build_skipped = 0

        for index, row in updated_storera.iterrows():
            current_category = str(row.get("კატეგორია", "")).strip()
            if current_category in PC_BUILD_CATEGORIES:
                pc_build_skipped += 1
                continue

            product_name = row.get("სახელი", "")
            storera_sku = row.get(STORERA_CODE_COLUMN, "")
            alt_code = row.get(STORERA_ALT_CODE_COLUMN, "")
            orig_qty = _parse_int(row.get("რაოდენობა"), 0)
            orig_active = _parse_int(row.get(ACTIVE_COLUMN), 1)

            if is_empty_code(storera_sku) and is_empty_code(alt_code):
                unmatched_logs.append({
                    "პროდუქტი": product_name,
                    "კატეგორია": current_category,
                    "შიდა კოდი": "",
                    "1C / FINA / FMG": "",
                    "მიზეზი": "შიდა კოდი და 1C ველი ცარიელია",
                })
                if deactivate_empty_codes:
                    self._deactivate_row(
                        updated_storera,
                        index,
                        product_name=product_name,
                        storera_sku=storera_sku,
                        alt_code=alt_code,
                        current_category=current_category,
                        orig_qty=orig_qty,
                        orig_active=orig_active,
                        reason="კოდები ცარიელია",
                        match_label="დაუსმეჩებელი",
                        change_logs=change_logs,
                    )
                continue

            match, match_method = self._find_supplier_match(
                storera_sku, alt_code, sku_index, vrtx_code_index, alta_code_index
            )
            if match is None:
                unmatched_logs.append({
                    "პროდუქტი": product_name,
                    "კატეგორია": current_category,
                    "შიდა კოდი": str(storera_sku).strip() if not is_empty_code(storera_sku) else "",
                    "1C / FINA / FMG": str(alt_code).strip() if not is_empty_code(alt_code) else "",
                    "მიზეზი": "მომწოდებლებში ვერ მოიძებნა (SKU, VRTX, Alta)",
                })
                if deactivate_missing_from_supplier:
                    self._deactivate_row(
                        updated_storera,
                        index,
                        product_name=product_name,
                        storera_sku=storera_sku,
                        alt_code=alt_code,
                        current_category=current_category,
                        orig_qty=orig_qty,
                        orig_active=orig_active,
                        reason="მომწოდებლებში აღარ არის",
                        match_label="მომწოდებლებში აღარაა",
                        change_logs=change_logs,
                    )
                continue

            matched_count += 1
            new_qty = _parse_int(match["რაოდენობა"], 0)
            new_active = _active_from_quantity(new_qty)

            updated_storera.at[index, "რაოდენობა"] = new_qty
            updated_storera.at[index, ACTIVE_COLUMN] = new_active

            if orig_qty != new_qty or orig_active != new_active:
                change_logs.append({
                    "პროდუქტი": product_name,
                    "შიდა კოდი": str(storera_sku).strip() if not is_empty_code(storera_sku) else "",
                    "1C / FINA / FMG": str(alt_code).strip() if not is_empty_code(alt_code) else "",
                    "მეჩინგი": match_method,
                    "კატეგორია": current_category,
                    "მომწოდებელი": match["მომწოდებელი"],
                    "ძველი მარაგი": orig_qty,
                    "ახალი მარაგი": new_qty,
                    "ძველი აქტიური": orig_active,
                    "ახალი აქტიური": new_active,
                    "სტატუსი": self._change_status(orig_qty, new_qty, orig_active, new_active),
                })

        updated_storera = self._sync_active_with_quantity(updated_storera)
        changes_df = pd.DataFrame(change_logs)
        unmatched_df = pd.DataFrame(unmatched_logs)
        summary = self.build_sync_summary(
            total_rows, matched_count, pc_build_skipped, changes_df, unmatched_df
        )
        logger.info(
            "STORERA_SYNC_DONE: დასინქრონებული=%s, ცვლილება=%s, დაუსმეჩებელი=%s, "
            "გამორთული_დაუსმეჩებელი=%s, ჩაირთო=%s, გამოირთო=%s, შედეგი_ხაზები=%s",
            summary["matched"],
            summary["changed"],
            summary["unmatched"],
            summary.get("deactivated_unmatched", 0),
            summary["turned_on"],
            summary["turned_off"],
            len(updated_storera),
        )
        return updated_storera, changes_df, unmatched_df, summary
