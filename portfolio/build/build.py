# -*- coding: utf-8 -*-
"""portfolio.html 생성 스크립트.
모든 수치는 원본 파일(업로드 5종, 저장소 JSON/DB)에서 읽거나 projects.md의 출처 표에 있는 값만 쓴다.
usage: python3 build.py <uploads_dir> <scratch_dir_with_extracted_json>
"""
import json, re, sqlite3, sys, html
from pathlib import Path
from pygments import highlight
from pygments.lexers import PythonLexer
from pygments.formatters import HtmlFormatter
from pygments.style import Style
from pygments.token import Keyword, Name, Comment, String, Number, Operator, Punctuation, Text

ROOT = Path(__file__).resolve().parents[2]          # /home/user/pivot
OUT = ROOT / "portfolio"
SCR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp")
ICONS = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp")

P = "#5F3BD1"; P2 = "#5431C1"; G = "#79FF33"; BG = "#F6F6F6"; LINE = "#E7E7E7"
INK = "#16131F"; SUB = "#6B6880"; LAV = "#9C86E6"; LAV2 = "#C9C2EE"; RED = "#E5484D"; AMB = "#D98A0B"

# ------------------------------------------------------------------ data
meta_bs = json.load(open(ROOT / "site/public/data/blindspots.json"))
valid = json.load(open(ROOT / "site/public/data/news_validation.json"))
J = json.load(open(SCR / "JEONBUK_DATA.json"))
C = json.load(open(SCR / "COST_CYCLE_DATA.json"))
V = json.load(open(SCR / "VALIDATION_DATA.json"))
con = sqlite3.connect(ROOT / "pipeline_v2/discover.db")
daily = con.execute("select substr(first_seen,1,10) d,count(*) from events_raw group by d order by d").fetchall()
tot, rel = con.execute("select count(*), sum(relevant) from events_raw").fetchone()
cand = con.execute("select count(*) from events_raw where status='CANDIDATE'").fetchone()[0]
assert (tot, rel, cand) == (35191, 20305, 3974), (tot, rel, cand)
assert meta_bs["blindspot_count"] == 272 and meta_bs["grade_counts"] == {"YELLOW": 160, "RED": 112}
sens = V["sensitivity"]; gochang_first = sum(r["1위"] == "고창군" for r in sens)
assert (len(sens), gochang_first) == (12, 11)
scen = C["cost_scenarios"]
assert scen[3]["비용절감_억"] == "85.0" and scen[3]["커버율%"] == "97.0"

def icon(name, size=28, color="currentColor", sw=1.75):
    s = (ICONS / f"{name}.svg").read_text()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'width="24"', f'width="{size}"', s); s = re.sub(r'height="24"', f'height="{size}"', s)
    s = re.sub(r'stroke-width="2"', f'stroke-width="{sw}"', s)
    s = s.replace('stroke="currentColor"', f'stroke="{color}"')
    s = re.sub(r'class="[^"]*"', 'class="ic"', s)
    return s.strip()

# ------------------------------------------------------------------ code highlight
class CodeStyle(Style):
    background_color = "#17122B"
    styles = {Text: "#E9E6F5", Keyword: "#B9A6FF", Keyword.Constant: "#B9A6FF", Name: "#E9E6F5",
              Name.Function: "#FFFFFF bold", Name.Builtin: "#8FD3FF", String: G, Number: "#FFC46B",
              Comment: "italic #8A86A0", Operator: "#B9A6FF", Punctuation: "#B7B3C9"}

def code(src, nums):
    body = highlight(src.strip("\n"), PythonLexer(), HtmlFormatter(nowrap=True, noclasses=True, style=CodeStyle))
    lines = body.rstrip("\n").split("\n")
    rows = "".join(f'<div class="ln"><span class="no">{nums[i]}</span><span class="tx">{l or " "}</span></div>' for i, l in enumerate(lines))
    return rows

CODE_HHI = '''
for hs4, d in c.groupby("hs4"):
    by_country = d.groupby("statCdCntnKor1")["impDlr"].sum().sort_values(ascending=False)
    total = by_country.sum()
    shares = (by_country / total)
    hhi = float((shares ** 2).sum())
    top = by_country.index[0]

    alts = []
    for name, amt in by_country.iloc[1:6].items():
        alts.append({
            "country": name,
            "import_usd": int(amt),
            "share": num(amt / total),
            "kotra_offices": int(kotra_counts.get(name, 0)) if name in kotra_counts else None,
        })
'''
CODE_CLASSIFY = '''
def classify(title, text=""):
    t = f"{title} {text}".lower()
    d = sorted({k for k in DISRUPT if k in t})
    co = any(a in t for a in ACTION_ROOT) and any(w in t for w in TRADE_WORD)
    m = sorted({k.strip() for k in MATERIALS if k in t})
    if (d or co) and m:
        status = "RELEVANT"
    elif d or co:
        status = "CANDIDATE"
    else:
        status = "NONE"
    return d, m, status
'''

# ------------------------------------------------------------------ charts (inline SVG)
def svg_top_country():
    tc = meta_bs["top_country_counts"]
    top = [(k, v) for k, v in list(tc.items())[:5]]
    rest = meta_bs["blindspot_count"] - sum(v for _, v in top)
    data = top + [("기타 27개국", rest)]
    W, rowh, lw, bw = 640, 34, 120, 400
    mx = max(v for _, v in data)
    out = [f'<svg viewBox="0 0 {W} {rowh*len(data)}" width="{W}" height="{rowh*len(data)}">']
    for i, (k, v) in enumerate(data):
        y = i * rowh; w = max(4, bw * v / mx)
        col = P if i == 0 else LAV2
        out.append(f'<text x="{lw-14}" y="{y+22}" text-anchor="end" class="ax">{k}</text>')
        out.append(f'<rect x="{lw}" y="{y+7}" width="{w:.1f}" height="20" rx="4" fill="{col}"/>')
        pct = f" · {v/meta_bs['blindspot_count']*100:.1f}%" if i == 0 else ""
        out.append(f'<text x="{lw+w+10:.1f}" y="{y+23}" class="val{" strong" if i==0 else ""}">{v}건{pct}</text>')
    out.append("</svg>")
    return "".join(out)

def svg_grade_bar():
    r, y = meta_bs["grade_counts"]["RED"], meta_bs["grade_counts"]["YELLOW"]
    W = 640; tot_ = r + y; wr = W * r / tot_
    return (f'<svg viewBox="0 0 {W} 40" width="{W}" height="40">'
            f'<rect x="0" y="0" width="{wr-1:.1f}" height="40" rx="4" fill="{RED}"/>'
            f'<rect x="{wr+1:.1f}" y="0" width="{W-wr-1:.1f}" height="40" rx="4" fill="{AMB}"/>'
            f'<text x="16" y="26" class="barlbl">RED 위험 {r}</text>'
            f'<text x="{wr+17:.1f}" y="26" class="barlbl">YELLOW 주의 {y}</text></svg>')

def svg_daily_cum():
    W, H, pl, pb, pt, pr = 820, 400, 64, 40, 16, 120
    cum = []; s = 0
    for d, n in daily:
        s += n; cum.append((d, s))
    n = len(cum); mx = 40000
    X = lambda i: pl + (W - pl - pr) * i / (n - 1)
    Y = lambda v: pt + (H - pt - pb) * (1 - v / mx)
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(cum))
    area = f"{X(0):.1f},{Y(0):.1f} " + pts + f" {X(n-1):.1f},{Y(0):.1f}"
    g = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}">']
    for t in (0, 10000, 20000, 30000, 40000):
        g.append(f'<line x1="{pl}" x2="{W-pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" class="grid"/>')
        g.append(f'<text x="{pl-10}" y="{Y(t)+5:.1f}" text-anchor="end" class="ax">{t//1000}k</text>')
    g.append(f'<polygon points="{area}" fill="{P}" fill-opacity="0.12"/>')
    g.append(f'<polyline points="{pts}" fill="none" stroke="{P}" stroke-width="2.5" stroke-linejoin="round"/>')
    for i, (d, _) in enumerate(cum):
        if d.endswith("-01") or i == 0 or i == n - 1:
            g.append(f'<text x="{X(i):.1f}" y="{H-12}" text-anchor="middle" class="ax">{d[5:7]}.{d[8:]}</text>')
    lx, ly = X(n - 1), Y(cum[-1][1])
    g.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="6" fill="{P}" stroke="#fff" stroke-width="2"/>')
    g.append(f'<text x="{lx+12:.1f}" y="{ly+6:.1f}" class="val strong">{cum[-1][1]:,}건</text>')
    g.append("</svg>")
    return "".join(g), cum[0][0], cum[-1][0], n

