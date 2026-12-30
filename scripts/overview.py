"""總覽 index.html：找公司、比 ROIC、看規律和接下來的日期。只排版，不算分。

index.html 裡面放沒有疑慮的公司；companies/_local/overview.js 有的話，就換成那裡面的全部公司。
"""
import json
import re
from collections import Counter
from html import escape
from statistics import median
from urllib.parse import quote

import build as b
import metrics as m
from page import CSS, inl

TTM = b.TTM

MORE = """
.nav a:last-child{margin-left:auto}
.head{gap:24px}
.find{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center}
.find input{font:inherit;font-size:20px;color:var(--ink);background:var(--panel);border:2px solid var(--ink);border-radius:12px;padding:13px 20px;flex:1 1 300px;min-width:0}
.find select{font:inherit;font-size:16px;color:var(--ink);appearance:none;background:linear-gradient(45deg,transparent 50%,var(--ink2) 50%) right 21px center/7px 7px no-repeat,linear-gradient(-45deg,transparent 50%,var(--ink2) 50%) right 14px center/7px 7px no-repeat,var(--panel);border:1.5px solid var(--gray2);border-radius:10px;padding:10px 42px 10px 16px}
.ex{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;font-size:15.5px;color:var(--ink2)}.ex a{background:var(--track);border-radius:8px;padding:4px 12px;text-decoration:none;color:var(--ink)}.ex a:hover{background:var(--ink);color:var(--panel)}
.pick{display:flex;flex-wrap:wrap;gap:8px}
.pick button{font:inherit;font-size:16px;color:var(--ink);background:var(--track);border:0;border-radius:8px;padding:7px 14px;cursor:pointer;font-weight:600;display:inline-flex;align-items:center;gap:8px}
.pick button small{font-weight:500;color:var(--ink2);font-size:15px}
.pick button[aria-pressed=true]{background:var(--ink);color:var(--panel)}.pick button[aria-pressed=true] small{color:inherit}
.sg{flex:none;width:11px;height:11px;border-radius:50%;display:inline-block;background:var(--ink)}
.sg.k1{background:none;box-shadow:inset 0 0 0 2.5px var(--hot)}.sg.k2{background:none;box-shadow:inset 0 0 0 1.5px var(--gray2)}
button[aria-pressed=true] .sg.k0{background:var(--panel)}
.dir{display:grid;gap:0}.dir>div{display:grid;grid-template-columns:10.5em 1fr;gap:6px 20px;padding:13px 0;border-bottom:1px solid var(--line);align-items:baseline}.dir>div:first-child{border-top:1.5px solid var(--ink)}
.dir h3{margin:0;font-size:16.5px}.dir h3 a{text-decoration:none}.dir h3 a:hover{text-decoration:underline}.dir h3 small{font-weight:500;color:var(--ink3);font-size:14px;margin-left:6px}
.dir p{display:flex;flex-wrap:wrap;gap:7px}
.co{display:inline-flex;align-items:center;gap:8px;background:var(--panel);border-radius:8px;padding:4px 12px 4px 10px;text-decoration:none;font-weight:650;font-size:16px;line-height:1.55;box-shadow:inset 0 0 0 1px var(--line),0 1px 2px rgb(0 0 0/.08)}
.co:hover{background:var(--ink);color:var(--panel)}.co small{font-weight:500;color:var(--ink3);font-size:14.5px;font-variant-numeric:tabular-nums}.co:hover small{color:inherit}.co:hover .sg.k0{background:var(--panel)}
.co i{font-style:normal;font-weight:700;min-width:1em;text-align:center}.co em{flex:none;width:9px;height:9px;border-radius:50%;background:var(--hot);display:inline-block}
.dot{display:grid;grid-template-columns:10.5em 1fr;gap:0 16px;align-items:center;font-size:16px}
.dot>span{line-height:1.35;padding:3px 0}.dot>span a{text-decoration:none}.dot>span a:hover{text-decoration:underline}.dot>span small{color:var(--ink3);margin-left:6px;font-size:14px}
.dot .r{position:relative;border-bottom:1px solid var(--line);background:linear-gradient(var(--gray),var(--gray)) var(--z) 0/1px 100% no-repeat}
.dot .r a{position:absolute;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;z-index:1}
.dot .r a::before{content:"";position:absolute;inset:7px;border-radius:50%;background:var(--gray2);box-shadow:0 0 0 2px var(--panel)}
.dot .r a.top::before{background:var(--ink)}.dot .r a:hover,.dot .r a:focus-visible{z-index:3}.dot .r a:hover::before,.dot .r a:focus-visible::before{background:var(--cool);inset:5px}
.dot .r b{position:absolute;font-size:14px;line-height:20px;margin-top:-10px;font-weight:600;white-space:nowrap;pointer-events:none}
.dot .r u{position:absolute;top:18%;bottom:18%;border-left:2.5px solid var(--cool)}
.dot .ax{position:relative;height:26px;font-size:14px;color:var(--ink3)}.dot .ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.map{display:grid;grid-template-columns:5.6em repeat(3,1fr);gap:4px}
.map .ax{font-size:15px;font-weight:700;line-height:1.45;padding:12px 8px 0 0}.map .ax small{display:block;font-weight:500;color:var(--ink3);font-size:14px}
.map .cx{font-size:15px;font-weight:700;padding:8px 14px 2px}.map .cx small{font-weight:500;color:var(--ink3);font-size:14px;margin-left:6px}
.cell{background:var(--bg);border-radius:8px;padding:12px 14px 16px;min-height:110px;display:flex;flex-direction:column;gap:10px}
.cell.best{background:color-mix(in srgb,var(--cool) 13%,var(--panel))}
.cell>span{font-size:14px;color:var(--ink3);line-height:1.4}.cell div{display:flex;flex-wrap:wrap;gap:8px}
.cmp{border-collapse:separate;border-spacing:3px;min-width:900px}
.cmp th{border:0;padding:4px 4px 8px;white-space:normal;text-wrap:balance;text-align:center;font-size:14px;line-height:1.4;vertical-align:bottom;color:var(--ink2)}
.cmp td{border:0;border-radius:6px;padding:9px 4px;text-align:center;font-size:15px;width:7.4%}
.cmp th:first-child,.cmp td:first-child{text-align:left;position:sticky;left:0;background:var(--panel);width:auto;white-space:nowrap;padding-right:14px;font-weight:700;font-size:16px}
.cmp .s{background:color-mix(in srgb,var(--cool) 30%,var(--panel));font-weight:700}.cmp .m{background:var(--track)}.cmp .w{background:color-mix(in srgb,var(--hot) 32%,var(--panel));font-weight:700}.cmp .u{color:var(--ink3)}
.cmp .gap{padding-left:14px;background-clip:content-box}
.all td{padding:11px 14px 11px 0}.all th:nth-child(n+3):nth-child(-n+5),.all td:nth-child(n+3):nth-child(-n+5){text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.all td:first-child{font-weight:700;min-width:8.5em}.all td:first-child a{text-decoration:none}.all td:first-child a:hover{text-decoration:underline}.all td small{display:block;font-weight:500;color:var(--ink3);font-size:13.5px;line-height:1.45}
.all td:nth-child(2){color:var(--ink2)}.all td:last-child{white-space:nowrap;font-size:14.5px;color:var(--ink2)}.all td:last-child .sg{margin-right:7px}
.pt{display:grid;grid-template-columns:1fr 15em;gap:6px 32px;padding:16px 0;border-bottom:1px solid var(--line);align-items:center}.pt:first-child{border-top:1px solid var(--line)}
.pt b{font-size:17px}.pt details{grid-column:1/-1;border:0}.pt summary{padding:2px 0;font-size:15px;font-weight:500;color:var(--ink2)}.pt details>div{padding:8px 0 6px;font-size:15.5px;color:var(--ink2)}
.bar3{display:flex;gap:2px;height:22px}.bar3 span{font-size:13.5px;line-height:22px;text-align:center;font-weight:700;border-radius:3px;min-width:1.5em}.bar3 .y{background:var(--cool);color:var(--on)}.bar3 .n{background:var(--hot);color:var(--on)}.bar3 .x{background:var(--track)}
.both{display:grid;grid-template-columns:215px 1fr 1fr;gap:4px 24px;padding:14px 0;border-bottom:1px solid var(--line);font-size:16.5px}
.both.h{font-size:14.5px;font-weight:600;color:var(--ink2);padding:0 0 8px}.both i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}
.ev{display:grid;grid-template-columns:10em 8em 1fr;gap:2px 20px;padding:13px 0;border-bottom:1px solid var(--line);font-size:16px}.ev:first-child{border-top:1px solid var(--line)}.ev span{color:var(--ink2)}.ev a{font-weight:700}
.miss{display:grid;grid-template-columns:10em 1fr;gap:9px 16px;font-size:16px;align-items:center;line-height:1.35}.miss a{text-decoration:none}.miss a:hover{text-decoration:underline}
.miss .r{position:relative;height:18px;background:var(--track);border-radius:3px}.miss .r i{position:absolute;left:0;top:0;height:18px;border-radius:3px;background:var(--ink)}.miss .r b{position:absolute;right:0;top:-1px;transform:translateX(calc(100% + 10px));font-size:14.5px;line-height:20px;white-space:nowrap;font-weight:600}
.miss .r{margin-right:6em}
[hidden]{display:none!important}
.none{color:var(--ink3);font-size:16px}
@media(max-width:900px){.ev{grid-template-columns:1fr}.pt{grid-template-columns:1fr}}
@media(max-width:620px){
.dir>div{grid-template-columns:1fr}.dot{grid-template-columns:1fr}.dot>span{padding:8px 0 0}.miss{grid-template-columns:8em 1fr}
.map{grid-template-columns:repeat(3,1fr);gap:4px}.map .ax{grid-column:1/-1;padding:14px 0 2px}.map .ax small{display:inline;margin-left:6px}.map .cx.no{display:none}.map .cx{padding:4px 2px;font-size:14px}.map .cx small{display:block;margin:0}
.cell{padding:8px;min-height:84px}.cell>span{display:none}.co{font-size:15px;padding:4px 9px;gap:6px}
.both{grid-template-columns:1fr 1fr}.both>:first-child{grid-column:1/-1}
.all thead{display:none}.all tr{display:block;padding:12px 0;border-bottom:1px solid var(--line)}.all td{display:block;border:0;padding:1px 0;text-align:left!important}.all td[data-h]::before{content:attr(data-h) " ";color:var(--ink3)}
}
"""

