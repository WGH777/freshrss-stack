# FresRSS Stack — 个人 RSS 情报中心

基于 **RSSHub + FreshRSS + Nginx** 的自托管 RSS 订阅方案，附带一套可维护的信息源管理工具链（`rss-library`）。

> 目标：在低配 VPS（2 核 / 2.4GB）上稳定运行，用脚本管理数百个信息源，而不是手工维护 OPML。

---

## 架构

```
                    ┌──────────────────────────────┐
   浏览器 / 手机 ───▶│  Nginx (80/443)              │
                    │  ├── read.example.com ──────▶│──▶ FreshRSS (:80)
                    │  ├── rss.example.com ───────▶│──▶ RSSHub  (:1200)
                    │  └── /rss/ 静态 RSS 文件      │
                    └──────────────────────────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    │   rss-network (bridge)     │
                    └─────────────┬─────────────┘
                                  │
                  ┌───────────────┴───────────────┐
                  │                               │
            ┌─────▼──────┐                  ┌─────▼──────┐
            │  RSSHub    │                  │ FreshRSS   │
            │  :1200     │                  │ SQLite     │
            └────────────┘                  └────────────┘
```

| 组件 | 作用 | 端口 |
|---|---|---|
| **RSSHub** | 把不支持 RSS 的网站转成 RSS | 1200 |
| **FreshRSS** | RSS 阅读器（Web UI + API） | 6273 → 容器 80 |
| **Nginx** | 统一反向代理 + HTTPS 终结 | 80 / 443 |

---

## 目录结构

```
.
├── docker-compose.yml          # 三个服务的编排
├── nginx/conf.d/
│   ├── 00-default-deny.conf    # 默认拒绝（防扫描探测）
│   ├── freshrss.conf           # read.example.com → FreshRSS
│   └── rss.conf                # rss.example.com  → RSSHub
└── rss-library/                # 信息源管理工具链
    ├── data/
    │   ├── sources.json        # ★ 唯一数据源（所有订阅在此维护）
    │   ├── categories.json     # 分类与刷新间隔
    │   └── legal_cache.json    # 法律法规缓存
    ├── scripts/
    │   ├── build.py            # 主构建入口
    │   ├── validator.py        # 源可用性校验（HTTP 状态/评分）
    │   ├── deduplicate.py      # 去重
    │   ├── generate_opml.py    # 生成 OPML
    │   ├── generate_report.py  # 生成 Markdown 报告
    │   ├── generate_dashboard.py # 生成静态仪表盘 HTML
    │   ├── generate_legal_rss.py # 法律法规 RSS 生成
    │   ├── fetch_legal_data.py # 法规数据抓取
    │   └── backup.py           # FreshRSS 数据库备份
    └── README.md               # rss-library 详细说明
```

---

## 快速部署

### 1. 前置条件

- Docker + Docker Compose v2
- 一个域名（本文以 `example.com` 为例）
- 证书（Let's Encrypt，见下方）

### 2. 克隆并启动

```bash
git clone <repo-url> freshrss-stack
cd freshrss-stack

# 启动 RSSHub + FreshRSS
docker compose up -d rsshub freshrss

# 首次访问 FreshRSS 完成安装向导
# http://<服务器IP>:6273
```

### 3. 申请证书

```bash
# 停掉占用 80 端口的服务
docker compose stop nginx 2>/dev/null || true

# standalone 模式签发
docker run --rm -p 80:80 \
  -v /etc/letsencrypt:/etc/letsencrypt \
  certbot/certbot certonly --standalone \
  -d read.example.com -d rss.example.com \
  --agree-tos -m you@example.com --non-interactive
```

### 4. 改配置并启动 Nginx

仓库里的配置使用 `example.com` 作为占位域名，部署时替换成你自己的：

```bash
# 把 example.com 换成你的真实域名
sed -i 's/read\.example\.com/read.你的域名.com/g'  nginx/conf.d/freshrss.conf
sed -i 's/rss\.example\.com/rss.你的域名.com/g'    nginx/conf.d/rss.conf

docker compose up -d nginx
```

### 5. 证书自动续期

```bash
# 加入 crontab
echo "0 0 * * * docker run --rm -p 80:80 -v /etc/letsencrypt:/etc/letsencrypt certbot/certbot renew --quiet && docker exec nginx nginx -s reload" | crontab -
```

> 若使用 Cloudflare 橙色云代理：**80 端口的 server 块不要做 301 跳转**，直接反代后端，否则会 `ERR_TOO_MANY_REDIRECTS`。本仓库的配置已按此处理。

---

## rss-library 使用

`sources.json` 是唯一数据源，OPML 一律脚本生成，不手工维护。

```bash
cd rss-library

# 完整构建：校验所有源 → 去重 → 生成 OPML/报告/仪表盘
python3 scripts/build.py --env production

# 只校验源可用性
python3 scripts/validator.py --env production

# 导入 FreshRSS
docker cp opml/sources-freshrss.opml freshrss:/tmp/
docker exec freshrss php /var/www/FreshRSS/cli/import-for-user.php \
  --user=<你的用户名> --filename=/tmp/sources-freshrss.opml
```

### 定时任务建议

```cron
# 每日 03:00 构建
0 3 * * * cd /path/to/rss-library && python3 scripts/build.py --env production >> reports/auto-build.log 2>&1

# 每周日 04:00 全量备份
0 4 * * 0 cd /path/to/rss-library && python3 scripts/backup.py --full >> reports/auto-backup.log 2>&1
```

### 源质量评分

`validator.py` 自动按以下维度打分（0–100）：

- 是否官方源
- HTTP 状态码
- 是否含发布时间字段
- 更新频率
- 内容完整性
- XML 规范性

---

## 本仓库**不包含**的内容

| 内容 | 原因 |
|---|---|
| FreshRSS 数据库（SQLite） | 含文章、用户密码哈希 |
| `config/config.*.json` | 可能含实例地址/凭据 |
| 证书私钥 | 敏感 |
| OPML / 报告 / 备份产物 | 由脚本生成，无需入库 |
| 其他项目配置（sub2api / ppt 等） | 与本栈无关 |

---

## 常见问题

**Q: FreshRSS 端口为什么用 6273？**
A: 高位端口降低被爆破概率；同时避开过 6272（曾遇内核 TCP 残留导致无法绑定）。

**Q: RSSHub 内存占用高？**
A: 已在 compose 里限制 `--max-old-space-size=512` 并配置日志轮转（10MB × 3）。

**Q: 部分源一直失败？**
A: 常见原因：目标站封 VPS IP、需要 API Key、RSSHub 路由依赖外部 API。可在 `sources.json` 里标注后搁置，仪表盘会把异常源折叠显示。

---

## License

配置与脚本部分可自由使用。RSSHub（AGPL-3.0）与 FreshRSS（AGPL-3.0）遵循各自上游许可。
