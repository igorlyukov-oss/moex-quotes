#!/usr/bin/env python3
import csv
import json
import os
import ssl
import tempfile
import time
import urllib.request
from datetime import datetime, timezone

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "moex.csv")

WATCHLIST = {
    "IMOEX",
    "EQMX", "UGLD", "SELG", "SNGSP", "AKGD", "GOLD", "PLZL",
    "MAGN", "NLMK", "CHMF", "MTLRP", "RASP", "GMKN", "RUAL",
    "ENPG", "SGZH", "PHOR", "AKRN", "RAGR", "GCHE", "AQUA",
    "ALRS", "SNGS", "SBMM", "LQDT",
}

BOARD_SOURCES = [
    ("TQBR", "https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities.json?iss.meta=off&iss.only=marketdata,securities&marketdata.columns=SECID,LAST,LCURRENTPRICE&securities.columns=SECID,PREVPRICE"),
    ("TQTF", "https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQTF/securities.json?iss.meta=off&iss.only=marketdata,securities&marketdata.columns=SECID,LAST,LCURRENTPRICE&securities.columns=SECID,PREVPRICE"),
    ("TQFD", "https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQFD/securities.json?iss.meta=off&iss.only=marketdata,securities&marketdata.columns=SECID,LAST,LCURRENTPRICE&securities.columns=SECID,PREVPRICE"),
]

INDEX_ENDPOINTS = [
    ("SNDX", "https://iss.moex.com/iss/engines/stock/markets/index/boards/SNDX/securities.json?iss.meta=off&iss.only=marketdata&marketdata.columns=SECID,CURRENTVALUE,LASTVALUE"),
]


def fetch_json(url: str, retries: int = 3, delay: float = 2.0, timeout: float = 20.0) -> dict:
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Connection": "close",
    }
    ctx = ssl._create_unverified_context()
    last_err = None
    for attempt in range(1, retries + 1):
        print(f"[INFO] fetching {url} (attempt {attempt}/{retries})", flush=True)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                raw = resp.read()
                return json.loads(raw.decode("utf-8"))
        except Exception