def svg_recall():
    rows = [("R3", "held-out 15건", 47, "학습셋 86% 대비 과적합 확인"),
            ("R4", "held-out 15건, 로컬", 87, "행위어근 + 무역어 공존 규칙 추가"),
            ("R5", "held-out 15건, 실API", 53, "실환경에서 20%p 이상 하락 확인"),
            ("R8", "실제 사건 12건", 83, "3단계 분류(CANDIDATE) 도입"),
            ("R12", "구조적 RED 15건", 53, "네이버 47% + 구글 47% → OR 결합 53%")]
    src = {r["round"]: r["recall"] for r in valid["rounds"]}
    assert src["3"] == 47 and src["4"] == 87 and src["5"] == 53 and src["8"] == 83 and src["12-정정"] == 53
    W, rh, lw, bw = 760, 62, 210, 420
    g = [f'<svg viewBox="0 0 {W} {rh*len(rows)+8}" width="100%">']
    for i, (r, ds, v, note) in enumerate(rows):
        y = i * rh
        g.append(f'<text x="0" y="{y+24}" class="ax strong">{r}</text><text x="44" y="{y+24}" class="ax">{ds}</text>')
        g.append(f'<rect x="{lw}" y="{y+8}" width="{bw}" height="22" rx="4" fill="#ECE9F6"/>')
        g.append(f'<rect x="{lw}" y="{y+8}" width="{bw*v/100:.1f}" height="22" rx="4" fill="{P if i==len(rows)-1 else LAV}"/>')
        g.append(f'<text x="{lw+bw+12}" y="{y+26}" class="val strong">{v}%</text>')
        g.append(f'<text x="{lw}" y="{y+50}" class="note">{note}</text>')
    g.append("</svg>")
    return "".join(g)

SEQ = ["#EEEAFB", "#C9BEF2", "#9C86E6", "#6E4FD8", "#3E2496"]
def bin_(v):
    return 0 if v < 15 else 1 if v < 25 else 2 if v < 32 else 3 if v < 37 else 4

def svg_map():
    vals = J["scen"]["0|농촌우선|0"]["sgg"]
    summ = {r["시군"] if "시군" in r else r.get("시군구", ""): r for r in V["summary_sigungu"]} if isinstance(V["summary_sigungu"], list) else {}
    g = ['<svg viewBox="55 40 450 252" width="900" height="504">']
    for p, s in zip(J["paths"], vals):
        b = bin_(s["v"]); g.append(f'<path d="{p["d"]}" fill="{SEQ[b]}" stroke="#FFFFFF" stroke-width="1.2" stroke-linejoin="round"/>')
    for p, s in zip(J["paths"], vals):
        b = bin_(s["v"]); col = "#FFFFFF" if b >= 3 else INK
        nm = p["nm"].replace("특별자치", "")
        g.append(f'<text x="{p["cx"]}" y="{p["cy"]-2}" text-anchor="middle" class="mapnm" fill="{col}">{nm}</text>')
        g.append(f'<text x="{p["cx"]}" y="{p["cy"]+8}" text-anchor="middle" class="mapv" fill="{col}">{s["v"]}</text>')
    g.append("</svg>")
    return "".join(g), vals

def svg_timeline():
    tl = C["cycle_timeline"]
    W, H, pl, pr, pt, pb = 900, 250, 60, 160, 14, 34
    a = [int(r["미커버인구"]) for r in tl]; b = [int(r["미커버인구_승격없음"]) for r in tl]
    n = len(tl); mx = 200000
    X = lambda i: pl + (W - pl - pr) * i / (n - 1); Y = lambda v: pt + (H - pt - pb) * (1 - v / mx)
    g = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}">']
    for t in (0, 50000, 100000, 150000, 200000):
        g.append(f'<line x1="{pl}" x2="{W-pr}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" class="grid"/>')
        g.append(f'<text x="{pl-10}" y="{Y(t)+5:.1f}" text-anchor="end" class="ax">{t//10000}만</text>')
    for arr, col, dash in ((b, "#A7A3B8", "6 5"), (a, P, "")):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(arr))
        g.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.5" stroke-dasharray="{dash}" stroke-linejoin="round"/>')
    for i, r in enumerate(tl):
        if r["분기"].endswith("Q2"):
            g.append(f'<text x="{X(i):.1f}" y="{H-12}" text-anchor="middle" class="ax">{r["분기"][:4]}</text>')
    g.append(f'<text x="{X(n-1)+10:.1f}" y="{Y(b[-1])+5:.1f}" class="ax">승격 없음 {b[-1]/10000:.1f}만</text>')
    g.append(f'<text x="{X(n-1)+10:.1f}" y="{Y(a[-1])+5:.1f}" class="ax strong">동적 승격 {a[-1]/10000:.1f}만</text>')
    g.append("</svg>")
    return "".join(g), tl[-1]

def svg_carbon():
    crop, soil = 1.006, 0.352; tot_ = 1.358
    W = 560; wc = W * crop / tot_
    return (f'<svg viewBox="0 0 {W} 44" width="{W}" height="44">'
            f'<rect x="0" y="0" width="{wc-1:.1f}" height="44" rx="4" fill="{P}"/>'
            f'<rect x="{wc+1:.1f}" y="0" width="{W-wc-1:.1f}" height="44" rx="4" fill="{LAV}"/>'
            f'<text x="16" y="28" class="barlbl">작물 흡수 {crop}</text>'
            f'<text x="{wc+14:.1f}" y="28" class="barlbl">토양 고정 {soil}</text></svg>')

# ------------------------------------------------------------------ awards (count from file)
def awards():
    txt = next(Path(SCR / "uploads").glob("b8e0a226-*")).read_text(encoding="utf-8")
    lines = [l.strip() for l in txt.splitlines() if l.strip()]
    aw = [l for l in lines if re.search(r"수상|우수상|최우수상|대상|장려상|1위|총장상|우리은행장상", l) and not l.startswith("2026 BIG")]
    return aw

# ------------------------------------------------------------------ page chrome
TOTAL = 14
def chrome(n, label, dark=False):
    cls = "hdr dark" if dark else "hdr"
    return (f'<div class="{cls}"><span class="lab">{label}</span><span class="pg">Page {n:02d}</span></div>'
            f'<div class="ftr{" dark" if dark else ""}"><span>현대오토에버 인턴십 지원<br>데이터·IT 포트폴리오</span>'
            f'<span>비즈니스 문제를<br>IT로 번역하는 사람</span></div>')

def use_line(text):
    return (f'<div class="use"><div class="use-badge">{icon("car-front", 26, P)}<b>활용</b></div>'
            f'<div class="use-tx"><span class="use-k">현대오토에버에서 이렇게 쓰겠습니다</span>{text}</div></div>')

def check(txt="확인 필요"):
    return f'<span class="chk">[{txt}]</span>'

