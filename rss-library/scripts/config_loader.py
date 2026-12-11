"""
config_loader.py — 加载环境配置
"""

import json
import os

_CONFIG_DIR = os.path.join(os.path.dirname(__file__), "..", "config")


def load(env: str = "production") -> dict:
    """加载指定环境的配置文件。"""
    path = os.path.join(_CONFIG_DIR, f"config.{env}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"配置文件不存在: {path}")
    with open(path) as f:
        return json.load(f)


def get_sources_path() -> str:
    return os.path.join(os.path.dirname(__file__), "..", "data", "sources.json")


def get_categories_path() -> str:
    return os.path.join(os.path.dirname(__file__), "..", "data", "categories.json")
