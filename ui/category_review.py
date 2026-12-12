"""🏷️ კატეგორიების შემოწმება — რამდენად კარგად დალაგდა პროდუქტები ერთიან ხეზე.

- შეჯამება: რამდენი დალაგდა ავტომატურად და რამდენი ელოდება შემოწმებას
- ჯგუფი/კატეგორია × მომწოდებელი ცხრილი
- "განსახილველი" პროდუქტები — კატეგორიის ხელით მინიჭება (by_product override)
- მომწოდებლის კატეგორიების რუკა — მთელი კატეგორიის გადატანა (by_raw override)
ცვლილებები ინახება config/category_overrides.json-ში და მაშინვე ჩანს.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils import categorizer
from utils.category_groups import RAW_COL, add_group_column, clear_cache

METHOD_LABELS = {
    "override": "ხელით",
    "path": "Alta-ს გზა",
    "alias": "მომწოდებლის კატეგორია",
    "alias+name": "კატეგორია + სახელი",
    "name": "სახელით",
    "review": "განსახილველი",
}


def _leaf_options() -> tuple[list[str], dict[str, str]]:
    """Selectbox-ისთვის: "ჯგუფი › კატეგორია" → leaf id."""
    label_to_id: dict[str, str] = {}
    for g in categorizer.groups():
        for leaf in g["leaves"]:
            label_to_id[f"{g['ka']} › {leaf['ka']}"] = leaf["id"]
    return list(label_to_id), label_to_id


def _leaf_label(leaf_id: str) -> str:
    info = categorizer.leaf_info(leaf_id)
    return f"{info.group_ka} › {info.ka}"


def _save(kind: str, changes: dict[str, str]) -> None:
    if not changes:
        return
    data = categorizer.load_overrides()
    data[kind].update(changes)
    categorizer.save_overrides(data)
    clear_cache()


def _render_summary(df: pd.DataFrame) -> None:
    total = len(df)
    review = int((df["category_id"] == categorizer.fallback_leaf()).sum())
    manual = int((df["კატეგორიზაცია"] == "override").sum())
    hidden = int((~df["საიტზე"]).sum())
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("სულ პროდუქტი", total)
    c2.metric("დალაგდა", f"{(total - review) / total:.1%}" if total else "—")
    c3.metric("განსახილველი", review)
    c4.metric("საიტზე დამალული", hidden, help="visible_on_site=false ჯგუფები (ტექნიკა, ტელეფონები...)")
    st.caption(
        "როგორ დადგინდა: "
        + " · ".join(
            f"{METHOD_LABELS.get(m, m)}: {n}"
            for m, n in df["კატეგორიზაცია"].value_counts().items()
        )
        + (f" · ხელით შესწორებული: {manual}" if manual else "")
    )


def _render_matrix(df: pd.DataFrame) -> None:
    st.markdown("#### ჯგუფი / კატეგორია × მომწოდებელი")
    pivot = pd.pivot_table(
        df,
        index=["ჯგუფი", "კატეგორია"],
        columns="მომწოდებელი",
        values="დასახელება",
        aggfunc="count",
        fill_value=0,
        margins=True,
        margins_name="სულ",
    )
    st.dataframe(pivot, use_container_width=True, height=420)

    groups = sorted(df["ჯგუფი"].unique())
    c1, c2 = st.columns(2)
    group = c1.selectbox("ჯგუფი", groups, key="catrev_group")
    cats = sorted(df.loc[df["ჯგუფი"] == group, "კატეგორია"].unique())
    cat = c2.selectbox("კატეგორია", cats, key="catrev_cat")
    sample = df[(df["ჯგუფი"] == group) & (df["კატეგორია"] == cat)]
    st.caption(f"{len(sample)} პროდუქტი — გადახედე, ხომ არ ერია სხვა რამე")
    st.dataframe(
        sample[["მომწოდებელი", RAW_COL, "დასახელება", "კატეგორიზაცია"]].replace(
            {"კატეგორიზაცია": METHOD_LABELS}
        ),
        use_container_width=True,
        hide_index=True,
        height=300,
    )


def _render_product_editor(df: pd.DataFrame) -> None:
    st.markdown("#### პროდუქტების ხელით გადატანა")
    only_review = st.checkbox("მხოლოდ განსახილველი", value=True, key="catrev_only_review")
    query = st.text_input("ძებნა სახელით", "", key="catrev_query")

    work = df
    if only_review:
        work = work[work["category_id"] == categorizer.fallback_leaf()]
    if query.strip():
        work = work[work["დასახელება"].str.contains(query.strip(), case=False, na=False, regex=False)]
    work = work.head(500)
    if work.empty:
        st.success("აქ არაფერია შესამოწმებელი.")
        return

    options, label_to_id = _leaf_options()
    table = pd.DataFrame({
        "მომწოდებელი": work["მომწოდებელი"].values,
        "დასახელება": work["დასახელება"].values,
        RAW_COL: work[RAW_COL].values,
        "კატეგორია": [_leaf_label(x) for x in work["category_id"]],
    })
    edited = st.data_editor(
        table,
        key="catrev_products_editor",
        use_container_width=True,
        hide_index=True,
        disabled=["მომწოდებელი", "დასახელება", RAW_COL],
        column_config={
            "კატეგორია": st.column_config.SelectboxColumn("კატეგორია", options=options, required=True),
        },
    )
    changed = edited[edited["კატეგორია"] != table["კატეგორია"]]
    if st.button(f"💾 შენახვა ({len(changed)})", disabled=changed.empty, key="catrev_save_products"):
        _save(
            "by_product",
            {
                categorizer.override_key(r["მომწოდებელი"], r["დასახელება"]): label_to_id[r["კატეგორია"]]
                for _, r in changed.iterrows()
            },
        )
        st.success(f"შენახულია {len(changed)} პროდუქტი.")
        st.rerun()


def _render_raw_mapping(df: pd.DataFrame) -> None:
    st.markdown("#### მომწოდებლის კატეგორიების რუკა")
    st.caption(
        "თითო მომწოდებლის კატეგორია და სად მიდის მისი პროდუქტები. "
        "თუ მთელი კატეგორია არასწორ ადგილზეა, აირჩიე სწორი და შეინახე. "
        "Yversy-ს და სხვა ზოგად კატეგორიებს ჯობია პროდუქტის დონეზე შეასწორო."
    )
    grouped = (
        df.groupby(["მომწოდებელი", RAW_COL])["category_id"]
        .agg(lambda s: s.value_counts().index[0])
        .reset_index(name="leaf")
    )
    counts = df.groupby(["მომწოდებელი", RAW_COL]).size().reset_index(name="რაოდენობა")
    spread = (
        df.groupby(["მომწოდებელი", RAW_COL])["category_id"].nunique().reset_index(name="კატეგორიები")
    )
    grouped = grouped.merge(counts).merge(spread).sort_values("რაოდენობა", ascending=False)

    options, label_to_id = _leaf_options()
    table = pd.DataFrame({
        "მომწოდებელი": grouped["მომწოდებელი"].values,
        RAW_COL: grouped[RAW_COL].values,
        "რაოდენობა": grouped["რაოდენობა"].values,
        "კატეგორიები": grouped["კატეგორიები"].values,
        "ძირითადად მიდის": [_leaf_label(x) for x in grouped["leaf"]],
    })
    edited = st.data_editor(
        table,
        key="catrev_raw_editor",
        use_container_width=True,
        hide_index=True,
        height=420,
        disabled=["მომწოდებელი", RAW_COL, "რაოდენობა", "კატეგორიები"],
        column_config={
            "კატეგორიები": st.column_config.NumberColumn(
                "კატეგორიები", help="რამდენ სხვადასხვა კატეგორიაში გადანაწილდა (სახელის მიხედვით)"
            ),
            "ძირითადად მიდის": st.column_config.SelectboxColumn(
                "ძირითადად მიდის", options=options, required=True
            ),
        },
    )
    changed = edited[edited["ძირითადად მიდის"] != table["ძირითადად მიდის"]]
    if st.button(
        f"💾 მთელი კატეგორიის გადატანა ({len(changed)})",
        disabled=changed.empty,
        key="catrev_save_raw",
    ):
        _save(
            "by_raw",
            {
                categorizer.override_key(r["მომწოდებელი"], r[RAW_COL]): label_to_id[r["ძირითადად მიდის"]]
                for _, r in changed.iterrows()
            },
        )
        st.success(f"შენახულია {len(changed)} კატეგორია.")
        st.rerun()


def render_category_review(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("ბაზა ცარიელია.")
        return
    df = add_group_column(df)
    _render_summary(df)
    tab_matrix, tab_products, tab_raw = st.tabs(
        ["📊 განაწილება", "✏️ პროდუქტები", "🗺️ მომწოდებლის კატეგორიები"]
    )
    with tab_matrix:
        _render_matrix(df)
    with tab_products:
        _render_product_editor(df)
    with tab_raw:
        _render_raw_mapping(df)