# ------------------------------------------------------------------ CSS
CSS = """
@font-face{font-family:'Pretendard';font-weight:400;src:url(fonts/Pretendard-Regular.woff2) format('woff2')}
@font-face{font-family:'Pretendard';font-weight:500;src:url(fonts/Pretendard-Medium.woff2) format('woff2')}
@font-face{font-family:'Pretendard';font-weight:600;src:url(fonts/Pretendard-SemiBold.woff2) format('woff2')}
@font-face{font-family:'Pretendard';font-weight:700;src:url(fonts/Pretendard-Bold.woff2) format('woff2')}
@font-face{font-family:'Pretendard';font-weight:800;src:url(fonts/Pretendard-ExtraBold.woff2) format('woff2')}
@font-face{font-family:'Inter';font-weight:400;src:url(fonts/inter-latin-400-normal.woff2) format('woff2')}
@font-face{font-family:'Inter';font-weight:500;src:url(fonts/inter-latin-500-normal.woff2) format('woff2')}
@font-face{font-family:'Inter';font-weight:600;src:url(fonts/inter-latin-600-normal.woff2) format('woff2')}
@font-face{font-family:'Inter';font-weight:700;src:url(fonts/inter-latin-700-normal.woff2) format('woff2')}
@font-face{font-family:'Inter';font-weight:800;src:url(fonts/inter-latin-800-normal.woff2) format('woff2')}
@font-face{font-family:'JetBrains Mono';font-weight:400;src:url(fonts/jetbrains-mono-latin-400-normal.woff2) format('woff2')}
@font-face{font-family:'JetBrains Mono';font-weight:500;src:url(fonts/jetbrains-mono-latin-500-normal.woff2) format('woff2')}
@page{size:1920px 1080px;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:#2a2540}
body{font-family:'Pretendard',sans-serif;color:#16131F;letter-spacing:-0.02em;line-height:1.55;-webkit-font-smoothing:antialiased}
.page{width:1920px;height:1080px;position:relative;overflow:hidden;background:#F6F6F6;margin:0 auto 24px;break-after:page}
@media print{.page{margin:0}html,body{background:none}}
.en,.pg,.num,.eyebrow{font-family:'Inter','Pretendard',sans-serif}
.purple{background:#5F3BD1;color:#fff}.green{background:#79FF33;color:#1B1340}
.hdr{position:absolute;top:36px;left:96px;right:96px;display:flex;justify-content:space-between;font-size:14px;font-weight:600;color:#5F3BD1}
.hdr .pg{color:#6B6880;font-weight:500}.hdr.dark,.hdr.dark .pg{color:rgba(255,255,255,.85)}
.ftr{position:absolute;bottom:26px;left:96px;right:96px;display:flex;justify-content:space-between;font-size:12px;line-height:1.45;color:#8C89A0}
.ftr span{text-decoration:underline;text-underline-offset:3px}.ftr span:last-child{text-align:right}
.ftr.dark{color:rgba(255,255,255,.75)}
.green .hdr,.green .hdr .pg,.green .ftr{color:#1B1340}
.head{position:absolute;top:92px;left:96px;right:96px}
.eyebrow{display:inline-flex;align-items:center;gap:10px;font-size:15px;font-weight:600;color:#5F3BD1}
.eyebrow .pill{background:#5F3BD1;color:#fff;border-radius:999px;padding:4px 14px;font-size:14px}
h1{font-size:42px;font-weight:700;letter-spacing:-0.03em;line-height:1.3;margin-top:12px}
h1 em{font-style:normal;color:#5F3BD1}
.sub{font-size:21px;font-weight:500;color:#6B6880;margin-top:6px}
.body{position:absolute;left:96px;right:96px;top:272px;bottom:184px}
.card{background:#fff;border:1.5px solid #E7E7E7;border-radius:10px;padding:24px 28px}
.lbl{font-family:'Inter','Pretendard';font-size:13px;font-weight:700;letter-spacing:.04em;color:#5F3BD1;text-transform:uppercase}
.h3{font-size:22px;font-weight:600;letter-spacing:-0.02em;margin-top:6px}
.t{font-size:16px;color:#3B3850}
.t.sm{font-size:15px}
.muted{color:#6B6880}
.num{font-weight:700;letter-spacing:-0.035em;line-height:1;color:#16131F}
.num small{font-size:.42em;font-weight:600;margin-left:4px;letter-spacing:-0.02em}
.kpi .num{font-size:64px}.kpi .k{font-size:15px;color:#6B6880;margin-top:10px;font-weight:500}
.kpi.acc .num{color:#5F3BD1}
.chk{color:#E5484D;font-weight:600;font-size:.92em;white-space:nowrap}
.purple .chk{background:#fff;color:#D92D33;padding:1px 8px;border-radius:5px}
.node.fixed{flex:none}
.use{position:absolute;left:96px;right:96px;bottom:76px;height:84px;background:#5F3BD1;border-radius:999px;display:flex;align-items:center;padding:0 36px 0 14px;gap:24px;color:#fff}
.use-badge{width:120px;height:58px;border-radius:999px;background:#fff;display:flex;align-items:center;justify-content:center;gap:8px;color:#5F3BD1;font-size:17px;flex:none}
.use-tx{font-size:19px;font-weight:500;line-height:1.45}
.use-k{display:block;font-size:13px;font-weight:700;color:#79FF33;letter-spacing:.02em}
.ic{display:inline-block;vertical-align:middle;flex:none}
.flow{display:flex;align-items:stretch;gap:0}
.node{background:#fff;border:1.5px solid #E7E7E7;border-radius:10px;padding:16px 18px;flex:1}
.node .lbl{font-size:12px}.node .nt{font-size:17px;font-weight:600;margin-top:4px;line-height:1.35}.node .nd{font-size:14px;color:#6B6880;margin-top:6px;line-height:1.45}
.node.acc{border-color:#5F3BD1;background:#F3F0FD}
.arrow{width:36px;display:flex;align-items:center;justify-content:center;color:#5F3BD1;flex:none}
.codecard{background:#17122B;border-radius:10px;overflow:hidden;color:#E9E6F5}
.codecard .cbar{display:flex;justify-content:space-between;align-items:center;padding:12px 18px;border-bottom:1px solid rgba(255,255,255,.08);font-family:'JetBrains Mono';font-size:13px;color:#A9A4C2}
.codecard .cbar b{color:#79FF33;font-weight:500}
.codecard pre{font-family:'JetBrains Mono',monospace;font-size:14px;line-height:1.62;padding:12px 0 14px;letter-spacing:0}
.ln{display:flex;white-space:pre}.ln .no{width:52px;text-align:right;padding-right:16px;color:#5D5878;flex:none;user-select:none}
.shot{border-radius:10px;overflow:hidden;border:1.5px solid #E7E7E7;background:#fff;box-shadow:0 18px 40px -24px rgba(40,20,110,.35)}
.shot .bar{height:30px;background:#EEECF4;display:flex;align-items:center;gap:7px;padding:0 12px}
.shot .bar i{width:10px;height:10px;border-radius:50%;background:#CFCBDD;display:block}
.shot .bar span{margin-left:12px;font-family:'Inter';font-size:12px;color:#8C89A0}
.shot img{display:block;width:100%}
.cap{font-size:13px;color:#8C89A0;margin-top:8px}
svg text{font-family:'Pretendard','Inter',sans-serif}
svg .ax{font-size:14px;fill:#6B6880}svg .ax.strong{fill:#16131F;font-weight:700}
svg .val{font-size:15px;fill:#3B3850;font-weight:600}svg .val.strong{fill:#16131F;font-weight:700}
svg .note{font-size:13px;fill:#8C89A0}
svg .grid{stroke:#E7E7E7;stroke-width:1}
svg .barlbl{font-size:16px;fill:#fff;font-weight:700}
svg .mapnm{font-size:7.2px;font-weight:700;letter-spacing:-0.02em}
svg .mapv{font-size:7.6px;font-weight:600;font-family:'Inter'}
.tag{display:inline-flex;align-items:center;gap:6px;border:1.5px solid #D9D4F2;border-radius:999px;padding:5px 14px;font-size:14px;font-weight:500;color:#3B3850;background:#fff}
.split{position:relative;border:1.5px solid currentColor;padding:26px 56px}
.split:before,.split:after{content:'';position:absolute;left:50%;width:120px;transform:translateX(-50%);height:4px;background:var(--bg)}
.split:before{top:-2.5px}.split:after{bottom:-2.5px}
.vtext{position:absolute;left:52px;bottom:120px;writing-mode:vertical-rl;transform:rotate(180deg);font-family:'Inter';font-size:13px;letter-spacing:.2em;opacity:.8}
table.sc{width:100%;border-collapse:collapse;font-size:15px}
table.sc th{font-size:13px;font-weight:600;color:#6B6880;text-align:right;padding:10px 12px;border-bottom:1.5px solid #E7E7E7}
table.sc th:first-child,table.sc td:first-child{text-align:left}
table.sc td{padding:9px 12px;text-align:right;border-bottom:1px solid #EFEDF5;font-family:'Inter','Pretendard';font-variant-numeric:tabular-nums}
table.sc tr.hl td{background:#F3F0FD;font-weight:700;color:#5F3BD1}
.mtx{width:100%;border-collapse:separate;border-spacing:0}
.mtx th{font-size:17px;font-weight:600;color:#3B3850;padding:12px 10px;text-align:center;border-bottom:1.5px solid #E7E7E7}
.mtx th:first-child{text-align:left}
.mtx td{padding:24px 10px;text-align:center;border-bottom:1px solid #EAE8F1;font-size:18px}
.mtx td:first-child{text-align:left;font-weight:600}
.dot{display:inline-block;width:22px;height:22px;border-radius:50%;vertical-align:middle}
.dot.f{background:#5F3BD1}.dot.h{border:2.5px solid #5F3BD1;background:#fff}.dot.n{width:8px;height:8px;background:#DAD7E5}
"""

# ------------------------------------------------------------------ pages
def ar(size=26):
    return f'<div class="arrow">{icon("arrow-right", size, P)}</div>'

def shot(img, url, w=None, cap=None, h=None):
    st = f' style="width:{w}px"' if w else ""
    ist = f' style="height:{h}px;object-fit:cover;object-position:top"' if h else ""
    c = f'<div class="cap">{cap}</div>' if cap else ""
    return f'<div{st}><div class="shot"><div class="bar"><i></i><i></i><i></i><span>{url}</span></div><img src="assets/{img}"{ist}></div>{c}</div>'

