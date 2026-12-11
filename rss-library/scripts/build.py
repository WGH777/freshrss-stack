#!/usr/bin/env python3
"""
build.py — 一键构建 RSS Library

用法:
  python build.py                          # 默认 production
  python build.py --env dev                # 开发环境
  python build.py --env dev --skip-validate  # 跳过验证（快速调试）
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

# 确保脚本目录在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_loader import load as load_config, get_sources_path, get_categories_path
from deduplicate import deduplicate
from validator import validate_all
from generate_opml import generate as generate_opml
from generate_report import generate_sources_md, generate_report_md
from generate_dashboard import generate as generate_dashboard
from backup import backup_freshrss, git_commit
from generate_legal_rss import generate as generate_legal_rss


def main():
    parser = argparse.ArgumentParser(description="RSS Library 一键构建")
    parser.add_argument("--env", default="production", choices=["dev", "production"], help="构建环境")
    parser.add_argument("--skip-validate", action="store_true", help="跳过验证步骤")
    args = parser.parse_args()

    env = args.env
    skip_validate = args.skip_validate
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    start_time = datetime.now(timezone.utc)

    print(f"\n{'='*50}")
    print(f"  RSS Library 构建开始")
    print(f"  环境: {env}")
    print(f"  时间: {start_time.isoformat()}")
    print(f"{'='*50}\n")

    # 1. 加载配置
    print("📁 加载配置...")
    cfg = load_config(env)
    sources_path = get_sources_path()
    categories_path = get_categories_path()

    if not os.path.exists(sources_path):
        print(f"❌ 未找到 sources.json: {sources_path}")
        sys.exit(1)
    if not os.path.exists(categories_path):
        print(f"❌ 未找到 categories.json: {categories_path}")
        sys.exit(1)

    with open(sources_path) as f:
        sources = json.load(f)
    with open(categories_path) as f:
        categories_data = json.load(f)
    categories = categories_data["categories"]

    print(f"  加载 {len(sources)} 个源, {len(categories)} 个分类\n")

    # 2. 去重
    print("🔍 去重...")
    sources = deduplicate(sources)
    dup_count = sum(1 for s in sources if s.get("duplicate"))
    print(f"  发现 {dup_count} 个重复源\n")

    # 3. 验证
    if skip_validate:
        print("⏭️  跳过验证步骤\n")
    else:
        print("🌐 验证 RSS 可达性...")
        results = validate_all(sources, cfg)

        # 将验证结果写回 sources
        for i, result in enumerate(results):
            sources[i]["http_status"] = result.get("http_status", 0)
            sources[i]["last_check"] = result.get("last_check", "")
            sources[i]["quality_score"] = result.get("quality_score", 0)
            sources[i]["quality_details"] = result.get("quality_details", {})
            sources[i]["error"] = result.get("error", "")

    print()

    # 4. 更新 sources.json（写回验证结果）
    print("💾 更新 sources.json...")
    with open(sources_path, "w", encoding="utf-8") as f:
        json.dump(sources, f, ensure_ascii=False, indent=2)
    print("  已保存\n")

    # 5. 生成 OPML
    print("📄 生成 OPML...")
    opml_dir = os.path.join(base_dir, cfg["output_dir"]["opml"])
    os.makedirs(opml_dir, exist_ok=True)
    generate_opml(sources, categories, cfg, opml_dir)
    print()

    # 6. 生成报告
    print("📊 生成报告...")
    report_dir = os.path.join(base_dir, cfg["output_dir"]["reports"])
    os.makedirs(report_dir, exist_ok=True)
    generate_sources_md(sources, categories, report_dir)
    generate_report_md(sources, categories, output_dir=report_dir)
    print()

    # 7. 生成仪表盘
    print("📈 生成仪表盘...")
    generate_dashboard()
    print()
    # 9. 生成法律法规 RSS
    print("📜 生成法律法规 RSS...")
    generate_legal_rss()
    print()

    # 8. 自动备份
    if not skip_validate:
        print("💾 自动备份...")
        backup_freshrss()
        git_commit()
        print()

    # 7. 统计
    active = [s for s in sources if not s.get("duplicate")]
    verified_ok = sum(1 for s in active if s.get("http_status") == 200)
    verified_fail = sum(1 for s in active if s.get("http_status", 0) not in (200, 0))
    unverified = sum(1 for s in active if not s.get("http_status"))

    end_time = datetime.now(timezone.utc)
    duration = (end_time - start_time).total_seconds()

    print(f"{'='*50}")
    print(f"  ✅ 构建完成!")
    print(f"  耗时: {duration:.1f}s")
    print(f"  环境: {env}")
    print(f"{'='*50}")
    print(f"  总源数:      {len(active)}")
    print(f"  验证通过:    {verified_ok}")
    print(f"  验证失败:    {verified_fail}")
    print(f"  未验证:      {unverified}")
    print(f"  重复标记:    {dup_count}")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
