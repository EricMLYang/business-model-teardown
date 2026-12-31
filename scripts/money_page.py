"""把 money.py 算好的兩堆錢畫出來。只排版，不算。

一塊錢的顏色照它的脾氣分：藍色是留下的，淺藍是今年花掉、好處以後才來的，灰色是花掉就沒了的或壓在生意裡的；
斜線是不算進分母的，一種是別人先墊、不用付報酬，一種是放著沒在做本業。
"""
import json
import math
from html import escape

import build as b
import money as y
from page import fold, grid, tip, wide

CSS = """
.ctl{display:flex;flex-wrap:wrap;gap:10px 32px;align-items:center;font-size:15px;color:var(--ink2)}.ctl>div{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.ctl span{margin-right:6px}
.ctl button{font:inherit;font-size:15px;line-height:1.4;color:var(--ink);background:none;border:1.5px solid var(--gray);border-radius:8px;padding:5px 13px;cursor:pointer}.ctl button[aria-pressed=true]{background:var(--ink);color:var(--panel);border-color:var(--ink)}
.heap{display:grid;gap:7px}.heap h3{margin:0}.heap>p{margin-bottom:9px}
.hrow{display:grid;grid-template-columns:7.6em minmax(0,1fr);gap:0 14px;align-items:center;font-size:15px;line-height:1.35}.hrow>b{font-weight:600;color:var(--ink2);display:flex;justify-content:space-between;gap:8px;white-space:nowrap}.hrow>b small{font-size:14px;font-weight:500;color:var(--ink3)}.hrow.now>b{color:var(--ink);font-weight:700}.hrow+.hrow.gap{margin-top:12px}
.bar{position:relative;display:flex;height:42px;min-width:0}
.s{container-type:inline-size;flex:none;overflow:hidden;border-right:2px solid transparent;background-clip:padding-box;border-radius:4px;font-size:14px;line-height:17px;transition:width .35s ease}
.s b{display:none;align-content:center;height:100%;white-space:nowrap;padding:0 0 0 7px;font-weight:700}.s b i{display:none;font-style:normal;font-weight:500;font-size:13px}
.over{position:absolute;bottom:-1px;height:5px;background:var(--hot);border-radius:0 0 4px 4px}
.s.keep{background-color:var(--cool);color:var(--on)}.s.later{background-color:color-mix(in srgb,var(--cool) 26%,var(--panel))}.s.bad{background-color:var(--hot);color:var(--on)}
.s.gone{background-color:var(--gray)}.s.gone+.s.gone{background-color:var(--track)}.s.later+.s.gone{background-color:color-mix(in srgb,var(--gray) 62%,var(--panel))}.s.tax{background-color:var(--track)}
.s.slow,.s.own{background-color:var(--ink);color:var(--panel)}.s.slow2{background-color:color-mix(in srgb,var(--ink) 78%,var(--panel));color:var(--panel)}.s.past,.s.debt{background-color:var(--ink3);color:var(--panel)}
.s.fast,.s.rent{background-color:var(--gray)}.s.fast2{background-color:color-mix(in srgb,var(--gray) 62%,var(--panel))}.s.cash{background-color:var(--track)}
.s.pay{background-color:var(--cool);color:var(--on)}.s.pay2{background-color:color-mix(in srgb,var(--cool) 62%,var(--panel));color:var(--on)}
.s.free,.s.idle{background-image:repeating-linear-gradient(135deg,var(--gray) 0 1.5px,transparent 1.5px 7px);box-shadow:inset 0 0 0 1px var(--gray)}.s.free b,.s.idle b{width:max-content;height:auto;margin:3px 0 0 4px;padding:1px 5px 0;background:var(--panel);border-radius:3px}
.s:hover,.s:focus-visible{filter:brightness(1.1)}
.band{position:relative;padding-top:20px;font-size:15px;color:var(--ink2);line-height:1.5}.band u{position:absolute;top:0;height:14px;border:solid var(--ink2);border-width:0 1.5px;background:var(--track);text-decoration:none}.band u i{position:absolute;left:0;top:2px;height:10px;background:var(--cool)}.band u i.neg{background:var(--hot)}.band b{color:var(--ink)}
.key3{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:14.5px;color:var(--ink2);line-height:1.5}.key3 span{display:flex;gap:8px;align-items:center}.key3 i{flex:none;width:26px;height:14px;border-radius:3px}
.alt>div{display:grid;grid-template-columns:18em minmax(0,1fr) 9em;gap:0 22px;align-items:center;padding:9px 0;border-bottom:1px solid var(--line)}.alt>div>b{font-size:16px;font-weight:600;line-height:1.4}.alt small{display:block;font-size:14px;font-weight:400;color:var(--ink2);line-height:1.5}
.alt .r{position:relative;height:16px}.alt .r i{position:absolute;top:1px;height:14px;border-radius:0 4px 4px 0;background:var(--gray)}.alt .me .r i{background:var(--ink)}.alt .r i.neg{border-radius:4px 0 0 4px}.alt .r u{position:absolute;top:-7px;bottom:-7px;border-left:1.5px dashed var(--ink2)}
.alt .v{font-size:16px;font-weight:700;white-space:nowrap}.alt .v small{display:inline;margin-left:8px}
@media(max-width:620px){.hrow{grid-template-columns:minmax(0,1fr);gap:3px 0}.hrow>b{justify-content:flex-start}.hrow>b span{display:none}.band span{padding-left:0!important}.alt>div{grid-template-columns:minmax(0,1fr) auto;gap:6px 14px}.alt>div>b{grid-column:1/-1}}
@media(prefers-reduced-motion:reduce){.s{transition:none}}
""" + "".join(f"@container (min-width:{n / 2:g}em){{.a{n} b{{display:grid}}}}" for n in range(3, 16)) + "".join(f"@container (min-width:{n / 2:g}em){{.h{n} b i.h{{display:block}}}}" for n in range(3, 16)) + "".join(f"@container (min-width:{n / 2:g}em){{.q{n} b i.h{{display:none}}.q{n} b i.q{{display:block}}}}" for n in range(3, 26)) + "\n"


