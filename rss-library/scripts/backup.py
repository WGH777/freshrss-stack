#!/usr/bin/env python3
"""
backup.py — 自动备份

职责：
1. 导出 FreshRSS SQLite 数据到 backup/freshrss/
2. 提交 git（追踪 sources.json 等变更）
3. 每周日生成全量 tar.gz 到 backup/full/
4. 清理 30 天前的备份

用法：
  python3 scripts/backup.py
  python3 scripts/backup.py --full   # 强制全量
"""

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_DIR = os.path.join(BASE_DIR, "backup")
FRESHRSS_BACKUP = os.path.join(BACKUP_DIR, "freshrss")
FULL_BACKUP = os.path.join(BACKUP_DIR, "full")
RETENTION_DAYS = 30


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")


def backup_freshrss():
    """从 Docker 容器导出 FreshRSS SQLite 数据库。"""
    os.makedirs(FRESHRSS_BACKUP, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    out_path = os.path.join(FRESHRSS_BACKUP, f"{date_str}.sqlite.gz")

    try:
        # 查找 SQLite 文件
        result = subprocess.run(
            ["docker", "exec", "freshrss", "find", "/var/www/FreshRSS/data", "-name", "*.sqlite", "-type", "f"],
            capture_output=True, text=True, timeout=15,
        )
        sqlite_files = [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]
        if not sqlite_files:
            log("  ⚠️ 未找到 SQLite 文件")
            return

        for db_file in sqlite_files:
            db_name = os.path.basename(db_file)
            out_path = os.path.join(FRESHRSS_BACKUP, f"{date_str}_{db_name}.gz")
            try:
                result = subprocess.run(
                    ["docker", "exec", "freshrss", "cat", db_file],
                    capture_output=True, timeout=30,
                )
                with gzip.open(out_path, "wb") as f_gz:
                    f_gz.write(result.stdout)
                size_mb = os.path.getsize(out_path) / 1024 / 1024
                log(f"  ✅ FreshRSS 备份: {db_name} ({size_mb:.1f}MB)")
            except Exception as e:
                log(f"  ⚠️ 备份失败 {db_name}: {e}")

    except Exception as e:
        log(f"  ⚠️ FreshRSS 备份失败: {e}")


def git_commit():
    """提交 sources.json 和其他变更到 git。"""
    try:
        # 检查是否有变更
        result = subprocess.run(
            ["git", "-C", BASE_DIR, "status", "--porcelain"],
            capture_output=True, text=True, timeout=10,
        )
        if not result.stdout.strip():
            log("  无变更，跳过 git commit")
            return True

        subprocess.run(
            ["git", "-C", BASE_DIR, "add", "-A"],
            capture_output=True, timeout=10,
        )
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        subprocess.run(
            ["git", "-C", BASE_DIR, "commit", "-m", f"auto: daily update {date_str}", "--quiet"],
            capture_output=True, timeout=10,
        )
        log("  ✅ Git commit 完成")
        return True
    except Exception as e:
        log(f"  ⚠️ Git commit 失败: {e}")
        return False


def full_backup(force: bool = False):
    """每周日或强制生成全量 tar.gz。"""
    today = datetime.now()
    if not force and today.weekday() != 6:  # 6 = Sunday
        return

    os.makedirs(FULL_BACKUP, exist_ok=True)
    date_str = today.strftime("%Y-%m-%d")
    archive_name = f"{date_str}-full.tar.gz"
    archive_path = os.path.join(FULL_BACKUP, archive_name)

    try:
        # 打包 backup/freshrss 到 tar.gz
        os.makedirs(FULL_BACKUP, exist_ok=True)
        subprocess.run(
            ["tar", "-czf", archive_path,
             "-C", BASE_DIR,
             "data/sources.json", "data/categories.json",
             "config/config.prod.json",
             "scripts/", "README.md", "CHANGELOG.md",
             "backup/freshrss/"],
            capture_output=True, timeout=60,
        )
        size_mb = os.path.getsize(archive_path) / 1024 / 1024
        log(f"  ✅ 全量备份: {archive_name} ({size_mb:.1f}MB)")
    except Exception as e:
        log(f"  ⚠️ 全量备份失败: {e}")


def cleanup():
    """清理超过保留天数的备份。"""
    now = datetime.now().timestamp()
    for root, dirs, files in os.walk(BACKUP_DIR):
        for f in files:
            path = os.path.join(root, f)
            age_days = (now - os.path.getmtime(path)) / 86400
            if age_days > RETENTION_DAYS:
                os.remove(path)
                log(f"  🗑️ 清理旧备份: {f}")


def main():
    parser = argparse.ArgumentParser(description="RSS Library 自动备份")
    parser.add_argument("--full", action="store_true", help="强制全量备份")
    args = parser.parse_args()

    log("📦 开始备份...")
    backup_freshrss()
    git_commit()
    full_backup(force=args.full)
    cleanup()
    log("✅ 备份完成")


if __name__ == "__main__":
    main()
