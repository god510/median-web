"""生成 A 股代码表 codes.json，供网页端批量查询行情使用。

数据来源：新浪财经 hs_a 节点（沪深主板、创业板、科创板、北交所全部 A 股，含 ST）。
结构：{"updated": "2026-12-18", "count": 5582, "stocks": [["sh600000", "浦发银行"], ...]}
"""

import datetime
import json
import os
import time

import requests

BASE = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center."
NODE = "hs_a"
HEADERS = {
    "Referer": "https://finance.sina.com.cn",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
}
OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "codes.json")


def fetch_json(url, params, retries=3):
    last_err = None
    for _ in range(retries):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            return json.loads(resp.text)
        except Exception as e:
            last_err = e
            time.sleep(1)
    raise RuntimeError(f"请求失败: {url} -> {last_err}")


def fetch_stocks():
    total = int(fetch_json(BASE + "getHQNodeStockCount", {"node": NODE}))
    stocks = []
    page = 1
    while len(stocks) < total:
        data = fetch_json(
            BASE + "getHQNodeData",
            {"page": page, "num": 100, "sort": "symbol", "asc": 1, "node": NODE, "symbol": ""},
        )
        if not data:
            break
        stocks.extend([item["symbol"], item["name"]] for item in data)
        page += 1
    return stocks


def main():
    stocks = fetch_stocks()
    result = {
        "updated": datetime.date.today().isoformat(),
        "count": len(stocks),
        "stocks": stocks,
    }
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    print(f"已写入 {OUT_FILE}，共 {len(stocks)} 只")


if __name__ == "__main__":
    main()
