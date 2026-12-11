# 全球情报中心 RSS Library

> 可维护、可扩展、可迁移的全球 RSS 信息源仓库。

## 目录结构

```
rss-library/
├── data/
│   ├── sources.json        # 📌 唯一数据源（手工维护）
│   └── categories.json     # 分类定义 + 刷新策略
├── config/
│   ├── config.dev.json     # 开发环境配置（Docker 内部地址）
│   └── config.prod.json    # 生产环境配置（公网域名）
├── opml/
│   ├── sources-standard.opml   # 标准 OPML
│   └── sources-freshrss.opml   # FreshRSS 优化 OPML（含刷新频率）
├── reports/
│   ├── sources.md          # 源清单
│   └── report.md           # 统计报告
├── scripts/
│   ├── build.py            # 🏗 一键构建入口
│   ├── validator.py        # 验证 RSS 可达性 + 质量评分
│   ├── deduplicate.py      # 去重
│   ├── generate_opml.py    # 生成 OPML
│   ├── generate_report.py  # 生成报告
│   └── config_loader.py    # 环境配置加载器
├── CHANGELOG.md
└── README.md
```

## 使用方法

### 构建（全流程）

```bash
# 生产环境（公网域名）
python3 scripts/build.py

# 开发环境（Docker 内部地址）
python3 scripts/build.py --env dev

# 跳过验证（快速调试）
python3 scripts/build.py --env dev --skip-validate
```

`build.py` 会自动完成：去重 → 验证 → 评分 → 生成 OPML → 生成报告

### 各步骤独立执行

```bash
python3 scripts/validator.py
python3 scripts/deduplicate.py
python3 scripts/generate_opml.py --env dev
python3 scripts/generate_report.py
```

## 导入到 FreshRSS

1. 构建后获取 OPML 文件
2. FreshRSS → 订阅管理 → 导入 OPML
3. 选择 `opml/sources-freshrss.opml`

## 添加新源

1. 编辑 `data/sources.json`，按格式添加条目
2. 运行 `python3 scripts/build.py` 自动验证和生成
3. 重新导入 OPML 到 FreshRSS

## RSSHub 地址策略

| 环境 | 地址 | 说明 |
|---|---|---|
| dev | `http://rsshub:1200/...` | Docker 内部，FreshRSS 容器可访问 |
| production | `https://rss.example.com/...` | 公网域名 |

仅需修改 `config/config.{env}.json` 中的 `rsshub_opml_url`，即可重新生成全部 OPML。

## 数据字段说明

| 字段 | 说明 |
|---|---|
| `id` | 唯一标识 |
| `official` | 是否官方源 |
| `url` | 官方 RSS 地址 |
| `rsshub_route` | RSSHub 路由路径 |
| `refresh_interval` | 刷新间隔（分钟） |
| `quality_score` | 质量评分（0-100，自动计算） |
| `docs_url` | RSSHub 路由文档链接 |

## 原则

- `sources.json` 是唯一数据源，OPML/MD/Report 均由脚本自动生成
- 优先官方 RSS，无官方时用 RSSHub
- 仓库与 Docker 部署解耦，可 git 管理、可迁移
