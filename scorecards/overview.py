"""總覽頁 index.html：所有公司放在同一張地圖上，點名字就跳過去。只排版，不算分。"""
import re
from html import escape

import build as b
from page import CSS, inl, tag

MORE = """
.head{display:grid;gap:22px}
.find{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center}
.find input{font:inherit;font-size:17px;color:var(--ink);background:var(--panel);border:1.5px solid var(--gray2);border-radius:10px;padding:10px 16px;flex:1 1 300px;min-width:0}
.find select{font:inherit;font-size:16px;color:var(--ink);appearance:none;background:linear-gradient(45deg,transparent 50%,var(--ink2) 50%) right 21px center/7px 7px no-repeat,linear-gradient(-45deg,transparent 50%,var(--ink2) 50%) right 14px center/7px 7px no-repeat,var(--panel);border:1.5px solid var(--gray2);border-radius:10px;padding:10px 42px 10px 16px}
.pick{display:flex;flex-wrap:wrap;gap:8px}
.pick button{font:inherit;font-size:16px;color:var(--ink);background:var(--track);border:0;border-radius:8px;padding:7px 14px;cursor:pointer;font-weight:600}
.pick button small{font-weight:500;color:var(--ink2);margin-left:6px;font-size:15px}
.pick button[aria-pressed=true]{background:var(--ink);color:var(--panel)}.pick button[aria-pressed=true] small{color:inherit}
.map{display:grid;grid-template-columns:5.6em repeat(3,1fr);gap:4px}
.map .ax{font-size:15px;font-weight:700;line-height:1.45;padding:12px 8px 0 0}.map .ax small{display:block;font-weight:500;color:var(--ink3);font-size:14px}
.map .cx{font-size:15px;font-weight:700;padding:8px 14px 2px}.map .cx small{font-weight:500;color:var(--ink3);font-size:14px;margin-left:6px}
.cell{background:var(--bg);border-radius:8px;padding:12px 14px 16px;min-height:128px;display:flex;flex-direction:column;gap:10px}
.cell.best{background:color-mix(in srgb,var(--cool) 13%,var(--panel))}
.cell>span{font-size:14px;color:var(--ink3);line-height:1.4}
.cell div{display:flex;flex-wrap:wrap;gap:8px}
.co{display:inline-flex;align-items:center;gap:8px;background:var(--panel);border-radius:8px;padding:6px 13px 6px 10px;text-decoration:none;font-weight:700;font-size:16.5px;line-height:1.5;box-shadow:0 1px 2px rgb(0 0 0/.13)}
.co:hover{background:var(--ink);color:var(--panel)}.co i{font-style:normal;font-weight:700;min-width:1em;text-align:center}
.co em{flex:none;width:9px;height:9px;border-radius:50%;background:var(--hot);display:inline-block}
.row{display:grid;grid-template-columns:62px 1fr 9.5em;gap:4px 22px;padding:22px 10px;margin:0 -10px;border-bottom:1px solid var(--line);text-decoration:none;align-items:start;border-radius:8px}
.row:hover{background:var(--bg)}
.row .g{font-size:52px;font-weight:700;line-height:1;text-align:center;padding-top:4px}
.row h3{margin:0;font-size:20px}.row h3 small{font-weight:500;color:var(--ink3);font-size:15px;margin-left:8px}
.row .say{font-size:17px;line-height:1.6}.row .more{font-size:15px;line-height:1.65;color:var(--ink2);margin-top:6px}
.row .num{font-size:15px;line-height:1.7;color:var(--ink2)}.row .num b{font-size:24px;line-height:1.3;color:var(--ink);display:block}
.cmp{border-collapse:separate;border-spacing:3px;min-width:900px}
.cmp th{border:0;padding:4px 4px 8px;white-space:normal;text-wrap:balance;text-align:center;font-size:14px;line-height:1.4;vertical-align:bottom;color:var(--ink2)}
.cmp td{border:0;border-radius:6px;padding:9px 4px;text-align:center;font-size:15px;width:7.4%}
.cmp th:first-child,.cmp td:first-child{text-align:left;position:sticky;left:0;background:var(--panel);width:auto;white-space:nowrap;padding-right:14px;font-weight:700;font-size:16px}
.cmp .s{background:color-mix(in srgb,var(--cool) 30%,var(--panel));font-weight:700}.cmp .m{background:var(--track)}.cmp .w{background:color-mix(in srgb,var(--hot) 32%,var(--panel));font-weight:700}.cmp .u{color:var(--ink3)}
.cmp .gap{padding-left:14px;background-clip:content-box}
.both{display:grid;grid-template-columns:215px 1fr 1fr;gap:4px 24px;padding:14px 0;border-bottom:1px solid var(--line);font-size:16.5px}
.both.h{font-size:14.5px;font-weight:600;color:var(--ink2);padding:0 0 8px}.both i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}
.ev{display:grid;grid-template-columns:13em 9em 1fr;gap:2px 20px;padding:14px 0;border-bottom:1px solid var(--line);font-size:16px}.ev span{color:var(--ink2)}.ev a{font-weight:700}
[hidden]{display:none!important}
.none{color:var(--ink3);font-size:16px}
@media(max-width:900px){.ev{grid-template-columns:1fr}}
@media(max-width:620px){
.map{grid-template-columns:repeat(3,1fr);gap:4px}.map .ax{grid-column:1/-1;padding:14px 0 2px}.map .ax small{display:inline;margin-left:6px}.map .cx.no{display:none}.map .cx{padding:4px 2px;font-size:14px}.map .cx small{display:block;margin:0}
.cell{padding:8px;min-height:84px}.cell>span{display:none}.co{font-size:15px;padding:5px 8px;gap:5px}
.both{grid-template-columns:1fr 1fr}.both>:first-child{grid-column:1/-1}
.row{grid-template-columns:44px 1fr;gap:4px 14px}.row .g{font-size:38px}.row .num{grid-column:2}.row .num b{display:inline;font-size:18px;margin-right:8px}.row .num br{display:none}
}
"""