JS = r"""
const $=s=>[...document.querySelectorAll(s)],q=document.getElementById('q'),tip=document.getElementById('tip'),on={};
function run(){const w=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
$('[data-k]').forEach(e=>e.hidden=!(w.every(x=>e.dataset.k.includes(x))&&Object.entries(on).every(([k,v])=>!v||e.dataset[k]===v)));
$('.dir>div').forEach(e=>e.hidden=!e.querySelector('[data-k]:not([hidden])'));
const n=$('.dir .co').filter(e=>!e.hidden).length,no=document.getElementById('none');no.hidden=n>0;no.firstElementChild.href='search.html#'+encodeURIComponent(q.value.trim())}
if(q){q.addEventListener('input',run);
q.addEventListener('keydown',e=>{if(e.key==='Enter'){const a=$('.dir .co').find(r=>!r.hidden);location.href=a&&q.value.trim()?a.href:'search.html#'+encodeURIComponent(q.value.trim())}if(e.key==='Escape'){q.value='';run()}});
document.addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement!==q){e.preventDefault();q.focus()}});
$('.pick').forEach(b=>{const k=b.dataset.by,all=[...b.children];all.forEach(x=>x.addEventListener('click',()=>{on[k]=on[k]===x.dataset.v?'':x.dataset.v;all.forEach(y=>y.setAttribute('aria-pressed',y.dataset.v===on[k]));run()}))});
const list=document.getElementById('list');
document.getElementById('by').addEventListener('change',e=>{const k=e.target.value;$('#list tr').sort((a,z)=>k==='i'?a.dataset.i-z.dataset.i:z.dataset[k]-a.dataset[k]).forEach(r=>list.append(r))})}
function show(e){const t=e.target.closest('[data-tip]');if(!t){tip.style.opacity=0;return}
const[v,k]=t.dataset.tip.split('|');tip.replaceChildren(Object.assign(document.createElement('b'),{textContent:v}),document.createTextNode(k||''));
const r=t.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;
tip.style.left=Math.max(8,Math.min(innerWidth-w-8,r.left+r.width/2-w/2))+'px';tip.style.top=(r.top-h-6>56?r.top-h-6:r.bottom+6)+'px';tip.style.opacity=1}
['pointerover','focusin'].forEach(n=>document.addEventListener(n,show));document.addEventListener('scroll',()=>tip.style.opacity=0,{passive:true});
"""

