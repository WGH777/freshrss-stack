#!/usr/bin/env python3
"""generate_dashboard.py — 暗色和风/硬核宅男风格"""

import json, os, random
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CSS = r"""
  * { margin:0; padding:0; box-sizing:border-box; }
  body {
    font-family: 'Noto Sans JP', 'Noto Sans SC', sans-serif;
    background: #111114; color: #c0c4cc;
    padding: 2rem; max-width: 1100px; margin: 0 auto;
    -webkit-font-smoothing: antialiased;
  }
  /* subtle grid bg */
  body::before {
    content: ''; position: fixed; top:0; left:0; width:100%; height:100%;
    background-image:
      linear-gradient(rgba(255,255,255,0.02) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events:none; z-index:-1;
  }
  h1 {
    font-size: 1.2rem; font-weight: 700; color: #e8eaf0;
    letter-spacing: 0.08em; margin-bottom: 0.1rem;
  }
  h1::before { content: '# '; color: #569cd6; font-weight: 400; }
  .subtitle { font-size:0.75rem; color:#666c80; margin-bottom:1.5rem; }
  .subtitle a { color:#569cd6; text-decoration:none; }
  .subtitle a:hover { color:#7ec8e3; }

  .grid { display:grid; grid-template-columns:repeat(4,1fr); gap:0.75rem; margin-bottom:1.5rem; }
  @media (max-width:700px) { .grid { grid-template-columns:repeat(2,1fr); } }

  .card {
    background: #16171d; border: 1px solid #23252d;
    border-radius: 6px; padding: 1rem 1.15rem;
    transition: all 0.2s;
  }
  .card:hover { border-color: #569cd6; background: #1a1b24; }
  .card .l { font-size:0.6rem; font-weight:600; color:#666c80; letter-spacing:0.06em; margin-bottom:0.25rem; }
  .card .v { font-size:1.6rem; font-weight:700; color:#e8eaf0; letter-spacing:-0.02em; line-height:1.1; }
  .card .b { font-size:0.65rem; color:#666c80; margin-top:0.3rem; }

  .tabs { display:flex; gap:0; margin-bottom:1.25rem; border-bottom: 1px solid #23252d; }
  .tab {
    padding:0.45rem 1rem; cursor:pointer; font-size:0.75rem; font-weight:500;
    color:#666c80; border-bottom: 2px solid transparent;
    transition:all 0.15s; user-select:none;
  }
  .tab:hover { color:#c0c4cc; }
  .tab.active { color:#569cd6; border-bottom-color:#569cd6; }
  .tab .badge {
    display:inline-block; padding:0.05rem 0.35rem; border-radius:2px;
    font-size:0.55rem; margin-left:0.3rem; vertical-align:middle; font-weight:600;
  }
  .tab .badge.ok { background:rgba(86,156,214,0.12); color:#569cd6; }

  .panel { display:none; }
  .panel.active { display:block; }

  .table-wrap {
    background: #16171d; border: 1px solid #23252d;
    border-radius: 6px; overflow: hidden;
  }
  table { width:100%; border-collapse:collapse; font-size:0.75rem; }
  th { text-align:left; color:#666c80; font-weight:600; padding:0.65rem 0.9rem; border-bottom:1px solid #23252d; font-size:0.6rem; letter-spacing:0.06em; }
  td { padding:0.5rem 0.9rem; border-bottom:1px solid rgba(255,255,255,0.03); color:#c0c4cc; }
  tr:last-child td { border-bottom:none; }
  tr:hover td { background:rgba(86,156,214,0.04); }

  .sc { font-weight:600; }
  .sc-hi { color:#569cd6; }
  .sc-md { color:#dcdcaa; }
  .sc-lo { color:#f44747; }

  .tag { display:inline-block; padding:0.1rem 0.4rem; border-radius:2px; font-size:0.6rem; font-weight:500; }
  .tag-off { background:rgba(86,156,214,0.1); color:#569cd6; border:1px solid rgba(86,156,214,0.15); }
  .tag-rs { background:rgba(206,145,120,0.1); color:#ce9178; border:1px solid rgba(206,145,120,0.15); }
  .tag-er { background:rgba(244,71,71,0.1); color:#f44747; border:1px solid rgba(244,71,71,0.15); }

  .cat-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(130px,1fr)); gap:0.5rem; }
  .cat-item { background:#16171d; border:1px solid #23252d; border-radius:6px; padding:0.7rem 0.8rem; }
  .cat-item:hover { border-color:rgba(86,156,214,0.25); }
  .cat-item .n { font-size:0.65rem; color:#666c80; font-weight:500; }
  .cat-item .c { font-size:1.2rem; font-weight:700; color:#e8eaf0; margin-top:0.1rem; }
  .cat-item .b { font-size:0.45rem; color:#4a4f62; margin-top:0.2rem; }

  .footer { margin-top:2rem; padding-top:1rem; border-top:1px solid #23252d; color:#4a4f62; font-size:0.65rem; text-align:center; }
"""

def _sp(pct, w=16):
    return "█" * int(pct/100*w) + "░" * (w - int(pct/100*w))