JS = """
const $=s=>[...document.querySelectorAll(s)],q=document.getElementById('q'),list=document.getElementById('list');let g='';
function run(){const w=q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);let n=0;
$('[data-k]').forEach(e=>{const ok=w.every(x=>e.dataset.k.includes(x))&&(!g||e.dataset.g===g);e.hidden=!ok;if(ok&&e.classList.contains('row'))n++});
document.getElementById('none').hidden=n>0}
q.addEventListener('input',run);
q.addEventListener('keydown',e=>{if(e.key==='Enter'){const a=$('.row').find(r=>!r.hidden);if(a)location.href=a.href}if(e.key==='Escape'){q.value='';run()}});
document.addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement!==q){e.preventDefault();q.focus()}});
$('.pick button').forEach(x=>x.addEventListener('click',()=>{g=g===x.dataset.v?'':x.dataset.v;$('.pick button').forEach(y=>y.setAttribute('aria-pressed',y.dataset.v===g&&g!==''));run()}));
document.getElementById('by').addEventListener('change',e=>{const k=e.target.value;$('.row').sort((a,z)=>k==='name'?a.dataset.name.localeCompare(z.dataset.name,'zh-Hant'):k==='date'?z.dataset.date.localeCompare(a.dataset.date):z.dataset[k]-a.dataset[k]).forEach(r=>list.append(r))});
"""

LEVEL = {b.S: "s", b.M: "m", b.W: "w", b.U: "u"}


plain = lambda t: re.sub(r" ?(\[\d+\])+", "", t)  # 總覽沒有來源清單，拿掉引用編號


def when(t):
    """把「2027 年 2 月下旬」換成可以排序的數字；看不出日期就排最後。"""
    m = re.search(r"(20\d\d)\s*[年/-]\s*(\d{1,2})?", t)
    if not m:
        return None
    day = 25 if "下旬" in t or "底" in t else 15 if "中旬" in t else 5
    n = re.search(r"月\s*(\d{1,2})\s*日", t) or re.search(r"20\d\d[/-]\d{1,2}[/-](\d{1,2})", t)
    return int(m[1]) * 10000 + int(m[2] or 12) * 100 + (int(n[1]) if n else day)