LEVEL = {b.S: "s", b.M: "m", b.W: "w", b.U: "u"}
# 做到哪裡：代號, 按鈕上的字, 哪幾種進度, 一句說明, 記號
STAGES = [
    ("done", "可以直接看", ("已評分", "整頁寫好，抽查過數字"), "整頁寫好，數字抽查過", 0),
    ("check", "出處還沒補核", ("整頁寫好，出處還沒補核",), "整頁寫好，但有些數字還沒打開原文核對，先不要引用", 1),
    ("note", "還沒寫成頁", ("只有筆記", "只有數字", "只有名字", "還沒評分"), "只有筆記、財報數字或名字", 2),
    ("old", "11 月的舊整理", ("11 月的舊整理",), "只有重點，還沒照現在的 15 項重寫", 2),
]
ASK = ["群聯 存貨天數", "光通訊 毛利率", "ROIC>15 現金轉換<60", "缺貨", "判斷 2027"]


def plain(t):
    return m.plain(t)  # 總覽沒有來源清單，拿掉引用編號


def ask(q, text=None):
    return f'<a href="search.html#{quote(q)}">{escape(text or q)}</a>'


def when(t):
    """把「2027 年 2 月下旬」換成可以排序的數字；看不出日期就是 None。"""
    x = re.search(r"(20\d\d)\s*[年/-]\s*(\d{1,2})?", t)
    if not x:
        return None
    day = 25 if "下旬" in t or "底" in t else 15 if "中旬" in t else 5
    n = re.search(r"月\s*(\d{1,2})\s*日", t) or re.search(r"20\d\d[/-]\d{1,2}[/-](\d{1,2})", t)
    return int(x[1]) * 10000 + int(x[2] or 12) * 100 + (int(n[1]) if n else day)


