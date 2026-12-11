"""
deduplicate.py — 去重处理

按 URL 和 RSSHub Route 检测重复源，标记重复项。
"""

import json
from typing import Any

import config_loader


def deduplicate(sources: list[dict]) -> list[dict]:
    """
    检测并标记重复源。
    
    规则：
    1. 相同 url 视为重复
    2. 相同 rsshub_route 视为重复
    3. 保留第一个出现的，后续标记 duplicate_of
    """
    seen_urls: dict[str, int] = {}      # url -> index
    seen_routes: dict[str, int] = {}     # route -> index
    deduped: list[dict] = []
    removed_count = 0

    for i, src in enumerate(sources):
        src = dict(src)  # 浅拷贝，不修改原始对象
        is_dup = False
        dup_of = None

        url = src.get("url", "").strip()
        if url:
            # 标准化 URL（去掉末尾 / 和 fragment）
            norm_url = url.rstrip("/").split("#")[0]
            if norm_url in seen_urls:
                dup_of = sources[seen_urls[norm_url]].get("name") or seen_urls[norm_url]
                is_dup = True
            else:
                seen_urls[norm_url] = i

        route = src.get("rsshub_route", "").strip()
        if route and not is_dup:
            if route in seen_routes:
                dup_of = sources[seen_routes[route]].get("name") or seen_routes[route]
                is_dup = True
            else:
                seen_routes[route] = i

        if is_dup:
            src["duplicate"] = True
            src["duplicate_of"] = dup_of
            removed_count += 1
        else:
            src["duplicate"] = False

        deduped.append(src)

    return deduped


# --- 独立入口 ---
if __name__ == "__main__":
    path = config_loader.get_sources_path()
    with open(path) as f:
        sources = json.load(f)

    deduped = deduplicate(sources)
    dups = [s for s in deduped if s.get("duplicate")]

    print(f"总源数: {len(deduped)}")
    print(f"重复源: {len(dups)}")
    if dups:
        print("\n重复列表:")
        for d in dups:
            print(f"  - {d.get('name')} → 重复于: {d.get('duplicate_of')}")
