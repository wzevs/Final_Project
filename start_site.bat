@echo off
cd /d "%~dp0"
echo === GeekSpot storefront ===
echo [1/2] Catalog export: inventory.db -^> site\data\products.json
python scripts\export_site_catalog.py
echo [2/2] Serving site\ on http://localhost:8090
start "" http://localhost:8090
python -m http.server 8090 --directory site