def effect(rows, cause, seen=()):
    """這件事變多時，對這家公司是好（1）、壞（-1）還是兩面都有（0）。照因果表的方向往下推。"""
    up = lambda r: 1 if re.search(r"[＋+]", r.get("方向", "")) else -1
    mine = [r for r in rows if r.get("原因") == cause]
    v = {up(r) for r in mine if r.get("推動") in ("營收", "營業利益率")}
    if not v:  # 沒有直接推動營收或利益率：看它推動的那件事，再加上投入的錢有沒有變多（變多算壞事）
        v = {up(r) * effect(rows, r["推動"], (*seen, cause)) for r in mine if r.get("推動") not in (*b.DRIVERS, *seen, cause)}
        v |= {-up(r) for r in mine if r.get("推動") == "投入資本"}
    return v.pop() if len(v) == 1 else 0


class Row:
    """總覽要用到的，一家一份。"""

    def __init__(self, c):
        f, d = c.d.doc.front, c.d
        self.c, self.name, self.full, self.to, self.d, self.s = c, c.name, c.full, escape(c.href(), quote=True), d, c.s
        self.stage = next(x for x in STAGES if c.stage in x[2])
        self.grp, self.spot = c.groups[0]
        self.say = plain(d.doc.finding.get("總分", ""))
        at = lambda n: c.v.get(n, {}).get(TTM)
        self.roic, self.grow, self.cash = at("ROIC"), at("營收成長"), at("現金轉換")
        self.fill = sum(ok for _, ok in b.needs(d))
        self.worry = "・" + "、".join(c.worry) if c.worry else ""
        rows = d.doc.get("因果")["rows"]
        self.causes = {x: effect(rows, x) for x in dict.fromkeys(r.get("原因") for r in rows) if x and x not in b.DRIVERS}
        key = " ".join([c.slug, c.name, c.full, f.get("產業", ""), *(x for g in c.groups for x in g)]).lower()
        self.data = f'data-k="{escape(key, quote=True)}" data-g="{self.stage[0]}" data-p="{"w" if c.worry else "c"}"'

    def mark(self):
        return f'<span class="sg k{self.stage[4]}"></span>'


