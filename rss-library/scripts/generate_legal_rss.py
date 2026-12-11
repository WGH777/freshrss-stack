#!/usr/bin/env python3
"""
generate_legal_rss.py — 将法律法规缓存数据生成为 RSS

从 legal_cache.json 读取数据，生成 OPML 和 RSS XML。
"""

import json
import os
import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_FILE = os.path.join(DATA_DIR, "legal_cache.json")
OPML_DIR = os.path.join(BASE_DIR, "opml")


def load_cache() -> dict | None:
    if not os.path.exists(CACHE_FILE):
        return None
    with open(CACHE_FILE) as f:
        return json.load(f)


def generate_rss_xml(cache: dict) -> str | None:
    """生成 RSS 2.0 XML。"""
    news = cache.get("news", [])
    stats = cache.get("stats", {})
    if not news:
        return None

    now = datetime.now(timezone.utc)
    now_str = now.strftime("%a, %d %b %Y %H:%M:%S +0000")

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = "国家法律法规数据库 - 新法速递"
    ET.SubElement(channel, "link").text = "https://flk.npc.gov.cn"
    ET.SubElement(channel, "description").text = "全国人大常委会办公厅主办的国家法律法规数据库最新公布法规"
    ET.SubElement(channel, "language").text = "zh-cn"
    ET.SubElement(channel, "lastBuildDate").text = now_str

    # 分类统计作为文章补充
    if stats:
        ET.SubElement(channel, "category").text = f"法律{stats.get('法律',0)}部 | 行政法规{stats.get('行政法规',0)}部 | 地方法规{stats.get('地方法规',0)}部"

    for item in news:
        item_el = ET.SubElement(channel, "item")
        ET.SubElement(item_el, "title").text = item.get("title", "")
        ET.SubElement(item_el, "link").text = f"https://flk.npc.gov.cn"
        ET.SubElement(item_el, "description").text = f"【{item.get('category','')}】公布日期: {item.get('pub_date','')}"
        ET.SubElement(item_el, "category").text = item.get("category", "")
        ET.SubElement(item_el, "pubDate").text = f"{item.get('pub_date','')} +0800"
        ET.SubElement(item_el, "guid", isPermaLink="false").text = item.get("id", "")

    rough = ET.tostring(rss, encoding="unicode")
    reparsed = minidom.parseString(rough)
    return reparsed.toprettyxml(indent="  ")


def generate_opml_xml(cache: dict) -> str | None:
    """生成 OPML，将法律板块加入现有订阅列表。"""
    stats = cache.get("stats", {})
    total = sum(stats.values()) if stats else 0

    root = ET.Element("opml", version="2.0")
    head = ET.SubElement(root, "head")
    ET.SubElement(head, "title").text = "国家法律法规数据库"
    ET.SubElement(head, "dateCreated").text = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")

    body = ET.SubElement(root, "body")
    cat = ET.SubElement(body, "outline", text="📜 法律法规", title="📜 法律法规")
    ET.SubElement(cat, "outline",
        type="rss",
        text="新法速递",
        title="新法速递",
        xmlUrl=f"https://read.example.com/rss/legal-news.xml",
        htmlUrl="https://flk.npc.gov.cn",
    )

    rough = ET.tostring(root, encoding="unicode")
    reparsed = minidom.parseString(rough)
    return reparsed.toprettyxml(indent="  ")


def generate():
    cache = load_cache()
    if not cache:
        print("  ⏭️  无缓存数据，跳过")
        return

    os.makedirs(OPML_DIR, exist_ok=True)

    # 生成 RSS
    rss_xml = generate_rss_xml(cache)
    if rss_xml:
        rss_path = os.path.join(OPML_DIR, "legal-news.xml")
        with open(rss_path, "w", encoding="utf-8") as f:
            f.write(rss_xml)
        print(f"  ✅ RSS: {rss_path}")

    # 生成 OPML 片段
    opml_xml = generate_opml_xml(cache)
    if opml_xml:
        opml_path = os.path.join(OPML_DIR, "legal.opml")
        with open(opml_path, "w", encoding="utf-8") as f:
            f.write(opml_xml)
        print(f"  ✅ OPML: {opml_path}")

    stats = cache.get("stats", {})
    print(f"  法律: {stats.get('法律',0)} | 行政法规: {stats.get('行政法规',0)} | 地方法规: {stats.get('地方法规',0)}")


if __name__ == "__main__":
    generate()
