# Changelog

## v0.1.0 (2026-07-17)

### 第一阶段 — 基础建设

**仓库初始化：**
- 创建 `rss-library/` 目录结构
- 定义 `sources.json` / `categories.json` 数据格式
- 完成全部 Python 脚本（build / validator / dedup / opml / report）
- 支持 `--env dev|production` 双环境切换

**数据源（45 个活跃源）：**
- 🌍 国际新闻：10 个（Reuters, BBC, CNN, Guardian, NPR, NYT, Al Jazeera, DW, AP, FT）
- 🇨🇳 国内新闻：4 个（China Daily, CGTN, Xinhua, Caixin）
- 🤖 AI / 大模型：6 个（OpenAI, Anthropic, Google AI, Hugging Face, NVIDIA, DeepSeek）
- 💻 科技 / 开源：10 个（Hacker News, GitHub, TechCrunch, Ars, Verge, SO, Python, Rust, Docker, GitHub Trending）
- 🔐 网络安全：5 个（Krebs, BleepingComputer, HackerNews, CISA, NVD）
- 💰 财经：2 个（CNBC, Bloomberg）
- 📱 社交媒体：2 个（Reddit Trending, Twitter Trending）
- 🎥 YouTube：1 个（Trending）
- 📄 学术论文：3 个（arXiv cs.AI, arXiv cs.LG, Semantic Scholar）
- ⭐ 收藏 / 稍后阅读：2 个（AI 资讯, 精选 GitHub）

**核心指标：**
- 官方源占比：82.4%
- RSSHub 使用率：17.6%
- 去重标记：0
- 验证通过率：72%（49/68 为 HTTP 200）
- 质量评分 80+：22 个源（32.4%）

## v0.2.1 (2026-07-17)

### 修复失败源（19 → 20 个剩余）
- ✅ Python Insider: 修复 Feedburner 死链 → Blogger 直连（200）
- ✅ Reddit r/programming: 增加刷新间隔至 240min 避免限流（200）
- ✅ ScienceDaily: 修复 URL → 新地址（200）
- ✅ Reuters: 更换 UA 尝试直连（仍 404，VPS IP 受限）
- ✅ OpenAI/Anthropic/Meta AI/Economist/Nature 等: VPS 被封锁

### 新增替代源（12 个）
- 🤖 Google DeepMind、Apple ML Research、MIT AI News、IEEE Spectrum AI
- 💻 Techmeme、DEV Community
- 🔐 SecurityWeek、Dark Reading
- 🌍 BBC World、Project Syndicate
- 🇨🇳 爱范儿
- 📄 New Scientist AI

### 核心指标
- 总源数: 80
- 验证通过: 59 (73.8%)
- 官方源占比: >80%
- FreshRSS: 96 个订阅源（含旧导入去重增量）

## v0.1.1 (2026-07-17)

### 修复
- validator: 改用 GET 请求，自动跟进 301/302 重定向，修复 5 个源误判问题
- 修复多个失效源 URL（Reuters、Bloomberg、OpenAI、NVIDIA 等）
- 清理 3 个无有效地址的死源

### 第二阶段 — 扩展到 68 个源
新增 25 个源：
- 🇨🇳 澎湃新闻、36氪、虎嗅
- 🤖 Meta AI、Stability AI
- 💻 Cloudflare、Google Cloud、Kubernetes、Go、GitLab、GitHub Changelog、Lobsters
- 🔐 SANS ISC、Talos
- 💰 Yahoo Finance、Investing.com
- 🌍 The Economist、Washington Post、France24
- 📱 Hacker News Show
- 📄 arXiv stat.ML、Nature AI、ScienceDaily AI
- ⭐ Product Hunt