SHORT = {"成本和費用": "成本", "銷售和管理": "銷管", "其他費用": "其他", "研發和其他費用": "其他", "供應商先墊": "供應商", "客戶先付和其他欠的": "客戶先付", "廠房設備": "廠房", "租來的資產": "租來的", "應收帳款": "應收",
         "買公司多付的": "併購", "營運用的現金": "現金", "投資別家": "投資", "以前虧掉的": "虧掉的", "本業收到的": "本業", "多借的": "借的", "用掉以前的現金": "舊現金", "本業燒掉的": "本業", "蓋廠、買設備": "蓋廠", "買別家股票": "買股",
         "買回自家股票": "買回", "留著的現金": "留著"}


def need(name, text):
    """名稱在上、數字在下，要多寬才放得下。單位是半個字，含兩邊的空隙。"""
    return max(3, math.ceil((max(wide(name) * .93, wide(text) * 1.04) + .85) * 2))


def seg(name, text, kind, v, most, what, full=""):
    """一塊錢。名稱放不下就換短的，再放不下只放數字，都放不下就留給滑過去的說明。full 是說明裡比較細的數字。"""
    short = SHORT.get(name, name)
    size = f"a{min(need('', text), 15)} h{min(need(short, text), 15)} q{min(need(name, text), 25)}"
    return f'<span class="s {kind} {size}" style="width:{v / most * 100:.2f}%" data-n="{escape(name)}" {tip(f"{name} {full or text}", what)}><b><i class="h">{escape(short)}</i><i class="q">{escape(name)}</i>{escape(text)}</b></span>'


def bar(parts, most, what=y.WHAT):
    return "".join(seg(n, t, k, v, most, what.get(n, ""), full) for n, t, k, v, full in parts)


# ---------- 兩堆錢，以前和現在 ----------
def state(x, u, mode):
    """一個時間點、一種單位：每一塊的名稱、圖上的數字、顏色、長度、說明裡的數字。"""
    k = 100 / x.rev if mode == "per" else 1
    full = (lambda v: f"{y.coin(v * k)} 元") if mode == "per" else u
    tag = (lambda v: f"{v * k:.0f}" if v * k >= 2.95 else y.coin(v * k)) if mode == "per" else u.num  # 圖上只放整數，細的留給說明
    put = lambda ps: [[p.name, tag(p.v), p.kind, round(p.v * k, 4), full(p.v)] for p in ps]
    if x.press <= 0:
        cap = f"別人先墊的比生意要用的還多，分母是負的（{full(x.press)}），ROIC 算不出來"
    else:
        cap = f"分母 {full(x.press)}，一年{'賺回' if x.nop >= 0 else '虧掉'} {full(abs(x.nop))}：ROIC {b.pct(x.nop / x.press)}"
    return dict(take=put(x.take), src=put(x.src), use=put(x.use), rev=round(x.rev * k, 4), free=round(x.free * k, 4), press=round(x.press * k, 4), nop=round(x.nop * k, 4), cap=cap)


def most(*xs):
    """兩個時間點、三條長條共用一個刻度，藍色和分母才比得出來。"""
    return max(max(sum(p[3] for p in x[k]) for k in ("take", "src", "use")) for x in xs)