# ---------- 各段 ----------
def top(rows):
    n = Counter(r.stage[0] for r in rows)
    hide = sum(bool(r.c.worry) for r in rows)
    pick = "".join(f'<button type="button" data-v="{k}" aria-pressed="false" title="{escape(say, quote=True)}"><span class="sg k{sg}"></span>{t}<small>{n[k]}</small></button>' for k, t, _, say, sg in STAGES if n[k])
    why = "。".join(f"{t}：{say}" for k, t, _, say, _ in STAGES if n[k]) + "。"
    much = f"{n['done']} 家可以直接看" if n["done"] < len(rows) else "都可以直接看"
    btn = lambda k, t, num: f'<button type="button" data-v="{k}" aria-pressed="false">{t}<small>{num}</small></button>'
    side = f'<div class="pick" data-by="p" role="group" aria-label="有沒有疑慮" style="margin-bottom:10px">{btn("c", "沒有疑慮", len(rows) - hide)}{btn("w", "還有疑慮", hide)}</div>' if 0 < hide < len(rows) else ""
    where = f"沒有疑慮的 {len(rows) - hide} 家放在 companies/，可以公開。還有疑慮的 {hide} 家放在 companies/_local/，只在這台電腦，GitHub 和別台電腦都看不到。" if hide else ""
    # 目錄：一個產業一列，一家一顆，照 ROIC 由高到低
    size = Counter(r.grp for r in rows)
    big = sorted((g for g in size if size[g] > 1 and g != "還沒分類"), key=lambda g: (-size[g], g))
    lone = [r for r in rows if r.grp not in big]
    line = ""
    for g in [*big, *(["其他"] if lone else [])]:
        who = sorted((r for r in rows if r.grp == g) if g != "其他" else lone, key=lambda r: (r.roic is None, -(r.roic or 0), r.name))
        chips = "".join(f'<a class="co" href="{r.to}" {r.data} data-tip="{escape(r.name + "|" + (r.say or r.stage[3]), quote=True)}">{r.mark()}{escape(r.name)}{f"<small>{b.pct(r.roic)}</small>" if r.roic is not None else ""}</a>' for r in who)
        line += f'<div><h3>{ask(g + " ROIC", g) if g != "其他" else g}<small>{len(who)}</small></h3><p>{chips}</p></div>'
    return f'''<section class="head" id="top"><div><p class="name">商業模式拆解</p><h1>{len(rows)} 家公司，{much}</h1></div>
<div class="find"><input id="q" type="search" autocomplete="off" placeholder="找公司、代號或產業，按 Enter 直接打開" aria-label="找公司"></div>
<div class="ex"><span>要問數字：</span>{"".join(ask(x) for x in ASK)}</div>
<div>{side}{f'<div class="pick" data-by="g" role="group" aria-label="做到哪裡" style="margin-bottom:12px">{pick}</div>' if len(n) > 1 else ""}<p class="sub">{escape(where)}{escape(why)}</p></div>
<div><div class="dir">{line}</div><p id="none" class="none" hidden>這裡沒有符合的公司。<a href="search.html">到查數字頁找</a></p><p class="sub" style="margin-top:12px">後面的百分比是近四季 ROIC：投入 100 元，一年賺回幾元。沒寫的是還沒有官方財報數字，或算不出來。點產業名稱，看同產業每一年的 ROIC。</p></div></section>'''


def dots(rows):
    """ROIC 點圖：一個產業一列，一家一點。"""
    have = [r for r in rows if r.roic is not None]
    size = Counter(r.grp for r in have)
    grp = {g: [r for r in have if r.grp == g] for g in size if size[g] >= 3 and g != "還沒分類"}
    if len(grp) < 3:
        return ""
    names = sorted(grp, key=lambda g: -median(r.roic for r in grp[g]))
    lo, hi = -.2, 1.0  # 超出去的貼在邊上，數字寫在旁邊
    x = lambda v: (min(max(v, lo), hi) - lo) / (hi - lo) * 88 + 2
    out, z = "", x(0)
    for g in names:
        who = sorted(grp[g], key=lambda r: r.roic)
        lane, last = {}, []
        for r in who:  # 靠太近的錯開
            k = next((i for i, p in enumerate(last) if x(r.roic) - p > 1.75), len(last))
            last[k:k + 1] = [x(r.roic)]
            lane[r] = k
        h = 22 + 18 * len(last)
        best, body = who[-1], f'<u style="left:{x(median(r.roic for r in who)):.1f}%"></u>'
        for r in who:
            body += f'<a class="{"top" if r is best else ""}" href="{r.to}" {r.data} style="left:{x(r.roic):.1f}%;top:{11 + 9 + 18 * lane[r]}px" aria-label="{escape(r.name, quote=True)} {b.pct(r.roic)}" data-tip="{escape(f"{b.pct(r.roic)}|{r.name}", quote=True)}"></a>'
        side = f"right:calc({100 - x(best.roic):.1f}% + 13px)" if x(best.roic) > 70 else f"left:calc({x(best.roic):.1f}% + 13px)"  # 太靠右的，字放左邊
        body += f'<b style="{side};top:{11 + 9 + 18 * lane[best]}px">{escape(best.name)}{f" {b.pct(best.roic)}" if best.roic > hi else ""}</b>'
        out += f'<span>{ask(g + " ROIC", g)}<small>{len(who)}</small></span><div class="r" style="height:{h}px;--z:{z:.1f}%">{body}</div>'
    ax = "".join(f'<span style="left:{x(v):.1f}%">{b.pct(v)}</span>' for v in (0, .2, .4, .6, .8, 1.0))
    t, z2 = names[0], names[-1]
    say = f"{t}的中位數 {b.pct(median(r.roic for r in grp[t]))}，{z2}只有 {b.pct(median(r.roic for r in grp[z2]))}"
    return f'''<section id="roic"><div><p class="name">比 ROIC：投入 100 元，一年賺回幾元（近四季）</p><h2>{escape(say)}</h2></div>
<div><div class="dot"><span></span><div class="ax">{ax}</div>{out}</div><p class="sub" style="margin-top:14px">一點是一家，點進去看那家；深色是同產業最高的，藍線是中位數；超過 100% 的貼在最右邊。只放三家以上算得出 ROIC 的產業。這裡一律留兩個月營收的現金當營運用，各家才比得起來。</p></div></section>'''