def page_cover():
    return f'''<section class="page purple" style="--bg:{P}">
<div class="hdr dark"><span class="lab" style="text-decoration:underline;text-underline-offset:4px">현대오토에버 인턴십 지원<br>직무 {check()}</span><span class="pg">Portfolio 2026</span></div>
<div style="position:absolute;left:0;right:0;top:150px;display:flex;flex-direction:column;align-items:center;gap:0">
  <div class="split" style="--bg:{P};color:#fff;padding:14px 44px;font-size:22px;font-weight:600">데이터 수집부터 현업 의사결정까지</div>
  <div style="height:56px;color:#fff;display:flex;align-items:center">{icon("arrow-down",28,"#fff")}</div>
  <div class="split" style="--bg:{P};color:{G};padding:40px 90px;text-align:center">
    <div style="font-size:84px;font-weight:800;letter-spacing:-0.04em;line-height:1.15;color:{G}">현장의 문제를<br>데이터와 IT로 풉니다</div>
  </div>
  <div style="height:56px;color:#fff;display:flex;align-items:center">{icon("arrow-down",28,"#fff")}</div>
  <div style="border:1.5px solid #fff;border-radius:999px;padding:16px 56px;font-size:26px;font-weight:600;color:#fff">비즈니스 문제를 IT로 번역하는 사람</div>
  <div style="display:flex;gap:14px;margin-top:56px">
   <span style="background:rgba(255,255,255,.12);border-radius:999px;padding:10px 24px;font-size:19px;color:#fff"><b style="color:#79FF33">4개</b> 데이터 · IT 프로젝트</span>
   <span style="background:rgba(255,255,255,.12);border-radius:999px;padding:10px 24px;font-size:19px;color:#fff"><b style="color:#79FF33">35,191건</b> 자동 수집 운영</span>
   <span style="background:rgba(255,255,255,.12);border-radius:999px;padding:10px 24px;font-size:19px;color:#fff"><b style="color:#79FF33">38건</b> 공모전 수상</span></div>
</div>
<div class="vtext" style="color:#fff">PORTFOLIO · DATA × IT</div>
<div style="position:absolute;right:96px;bottom:84px;text-align:right;color:#fff">
  <div style="font-size:15px;opacity:.8">지원자</div>
  <div style="font-size:30px;font-weight:700">{check("이름 확인 필요")}</div>
  <div style="font-size:16px;margin-top:6px;text-decoration:underline;text-underline-offset:4px" class="en">2026.12</div>
</div>
</section>'''

def page_contents():
    items = [("01", "Supply-Pivot", "공급망 사각지대 진단 플랫폼", ["공공 API 4계층 통합", "HHI · 1위국 비중", "정적 대시보드"]),
             ("02", "공급망 이슈 자동 수집", "하루 2회 무인 수집 시스템", ["네이버 API · 구글 RSS", "3단계 자동 분류", "재현율 검증"]),
             ("03", "전북 금융사막 대응", "우리은행 채널 최적화", ["실도로 이동시간", "MCLP 입지 최적화", "36개 시나리오"]),
             ("04", "카본팜", "탄소흡수량 산정 플랫폼", ["공공데이터 6종", "PINN · 위성영상", "자동 인증 흐름"])]
    cols = []
    for i, (no, t, s, bl) in enumerate(items):
        top = 300 + i * 70
        li = "".join(f"<div>· {b}</div>" for b in bl)
        cols.append(f'''<div style="position:absolute;left:{96+i*440}px;top:{top}px;width:400px">
<div style="display:inline-block;border:1.5px solid #1B1340;border-radius:50%;padding:4px 18px;font-family:Inter;font-weight:700;font-size:16px">{no}</div>
<div style="margin-top:14px;border:1.5px solid #1B1340;padding:18px 22px;background:rgba(255,255,255,.35)"><div style="font-size:24px;font-weight:700">{t}</div><div style="font-size:16px;font-weight:500;margin-top:2px">{s}</div></div>
<div style="margin-top:12px;border:1.5px solid #1B1340;padding:14px 22px;font-size:15px;line-height:1.75">{li}</div></div>''')
    return f'''<section class="page green">{chrome(2, "Contents")}
<div style="position:absolute;right:96px;top:84px;text-align:right"><div style="font-size:48px;font-weight:800;letter-spacing:-0.04em">목차</div><div class="en" style="font-size:22px;font-weight:700">Contents</div></div>
<div style="position:absolute;left:96px;top:104px;max-width:900px"><div style="font-size:30px;font-weight:700;line-height:1.35">수집 → 분석 → 현업 의사결정,<br>네 개의 프로젝트가 하나의 흐름입니다</div></div>
{"".join(cols)}
<div style="position:absolute;left:96px;right:96px;bottom:96px;display:flex;gap:16px;font-size:17px;font-weight:600">
<div style="border:1.5px solid #1B1340;border-radius:999px;padding:10px 26px">05 · 현장 경험: 카페 매니저</div>
<div style="border:1.5px solid #1B1340;border-radius:999px;padding:10px 26px">06 · 수상 · 활동 타임라인</div>
<div style="border:1.5px solid #1B1340;border-radius:999px;padding:10px 26px">07 · 마무리</div></div>
</section>'''

def page_about():
    comps = [("database-zap", "데이터 수집 자동화", "API, RSS를 묶어 사람 없이 매일 도는 수집기를 만듭니다.", "근거 · 02 하루 2회 자동 수집, 누적 35,191건"),
             ("route", "분석 · 최적화 모델링", "지표와 최적화 모델로 '어디에 무엇을'을 숫자로 답합니다.", "근거 · 03 MCLP, 실도로 이동시간, 36개 시나리오"),
             ("layout-dashboard", "현업용 대시보드", "결론이 한 화면에 보이도록 만들고, 한계도 같이 적습니다.", "근거 · 01 사각지대 272건 진단 대시보드")]
    cards = "".join(f'''<div class="card" style="display:flex;gap:22px;align-items:center;padding:26px 30px;flex:1">
<div style="width:64px;height:64px;border-radius:50%;background:#F0EDFC;display:flex;align-items:center;justify-content:center;flex:none">{icon(ic, 32, P)}</div>
<div><div style="font-size:22px;font-weight:700">{t}</div><div class="t" style="margin-top:4px">{d}</div><div style="font-size:14px;color:{P};font-weight:600;margin-top:8px">{e}</div></div></div>''' for ic, t, d, e in comps)
    stack = ["Python", "pandas", "SQLite", "REST API", "RSS 크롤링", "GitHub Actions", "Next.js", "TypeScript", "Tailwind", "recharts", "OSRM", "MCLP", "LLM API"]
    badges = "".join(f'<span class="tag">{s}</span>' for s in stack)
    return f'''<section class="page">{chrome(3, "About Me")}
<div class="head"><span class="eyebrow"><span class="pill">About Me</span></span>
<h1>경영학으로 문제를 읽고,<br><em>파이프라인으로 답을 만듭니다</em></h1></div>
<div class="body" style="top:290px;bottom:96px;display:grid;grid-template-columns:600px 1fr;gap:56px">
 <div style="display:flex;flex-direction:column;gap:16px">
  <div class="card"><div class="lbl">Education</div><div style="font-size:24px;font-weight:700;margin-top:8px">전북대학교 경영학과</div><div class="t muted">학년 · 졸업 예정 시기 {check()}</div></div>
  <div class="card"><div class="lbl">One line</div><div style="font-size:20px;font-weight:600;margin-top:8px;line-height:1.5">현장에서 들은 문제를 데이터 구조로 바꾸고, 매일 돌아가는 시스템으로 만듭니다.</div></div>
  <div class="card"><div class="lbl">Tools used in projects</div><div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px">{badges}</div>
  <div style="font-size:13px;color:#8C89A0;margin-top:14px">프로젝트 코드와 산출물에 실제로 쓰인 기술 기준</div></div>
  <div class="card" style="display:flex;gap:40px;align-items:center;flex:1;background:#F3F0FD;border-color:#D9D4F2">
   <div class="kpi acc"><div class="num" style="font-size:48px">38<small>건</small></div><div class="k">공모전 수상 (활동 기록 기준)</div></div>
   <div class="kpi"><div class="num" style="font-size:48px">3<small>건</small></div><div class="k">2026 AI · 공공데이터 · 빅데이터 대회 수상</div></div>
  </div>
 </div>
 <div style="display:flex;flex-direction:column;gap:20px"><div class="lbl" style="margin-bottom:-6px">Core Competencies</div>{cards}
</div>
</div></section>'''

