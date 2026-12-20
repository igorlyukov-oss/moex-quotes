#!/usr/bin/env python3
import csv
import json
import os
import ssl
import tempfile
import urllib.request

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "moex.csv")

SOURCES = [
    ("TQBR", "https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities.json?iss.meta=off&iss.only=marketdata,securities&marketdata.columns=SECID,LAST,LCURRENTPRICE&securities.columns=SECID,PREVPRICE"),
    ("TQTF", "https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQTF/securities.json?iss.meta=off&iss.only=marketdata,securities&marketdata.columns=SECID,LAST,LCURRENTPRICE&securities.columns=SECID,PREVPRICE"),
]

# Оставьте нужные тикеры или очистите set(), чтобы выгружать все бумаги режимов
WATCHLIST = {"SNGS", "SNGSP", "SBER", "LKOH", "GAZP"}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        return json.loads(resp.read().decode("utf-8"))


def pick_price(last, current, prev):
    for val in (last, current, prev):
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

    for board, url in SOURCES:
        data = fetch_json(url)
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
            if WATCHLIST and secid not in WATCHLIST:
                continue
            price = pick_price(
                r[idx_last],
                r[idx_cur],
                prev_by_sec.get(secid),
            )
            price_str = format_price_comma(price)
            if price_str != "":
                rows_map[secid] = (secid, board, price_str)

    out_abs = os.path.abspath(OUT_PATH)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix="moex_", suffix=".csv", dir=os.path.dirname(out_abs))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["SECID", "BOARD", "PRICE"])
            for secid in sorted(rows_map.keys()):
                writer.writerow(rows_map[secid])
        os.replace(tmp_path, out_abs)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


if __name__ == "__main__":
    main()
