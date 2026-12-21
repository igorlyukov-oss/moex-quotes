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
        except Exception as err:
            last_err = err
            print(f"[WARN] attempt {attempt}/{retries} failed for {url}: {err}", flush=True)
            if attempt < retries:
                time.sleep(delay * attempt)
    raise last_err


def pick_price(*vals):
    for val in vals:
        if val is not None and val != "":
            return val
    return ""


def format_price_comma(val) -> str:
    if val is None or val == "":
        return ""
    if isinstance(val, (int, float)):
        s = f"{val:.10f}".rstrip("0").rstrip(".")
    else:
        s = str(val).strip()
    return s.replace(".", ",")


def main():
    rows_map = {}

    for board, url in BOARD_SOURCES:
        try:
            data = fetch_json(url)
        except Exception as err:
            print(f"[ERROR] skip board {board}: {err}", flush=True)
            continue

        md_cols = data["marketdata"]["columns"]
        md_rows = data["marketdata"]["data"]
        sec_cols = data["securities"]["columns"]
        sec_rows = data["securities"]["data"]

        idx_md_sec = md_cols.index("SECID")
        idx_last = md_cols.index("LAST")
        idx_cur = md_cols.index("LCURRENTPRICE")

        idx_sec_id = sec_cols.index("SECID")
        idx_prev = sec_cols.index("PREVPRICE")

        prev_by_sec = {r[idx_sec_id]: r[idx_prev] for r in sec_rows}

        for r in md_rows:
            secid = r[idx_md_sec]
            if secid not in WATCHLIST:
                continue
            price = pick_price(r[idx_last], r[idx_cur], prev_by_sec.get(secid))
            price_str = format_price_comma(price)
            if price_str != "":
                rows_map[secid] = (secid, board, price_str)

    for board, url in INDEX_ENDPOINTS:
        try:
            data = fetch_json(url)
        except Exception as err:
            print(f"[ERROR] skip index {board}: {err}", flush=True)
            continue

        md_cols = data["marketdata"]["columns"]
        md_rows = data["marketdata"]["data"]

        idx_sec = md_cols.index("SECID")
        idx_cur_val = md_cols.index("CURRENTVALUE")
        idx_last_val = md_cols.index("LASTVALUE")

        for r in md_rows:
            secid = r[idx_sec]
            if secid not in WATCHLIST:
                continue
            price = pick_price(r[idx_cur_val], r[idx_last_val])
            price_str = format_price_comma(price)
            if price_str != "":
                rows_map[secid] = (secid, board, price_str)

    if not rows_map:
        raise RuntimeError("No quotes fetched from MOEX ISS")

    missing = sorted(WATCHLIST - set(rows_map.keys()))
    if missing:
        print(f"[INFO] Missing tickers: {', '.join(missing)}", flush=True)

    updated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    out_abs = os.path.abspath(OUT_PATH)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix="moex_", suffix=".csv", dir=os.path.dirname(out_abs))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["SECID", "BOARD", "PRICE", "UPDATED_UTC"])
            for secid in sorted(rows_map.keys()):
                secid, board, price_str = rows_map[secid]
                writer.writerow([secid, board, price_str, updated_utc])
        os.replace(tmp_path, out_abs)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    print(f"[INFO] Wrote {len(rows_map)} rows to {out_abs} at {updated_utc} UTC", flush=True)


if __name__ == "__main__":
    main()