def graded(rows):
    """評過分的公司：公司好不好 × 價格好不好，和十項並排。"""
    ok = sorted((r for r in rows if r.c.rated), key=lambda r: (-r.s["total"], r.name))
    if not ok:
        return ""
    zone = lambda v: 2 if v >= 35 else 1 if v >= 20 else 0
    cn, pn, rg = {2: "公司好", 1: "公司普通", 0: "公司弱"}, {2: "價格好", 1: "價格普通", 0: "價格差"}, {2: "35–50 分", 1: "20–30 分", 0: "0–15 分"}
    say = {(2, 2): "好公司，價格也好", (2, 1): "好公司，價格普通", (2, 0): "好公司，但價格不划算", (1, 2): "價格好，但公司普通", (1, 1): "兩邊都普通",
           (1, 0): "公司普通，價格也不划算", (0, 2): "價格好，但公司弱", (0, 1): "公司弱，價格普通", (0, 0): "兩邊都弱"}
    cells = '<span class="ax cx no"></span>' + "".join(f'<span class="cx">{pn[p]}<small>{rg[p]}</small></span>' for p in (0, 1, 2))
    for c in (2, 1, 0):
        cells += f'<span class="ax">{cn[c]}<small>{rg[c]}</small></span>'
        for p in (0, 1, 2):
            who = [r for r in ok if zone(r.s["co"]) == c and zone(r.s["pr"]) == p]
            chips = "".join(f'<a class="co" href="{r.to}" {r.data} data-tip="{escape(r.name + "|" + r.say, quote=True)}"><i>{r.s["grade"]}</i>{escape(r.name)}{"<em></em>" if r.s["red"] else ""}</a>' for r in who)
            cells += f'<div class="cell{" best" if c == p == 2 else ""}"><span>{say[c, p]}</span><div>{chips}</div></div>'
    names = [a["name"] for a in ok[0].s["items"]]
    th = "".join(f'<th class="{"gap" if i == 5 else ""}">{escape(n)}</th>' for i, n in enumerate(names))
    tr = "".join(f'<tr {r.data}><td><a href="{r.to}">{escape(r.name)}</a></td>{"".join(f"""<td class="{LEVEL[a["lev"]]}">{"不明" if a["lev"] == b.U else a["lev"]}</td>""" for a in r.s["items"])}<td><b>{r.s["total"]}</b></td></tr>' for r in ok)
    good = [r for r in ok if r.s["grade"] in "AB"]
    title = f"評過分的 {len(ok)} 家，" + (f"{len(good)} 家值得深挖" if good else "還沒有值得深挖的")
    return f'''<section id="grade"><div><p class="name">評分</p><h2>{title}</h2></div><div class="map">{cells}</div><p class="sub">越靠右上角，越值得先看。字母是等級，橘點代表有紅旗。</p>
<div><h3>同一項放在一起看，誰強誰弱</h3><div class="tbl"><table class="cmp"><thead><tr><th></th>{th}<th>總分</th></tr></thead><tbody>{tr}</tbody></table></div><p class="sub">前五項是公司好不好，後五項是價格好不好。等級說的是要不要花時間研究，不是買賣建議。其他公司還沒填股價，所以沒有評分。</p></div></section>'''


