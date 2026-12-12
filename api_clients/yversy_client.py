import os
import tempfile
from pathlib import Path

import requests
from dotenv import load_dotenv

from parsers.excel_parser import ExcelParser
from models.product import Product
from utils.logger import logger

load_dotenv()

DEFAULT_API_BASE = "https://api.yversy.com"
DEFAULT_TIMEOUT = 60


class YversyClient:
    """Yversy (yversy.com) B2B API — login + pricelist.xlsx export.

    Export იგივე სვეტებითაა, რაც ხელით გადმოწერილი Excel — პარსინგი
    რჩება ExcelParser + distributors.json ``yversy`` კონფიგზე (მათ შორის
    quantity_offset). კატეგორიზაცია ამ ეტაპზე უცვლელია (default: Yversy).
    """

    def __init__(self):
        self.api_base = os.getenv("YVERSY_API_BASE", DEFAULT_API_BASE).rstrip("/")
        self.email = os.getenv("YVERSY_EMAIL", "").strip()
        self.password = os.getenv("YVERSY_PASSWORD", "").strip()
        self.timeout = int(os.getenv("YVERSY_API_TIMEOUT", str(DEFAULT_TIMEOUT)))
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json",
            }
        )

    def _ensure_credentials(self):
        if not self.email or not self.password:
            raise ValueError(
                "Yversy API: დაამატეთ YVERSY_EMAIL და YVERSY_PASSWORD .env-ში."
            )

    @staticmethod
    def _extract_token(payload: dict) -> str | None:
        if not isinstance(payload, dict):
            return None
        for key in ("token", "access_token", "accessToken"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        result = payload.get("result")
        if isinstance(result, dict):
            for key in ("token", "access_token", "accessToken"):
                value = result.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        return None

    def login(self) -> str:
        """POST /app/auth — აბრუნებს Bearer token-ს."""
        self._ensure_credentials()
        url = f"{self.api_base}/app/auth"
        response = self._session.post(
            url,
            json={"email": self.email, "password": self.password},
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        token = self._extract_token(data)
        if not token:
            raise RuntimeError("Yversy API: login წარმატებულია, მაგრამ token ვერ მოიძებნა.")

        result = data.get("result") if isinstance(data, dict) else None
        user = result.get("user") if isinstance(result, dict) else None
        if isinstance(user, dict) and user.get("can_dealer_view") is False:
            raise RuntimeError(
                "Yversy API: ანგარიშს არ აქვს დილერის უფლება (can_dealer_view=false)."
            )

        self._session.headers["Authorization"] = f"Bearer {token}"
        logger.info("Yversy API: ავტორიზაცია წარმატებულია.")
        return token

    def download_pricelist(self) -> bytes:
        """GET /app/products/export-for-cart → pricelist.xlsx bytes."""
        if "Authorization" not in self._session.headers:
            self.login()

        url = f"{self.api_base}/app/products/export-for-cart"
        params = {"orderBy": "created_at", "orderDir": "desc"}
        response = self._session.get(
            url,
            params=params,
            timeout=self.timeout,
            headers={"Accept": "*/*"},
        )
        response.raise_for_status()

        content_type = (response.headers.get("content-type") or "").lower()
        data = response.content
        if data[:2] != b"PK":
            preview = response.text[:200] if "json" in content_type else f"len={len(data)}"
            raise RuntimeError(
                f"Yversy API: მოსალოდნელი იყო xlsx, მიღებულია {content_type or 'unknown'}: {preview}"
            )

        logger.info("Yversy API: გადმოწერილია pricelist.xlsx (%s bytes).", len(data))
        return data

    def fetch_products(self) -> list[Product]:
        """API export → იგივე ExcelParser ლოგიკა, რაც ხელით ფაილზე."""
        logger.info("Yversy API-დან მონაცემების წამოღება დაიწყო...")
        raw = self.download_pricelist()

        fd, tmp_path = tempfile.mkstemp(suffix=".xlsx")
        os.close(fd)
        path = Path(tmp_path)
        try:
            path.write_bytes(raw)
            products = ExcelParser(str(path), "yversy").parse()
        finally:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                logger.warning("Yversy API: დროებითი ფაილის წაშლა ვერ მოხერხდა: %s", path)

        logger.info("Yversy API: დამუშავდა %s პროდუქტი.", len(products))
        return products