def page_matrix():
    cols = ["01 Supply-Pivot", "02 자동 수집", "03 금융사막", "04 카본팜", "카페 매니저"]
    rows = [("데이터 수집 자동화 (API · 크롤링)", "ffnhn"), ("데이터 정제 · 통합", "ffhhh"), ("분석 · 최적화 모델링", "fhffn"),
            ("시각화 · 대시보드", "fhffn"), ("검증 · 한계 기록", "fffhn"), ("현장 운영 이해", "hnhhf")]
    dot = {"f": '<span class="dot f"></span>', "h": '<span class="dot h"></span>', "n": '<span class="dot n"></span>'}
    th = "".join(f"<th>{c}</th>" for c in cols)
    trs = "".join(f"<tr><td>{r}</td>" + "".join(f"<td>{dot[x]}</td>" for x in v) + "</tr>" for r, v in rows)
    biz = ["그룹 제조 · 물류 IT<br>(부품 공급망)", "시스템 구축 · 운영<br>(배치 자동화)", "내비게이션 · 지도<br>(위치 기반)", "그룹 DX · ESG<br>(공공데이터 연계)", "현업 사용자<br>이해"]
    bt = "".join(f'<td style="font-size:14px;font-weight:600;color:{P};line-height:1.4;padding-top:16px;border-bottom:none">{b}</td>' for b in biz)
    return f'''<section class="page">{chrome(4, "Competency Map")}
<div class="head"><span class="eyebrow"><span class="pill">역량 맵</span></span>
<h1>여섯 가지 역량이 <em>네 개 프로젝트와 현장 경험</em>에서 나왔습니다</h1></div>
<div class="body" style="top:250px;bottom:110px"><div class="card" style="padding:18px 34px 12px">
<table class="mtx"><thead><tr><th style="width:360px">역량 \\ 근거</th>{th}</tr></thead><tbody>{trs}
<tr><td style="color:{P};border-bottom:none;padding-top:16px">현대오토에버 사업 연결</td>{bt}</tr></tbody></table></div>
<div style="display:flex;gap:28px;margin-top:16px;font-size:14px;color:#6B6880;align-items:center">
<span>{dot["f"]} 핵심으로 수행</span><span>{dot["h"]} 부분 활용</span><span>{dot["n"]} 해당 없음</span>
<span style="margin-left:auto">판정 근거: projects.md의 프로젝트별 원본 파일. 프로젝트 내 개인 역할 범위는 {check()}</span></div></div>
</section>'''

def page_sp1():
    src = [("관세청 수출입통계", "HS6 × 국가 · 42개월"), ("한국은행 ECOS", "수입물가지수 · 18개월"), ("KOTRA 해외시장뉴스", "884건 중 공급망 60건"), ("KOTRA 해외법인", "9,927사 · 84개국")]
    srcs = "".join(f'<div class="node" style="padding:12px 16px"><div class="nt" style="font-size:16px">{a}</div><div class="nd" style="margin-top:2px">{b}</div></div>' for a, b in src)
    return f'''<section class="page">{chrome(5, "Project 01 · Supply-Pivot")}
<div class="head"><span class="eyebrow"><span class="pill">Project 01</span>Supply-Pivot · AI 기반 공급망 전환 설계 플랫폼 · 1/2</span>
<h1>흩어진 공공데이터 4계층을 묶어, <em>공급망 위기를 통계보다 먼저</em> 봅니다</h1></div>
<div class="body" style="display:grid;grid-template-columns:1fr 860px;gap:40px">
 <div style="display:flex;flex-direction:column;gap:18px">
  <div class="card" style="padding:20px 26px"><div class="lbl">Question</div><div style="font-size:20px;font-weight:600;margin-top:6px;line-height:1.45">중소기업은 특정국에 쏠린 원자재의 위기를 확정 통계가 나온 뒤에야 압니다. 데이터는 기관마다 흩어져 있고, 대체 공급선 연결도 없습니다.</div></div>
  <div class="lbl" style="margin-top:4px">Data Pipeline</div>
  <div class="flow" style="gap:0">
   <div style="display:flex;flex-direction:column;gap:8px;width:250px">{srcs}</div>
   {ar()}
   <div style="display:flex;flex-direction:column;gap:10px;flex:1">
    <div class="node"><div class="lbl">정제 · 통합</div><div class="nt">HS ↔ 산업분류 브리지, 국가명 매핑</div><div class="nd">값이 없으면 0을 넣지 않고 "산출 불가"로 표기</div></div>
    <div class="node acc"><div class="lbl">지표</div><div class="nt">HHI · 1위국 비중 · 단가 변동 · 뉴스 신호</div></div>
    <div class="node"><div class="lbl">3단 경보</div><div class="nt">세 계층 임계값을 모두 넘을 때만 경보</div><div class="nd">예측하지 않고 확정 통계를 진단</div></div>
   </div>
  </div>
 </div>
 <div class="codecard" style="align-self:start"><div class="cbar"><span>scripts/<b>build_static_data.py</b> · HHI와 대체 공급국 산출</span><span>Python · pandas</span></div>
 <pre>{code(CODE_HHI, list(range(647, 662)))}</pre>
 <div style="padding:0 18px 16px;font-size:14px;color:#B7B3C9;line-height:1.55;font-family:Pretendard">품목별 국가 수입액 비중의 제곱합이 HHI. 1위국을 뺀 상위 5개국을 대체 공급 후보로 묶고, KOTRA 해외법인 수를 붙여 실행 단계로 넘깁니다.</div></div>
</div>
<div class="use" style="background:#fff;border:1.5px solid #E7E7E7;color:#16131F"><div class="use-badge" style="background:{P};color:#fff">{icon("layers",24,"#fff")}<b>Stack</b></div>
<div class="use-tx" style="font-size:17px">Python (pandas, pyarrow, requests) · ECOS · UN Comtrade · 공공데이터포털 API · SQLite · Next.js · Tailwind · recharts · GitHub Pages</div></div>
</section>'''

def page_sp2():
    return f'''<section class="page">{chrome(6, "Project 01 · Supply-Pivot")}
<div class="head"><span class="eyebrow"><span class="pill">Project 01</span>Supply-Pivot · 결과와 성과 · 2/2</span>
<h1>355개 품목 중 <em>272개 관리 사각지대</em>를 찾아냈습니다</h1></div>
<div class="body" style="display:grid;grid-template-columns:700px 1fr;gap:44px">
 <div style="display:flex;flex-direction:column;gap:18px">
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
   <div class="card kpi acc" style="padding:20px 24px"><div class="num" style="font-size:56px">272<small>개</small></div><div class="k">수입 집중 사각지대 / 모집단 355개</div></div>
   <div class="card kpi" style="padding:20px 24px"><div class="num" style="font-size:56px">10<small>일</small></div><div class="k">골든타임 · 수입물가지수가 관세청보다 먼저 공표</div></div>
  </div>
  <div class="card" style="padding:18px 24px"><div class="lbl">위험 등급 분포 · 272개</div><div style="margin-top:10px">{svg_grade_bar()}</div></div>
  <div class="card" style="flex:1;padding:18px 24px"><div class="lbl">1위 수입국 분포</div><div class="h3" style="font-size:19px">사각지대 절반 이상이 한 나라에 쏠려 있습니다</div><div style="margin-top:6px">{svg_top_country()}</div></div>
 </div>
 <div style="display:flex;flex-direction:column;gap:18px">
  {shot("sp_blindspots.jpg", "supply-pivot / blindspots", cap="실제 구현 화면 · HHI × 1위국 비중 산점도 (데모 사이트 빌드 후 캡처)", h=430)}
  <div class="card" style="padding:16px 24px;display:flex;gap:40px"><div><span class="lbl">내 역할</span> <span class="t" style="margin-left:8px">{check()}</span></div><div><span class="lbl">수상</span> <span class="t" style="margin-left:8px">연결된 대회명 {check()}</span></div></div>
 </div>
</div>
{use_line("발표 로드맵에서 다음 적용처로 꼽은 <b>자동차 부품</b>처럼, 그룹 협력사 부품의 국가 의존도를 공공데이터로 상시 진단하는 공급망 IT에 쓰겠습니다.")}
</section>'''