def band(x, top):
    left = x["free"] / top * 100
    if x["press"] <= 0:
        return f'<div class="band" style="padding-top:2px"><span>{escape(x["cap"])}</span></div>'
    wide_ = min(abs(x["nop"]) / x["press"] * 100, (100 - left) / (x["press"] / top * 100) * 100)
    return f'<div class="band"><u style="left:{left:.2f}%;width:{x["press"] / top * 100:.2f}%"><i{" class=neg" if x["nop"] < 0 else ""} style="width:{wide_:.2f}%"></i></u><span style="display:block;padding-left:{min(left, 45):.2f}%"><b>{escape(x["cap"])}</b></span></div>'


def over(x, top):
    """花得比收的多的那一段。"""
    more = sum(p[3] for p in x["take"]) - x["rev"]
    return f'<u class="over" style="left:{x["rev"] / top * 100:.2f}%;width:{more / top * 100:.2f}%"></u>' if x["nop"] < 0 and more > 0 else ""


def rows(which, x, top, name, now):
    c = " now" if now else ""
    if which == "take":
        return f'<div class="hrow{c}"><b>{escape(name)}</b><div class="bar">{bar(x["take"], top)}{over(x, top)}</div></div>'
    return (f'<div class="hrow{c}{" gap" if now else ""}"><b>{escape(name)}<small>誰出的</small></b><div class="bar">{bar(x["src"], top)}</div></div>'
            f'<div class="hrow{c}"><b><span></span><small>變成什麼</small></b><div class="bar">{bar(x["use"], top)}</div></div>'
            f'<div class="hrow{c}"><b></b>{band(x, top)}</div>')


JS = """
{const D=JSON.parse(document.getElementById('md').textContent),q=i=>document.getElementById(i),E=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'),W=t=>[...t].reduce((a,c)=>a+(c.codePointAt(0)>0x2E80?1:.58),0),N=(n,t)=>Math.max(3,Math.ceil((Math.max(W(n)*.93,W(t)*1.04)+.85)*2-1e-9));
let Y=0,U='per';const R=matchMedia('(prefers-reduced-motion:reduce)');
const bar=(ps,m)=>ps.map(([n,t,k,v,f])=>{const h=D.h[n]||n;return`<span class="s ${k} a${Math.min(N('',t),15)} h${Math.min(N(h,t),15)} q${Math.min(N(n,t),25)}" style="width:${(v/m*100).toFixed(2)}%" data-n="${E(n)}" tabindex="0" data-tip="${E(n+' '+f+'|'+(D.w[n]||''))}"><b><i class="h">${E(h)}</i><i class="q">${E(n)}</i>${E(t)}</b></span>`}).join('');
const over=(x,m)=>{const o=sum(x.take)-x.rev;return x.nop<0&&o>0?`<u class="over" style="left:${(x.rev/m*100).toFixed(2)}%;width:${(o/m*100).toFixed(2)}%"></u>`:''};
const band=(x,m)=>{const l=x.free/m*100;if(x.press<=0)return`<div class="band" style="padding-top:2px"><span>${E(x.cap)}</span></div>`;const w=Math.min(Math.abs(x.nop)/x.press*100,(100-l)/(x.press/m*100)*100);return`<div class="band"><u style="left:${l.toFixed(2)}%;width:${(x.press/m*100).toFixed(2)}%"><i${x.nop<0?' class=neg':''} style="width:${w.toFixed(2)}%"></i></u><span style="display:block;padding-left:${Math.min(l,45).toFixed(2)}%"><b>${E(x.cap)}</b></span></div>`};
const row=(k,x,m,n,w)=>{const c=w?' now':'';return k==='take'?`<div class="hrow${c}"><b>${E(n)}</b><div class="bar">${bar(x.take,m)}${over(x,m)}</div></div>`:`<div class="hrow${c}${w?' gap':''}"><b>${E(n)}<small>誰出的</small></b><div class="bar">${bar(x.src,m)}</div></div><div class="hrow${c}"><b><span></span><small>變成什麼</small></b><div class="bar">${bar(x.use,m)}</div></div><div class="hrow${c}"><b></b>${band(x,m)}</div>`};
const sum=a=>a.reduce((t,p)=>t+p[3],0),top=(...x)=>Math.max(...x.flatMap(o=>[sum(o.take),sum(o.src),sum(o.use)]));
const draw=()=>{const a=D.x[Y],z=D.x[D.x.length-1],p=a[U],n=z[U],m=top(p,n),old={};for(const b of ['mt','mp'])[...q(b).querySelectorAll('.bar')].forEach((e,i)=>e.querySelectorAll('.s').forEach(s=>old[b+i+s.dataset.n]=s.style.width));
q('mt').innerHTML=row('take',p,m,a.l,0)+row('take',n,m,z.l,1);q('mp').innerHTML=row('pile',p,m,a.l,0)+row('pile',n,m,z.l,1);q('m1').textContent=a.s[U][0]+'。';q('m2').textContent=a.s[U][1]+'。';q('m3').textContent=U==='per'?a.s.per[2]:a.s.per[2].split('：')[0]+'。'+a.s.amt[2];
if(!R.matches)for(const b of ['mt','mp'])[...q(b).querySelectorAll('.bar')].forEach((e,i)=>e.querySelectorAll('.s').forEach(s=>{const w=s.style.width;s.style.transition='none';s.style.width=old[b+i+s.dataset.n]||'0%';s.offsetWidth;s.style.transition='';s.style.width=w}));
document.querySelectorAll('[data-y]').forEach(e=>e.setAttribute('aria-pressed',+e.dataset.y===Y));document.querySelectorAll('[data-u]').forEach(e=>e.setAttribute('aria-pressed',e.dataset.u===U))};
document.querySelectorAll('[data-y]').forEach(e=>e.addEventListener('click',()=>{Y=+e.dataset.y;draw()}));document.querySelectorAll('[data-u]').forEach(e=>e.addEventListener('click',()=>{U=e.dataset.u;draw()}))}
"""