def effect(rows, cause, seen=()):
    """這件事變多時，對這家公司是好（1）、壞（-1）還是兩面都有（0）。照因果表的方向往下推。"""
    up = lambda r: 1 if re.search(r"[＋+]", r.get("方向", "")) else -1
    mine = [r for r in rows if r.get("原因") == cause]
    v = {up(r) for r in mine if r.get("推動") in ("營收", "營業利益率")}
    if not v:  # 沒有直接推動營收或利益率：看它推動的那件事，再加上投入的錢有沒有變多（變多算壞事）
        v = {up(r) * effect(rows, r["推動"], (*seen, cause)) for r in mine if r.get("推動") not in (*b.DRIVERS, *seen, cause)}
        v |= {-up(r) for r in mine if r.get("推動") == "投入資本"}
    return v.pop() if len(v) == 1 else 0


def facts(slug, d, s, folder):
    f, doc = d.doc.front, d.doc
    fs = d.factors()
    mine = any(b.clean(list(r.values())[1]) for r in doc.get("你的看法")["rows"] if len(r) > 1)
    deep = (folder.parent / "companies" / slug / "README.md").exists()
    name = f.get("中文名") or f.get("公司") or slug
    return dict(slug=slug, d=d, s=s, name=name, full=" ".join(x for x in dict.fromkeys((f.get("公司"), f.get("代號"))) if x and x != name), kind=f.get("類型", ""), biz=f.get("產業", ""),
                date=f.get("填寫日", ""), say=doc.finding.get("總分", ""), risk=d.risk, roic=d.roic.get(b.TTM), top=fs[0]["name"] if fs else "",
                watch=[(list(r.values()) + ["", ""])[:2] for r in doc.get("接下來看什麼")["rows"]],
                step="深挖中" if deep else "你表態過了" if mine else "你還沒表態", causes={x: effect(doc.get("因果")["rows"], x) for x in dict.fromkeys(r.get("原因") for r in doc.get("因果")["rows"]) if x not in b.DRIVERS},
                done=s["grade"] != "–", key=" ".join([slug, name, f.get("公司", ""), f.get("代號", ""), f.get("產業", ""), f.get("類型", "")]).lower())


