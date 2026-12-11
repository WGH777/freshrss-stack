#!/usr/bin/env python3
"""
fetch_legal_data.py — 安全获取国家法律法规数据库公开数据

安全策略：
1. 仅调用首页聚合接口 /law-search/index/aggregateData（完全公开）
2. 每日 1 次，模拟浏览器请求
3. 增量比对，无变化不写盘
4. 不存 cookie、不设 session、不碰验证码
"""

import json
import os
import urllib.request
import hashlib
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_FILE = os.path.join(DATA_DIR, "legal_cache.json")
LOCK_FILE = os.path.join(DATA_DIR, ".legal_fetch.lock")

API_URL = "https://flk.npc.gov.cn/law-search/index/aggregateData"

REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://flk.npc.gov.cn/",
    "Connection": "close",
}


def fetch_aggregate() -> dict | None:
    """调用公开的首页聚合接口。"""
    req = urllib.request.Request(API_URL, headers=REQUEST_HEADERS, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body)
    except Exception as e:
        print(f"  ⚠️ 请求失败: {e}")
        return None


def extract_news(raw: dict) -> list[dict]:
    """从响应中提取新法速递列表。"""
    data = raw.get("data", {})
    items = data.get("xfsd", [])
    result = []
    for item in items:
        result.append({
            "id": item.get("bbbs", ""),
            "title": item.get("title", ""),
            "category": item.get("flxz", ""),
            "pub_date": item.get("gbrq", ""),
            "updated": datetime.now(timezone.utc).isoformat(),
        })
    return result


def extract_hot(raw: dict) -> dict:
    """提取热门查询和热门下载。"""
    data = raw.get("data", {})
    return {
        "popular_search": [
            {"title": s.get("title", ""), "category": s.get("flxz", ""), "date": s.get("gbrq", "")}
            for s in data.get("popularSearch", [])
        ],
        "popular_download": [
            {"title": s.get("title", ""), "category": s.get("flxz", ""), "date": s.get("gbrq", "")}
            for s in data.get("popularDownload", [])
        ],
    }


def extract_stats(raw: dict) -> dict:
    """提取分类统计。"""
    data = raw.get("data", {})
    counts = data.get("flflCount", [])
    return {item.get("key", ""): item.get("count", 0) for item in counts}


def has_changed(new_items: list) -> bool:
    """与缓存比对，判断是否有新数据。"""
    if not os.path.exists(CACHE_FILE):
        return True
    try:
        with open(CACHE_FILE) as f:
            old = json.load(f)
        old_ids = {item.get("id") for item in old.get("news", [])}
        new_ids = {item.get("id") for item in new_items}
        return not old_ids.issuperset(new_ids)
    except (json.JSONDecodeError, KeyError):
        return True


def save(news: list, hot: dict, stats: dict):
    """写入缓存。"""
    os.makedirs(DATA_DIR, exist_ok=True)
    cache = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "news": news,
        "hot": hot,
        "stats": stats,
    }
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    print(f"  ✅ 已缓存 {len(news)} 条新法")


def main():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] 获取法律法规数据...")

    raw = fetch_aggregate()
    if not raw:
        return

    news = extract_news(raw)
    hot = extract_hot(raw)
    stats = extract_stats(raw)

    if not has_changed(news):
        print("  无新数据，跳过写入")
        return

    save(news, hot, stats)

    # 分类统计摘要
    print(f"  分类: {', '.join(f'{k}({v})' for k, v in stats.items())}")
    print(f"  最新: {news[0]['title'][:30] if news else '无'}")


if __name__ == "__main__":
    main()
