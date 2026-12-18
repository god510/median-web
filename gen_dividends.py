"""生成每股分红表 dividends.json，用于网页端计算实时股息率。

数据来源：东方财富数据中心「分红送配」报表 RPT_SHAREBONUS_DET。
口径：取最近 12 个月内已除权除息（EX_DIVIDEND_DATE）的现金分红，累加得到每股分红(TTM，税前)。
结构：{"updated": "2026-12-18", "dps": {"601398": 0.32, ...}}
"""

import datetime
import json
import os
import time

import requests

API = "https://datacenter-web.eastmoney.com/api/data/v1/get"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://data.eastmoney.com/",
}
OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dividends.json")
PAGE_SIZE = 500
TTM_DAYS = 365


def fetch_page(start_date, page):
    params = {
        "reportName": "RPT_SHAREBONUS_DET",
        "columns": "SECURITY_CODE,PRETAX_BONUS_RMB,EX_DIVIDEND_DATE",
        "pageNumber": page,
        "pageSize": PAGE_SIZE,
        "sortColumns": "EX_DIVIDEND_DATE",
        "sortTypes": "-1",
        "filter": f"(EX_DIVIDEND_DATE>='{start_date}')",
        "source": "WEB",
        "client": "WEB",
    }
    last_err = None
    for _ in range(3):
        try:
            resp = requests.get(API, params=params, headers=HEADERS, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            if not data.get("success"):
                raise RuntimeError(data.get("message"))
            result = data.get("result") or {}
            return result.get("data") or [], result.get("count") or 0
        except Exception as e:
            last_err = e
            time.sleep(1)
    raise RuntimeError(f"请求失败: page={page} -> {last_err}")


def main():
    start_date = (datetime.date.today() - datetime.timedelta(days=TTM_DAYS)).isoformat()
    rows, total = fetch_page(start_date, 1)
    page = 1
    while len(rows) < total:
        page += 1
        more, _ = fetch_page(start_date, page)
        if not more:
            break
        rows.extend(more)

    # PRETAX_BONUS_RMB 为「每 10 股税前派息(元)」，除以 10 得到每股分红
    dps = {}
    for row in rows:
        code = row.get("SECURITY_CODE")
        bonus = row.get("PRETAX_BONUS_RMB")
        if not code or not bonus:
            continue
        dps[code] = dps.get(code, 0.0) + float(bonus) / 10

    dps = {k: round(v, 6) for k, v in dps.items() if v > 0}
    result = {
        "updated": datetime.date.today().isoformat(),
        "start": start_date,
        "dps": dps,
    }
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    print(f"已写入 {OUT_FILE}，覆盖 {len(dps)} 只（除权日 {start_date} 起，原始记录 {len(rows)} 条）")


if __name__ == "__main__":
    main()
