"""
generate_opml.py — 根据 sources.json + 环境配置生成 OPML

输出：
  - opml/sources-standard.opml  （通用格式）
  - opml/sources-freshrss.opml  （FreshRSS 优化，含刷新频率）
"""

import json
import os
import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom
from datetime import datetime, timezone
from typing import Any

import config_loader


def _build_url(source: dict, cfg: dict) -> str | None:
    """构建完整的 RSS URL。"""
    if source.get("url"):
        return source["url"]
    if source.get("rsshub_route"):
        base = cfg.get("rsshub_opml_url") or cfg["rsshub_base_url"].rstrip("/")
        route = source["rsshub_route"]
        return f"{base}{route}"
    return None


def _make_outline(source: dict, cfg: dict, categories: list[dict], freshrss_mode: bool = False) -> dict:
    """构建单个 <outline> 属性字典。"""
    url = _build_url(source, cfg)
    if not url:
        return None

    # 找到分类的默认刷新间隔
    cat_id = source.get("category", "")
    default_refresh = 60
    for cat in categories:
        if cat.get("id") == cat_id:
            default_refresh = cat.get("default_refresh", 60)
            break

    # 个人使用的刷新间隔
    refresh = source.get("refresh_interval", default_refresh)

    attrs = {
        "type": "rss",
        "text": source.get("name", ""),
        "title": source.get("name", ""),
        "xmlUrl": url,
        "htmlUrl": source.get("site_url", ""),
    }

    # FreshRSS 扩展：个人刷新频率
    if freshrss_mode:
        ns_key = f"{{https://freshrss.org/opml}}refreshInterval"
        attrs[ns_key] = str(refresh)

    return attrs


def _create_xml_doc(sources: list[dict], categories: list[dict], cfg: dict, freshrss_mode: bool = False) -> str:
    """生成 OPML XML 字符串。"""

    # FreshRSS 命名空间
    FRESHRSS_NS = "https://freshrss.org/opml"

    root = ET.Element("opml", version="2.0")
    if freshrss_mode:
        # 用 register_namespace 统一前缀
        ET.register_namespace("freshrss", FRESHRSS_NS)
    head = ET.SubElement(root, "head")
    title = ET.SubElement(head, "title")
    title.text = "全球情报中心 RSS 订阅"
    dt = ET.SubElement(head, "dateCreated")
    dt.text = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")

    body = ET.SubElement(root, "body")

    # 按分类分组
    cat_map = {c["id"]: c for c in categories}
    groups: dict[str, list] = {}
    for src in sources:
        if src.get("duplicate"):
            continue
        cat = src.get("category", "uncategorized")
        groups.setdefault(cat, []).append(src)

    # 写入每个分类
    for cat_id, cat_sources in groups.items():
        cat_info = cat_map.get(cat_id, {"name": cat_id})
        cat_name = cat_info.get("name", cat_id)

        cat_outline = ET.SubElement(body, "outline", text=cat_name, title=cat_name)

        for src in cat_sources:
            attrs = _make_outline(src, cfg, categories, freshrss_mode)
            if attrs:
                if not freshrss_mode:
                    # 标准版：去掉 Freshrss 专有属性
                    attrs.pop(f"{{https://freshrss.org/opml}}refreshInterval", None)
                ET.SubElement(cat_outline, "outline", attrib=attrs)

    # 美化输出
    rough_string = ET.tostring(root, encoding="unicode")
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")


def generate(sources: list[dict], categories: list[dict], cfg: dict, output_dir: str):
    """生成标准 OPML 和 FreshRSS OPML。"""
    os.makedirs(output_dir, exist_ok=True)

    # 标准 OPML
    standard_xml = _create_xml_doc(sources, categories, cfg, freshrss_mode=False)
    standard_path = os.path.join(output_dir, "sources-standard.opml")
    with open(standard_path, "w", encoding="utf-8") as f:
        f.write(standard_xml)
    print(f"  生成: {standard_path}")

    # FreshRSS OPML（含刷新频率）
    freshrss_xml = _create_xml_doc(sources, categories, cfg, freshrss_mode=True)
    freshrss_path = os.path.join(output_dir, "sources-freshrss.opml")
    with open(freshrss_path, "w", encoding="utf-8") as f:
        f.write(freshrss_xml)
    print(f"  生成: {freshrss_path}")


# --- 独立入口 ---
if __name__ == "__main__":
    import sys
    env = sys.argv[1] if len(sys.argv) > 1 else "production"
    cfg = config_loader.load(env)

    with open(config_loader.get_sources_path()) as f:
        sources = json.load(f)
    with open(config_loader.get_categories_path()) as f:
        categories = json.load(f)["categories"]

    output_dir = os.path.join(os.path.dirname(__file__), "..", cfg["output_dir"]["opml"])
    generate(sources, categories, cfg, output_dir)
