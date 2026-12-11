"""
validator.py — 验证 RSS 可达性并计算质量评分

对 sources.json 中的每个源发送 HEAD/GET 请求，解析 XML，
检查 pubDate、内容完整性，返回质量评分（0~100）。
"""

import json
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import requests

import config_loader


def _build_url(source: dict, cfg: dict) -> str | None:
    """根据源类型构建完整的请求 URL。"""
    if source.get("url"):
        return source["url"]
    if source.get("rsshub_route"):
        base = cfg["rsshub_base_url"].rstrip("/")
        route = source["rsshub_route"]
        return f"{base}{route}"
    return None


def _fetch(url: str, headers: dict | None, cfg: dict) -> dict:
    """发送 HTTP 请求，返回响应元数据。自动跟进重定向。"""
    timeout = cfg["validator"]["timeout"]
    max_redirects = cfg["validator"]["max_redirects"]
    ua = cfg["validator"]["user_agent"]

    req_headers = {"User-Agent": ua}
    if headers:
        req_headers.update(headers)

    try:
        s = requests.Session()
        s.max_redirects = max_redirects

        # 用 GET 而非 HEAD，更可靠地跟进重定向和获取内容
        get_resp = s.get(
            url,
            headers=req_headers,
            timeout=timeout,
            stream=True,
        )
        content = b""
        for chunk in get_resp.iter_content(chunk_size=8192):
            content += chunk
            if len(content) > 512 * 1024:
                break

        return {
            "http_status": get_resp.status_code,
            "content_type": get_resp.headers.get("Content-Type", ""),
            "final_url": get_resp.url,
            "body": content.decode("utf-8", errors="replace"),
            "headers": dict(get_resp.headers),
            "redirect_count": len(get_resp.history),
        }
    except requests.exceptions.RequestException as e:
        return {"http_status": 0, "error": str(e)}


def _parse_and_score(body: str | None, is_official: bool) -> dict:
    """解析 RSS XML，提取质量指标并计算评分。"""
    score = 0
    details = {"has_pubdate": False, "items_count": 0, "has_full_content": False, "xml_valid": False}

    if is_official:
        score += 30

    if not body:
        return {"score": score, "details": details}

    try:
        root = ET.fromstring(body)
        details["xml_valid"] = True
        score += 10

        # 兼容 RSS 2.0 和 Atom
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        items = root.findall(".//item") or root.findall(".//atom:entry", ns)
        details["items_count"] = len(items)

        # 检查是否有 pubDate / updated / published
        for item in items[:5]:
            pub = item.findtext("pubDate") or item.findtext("dc:date", namespaces={"dc": "http://purl.org/dc/elements/1.1/"})
            atom_updated = item.findtext("atom:updated", namespaces=ns)
            atom_published = item.findtext("atom:published", namespaces=ns)
            if pub or atom_updated or atom_published:
                details["has_pubdate"] = True
                score += 15
                break

        # 检查内容是否完整（非纯摘要）
        for item in items[:3]:
            content_encoded = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded")
            atom_content = item.findtext("atom:content", namespaces=ns)
            description = item.findtext("description", "")
            if content_encoded or atom_content:
                details["has_full_content"] = True
                score += 10
                break
            # 如果 description 长度 > 500，视为近似全文
            if len(description or "") > 500:
                details["has_full_content"] = True
                score += 10
                break

    except ET.ParseError:
        pass

    return {"score": min(score, 100), "details": details}


def validate(source: dict, cfg: dict) -> dict:
    """验证单个源，返回更新后的字段。"""
    url = _build_url(source, cfg)
    if not url:
        return {
            "http_status": 0,
            "last_check": datetime.now(timezone.utc).isoformat(),
            "quality_score": 0,
            "error": "no_url_or_route",
        }

    result = _fetch(url, source.get("headers"), cfg)
    http_status = result.get("http_status", 0)
    body = result.get("body")
    error = result.get("error")

    # 如果 HTTP 200，加基础分
    score = 0
    details = {}
    if http_status == 200:
        score += 20
        parse_result = _parse_and_score(body, source.get("official", False))
        score += parse_result["score"]
        details = parse_result["details"]

    return {
        "http_status": http_status,
        "last_check": datetime.now(timezone.utc).isoformat(),
        "quality_score": min(score, 100),
        "quality_details": details,
        "error": error or "",
    }


def validate_all(sources: list, cfg: dict, concurrency: int = 5) -> list:
    """批量验证所有源（简单顺序执行）。"""
    results = []
    total = len(sources)
    for i, src in enumerate(sources):
        print(f"  [{i+1}/{total}] {src.get('name')}... ", end="", flush=True)
        result = validate(src, cfg)
        results.append(result)
        status = result.get("http_status", 0)
        score = result.get("quality_score", 0)
        print(f"HTTP {status} | 评分 {score}")
        time.sleep(0.5)  # 礼貌延迟
    return results


# --- 独立入口 ---
if __name__ == "__main__":
    cfg = config_loader.load("dev")
    with open("data/sources.json") as f:
        sources = json.load(f)
    results = validate_all(sources, cfg)
    print(f"\n验证完成，共 {len(results)} 个源")