def render(cards, folder):
    cs = sorted((facts(*c, folder) for c in cards), key=lambda c: (not c["done"], -c["s"]["total"], c["name"]))
    ok, wait = [c for c in cs if c["done"]], [c for c in cs if not c["done"]]
    data = lambda c: f'data-k="{escape(c["key"], quote=True)}" data-g="{c["s"]["grade"]}"'
    good = [c for c in ok if c["s"]["grade"] in "AB"]
    title = "還沒有公司" if not cs else f"{len(cs)} 家公司，" + (f"{len(good)} 家值得深挖" if good else "還沒有值得深挖的" if ok else "都還沒評分")
    count = {k: sum(c["s"]["grade"] == k for c in cs) for k in ("A", "B", "C", "D", "E", "–")}
    mean = {g[1]: g[2] for g in b.GRADES}
    pick = "".join(f'<button type="button" data-v="{k}" aria-pressed="false">{k if k != "–" else "還沒評分"}<small>{mean.get(k, "")} {n}</small></button>' for k, n in count.items() if n or k != "–")
    head = f'''<section class="head"><div><p class="name">全部公司</p><h1>{title}</h1></div>
<div class="find"><input id="q" type="search" placeholder="找公司、代號或產業，按 Enter 直接跳過去" aria-label="找公司"></div><div class="pick" role="group" aria-label="只看某一級">{pick}</div></section>'''
    # 地圖：公司好不好 × 價格好不好
    zone = lambda v: 2 if v >= 35 else 1 if v >= 20 else 0
    cn = {2: "公司好", 1: "公司普通", 0: "公司弱"}
    pn = {2: "價格好", 1: "價格普通", 0: "價格差"}
    rg = {2: "35–50 分", 1: "20–30 分", 0: "0–15 分"}
    say = {(2, 2): "好公司，價格也好", (2, 1): "好公司，價格普通", (2, 0): "好公司，但價格不划算", (1, 2): "價格好，但公司普通", (1, 1): "兩邊都普通",
           (1, 0): "公司普通，價格也不划算", (0, 2): "價格好，但公司弱", (0, 1): "公司弱，價格普通", (0, 0): "兩邊都弱"}
    grid = '<span class="ax cx no"></span>' + "".join(f'<span class="cx">{pn[p]}<small>{rg[p]}</small></span>' for p in (0, 1, 2))
    for c in (2, 1, 0):
        grid += f'<span class="ax">{cn[c]}<small>{rg[c]}</small></span>'
        for p in (0, 1, 2):
            who = [x for x in ok if zone(x["s"]["co"]) == c and zone(x["s"]["pr"]) == p]
            chips = "".join(f'<a class="co" href="{x["slug"]}.html" {data(x)} title="{escape(b.clean(x["say"]), quote=True)}"><i>{x["s"]["grade"]}</i>{escape(x["name"])}{"<em></em>" if x["s"]["red"] else ""}</a>' for x in who)
            grid += f'<div class="cell{" best" if c == p == 2 else ""}"><span>{say[c, p]}</span><div>{chips}</div></div>'
    maps = f'<section><div><p class="name">地圖</p><h2>越靠右上角，越值得先看</h2></div><div class="map">{grid}</div><p class="sub">點名字就跳到那家公司。字母是等級，橘點代表有紅旗。</p></section>'
    # 清單
    rows = ""
    for c in cs:
        s, w = c["s"], c["watch"][0] if c["watch"] else None
        more = [f"紅旗：{'、'.join(s['red'])}" if s["red"] else "", f"最看不準：{c['top']}" if c["top"] else "", f"下一個要看：{w[0]}，{w[1]}" if w else ""]
        nums = f'<b>{s["total"]} 分</b>公司 {s["co"]}　價格 {s["pr"]}<br>ROIC {b.pct(c["roic"])}<br>{c["step"]}' if c["done"] else f'<b>還沒評分</b>缺 {s["unknown"]} 項'
        rows += f'''<a class="row" href="{c["slug"]}.html" {data(c)} data-name="{escape(c["name"], quote=True)}" data-date="{escape(c["date"], quote=True)}" data-total="{s["total"]}" data-co="{s["co"]}" data-pr="{s["pr"]}" data-roic="{c["roic"] if c["roic"] is not None else -9}">
<span class="g">{s["grade"]}</span><div><h3>{escape(c["name"])}<small>{escape(c["full"])}　{escape(c["biz"])}</small></h3><p class="say">{escape(b.clean(c["say"]))}</p><p class="more">{"<br>".join(escape(plain(x)) for x in more if x)}</p></div><div class="num">{nums}</div></a>'''
    sort = '<select id="by" aria-label="排序">' + "".join(f'<option value="{v}">{t}</option>' for v, t in (("total", "總分高的在前"), ("co", "公司分高的在前"), ("pr", "價格分高的在前"), ("roic", "ROIC 高的在前"), ("date", "最近更新的在前"), ("name", "照名字排"))) + "</select>"
    lists = f'<section><div class="find" style="justify-content:space-between"><div><p class="name">清單</p><h2>每家公司的結論</h2></div>{sort}</div><div><div id="list">{rows}</div><p id="none" class="none" hidden>沒有符合的公司。</p></div></section>'
    # 十項並排
    cmp_ = ""
    if ok:
        names = [a["name"] for a in ok[0]["s"]["items"]]
        th = "".join(f'<th class="{"gap" if i == 5 else ""}">{escape(n)}</th>' for i, n in enumerate(names))
        tr = "".join(f'<tr {data(c)}><td><a href="{c["slug"]}.html">{escape(c["name"])}</a></td>{"".join(f"""<td class="{LEVEL[a["lev"]]}">{"不明" if a["lev"] == b.U else a["lev"]}</td>""" for a in c["s"]["items"])}<td><b>{c["s"]["total"]}</b></td></tr>' for c in ok)
        cmp_ = f'<section><div><p class="name">並排比較</p><h2>同一項放在一起看，誰強誰弱</h2></div><div class="tbl"><table class="cmp"><thead><tr><th></th>{th}<th>總分</th></tr></thead><tbody>{tr}</tbody></table></div><p class="sub">前五項是公司好不好，後五項是價格好不好。</p></section>'
    # 同一個原因出現在好幾家
    share = {}
    for c in cs:
        for x in c["causes"]:
            share.setdefault(x, []).append(c)
    share = sorted(((k, v) for k, v in share.items() if k and len(v) > 1), key=lambda x: (-len(x[1]), x[0]))
    common = ""
    if share:
        link = lambda who: "、".join(f'<a href="{c["slug"]}.html#s4">{escape(c["name"])}</a>' for c in who) or '<span class="none">–</span>'
        body = '<div class="both h"><span>這件事變多時</span><span><i style="background:var(--cool)"></i>對誰是好事</span><span><i style="background:var(--hot)"></i>對誰是壞事</span></div>'
        for k, v in share:
            side = {x: [c for c in v if c["causes"][k] == x] for x in (1, -1, 0)}
            body += f'<div class="both"><b>{escape(k)}</b><span>{link(side[1])}</span><span>{link(side[-1]) if side[-1] or not side[0] else ""}{("<br>" if side[-1] else "") + "兩面都有：" + link(side[0]) if side[0] else ""}</span></div>'
        n, every = len(cs), [(k, {c["causes"][k] for c in v}) for k, v in share if len(v) == len(cs)]
        same = next((f"「{k}」變{'少' if x == {1} else '多'}，{n} 家會一起變差，所以它們不是 {n} 個獨立的判斷。" for w in ({1}, {-1}) for k, x in every if x == w), "") if n > 2 else ""
        tt = f"有 {len(every)} 件事，會同時影響全部 {n} 家" if every and n > 2 else "同一件事，對誰好、對誰不好"
        common = f'<section><div><p class="name">共同的原因</p><h2>{tt}</h2></div><div>{body}</div><p class="sub">{escape(same)}方向照各家的因果表往下推。出現在兩家以上，就可以考慮寫進 patterns/。</p></section>'
    # 接下來
    ev = sorted(((when(t), t, w, c) for c in cs for t, w in c["watch"] if when(t)), key=lambda x: x[0])
    evs = "".join(f'<div class="ev" {data(c)}><b>{escape(t)}</b><a href="{c["slug"]}.html#s7">{escape(c["name"])}</a><span>{inl(plain(w))}</span></div>' for _, t, w, c in ev)
    evs = f'<section><div><p class="name">接下來看什麼</p><h2>所有公司的下一個日期</h2></div><div>{evs}</div></section>' if evs else ""
    empty = '<p class="none">複製 _template.md，改名成公司英文名，填好再跑一次 build.py。</p>'
    # 有公司頁、但還沒有評分表的
    deep = folder.parent / "companies"
    lone = [p.name for p in sorted(deep.glob("[!_.]*")) if p.is_dir() and p.name not in {c["slug"] for c in cs}] if folder.name == "scorecards" and deep.exists() else []
    lone = f'<section><div><p class="name">還缺評分表</p><h2>已經有公司頁，但不在上面</h2></div><div class="pick">{"".join(f"""<a class="co" style="background:var(--track)" href="../companies/{escape(n)}/README.md">{escape(n)}</a>""" for n in lone)}</div></section>' if lone else ""
    n = sum(c["d"].doc.front.get("status") != "read" for c in cs)
    unread = f"{n} 家是 Agent 填的草稿，作者還沒讀過。" if n else ""
    body = head + (maps + cmp_ + lists + common + evs + lone if cs else f"<section>{empty}</section>")
    return f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>全部公司</title><style>{CSS}{MORE}</style></head><body><main>{body}<p class="foot">由資料夾裡每一份公司 .md 產生。等級說的是要不要花時間研究，不是買賣建議。{unread}</p></main><script>{JS if cs else ""}</script></body></html>
'''