def gen():
    src = json.load(open(os.path.join(BASE_DIR, "data", "sources.json")))
    cats = json.load(open(os.path.join(BASE_DIR, "data", "categories.json")))["categories"]
    cm = {c["id"]: c for c in cats}
    now = datetime.now(timezone.utc)
    act = [s for s in src if not s.get("duplicate")]
    t = len(act); off = sum(1 for s in act if s.get("official"))
    ok = [s for s in act if s.get("http_status") == 200]
    fl = [s for s in act if s.get("http_status", 0) not in (200, 0)]
    oks = sorted(ok, key=lambda x: x.get("quality_score", 0), reverse=True)[:35]
    fls = sorted(fl, key=lambda x: x.get("quality_score", 0))
    cd = {}
    for s in ok: c = s.get("category",""); cd[c] = cd.get(c, 0) + 1

    def rw(s, i=None):
        t = "official" if s.get("official") else "rsshub"
        l = "OFFICIAL" if s.get("official") else "RSSHUB"
        sc = s.get("quality_score", 0)
        cc = "sc-hi" if sc >= 80 else ("sc-md" if sc >= 40 else "sc-lo")
        cn = cm.get(s.get("category",""),{}).get("name","")
        ii = f'<td style="color:#4a4f62">{i+1:02d}</td>' if i is not None else ""
        return f'    <tr>{ii}<td>{s["name"]}</td><td style="color:#666c80">{cn}</td><td><span class="tag tag-{t}">{l}</span></td><td style="text-align:right"><span class="sc {cc}">{sc}</span></td><td style="text-align:right;color:#4a4f62">{s.get("refresh_interval", 60)}min</td></tr>'

    def rf(s):
        t = "official" if s.get("official") else "rsshub"
        l = "OFFICIAL" if s.get("official") else "RSSHUB"
        st = s.get("http_status", 0)
        cn = cm.get(s.get("category",""),{}).get("name","")
        lc = (s.get("last_check", "") or "")[:10] or "--"
        return f'    <tr><td>{s["name"]}</td><td style="text-align:center"><span class="tag tag-er">ERR_{st if st else "N/A"}</span></td><td style="color:#666c80">{cn}</td><td><span class="tag tag-{t}">{l}</span></td><td style="text-align:right;color:#4a4f62">{lc}</td></tr>'

    ro = "\n".join(rw(s, i) for i, s in enumerate(oks))
    rfall = "\n".join(rf(s) for s in fls)
    rc = "\n".join(f'    <div class="cat-item"><div class="n">{cm.get(c,{}).get("name",c)}</div><div class="c">{cd[c]}</div><div class="b">{_sp(cd[c]/len(ok)*100)}</div></div>' for c in sorted(cd))

    h = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>global_intelligence_center</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700&family=Noto+Sans+SC:wght@400;500;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>

<h1>global_intelligence_center</h1>
<p class="subtitle"><span style="color:#569cd6">$</span> {now.strftime("%Y-%m-%d %H:%M")} UTC · <a href="https://read.example.com">FreshRSS</a> · <a href="https://rss.example.com">RSSHub</a></p>

<div class="grid">
  <div class="card"><div class="l">SOURCES</div><div class="v">{t}</div><div class="b">official {off} · rsshub {t - off}</div></div>
  <div class="card"><div class="l">ACTIVE</div><div class="v">{len(ok)}</div><div class="b">{len(ok)/t*100:.0f}% online</div></div>
  <div class="card"><div class="l">ERRORS</div><div class="v">{len(fl)}</div><div class="b">pending fix</div></div>
  <div class="card"><div class="l">OFFICIAL%</div><div class="v">{off/t*100:.0f}%</div><div class="b">priority: official</div></div>
</div>

<div class="tabs">
  <div class="tab active" onclick="switchTab('ok')">ACTIVE · {len(ok)}</div>
  <div class="tab" onclick="switchTab('fail')">ERRORS · {len(fl)}</div>
  <div class="tab" onclick="switchTab('cats')">CATEGORIES</div>
</div>

<div id="panel-ok" class="panel active">
  <div class="table-wrap">
  <table><tr><th style="width:2.5rem">#</th><th>NAME</th><th>CATEGORY</th><th>TYPE</th><th style="text-align:right">SCORE</th><th style="text-align:right">REFRESH</th></tr>
{ro}
  </table></div>
</div>

<div id="panel-fail" class="panel">
  <div class="table-wrap">
  <table><tr><th>NAME</th><th style="text-align:center">STATUS</th><th>CATEGORY</th><th>TYPE</th><th style="text-align:right">LAST_CHECK</th></tr>
{rfall}
  </table></div>
</div>

<div id="panel-cats" class="panel">
  <div class="cat-grid">{rc}
  </div>
</div>

<script>
function switchTab(n){{
  document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
  var m={{ok:'ACTIVE',fail:'ERRORS',cats:'CATEGORIES'}};
  document.querySelectorAll('.tab').forEach(t=>{{if(t.textContent.includes(m[n]))t.classList.add('active');}});
  document.getElementById('panel-'+n).classList.add('active');
}}
</script>

<div class="footer">[auto-build 03:00] [backup 04:00 weekly] [{now.strftime("%Y-%m-%d %H:%M")}]</div>

</body>
</html>'''

    p = os.path.join(BASE_DIR, "reports", "dashboard.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(h)
    print(f"  ✅ {p}")

if __name__ == "__main__":
    gen()
