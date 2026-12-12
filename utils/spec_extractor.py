"""პროდუქტის სახელიდან მახასიათებლების ამოღება აღწერის შაბლონისთვის."""
from __future__ import annotations

import re

_INCHES = re.compile(r'(\d{2,3})\s*(?:\"|”|″|inch|in\b|")', re.I)
_RESOLUTION = re.compile(r'(\d{3,4}\s*[x×]\s*\d{3,4})', re.I)
_HZ = re.compile(r'(\d{2,3})\s*Hz', re.I)
_PANEL = re.compile(r'\b(IPS|VA|TN|OLED|QD-OLED)\b', re.I)
_RESPONSE = re.compile(r'(\d+(?:\.\d+)?)\s*ms', re.I)
_VRAM = re.compile(r'(\d+)\s*GB', re.I)
_STORAGE = re.compile(r'(\d+(?:\.\d+)?)\s*(TB|GB)\b', re.I)
_DDR = re.compile(r'\b(DDR[45])\b', re.I)
_MHZ = re.compile(r'(\d{4,5})\s*MHz', re.I)
_NVME = re.compile(r'\b(NVMe|M\.2|SATA|PCIe\s*4\.0|PCIe\s*5\.0)\b', re.I)


def extract_specs(name: str, category: str = "") -> dict[str, str]:
    text = str(name or "")
    cat = str(category or "").lower()
    specs: dict[str, str] = {}

    m = _INCHES.search(text)
    if m:
        specs["screen_size"] = f'{m.group(1)}\"'

    m = _RESOLUTION.search(text)
    if m:
        specs["resolution"] = m.group(1).replace(" ", "")

    m = _HZ.search(text)
    if m:
        specs["refresh_rate"] = f"{m.group(1)} Hz"

    m = _PANEL.search(text)
    if m:
        specs["panel"] = m.group(1).upper()

    m = _RESPONSE.search(text)
    if m:
        specs["response_time"] = f"{m.group(1)} ms"

    m = _VRAM.search(text)
    if m and ("vga" in cat or "video" in cat or "gpu" in cat or "rtx" in text.lower()):
        specs["vram"] = f"{m.group(1)} GB"

    m = _STORAGE.search(text)
    if m:
        specs["capacity"] = f"{m.group(1)} {m.group(2).upper()}"

    m = _DDR.search(text)
    if m:
        specs["memory_type"] = m.group(1).upper()

    m = _MHZ.search(text)
    if m:
        specs["frequency"] = f"{m.group(1)} MHz"

    m = _NVME.search(text)
    if m:
        specs["interface"] = m.group(1)

    return specs
