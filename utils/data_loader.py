import os
import streamlit as st
import pandas as pd
import requests
from database.database_manager import DatabaseManager
from services.product_service import ProductService
from api_clients.alta_client import AltaClient
from api_clients.gitec_client import GitecClient
from api_clients.vrtx_client import VrtxClient
from api_clients.yversy_client import YversyClient
from utils.logger import logger


def sync_inventory():
    """ბაზაში მონაცემების ჩაწერა (Write-Only)"""
    logger.info("SYNC_START: მომწოდებლების სინქრონიზაცია დაიწყო")
    try:
        db = DatabaseManager()
        service = ProductService(db)

        skip_excel = set()
        if os.getenv("VRTX_API_TOKEN", "").strip():
            skip_excel.add("vrtx")
        yversy_api_ready = bool(
            os.getenv("YVERSY_EMAIL", "").strip()
            and os.getenv("YVERSY_PASSWORD", "").strip()
        )
        if yversy_api_ready:
            skip_excel.add("yversy")

        data_path = "data/distributor_files/"
        if os.path.exists(data_path):
            logger.info("SYNC_STAGE: Excel იმპორტი დაიწყო (%s)", data_path)
            service.import_all_from_folder(data_path, skip_distributors=skip_excel)
            logger.info("SYNC_STAGE: Excel იმპორტი დასრულდა")

        if os.getenv("VRTX_API_TOKEN", "").strip():
            try:
                logger.info("SYNC_STAGE: VRTX API იმპორტი დაიწყო")
                vrtx = VrtxClient()
                vrtx_products = vrtx.fetch_products()
                if vrtx_products:
                    service.import_vrtx_products(vrtx_products)
                logger.info(
                    "SYNC_STAGE: VRTX API იმპორტი დასრულდა (პროდუქტები=%s)",
                    len(vrtx_products),
                )
            except Exception as api_error:
                logger.exception("SYNC_STAGE_ERROR: VRTX API")
                st.warning(f"VRTX API სინქრონიზაციის ხარვეზი: {api_error}")

        gitec = GitecClient()
        try:
            logger.info("SYNC_STAGE: GITEC API იმპორტი დაიწყო")
            gitec_products = gitec.fetch_products()
            if gitec_products:
                service.import_gitec_products(gitec_products)
            logger.info(
                "SYNC_STAGE: GITEC API იმპორტი დასრულდა (პროდუქტები=%s)",
                len(gitec_products),
            )
        except requests.Timeout:
            logger.exception("SYNC_STAGE_ERROR: GITEC API timeout")
            st.warning(
                f"GITEC API ძალიან ნელია ან არ პასუხობს (timeout {gitec.timeout}s). "
                "სინქრონიზაცია გრძელდება Alta-ზე."
            )
        except Exception as api_error:
            logger.exception("SYNC_STAGE_ERROR: GITEC API")
            st.warning(f"GITEC API სინქრონიზაციის ხარვეზი: {api_error}")

        if os.getenv("ALTA_USERNAME") and os.getenv("ALTA_PASSWORD"):
            try:
                logger.info("SYNC_STAGE: Alta API იმპორტი დაიწყო")
                alta = AltaClient()
                alta_products = alta.fetch_products()
                if alta_products:
                    service.import_alta_products(alta_products)
                logger.info(
                    "SYNC_STAGE: Alta API იმპორტი დასრულდა (პროდუქტები=%s)",
                    len(alta_products),
                )
            except Exception as api_error:
                logger.exception("SYNC_STAGE_ERROR: Alta API")
                st.warning(f"Alta API სინქრონიზაციის ხარვეზი: {api_error}")

        if yversy_api_ready:
            try:
                logger.info("SYNC_STAGE: Yversy API იმპორტი დაიწყო")
                yversy = YversyClient()
                yversy_products = yversy.fetch_products()
                if yversy_products:
                    service.import_yversy_products(yversy_products)
                logger.info(
                    "SYNC_STAGE: Yversy API იმპორტი დასრულდა (პროდუქტები=%s)",
                    len(yversy_products),
                )
            except Exception as api_error:
                logger.exception("SYNC_STAGE_ERROR: Yversy API")
                st.warning(f"Yversy API სინქრონიზაციის ხარვეზი: {api_error}")

        summary_df = db.fetch_products_dataframe()
        if summary_df.empty:
            logger.warning("SYNC_DONE: ბაზა ცარიელია")
        else:
            dist_counts = (
                summary_df.groupby("მომწოდებელი").size().sort_values(ascending=False).to_dict()
            )
            logger.info(
                "SYNC_DONE: სულ=%s, მომწოდებლების ჭრილი=%s",
                len(summary_df),
                dist_counts,
            )

    except Exception as e:
        logger.exception("SYNC_FATAL: კრიტიკული შეცდომა სინქრონიზაციაში")
        st.error(f"სინქრონიზაციის შეცდომა: {e}")


@st.cache_data(ttl=600)
def load_inventory_df():
    """ბაზიდან მონაცემების წაკითხვა (Read-Only)"""
    try:
        db = DatabaseManager()
        # 🚀 პირდაპირ ვიღებთ ბაზიდან უკვე დაფორმატებულ, 7-სვეტიან მზა DataFrame-ს
        df_raw = db.fetch_products_dataframe()

        if df_raw.empty:
            return pd.DataFrame()

        return df_raw
    except Exception as e:
        st.error(f"ბაზიდან მონაცემების წაკითხვის შეცდომა: {e}")
        return pd.DataFrame()