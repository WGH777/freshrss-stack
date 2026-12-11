"""
generate_report.py — 生成 sources.md 和 report.md
"""

import json
import os
from datetime import datetime, timezone
from typing import Any

import config_loader


def _classify_score(score: int) -> str:
    if score >= 80:
        return "🟢 优秀"
    elif score >= 60:
        return "🟡 良好"
    elif score >= 40:
        return "🟠 一般"
    else:
        return "🔴 待观察"


def generate_sources_md(sources: list[dict], categories: list[dict], output_dir: str):
    """生成 sources.md — 所有源清单。"""
    cat_map = {c["id"]: c for c in categories}
    lines = ["# 全球情报中心 — RSS 源清单", "", f"生成时间: {datetime.now(timezone.utc).isoformat()}", ""]

    # 按分类分组
    groups: dict[str, list] = {}
    for src in sources:
        if src.get("duplicate"):
            continue
        cat = src.get("category", "uncategorized")
        groups.setdefault(cat, []).append(src)

    for cat_id, cat_sources in sorted(groups.items()):
        cat_info = cat_map.get(cat_id, {"name": cat_id})
        cat_name = cat_info.get("name", cat_id)
        lines.append(f"## {cat_name}")
        lines.append("")

        lines.append("| # | 名称 | 类型 | 评分 | 刷新间隔 | 状态 | 语言 |")
        lines.append("|---|------|------|------|----------|------|------|")

        for i, src in enumerate(sorted(cat_sources, key=lambda x: x.get("name", ""))):
            name = src.get("name", "")
            source_type = "📡 官方" if src.get("official") else "🔗 RSSHub"
            score = src.get("quality_score", 0)
            score_str = f"{score}/100" if score else "-"
            refresh = src.get("refresh_interval", cat_info.get("default_refresh", 60))
            status = "✅" if src.get("http_status") == 200 else f"❌ {src.get('http_status', '未验证')}"
            lang = src.get("lang", "")
            lines.append(f"| {i+1} | {name} | {source_type} | {score_str} | {refresh}min | {status} | {lang} |")

        lines.append("")

    # 底部统计
    total = sum(1 for s in sources if not s.get("duplicate"))
    lines.append(f"---")
    lines.append(f"**总计: {total} 个活跃源**")
    lines.append("")

    content = "\n".join(lines)
    path = os.path.join(output_dir, "sources.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  生成: {path}")