def patterns(rows):
    """各家「對到哪些規律」那張表的合計。"""
    say, name = {}, {}
    for r in rows:
        for sec in r.d.doc.sec.values():
            for x in sec.get("對到哪些規律", {}).get("rows", []):
                v = (list(x.values()) + ["", "", ""])[:3]
                k = re.match(r"P\d+", v[0])
                if not k:
                    continue
                t = v[0][k.end():].strip()
                name.setdefault(k[0], Counter())[t] += 1 if t else 0
                side = 0 if v[1].startswith("支持") else 1 if v[1].startswith("反例") else 2
                say.setdefault(k[0], ([], [], []))[side].append((r, plain(v[2])))
    out, flip = "", []
    for k in sorted(say, key=lambda k: int(k[1:])):
        y, n, x = say[k]
        t = max(name[k], key=len)
        if len(n) > len(y):
            flip.append(t)
        bar = "".join(f'<span class="{c}" style="flex:{len(v)}">{len(v)}</span>' for c, v in (("y", y), ("n", n), ("x", x)) if v)
        who = "".join(f'<h3 style="margin:10px 0 4px">{h}</h3><ul>{"".join(f"""<li><a href="{r.to}">{escape(r.name)}</a>：{escape(why)}</li>""" for r, why in v)}</ul>' for h, v in (("反例", n), ("支持", y), ("看不出來", x)) if v)
        out += f'<div class="pt"><b>{escape(t)}</b><div class="bar3" role="img" aria-label="支持 {len(y)}，反例 {len(n)}，看不出來 {len(x)}">{bar}</div><details><summary>看是哪幾家、憑什麼</summary><div>{who}</div></details></div>'
    if not out:
        return ""
    title = f"「{flip[0]}」反例比支持多，要改寫" if flip else f"{len(say)} 條規律，目前支持和反例各有多少"
    key = "".join(f'<span><i style="background:{c}"></i>{t}</span>' for t, c in (("支持", "var(--cool)"), ("反例", "var(--hot)"), ("看不出來", "var(--track)")))
    return f'<section id="pattern"><div><p class="name">規律</p><h2>{escape(title)}</h2></div><div><div class="legend">{key}</div>{out}</div><p class="sub">Agent 從各家公司頁數出來的，還沒有一條寫進 patterns/。要寫哪一條、怎麼改寫，由你決定。</p></section>'


def shared(rows):
    """同一個原因出現在好幾家。"""
    share = {}
    for r in rows:
        for x in r.causes:
            share.setdefault(x, []).append(r)
    share = sorted(((k, v) for k, v in share.items() if len(v) > 1), key=lambda x: (-len(x[1]), x[0]))
    if not share:
        return ""
    link = lambda who: "、".join(f'<a href="{r.to}#s4">{escape(r.name)}</a>' for r in who) or '<span class="none">–</span>'
    head = '<div class="both h"><span>這件事變多時</span><span><i style="background:var(--cool)"></i>對誰是好事</span><span><i style="background:var(--hot)"></i>對誰是壞事</span></div>'
    body = []
    for k, v in share:
        side = {x: [r for r in v if r.causes[k] == x] for x in (1, -1, 0)}
        body.append(f'<div class="both"><b>{escape(k)}</b><span>{link(side[1])}</span><span>{link(side[-1]) if side[-1] or not side[0] else ""}{("<br>" if side[-1] else "") + "兩面都有：" + link(side[0]) if side[0] else ""}</span></div>')
    rest = f'<details><summary>另外 {len(body) - 10} 件事</summary><div>{"".join(body[10:])}</div></details>' if len(body) > 10 else ""
    k, v = share[0]
    return f'<section id="cause"><div><p class="name">共同的原因</p><h2>「{escape(k)}」同時影響 {len(v)} 家</h2></div><div>{head}{"".join(body[:10])}{rest}</div><p class="sub">方向照各家的因果表往下推。一件事會同時影響好幾家時，這幾家就不是各自獨立的判斷。</p></section>'


def coming(rows):
    ev = sorted(((w, t, x, r) for r in rows for t, x, *_ in m.calls(r.d) for w in [when(t)] if w), key=lambda x: (x[0], x[3].name))
    if not ev:
        return ""
    body = [f'<div class="ev" {r.data}><b>{escape(t)}</b><a href="{r.to}#s7">{escape(r.name)}</a><span>{escape(x)}</span></div>' for _, t, x, r in ev]
    rest = f'<details><summary>後面還有 {len(body) - 12} 條</summary><div>{"".join(body[12:])}</div></details>' if len(body) > 12 else ""
    return f'<section id="next"><div><p class="name">接下來看什麼</p><h2>{len(body)} 條會到期的判斷，最近一條是 {escape(ev[0][1])}的{escape(ev[0][3].name)}</h2></div><div>{"".join(body[:12])}{rest}</div><p class="sub">看到什麼就算錯，寫在各家的「接下來看什麼」。</p></section>'


def lacking(rows):
    full = [r for r in rows if r.stage[0] in ("done", "check")]
    if len(full) < 5:
        return ""
    n = Counter(k for r in full for k, ok in b.needs(r.d) if ok)
    names = [k for k, _ in b.needs(full[0].d)]
    order = sorted(names, key=lambda k: (n[k], names.index(k)))
    body = "".join(f'<span>{ask("還缺 " + k, k)}</span><span class="r"><i style="width:{n[k] / len(full) * 100:.0f}%"></i><b>{n[k]}／{len(full)}</b></span>' for k in order)
    return f'<section id="lack"><div><p class="name">完整度</p><h2>最常沒寫的是「{escape(order[0])}」，{len(full)} 家只有 {n[order[0]]} 家寫了</h2></div><div><div class="miss">{body}</div><p class="sub" style="margin-top:14px">每家該回答的 15 個問題，整頁寫好的 {len(full)} 家裡有幾家寫了。只看有沒有寫，不看寫得好不好。點問題看是哪幾家還缺。</p></div></section>'