def page_nw1():
    steps = [("clock", "스케줄러", "GitHub Actions", "매일 09:00 · 17:00 KST"),
             ("search", "수집", "네이버 API · 구글뉴스 RSS", "사건어 8 × 품목어 15 + 광역 4 = 124개 쿼리"),
             ("filter", "정제", "태그 제거 · 기간 필터", "URL 기준 중복 제거, 429 재시도"),
             ("git-branch", "분류", "RELEVANT · CANDIDATE · NONE", "품목어 사전: 관세청 HS6 1,109개 품목명에서 추출"),
             ("database", "적재 · 배포", "SQLite → JSON → 사이트", "재빌드 후 gh-pages 자동 배포")]
    nodes = []
    for i, (ic, l, t, d) in enumerate(steps):
        acc = " acc" if i == 3 else ""
        nodes.append(f'<div class="node{acc}" style="padding:18px 18px"><div style="color:{P}">{icon(ic, 30, P)}</div><div class="lbl" style="margin-top:10px">{l}</div><div class="nt">{t}</div><div class="nd">{d}</div></div>')
        if i < len(steps) - 1: nodes.append(ar(24))
    return f'''<section class="page">{chrome(7, "Project 02 · 공급망 이슈 자동 수집")}
<div class="head"><span class="eyebrow"><span class="pill">Project 02</span>공급망 이슈 자동 수집 시스템 · Supply-Pivot 실시간 탐지 모듈 · 1/2</span>
<h1>사람이 매일 검색하던 일을, <em>하루 두 번 스스로 도는 시스템</em>으로</h1></div>
<div class="body">
 <div class="flow">{"".join(nodes)}</div>
 <div style="display:grid;grid-template-columns:900px 1fr;gap:36px;margin-top:24px">
  <div class="codecard"><div class="cbar"><span>pipeline_v2/<b>discover_collect.py</b> · 3단계 분류 (docstring 생략)</span><span>Python 표준 라이브러리</span></div>
  <pre>{code(CODE_CLASSIFY, [80] + list(range(97, 108)))}</pre></div>
  <div style="display:flex;flex-direction:column;gap:14px">
   <div class="card" style="padding:18px 24px"><div class="lbl">Why 3단계</div><div class="t" style="margin-top:6px">사건 신호는 있는데 품목어가 없는 기사를 버리지 않고 <b>CANDIDATE</b>로 남깁니다. 사람이 보고 새 품목어를 사전에 추가하는 발견 경로입니다.</div></div>
   <div class="card" style="padding:18px 24px"><div class="lbl">무엇을 저장하나</div><div class="t" style="margin-top:6px">제목 · 링크 · 발행시각 · 발췌 200자만 저장합니다. 검색어별 전체 건수는 일자별로 따로 기록해 관심도 추이를 봅니다.</div></div>
   <div class="card" style="padding:18px 24px"><div class="lbl">운영 안정성</div><div class="t" style="margin-top:6px">키가 없으면 그 소스만 건너뛰고, 연속 5회 실패하면 중단합니다. 실행마다 수집 · 신규 · 오류 건수를 runs 테이블에 기록합니다.</div></div>
  </div>
 </div>
</div>
<div class="use" style="background:#fff;border:1.5px solid #E7E7E7;color:#16131F"><div class="use-badge" style="background:{P};color:#fff">{icon("layers",24,"#fff")}<b>Stack</b></div>
<div class="use-tx" style="font-size:17px">Python 표준 라이브러리 (urllib, sqlite3, xml) · 네이버 검색 API · Google News RSS · GitHub Actions cron · Next.js 정적 빌드 · gh-pages</div></div>
</section>'''

def page_nw2():
    chart, d0, d1, ndays = svg_daily_cum()
    return f'''<section class="page">{chrome(8, "Project 02 · 공급망 이슈 자동 수집")}
<div class="head"><span class="eyebrow"><span class="pill">Project 02</span>결과와 검증 · 2/2</span>
<h1>{ndays}일 동안 <em>{tot:,}건</em>, 그리고 숫자로 검증한 재현율</h1></div>
<div class="body" style="display:grid;grid-template-columns:880px 1fr;gap:40px">
 <div style="display:flex;flex-direction:column;gap:18px">
  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px">
   <div class="card kpi acc" style="padding:20px 22px"><div class="num" style="font-size:50px">{tot:,}</div><div class="k">누적 수집 기사</div></div>
   <div class="card kpi" style="padding:20px 22px"><div class="num" style="font-size:50px">{rel:,}</div><div class="k">RELEVANT 자동 분류</div></div>
   <div class="card kpi" style="padding:20px 22px"><div class="num" style="font-size:50px">{cand:,}</div><div class="k">CANDIDATE 사람 검토 후보</div></div>
  </div>
  <div class="card" style="flex:1"><div class="lbl">누적 수집량 · {d0.replace("-", ".")} ~ {d1.replace("-", ".")}</div><div style="margin-top:12px">{chart}</div></div>
 </div>
 <div style="display:flex;flex-direction:column;gap:16px">
  <div class="card" style="flex:1"><div class="lbl">재현율 검증 로그 · 실제 사건을 얼마나 잡았나</div>
  <div class="h3" style="font-size:19px">로컬 87%에서 멈추지 않고 실제 API로 다시 쟀습니다</div>
  <div style="margin-top:14px">{svg_recall()}</div>
  <div style="font-size:13px;color:#8C89A0;margin-top:2px">라운드마다 검증 세트가 다릅니다. 출처: news_validation.json</div></div>
  <div class="card" style="padding:16px 22px"><div class="lbl">오탐 원인 제거</div><div class="t sm" style="margin-top:4px">DB 실측 감사에서 오탐 1위 키워드 '은'(조사와 충돌), '럼프'(트럼프의 일부)를 찾아 사전에서 제거했습니다.</div></div>
 </div>
</div>
{use_line("시스템을 만들고 끝내지 않고, 실제 데이터로 성능을 다시 재고 한계를 기록하는 운영 습관으로 그룹 IT 서비스의 품질 관리에 기여하겠습니다.")}
</section>'''

def page_fin1():
    m, vals = svg_map()
    return f'''<section class="page">{chrome(9, "Project 03 · 전북 금융사막")}
<div class="head"><span class="eyebrow"><span class="pill">Project 03</span>전북 금융사막 동적 대응 시스템 · 우리은행 채널 최적화 · 1/2</span>
<h1>직선거리가 아니라 <em>실제 도로</em>로, 금융 사각지대를 다시 그렸습니다</h1></div>
<div class="body" style="display:grid;grid-template-columns:940px 1fr;gap:40px">
 <div class="card" style="padding:18px 20px"><div style="display:flex;justify-content:space-between;align-items:flex-start">
   <div><div class="lbl">전북 14개 시군 · 금융 취약지수 (인구가중)</div><div class="h3" style="font-size:19px">고창 41.7 · 장수 39.9 · 부안 38.5 순, 전주 7.9</div></div>
   <div style="display:flex;gap:4px;align-items:center;font-size:12px;color:#6B6880">낮음{"".join(f'<span style="width:26px;height:12px;background:{c};display:inline-block;border-radius:2px"></span>' for c in SEQ)}높음</div></div>
   <div style="margin-top:2px;display:flex;justify-content:center">{m}</div>
   <div style="font-size:13px;color:#8C89A0">원본 HTML에 포함된 시군 경계와 기본 시나리오 값으로 다시 그림. 구간: 15 / 25 / 32 / 37</div></div>
 <div style="display:flex;flex-direction:column;gap:16px">
  <div class="card" style="padding:20px 24px"><div class="lbl">Question</div><div style="font-size:19px;font-weight:600;margin-top:6px;line-height:1.45">영업점이 줄어드는 농산촌, 65세 이상 모바일뱅킹 이용률은 27.8%. 고위험군 63,017명의 대면 금융 접근을 어떻게 지킬까?</div></div>
  <div class="card" style="padding:20px 24px"><div class="lbl">Method</div>
   <div style="display:flex;flex-direction:column;gap:10px;margin-top:10px;font-size:16px">
    <div style="display:flex;gap:12px;align-items:center">{icon("map", 24, P)}<span><b>6,485개 격자</b>로 전북 전역을 나눔</span></div>
    <div style="display:flex;gap:12px;align-items:center">{icon("route", 24, P)}<span><b>OSRM</b> 실도로 주행시간 산출</span></div>
    <div style="display:flex;gap:12px;align-items:center">{icon("target", 24, P)}<span><b>MCLP</b> 최대 커버리지 입지 최적화</span></div>
    <div style="display:flex;gap:12px;align-items:center">{icon("git-branch", 24, P)}<span><b>36개 시나리오</b>, 민감도 분석 12회</span></div></div></div>
  <div class="card" style="padding:20px 24px;background:#F3F0FD;border-color:#D9D4F2"><div class="lbl">Insight</div>
   <div style="font-size:17px;margin-top:6px;line-height:1.5">직선거리는 고창 11.8km, 무주 11.6km로 비슷하지만 실도로로는 <b style="color:{P}">무주가 20.1분으로 전북 최장</b>. 거리 대신 시간으로 봐야 하는 이유입니다.</div></div>
 </div>
</div>
<div class="use" style="background:#fff;border:1.5px solid #E7E7E7;color:#16131F"><div class="use-badge" style="background:{P};color:#fff">{icon("layers",24,"#fff")}<b>Method</b></div>
<div class="use-tx" style="font-size:17px">격자 분석 · OSRM 실도로 라우팅 · MCLP 최적화 · 시나리오 · 민감도 분석 · SVG 지도 기반 단일 HTML 대시보드 (분석 코드 원본 {check()})</div></div>
</section>'''