def piles(d):
    """第一張：兩堆錢，以前和現在。回傳 (卡片, 網頁程式)。"""
    xs = y.looks(d)
    if not xs:
        return "", ""
    z, u = xs[-1], d.u
    data = [dict(l=x.label, per=state(x, u, "per"), amt=state(x, u, "amt")) for x in xs]
    lost = any(x.nop < 0 for x in xs)
    key = ('<div><div class="key3"><span><i class="s keep"></i>留下的</span><span><i class="s later"></i>今年花掉，好處以後才來</span><span><i class="s own"></i>算進分母的</span>'
           '<span><i class="s free"></i>不算進分母的：左邊是別人先墊、不用付報酬，右邊是放著沒在做本業</span>' + ('<span><i style="background:var(--hot);height:5px"></i>花得比收的多</span>' if lost else "")
           + '</div><p class="sub" style="margin-top:8px">「誰出的」和「變成什麼」一樣長，因為是同一筆錢從兩邊看。點一下任何一塊，看它是什麼錢。分母用期初和期末的平均，跟 ROIC 的算法一樣；兩個月營收的現金當成營運用。</p></div>')
    now = data[-1]["per"]
    if len(xs) == 1:
        top = most(now)
        say = f"每收 100 元，留下 {y.coin(z.nop / z.rev * 100)} 元，壓著 {y.coin(z.press / z.rev * 100)} 元"
        return f'''<section id="money"><div><p class="name">先看錢</p><h2>{escape(say)}</h2></div>
<div class="heap"><h3>分子：一年收進來的錢，分給誰</h3>{rows("take", now, top, z.label, True)}</div><div class="heap"><h3>分母：一直壓在裡面的錢，誰出的、變成了什麼</h3>{rows("pile", now, top, z.label, True)}</div>{key}{other(d)}</section>''', ""
    for x, o in zip(xs[:-1], data):
        o["s"] = y.tell(x, z, u)
    a, top = data[0], most(data[0]["per"], now)
    years = "".join(f'<button type="button" data-y="{i}" aria-pressed="{"true" if i == 0 else "false"}">{escape(o["l"])}</button>' for i, o in enumerate(data[:-1]))
    names = {p[0] for o in data for m in ("per", "amt") for k in ("take", "src", "use") for p in o[m][k]}
    pack = json.dumps(dict(x=data, w={n: y.WHAT.get(n, "") for n in sorted(names)}, h={n: SHORT[n] for n in sorted(names) if n in SHORT}), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    parts = [("分子", "take"), ("誰出的", "src"), ("變成什麼", "use")]
    table = "".join(f"<h4>{t}（每收 100 元）</h4>" + grid([{"": n, **{x.label: next((p[1] for p in o["per"][k] if p[0] == n), "–") for x, o in zip(xs, data)}} for n in dict.fromkeys(p[0] for o in data for p in o["per"][k])], "nums") for t, k in parts)
    return f'''<section id="money"><div><p class="name">先看錢：兩堆錢，以前和現在差在哪</p><h2 id="m3">{escape(a["s"]["per"][2])}</h2></div>
<div class="ctl"><div role="group" aria-label="拿哪一年比"><span>拿哪一年跟{escape(z.label)}比</span>{years}</div><div role="group" aria-label="單位"><span>單位</span><button type="button" data-u="per" aria-pressed="true">每收 100 元</button><button type="button" data-u="amt" aria-pressed="false">實際金額</button></div></div>
<div class="heap"><h3>分子：一年收進來的錢，分給誰</h3><p class="read" id="m1">{escape(a["s"]["per"][0])}。</p><div id="mt" class="heap">{rows("take", a["per"], top, a["l"], False)}{rows("take", now, top, z.label, True)}</div></div>
<div class="heap"><h3>分母：一直壓在裡面的錢，誰出的、變成了什麼</h3><p class="read" id="m2">{escape(a["s"]["per"][1])}。</p><div id="mp" class="heap">{rows("pile", a["per"], top, a["l"], False)}{rows("pile", now, top, z.label, True)}</div></div>
{key}{other(d)}<div>{fold("每一塊、每一年的數字", table)}</div></section><script type="application/json" id="md">{pack}</script>''', JS


# ---------- 同一筆錢，換一個地方算 ----------
def other(d):
    year, xs = y.views(d)
    if len(xs) < 2:
        return ""
    base = xs[0][1]
    vals = [x[1] for x in xs]
    cap = max(abs(base) * 2.6, .05)
    clip = lambda v: max(-cap, min(cap, v))
    lo, hi = min(0, *map(clip, vals)), max(0, *map(clip, vals))
    k = 100 / ((hi - lo) or 1)
    zero, line = -lo * k, (clip(base) - lo) * k
    out = ""
    for i, (n, v, dx, why) in enumerate(xs):
        w, left = abs(clip(v)) * k, zero if v >= 0 else zero - abs(clip(v)) * k
        diff = f'<small>{"多" if dx > 0 else "少"} {y.point(dx)} 點</small>' if i else ""
        more = "…" if abs(v) > cap else ""
        out += (f'<div class="{"" if i else "me"}"><b>{escape(n)}<small>{escape(why)}</small></b><div class="r"><i class="{"neg" if v < 0 else ""}" style="left:{left:.2f}%;width:{max(w, .4):.2f}%"></i>'
                f'{f"""<u style="left:{line:.2f}%"></u>""" if i else ""}</div><span class="v">{b.pct(v)}{more}{diff}</span></div>')
    far = max(xs[1:], key=lambda x: abs(x[2]))
    say = f"同一筆錢，算在分子還是分母、算不算進來，ROIC 就不一樣。這一家差最多的是「{far[0]}」：{b.pct(base)} 變成 {b.pct(far[1])}。"
    return f'<div><h3>同一筆錢，換一個地方算（{escape(year)}）</h3><p class="read" style="margin-bottom:10px">{escape(say)}</p><div class="alt">{out}</div></div>'


# ---------- 這幾年的現金從哪來、去哪了 ----------
def cash(d):
    f = y.flows(d)
    if not f:
        return ""
    u, whole = d.u, f["whole"]
    put = lambda ps: "".join(seg(p.name, y.coin(p.v / whole * 100), p.kind, p.v, whole, f"{u(p.v)}。{y.FLOW.get(p.name, '')}") for p in ps)
    a, z = f["years"]
    if f["ocf"] <= 0:
        say = f"這幾年本業付出去的現金比收到的多 {u(-f['ocf'])}，靠借錢或股東補。"
    else:  # 幾元再投入、幾元還股東，已經寫在卡片的標題
        say = "再放進生意的，是蓋廠、買設備、買公司、買股票；還給股東的，是股利和買回股票。" + ("兩邊加起來超過 100 元，不夠的靠借錢、舊的現金或發新股。" if f["put"] + f["back"] > f["ocf"] * 1.03 else "")
    lack = f'<p class="sub" style="margin-top:8px">公司沒有單獨公布，或原始數字還沒有的：{"、".join(f["lack"])}。金額會落在「其他」。</p>' if f["lack"] else ""
    return f'''<div><h3>{escape(a)} 到 {escape(z)} 年，現金從哪裡來、去了哪裡</h3><p class="read" style="margin-bottom:14px">{escape(say)}</p><div class="heap">
<div class="hrow"><b>從哪裡來</b><div class="bar">{put(f["src"])}</div></div><div class="hrow"><b>去了哪裡</b><div class="bar">{put(f["use"])}</div></div></div>
<p class="sub" style="margin-top:10px">{f["n"]} 年加起來是 {escape(u(whole))}，把它當成 100 元。藍色是本業收到的，和還給股東的。</p>{lack}</div>'''