def table(rows):
    size = Counter(r.grp for r in rows)
    order = sorted(rows, key=lambda r: (r.grp == "還沒分類", -size[r.grp], r.grp, r.roic is None, -(r.roic or 0)))
    v = lambda x: "–" if x is None else b.pct(x)
    body = "".join(f'<tr {r.data} data-i="{i}" data-roic="{-9 if r.roic is None else round(r.roic, 4)}" data-grow="{-9 if r.grow is None else round(r.grow, 4)}" data-fill="{r.fill}"><td><a href="{r.to}">{escape(r.name)}</a><small>{escape(r.grp if r.grp != "還沒分類" else r.full)}</small></td><td>{escape(r.say)}</td><td data-h="ROIC">{v(r.roic)}</td><td data-h="營收成長">{b.signed(r.grow)}</td><td data-h="現金轉換">{v(r.cash)}</td><td>{r.mark()}{r.stage[1]}<small>{r.fill}／15{escape(r.worry)}</small></td></tr>' for i, r in enumerate(order))
    pick = '<select id="by" aria-label="排序">' + "".join(f'<option value="{k}">{t}</option>' for k, t in (("i", "照產業排"), ("roic", "ROIC 高的在前"), ("grow", "營收成長快的在前"), ("fill", "寫得多的在前"))) + "</select>"
    return f'<section id="all"><div class="find" style="justify-content:space-between"><div><p class="name">清單</p><h2>每家的重點</h2></div>{pick}</div><div class="tbl"><table class="all"><thead><tr><th>公司</th><th>重點</th><th>ROIC</th><th>營收成長</th><th>現金轉換</th><th>做到哪</th></tr></thead><tbody id="list">{body}</tbody></table></div><p class="sub">數字都是近四季。現金轉換是帳面賺 100 元，實際收到幾元現金。</p></section>'


PARTS = (("roic", "比 ROIC", dots), ("grade", "評分", graded), ("pattern", "規律", patterns), ("cause", "共同原因", shared), ("next", "接下來", coming), ("lack", "還缺什麼", lacking), ("all", "每家的重點", table))


def inner(pool):
    """（選單, 內容）"""
    rows = [Row(c) for c in pool]
    got = [(k, t, f(rows)) for k, t, f in PARTS]
    nav = '<a href="#top" style="opacity:1"><b>全部公司</b></a>' + "".join(f'<a href="#{k}">{t}</a>' for k, t, x in got if x) + '<a href="search.html">查數字</a>'
    n = sum(c.d.doc.front.get("status") != "read" for c in pool)
    foot = f'<p class="foot">由 companies/ 裡每一家的 .md 產生，改完跑 scripts/build.py 就會更新。{f"{n} 家是 Agent 填的草稿，作者還沒讀過。" if n else ""}</p>'
    return nav, top(rows) + "".join(x for *_, x in got) + foot


def extra(pool):
    """放在 companies/_local/：打開 index.html 時，把內容換成全部公司。"""
    nav, body = inner(pool)
    js = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
    return f"document.querySelector('.nav div').innerHTML={js(nav)};\ndocument.querySelector('main').innerHTML={js(body)};\n"


def render(pool):
    nav, body = inner(pool)
    return f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>全部公司</title><style>{CSS}{MORE}</style></head><body><nav class="nav" aria-label="章節"><div>{nav}</div></nav><main>{body}</main><div id="tip" role="status"></div>
<script src="companies/_local/overview.js"></script><script>{JS}</script></body></html>
'''


def listing(pool):
    """companies/README.md 裡的表，在 GitHub 上直接看得到。"""
    rows = sorted((Row(c) for c in pool), key=lambda r: (r.grp, r.roic is None, -(r.roic or 0)))
    cell = lambda t: plain(t).replace("|", "／")
    body = [[f"[{r.name}]({r.c.slug}/{r.c.slug}.md)", r.grp, cell(r.say), "–" if r.roic is None else b.pct(r.roic), f"{r.s['grade']}，{r.s['total']} 分" if r.c.rated else "還沒評分", f"{r.fill}／15"] for r in rows]
    return "\n".join([b.BEGIN, "", b.table(["公司", "產業", "重點", "近四季 ROIC", "等級", "寫了幾題"], body), "", b.END])