def page_fin2():
    rows = "".join(
        f'<tr class="{"hl" if i == 3 else ""}"><td style="font-family:Pretendard">{s["시나리오"]}</td><td>{s["은행"]}</td><td>{s["대리업"]}</td><td>{s["이동점포"]}</td>'
        f'<td>{s["연간비용_억"]}</td><td>{s["비용절감_억"]}</td><td>{s["커버율%"]}%</td><td>{int(s["커버변화_명"]):+,}</td></tr>' for i, s in enumerate(scen))
    tl, last = svg_timeline()
    return f'''<section class="page">{chrome(10, "Project 03 · 전북 금융사막")}
<div class="head"><span class="eyebrow"><span class="pill">Project 03</span>결과와 성과 · 2/2</span>
<h1>폐점은 받아들이되 접근은 지킵니다: <em>연 85억 절감, 접근율 97.0%</em></h1></div>
<div class="body" style="display:grid;grid-template-columns:1000px 1fr;gap:36px">
 <div style="display:flex;flex-direction:column;gap:16px">
  <div class="card" style="padding:16px 22px"><div class="lbl">채널 시나리오 비교 · 출처 COST_CYCLE_DATA</div>
  <table class="sc" style="margin-top:2px"><thead><tr><th>시나리오</th><th>은행</th><th>대리업</th><th>이동점포</th><th>연간비용(억)</th><th>절감(억)</th><th>15분 접근율</th><th>커버 변화(명)</th></tr></thead><tbody>{rows}</tbody></table></div>
  <div class="card" style="flex:1;padding:16px 22px"><div class="lbl">우체국 대리업 단계 승격 시 미커버 인구 (낮을수록 좋음) · 2026Q2 ~ 2030Q2</div>
  <div style="margin-top:6px">{tl}</div></div>
 </div>
 <div style="display:flex;flex-direction:column;gap:16px">
  {shot("fin_top.jpg", "전북 금융사막 동적 대응 시스템", cap="실제 구현 화면 · 단일 HTML 대시보드", h=300)}
  <div class="card" style="padding:18px 22px;display:flex;gap:16px;align-items:center;background:#F3F0FD;border-color:#D9D4F2">{icon("award", 40, P)}
   <div><div style="font-size:17px;font-weight:700">2026 제4회 전북 청년 AI · 빅데이터 대회 우리은행장상</div><div class="t sm muted">2026.11 · 내 역할 {check()}</div></div></div>
  <div class="card" style="padding:16px 22px"><div class="lbl">검증</div><div class="t sm" style="margin-top:4px">가중치 · 정규화 · 공급점 정의를 바꾼 민감도 분석 12회 중 <b>11회에서 고창군 1위</b>. 우선순위가 가정에 흔들리지 않음을 확인했습니다.</div></div>
 </div>
</div>
{use_line("내비게이션 · 지도 사업의 경로 데이터로 '얼마나 걸리는가'를 기준 삼아, 거점 위치와 서비스 범위를 설계하는 위치 기반 서비스에 쓰겠습니다.")}
</section>'''

def page_carbon():
    ds = [("cloud-sun", "팜맵 농업기상 API", "농정원"), ("sprout", "팜맵 토양검정 API", "농정원"), ("map", "팜맵 공간정보 · 전북", "농정원"),
          ("satellite", "탄소공간지도", "국토교통부"), ("chart-line", "배출권 시세", "금융위원회"), ("leaf", "국가 온실가스 인벤토리", "온실가스종합정보센터")]
    dcards = "".join(f'<div class="node" style="padding:12px 14px;display:flex;gap:12px;align-items:center">{icon(i if (ICONS/(i+".svg")).exists() else "database", 26, P)}<div><div class="nt" style="font-size:15px;margin:0">{a}</div><div class="nd" style="margin:0;font-size:13px">{b}</div></div></div>' for i, a, b in ds)
    return f'''<section class="page">{chrome(11, "Project 04 · 카본팜")}
<div class="head"><span class="eyebrow"><span class="pill">Project 04</span>카본팜 CarbonFarm · 작물 탄소흡수량 실검증 · 자동인증 플랫폼</span>
<h1>공공데이터 6종으로, 농가 탄소흡수량을 <em>필지 단위로 계산</em>합니다</h1></div>
<div class="body" style="display:grid;grid-template-columns:440px 560px 1fr;gap:32px">
 <div style="display:flex;flex-direction:column;gap:14px">
  <div class="lbl">Question</div>
  <div class="card kpi" style="padding:18px 22px"><div class="num" style="font-size:52px">0.3<small>% 미만</small></div><div class="k">저탄소 인증을 받은 농가 비율</div></div>
  <div class="card kpi" style="padding:18px 22px"><div class="num" style="font-size:52px">200<small>만원 · 3개월</small></div><div class="k">인증 1건당 평균 비용과 기간</div></div>
  <div class="card" style="padding:16px 22px"><div class="t sm">통계계수(IPCC) 방식은 필지마다 다른 생육을 반영하지 못합니다. ESG 공시와 Scope 3 요구는 커지는데 근거 데이터가 없습니다.</div></div>
 </div>
 <div style="display:flex;flex-direction:column;gap:12px">
  <div class="lbl">Data → Model</div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">{dcards}</div>
  <div style="display:flex;justify-content:center;color:{P}">{icon("arrow-down", 26, P)}</div>
  <div class="node acc fixed" style="padding:14px 18px"><div class="nt" style="margin:0">PINN · 물리정보신경망</div><div class="nd">작물 생장 방정식을 손실함수에 넣어 포장 단위 일별 흡수량 추정, 작물흡수와 토양고정을 분리</div></div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
   <div class="node" style="padding:12px 16px"><div class="nt" style="margin:0;font-size:15px">YOLOv8 + SAM</div><div class="nd" style="font-size:13px">위성영상 필지 단위 작물 구분</div></div>
   <div class="node" style="padding:12px 16px"><div class="nt" style="margin:0;font-size:15px">RAG + LLM</div><div class="nd" style="font-size:13px">인증 신청서 자동 작성</div></div></div>
 </div>
 <div style="display:flex;flex-direction:column;gap:14px">
  <div class="shot"><div class="bar"><i></i><i></i><i></i><span>CarbonFarm · 탄소흡수 진단</span></div><img src="assets/cf_popup.jpg" style="height:250px;object-fit:cover;object-position:top"></div>
  <div class="card" style="padding:16px 20px"><div class="lbl">시연 필지 진단값 · 총 1.358 tCO₂</div><div style="margin-top:10px">{svg_carbon()}</div>
  <div style="font-size:13px;color:#E5484D;margin-top:8px;font-weight:600">발표 자료 명시: 시연 데이터는 검증용 시뮬레이션, 공공데이터 API 연동 진행 중</div></div>
  <div class="card" style="padding:12px 20px"><span class="t sm">내 역할 {check()} · 관련 수상 {check()}</span></div>
 </div>
</div>
{use_line("그룹의 ESG · Scope 3 데이터처럼 여러 기관에 흩어진 공공 API를 하나의 산정 파이프라인으로 묶는 DX 과제에 쓰겠습니다.")}
</section>'''

def page_cafe():
    cards = [("store", "매장 운영", "매장 운영을 맡았습니다. 시스템을 실제로 쓰는 현장의 흐름을 이해하는 바탕이 됐습니다.", "현업 화면의 요구사항 정리"),
             ("package", "판매 데이터 기반 재고 · 발주", "판매 데이터를 근거로 재고와 발주를 관리했습니다. 데이터가 현장 결정으로 이어지는 가장 작은 단위입니다.", "수요 데이터 기반 발주 · 재고 로직"),
             ("users", "인력 배치 · 역할 분담", "인력을 배치하고 역할을 나눴습니다. 팀 프로젝트의 역할 분담과 같은 문제입니다.", "역할이 분명한 협업 구조")]
    cs = "".join(f'''<div class="card" style="padding:40px 36px"><div style="width:76px;height:76px;border-radius:50%;background:#F0EDFC;display:flex;align-items:center;justify-content:center">{icon(i, 34, P)}</div>
<div style="font-size:26px;font-weight:700;margin-top:24px">{t}</div><div class="t" style="margin-top:12px;font-size:18px;min-height:84px">{d}</div>
<div style="margin-top:28px;padding-top:20px;border-top:1.5px dashed #D9D4F2;display:flex;gap:10px;align-items:center;color:{P};font-weight:600;font-size:17px">{icon("arrow-right", 22, P)}IT로 옮기면 · {it}</div></div>''' for i, t, d, it in cards)
    return f'''<section class="page">{chrome(12, "Field Experience")}
<div class="head"><span class="eyebrow"><span class="pill">현장 경험</span>카페 매니저</span>
<h1>매장에서 배운 것: <em>데이터는 현장의 언어로 써야</em> 움직입니다</h1></div>
<div class="body" style="top:290px">
 <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:24px">{cs}</div>
 <div class="card" style="margin-top:24px;display:flex;align-items:center;gap:24px;padding:20px 28px">{icon("circle-help", 30, "#E5484D")}
 <div class="t">근무 기간, 매장 규모, 재고 · 발주 개선 수치 {check()} · 원본 자료가 없어 요청문 내용만 사용했습니다.</div></div>
</div>
{use_line("현업 시스템을 만들 때, 화면을 쓰는 매장 · 공장 · 물류 현장 사람의 하루부터 이해하고 요구사항을 정리하겠습니다.")}
</section>'''