def generate_report_md(
    sources: list[dict],
    categories: list[dict],
    validated: list[dict] | None = None,
    output_dir: str = "reports",
):
    """生成 report.md — 统计数据。"""
    lang = "en"

    active = [s for s in sources if not s.get("duplicate")]
    total = len(active)
    official_count = sum(1 for s in active if s.get("official"))
    rsshub_count = sum(1 for s in active if s.get("rsshub_route"))
    duplicate_count = sum(1 for s in sources if s.get("duplicate"))

    # 分类分布
    cat_map = {c["id"]: c for c in categories}
    cat_dist = {}
    for s in active:
        cat = s.get("category", "uncategorized")
        cat_dist[cat] = cat_dist.get(cat, 0) + 1

    # 评分分布
    score_dist = {"优秀 (80+)": 0, "良好 (60-79)": 0, "一般 (40-59)": 0, "待观察 (<40)": 0}
    for s in active:
        score = s.get("quality_score", 0)
        if score >= 80:
            score_dist["优秀 (80+)"] += 1
        elif score >= 60:
            score_dist["良好 (60-79)"] += 1
        elif score >= 40:
            score_dist["一般 (40-59)"] += 1
        else:
            score_dist["待观察 (<40)"] += 1

    # 语言分布
    lang_dist = {}
    for s in active:
        l = s.get("lang", "unknown")
        lang_dist[l] = lang_dist.get(l, 0) + 1

    # 地区分布
    country_dist = {}
    for s in active:
        c = s.get("country", "global")
        country_dist[c] = country_dist.get(c, 0) + 1

    # HTTP 状态分布
    http_dist = {}
    for s in active:
        st = s.get("http_status", 0)
        key = f"HTTP {st}" if st else "未验证"
        http_dist[key] = http_dist.get(key, 0) + 1

    lines = [
        "# 全球情报中心 — 统计报告",
        "",
        f"**生成时间:** {datetime.now(timezone.utc).isoformat()}",
        f"**数据源:** data/sources.json",
        "",
        "---",
        "",
        "## 📊 总览",
        "",
        f"| 指标 | 数值 |",
        f"|---|---|",
        f"| 📡 总源数 | {total} |",
        f"| 🏢 官方源 | {official_count} ({official_count/total*100:.1f}%)" if total else "| 🏢 官方源 | 0 |",
        f"| 🔗 RSSHub 源 | {rsshub_count} ({rsshub_count/total*100:.1f}%)" if total else "| 🔗 RSSHub 源 | 0 |",
        f"| ❌ 重复标记 | {duplicate_count} |",
        "",
        "## 📂 分类分布",
        "",
    ]

    lines.append("| 分类 | 源数 |")
    lines.append("|------|------|")
    for cat_id in sorted(cat_dist):
        name = cat_map.get(cat_id, {}).get("name", cat_id)
        lines.append(f"| {name} | {cat_dist[cat_id]} |")

    lines += [
        "",
        "## ⭐ 质量评分分布",
        "",
        "| 等级 | 数量 |",
        "|------|------|",
    ]
    for label, count in score_dist.items():
        pct = count / total * 100 if total else 0
        bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
        lines.append(f"| {label} | {count} ({pct:.1f}%) {bar} |")

    lines += [
        "",
        "## 🌐 语言分布",
        "",
        "| 语言 | 数量 |",
        "|------|------|",
    ]
    for l, count in sorted(lang_dist.items(), key=lambda x: -x[1]):
        lang_label = {"en": "🇬🇧 English", "zh": "🇨🇳 中文", "ja": "🇯🇵 日本語", "unknown": "未分类"}.get(l, l)
        lines.append(f"| {lang_label} | {count} |")

    lines += [
        "",
        "## 🌍 地区分布",
        "",
        "| 地区 | 数量 |",
        "|------|------|",
    ]
    for c, count in sorted(country_dist.items(), key=lambda x: -x[1]):
        country_label = {"global": "全球", "china": "🇨🇳 中国", "us": "🇺🇸 美国", "unknown": "未分类"}.get(c, c)
        lines.append(f"| {country_label} | {count} |")

    lines += [
        "",
        "## 📡 HTTP 状态分布",
        "",
        "| 状态 | 数量 |",
        "|------|------|",
    ]
    for st, count in sorted(http_dist.items(), key=lambda x: -x[1]):
        lines.append(f"| {st} | {count} |")

    # 不可用源列表
    failed = [s for s in active if s.get("http_status", 0) != 200 and s.get("http_status", 0) != 0]
    if failed:
        lines += [
            "",
            "## ⚠️ 不可用源",
            "",
            "| 名称 | HTTP 状态 | 错误信息 |",
            "|------|-----------|----------|",
        ]
        for s in failed:
            err = s.get("error", "")[:60]
            lines.append(f"| {s.get('name', '')} | {s.get('http_status', 0)} | {err} |")

    lines.append("")

    content = "\n".join(lines)
    path = os.path.join(output_dir, "report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  生成: {path}")


# --- 独立入口 ---
if __name__ == "__main__":
    with open(config_loader.get_sources_path()) as f:
        sources = json.load(f)
    with open(config_loader.get_categories_path()) as f:
        categories = json.load(f)["categories"]
    generate_sources_md(sources, categories, "reports")
    generate_report_md(sources, categories, output_dir="reports")