def page_timeline():
    years = [("2020", 1, [], ["LINC+ 미래 상상대회"]),
             ("2021", 5, [], ["LINC+ 홍보 콘텐츠 경진대회", "전북청년허브센터 홍보 영상", "경상북도 관광 기념품"]),
             ("2022", 4, ["KAGG 제1회 디지털 전환 융합 공모전 아이디어 수상"], ["산학협력 EXPO 홍보영상 우수상", "김제시 참빛아이디어"]),
             ("2024", 1, ["전북대 마이비전 연합 창업캠프 아이디어 경진대회 최우수상"], []),
             ("2025", 17, ["학사지원 멘토링 최우수상 (총장상, 2025학년도)", "식약처 아이디어 해커톤 수상"], ["차세대 통합정보시스템 네이밍 우수상", "충청 유니버시아드 홍보 서포터즈 최우수상", "숏폼 · 영상 공모전 다수"]),
             ("2026", 10, ["제5회 AI 공공데이터 활용 및 창업 경진대회 대상", "전북 공공데이터 AI 활용 창업경진대회 최우수상", "제4회 전북 청년 AI · 빅데이터 대회 우리은행장상", "국제 문제해결 창의프로젝트 최우수상"], ["숏폼 · 영상 공모전 최우수상 등"])]
    assert sum(y[1] for y in years) == 38
    cols = []
    for y, n, hi, other in years:
        his = "".join(f'<div style="background:{P};color:#fff;border-radius:8px;padding:12px 14px;font-size:16px;font-weight:600;line-height:1.4">{h}</div>' for h in hi)
        ots = "".join(f'<div style="font-size:16px;color:#3B3850;line-height:1.45">· {o}</div>' for o in other)
        cols.append(f'''<div style="flex:{1.6 if y in ("2025","2026") else 1};display:flex;flex-direction:column;gap:10px;min-width:0">
<div style="display:flex;align-items:baseline;gap:10px"><span class="en" style="font-size:36px;font-weight:800;color:{P if y=="2026" else INK}">{y}</span><span style="font-size:14px;color:#6B6880;font-weight:600">수상 {n}건</span></div>
<div style="height:3px;background:{P if y in ("2025","2026") else LAV2};border-radius:2px;position:relative"><span style="position:absolute;left:0;top:-6px;width:15px;height:15px;border-radius:50%;background:#fff;border:3px solid {P}"></span></div>
<div style="display:flex;flex-direction:column;gap:8px;margin-top:6px">{his}{ots}</div></div>''')
    acts = [("chart-column", "전북대 COSS 빅데이터 서포터즈", "2025.04 ~ 2026.02, 5기 2026.04 ~ 2027.02"),
            ("users", "BIG DATA 2학기 멘토링 프로그램", "2025 · 2026, 09 ~ 12"),
            ("graduation-cap", "학사지원 · 자기주도학습 멘토", "2025.06 ~ 2026.01"),
            ("megaphone", "한국장학재단 공식 홍보대사 17기", "2026.05 ~ 2026.11")]
    ac = "".join(f'<div class="node" style="display:flex;gap:14px;align-items:center;padding:20px 20px">{icon(i if (ICONS/(i+".svg")).exists() else "award", 26, P)}<div><div class="nt" style="margin:0;font-size:15px">{a}</div><div class="nd" style="margin:0;font-size:13px">{b}</div></div></div>' for i, a, b in acts)
    return f'''<section class="page">{chrome(13, "Awards & Activities")}
<div class="head"><span class="eyebrow"><span class="pill">수상 · 활동</span>대외활동 경력 파일 기준</span>
<h1>수상 38건, 2026년에는 <em>AI · 공공데이터 대회</em>로 무게중심이 옮겨왔습니다</h1></div>
<div class="body" style="top:270px">
 <div class="card" style="padding:34px 32px;min-height:520px;display:flex;flex-direction:column;justify-content:space-between"><div style="display:flex;gap:28px">{"".join(cols)}</div>
 <div style="margin-top:18px;display:flex;gap:18px;font-size:13px;color:#6B6880;align-items:center"><span style="display:inline-block;width:14px;height:14px;border-radius:3px;background:{P}"></span>데이터 · AI · 창업 · 학업 관련 수상<span style="margin-left:auto">2023년은 기재된 활동 없음 · 콘텐츠 · 홍보 공모전은 대표 항목만 표기</span></div></div>
 <div class="lbl" style="margin-top:22px">데이터 관련 활동</div>
 <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:10px">{ac}</div>
</div>
</section>'''

def page_close():
    lines = [("고객 최우선", "그룹의 제조 · 물류 현장에서 생기는 데이터를, 현업이 바로 쓰는 시스템으로 바꾸겠습니다."),
             ("도전적 실행", "만든 시스템은 실제 데이터로 다시 검증하고, 한계까지 기록해 운영 품질을 지키겠습니다."),
             ("소통과 협력", "경영학의 시선으로 문제를 정의하고, 현업과 개발 사이의 번역가가 되겠습니다.")]
    ls = "".join(f'''<div style="display:flex;gap:22px;align-items:center"><span style="flex:none;border:1.5px solid {G};color:{G};border-radius:999px;padding:6px 18px;font-size:16px;font-weight:600">{k}</span><span style="font-size:30px;font-weight:600;line-height:1.45">{t}</span></div>''' for k, t in lines)
    return f'''<section class="page purple" style="--bg:{P}">{chrome(14, "Closing", dark=True)}
<div style="position:absolute;left:96px;top:100px;display:flex;flex-direction:column;align-items:flex-start">
 <div class="en" style="color:{G};font-weight:700;font-size:18px">Conclusion</div>
 <div style="display:flex;align-items:center;gap:0;margin-top:20px">
  <div class="split" style="--bg:{P};color:#fff;padding:18px 34px;font-size:26px;font-weight:700">현장의 문제를 듣고</div>
  <div style="width:56px;display:flex;justify-content:center">{icon("arrow-right",30,"#fff")}</div>
  <div class="split" style="--bg:{P};color:#fff;padding:18px 34px;font-size:26px;font-weight:700">데이터로 구조를 세우고</div>
  <div style="width:56px;display:flex;justify-content:center">{icon("arrow-right",30,"#fff")}</div>
  <div class="split" style="--bg:{P};color:{G};padding:18px 34px;font-size:26px;font-weight:800">매일 돌아가는 IT로 만듭니다</div>
 </div>
</div>
<div style="position:absolute;left:96px;right:96px;top:330px;border:1.5px solid rgba(255,255,255,.55);border-radius:28px;padding:64px 72px;display:flex;flex-direction:column;gap:46px">
 <div class="en" style="color:{G};font-weight:700;font-size:18px;margin-bottom:-12px">포부</div>{ls}</div>
<div style="position:absolute;left:96px;bottom:92px;display:flex;gap:48px;font-size:18px;align-items:center">
 <span style="display:flex;gap:10px;align-items:center">{icon("mail",24,G)} 이메일 {check()}</span>
 <span style="display:flex;gap:10px;align-items:center">{icon("phone",24,G)} 연락처 {check()}</span>
 <span style="display:flex;gap:10px;align-items:center">{icon("github",24,G) if (ICONS/"github.svg").exists() else icon("link",24,G)} GitHub · 데모 링크 {check()}</span>
</div>
<div style="position:absolute;right:96px;bottom:84px;font-size:64px;font-weight:800;color:{G};letter-spacing:-0.04em">감사합니다</div>
</section>'''

def main():
    pages = [page_cover(), page_contents(), page_about(), page_matrix(), page_sp1(), page_sp2(), page_nw1(), page_nw2(),
             page_fin1(), page_fin2(), page_carbon(), page_cafe(), page_timeline(), page_close()]
    assert len(pages) == TOTAL
    doc = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>포트폴리오 · 현대오토에버 인턴십 지원</title>
<meta name="viewport" content="width=1920">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css">
<style>{CSS}</style></head><body>
{"".join(pages)}
</body></html>'''
    (OUT / "portfolio.html").write_text(doc, encoding="utf-8")
    print("written", len(doc))

if __name__ == "__main__":
    main()
