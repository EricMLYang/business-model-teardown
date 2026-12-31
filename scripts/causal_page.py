"""把 causal.py 和 review.py 算好的結果排成公司頁「因果和推論」的圖和表。只排版，不算。

  how    錢是怎麼來的：因果圖、哪一件事影響最大、自己動動看
  after  推下去會怎樣：壞一年跟一直壞、三種情境、到時候兩堆錢長怎樣
  doubt  哪裡可能看錯：先弄清楚哪一件、別種解釋、五項審核
  watch  要盯的變數
"""
import json
from html import escape
from itertools import combinations

import build as b
import review
from causal import OTHER, SELF, code, points, show
from money import coin, looks
from page import fold, grid, inl, legend, paras, tag, tip, wide

CSS = """
.cmap{overflow-x:auto;margin:0 -4px;padding:4px}.cmap svg{min-width:860px}
.cmap .e{stroke:var(--gray2);fill:none;transition:opacity .12s}.cmap .nd{cursor:pointer;outline:none}
.cmap .nd rect{fill:var(--panel);stroke:var(--gray2);stroke-width:1.5}.cmap .nd.own rect{stroke:var(--ink);stroke-width:2.5}.cmap .nd.mid rect{fill:var(--bg);stroke:none}
.cmap .nd.end rect{fill:var(--ink);stroke:none}.cmap .nd.end text{fill:var(--panel)}.cmap .nd .v{font-weight:400}
.cmap .nd:focus-visible rect,.cmap .nd.pick rect{stroke:var(--cool);stroke-width:3.5}
.cmap.has .e:not(.on),.cmap.has .nd:not(.on),.cmap.has .g:not(.on){opacity:.16}.cmap.has .e.on{stroke:var(--ink)}
.info{background:var(--bg);border-radius:10px;padding:16px 20px;font-size:16px;color:var(--ink2);min-height:7.4em}.info:empty{display:none}.info b{color:var(--ink)}.info p+p{margin-top:4px}
.tor{display:grid;grid-template-columns:16em 1fr 9.5em;gap:2px 22px;align-items:center;padding:11px 0;border-bottom:1px solid var(--line)}
.tor>b{font-size:16.5px;line-height:1.4}.tor>b small{display:block;font-size:14px;font-weight:400;color:var(--ink2);line-height:1.5}.tor>span{font-size:14.5px;color:var(--ink2);line-height:1.5}.tor .div{margin:4px 4.6em}
.tor .div b{font-size:15px}
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:24px 30px}.trio h4{margin:0 0 6px;font-size:16.5px}.trio p{font-size:15px;line-height:1.6;color:var(--ink2)}
.trio .n{font-size:30px;font-weight:700;line-height:1.3;color:var(--ink)}.trio .n small{font-size:15px;font-weight:500;color:var(--ink3);margin-left:6px}
.trio>div{border-top:3px solid var(--c,var(--gray));padding-top:12px}
.duo{display:grid;grid-template-columns:1.15fr 1fr;gap:28px 44px;align-items:center}
.knobs{display:grid;grid-template-columns:1fr 1fr;gap:14px 40px}.knob{display:grid;grid-template-columns:1fr auto;gap:0 12px;font-size:15.5px;align-items:baseline}
.knob output{display:block;font-weight:700}.knob input,.knob small{grid-column:1/-1}.knob small{display:flex;justify-content:space-between;color:var(--ink3);font-size:13.5px;line-height:1.3}
.try .btns{display:flex;flex-wrap:wrap;gap:8px}.try .btns button[aria-pressed=true]{background:var(--ink);color:var(--panel);border-color:var(--ink)}
.res{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;font-size:15px;color:var(--ink2);line-height:1.5}.res b{display:block;font-size:28px;line-height:1.25;color:var(--ink)}
.eye td:nth-child(-n+2){white-space:nowrap}
.fut{display:grid;gap:0}.fut>div{display:grid;grid-template-columns:4.5em minmax(0,1fr) 6.5em;gap:0 20px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line);font-size:15.5px}.fut>div>b{font-size:16.5px}.fut .r{display:grid;gap:3px}.fut .r span{display:flex;align-items:center;gap:8px;font-size:14.5px;line-height:16px;white-space:nowrap}.fut .r i{height:13px;border-radius:0 4px 4px 0;min-width:2px}.fut .v{text-align:right;font-weight:700;font-size:17px}
.fun{display:grid;gap:0}.fun>div{display:grid;grid-template-columns:15em minmax(0,1fr) 8.6em 17em;gap:2px 20px;align-items:center;padding:11px 0;border-bottom:1px solid var(--line);font-size:15px;line-height:1.5}.fun b{font-size:16px;font-weight:600;line-height:1.45}.fun .r{position:relative;height:18px}.fun .r i{position:absolute;top:2px;height:14px;border-radius:4px;background:var(--gray)}.fun .now .r i{background:var(--ink)}.fun .r::before{content:"";position:absolute;left:50%;top:-13px;bottom:-13px;border-left:1.5px dashed var(--ink2)}.fun b small{display:block;font-size:14px;font-weight:400;color:var(--ink2)}.fun .v{font-weight:700;white-space:nowrap}.fun p{color:var(--ink2);font-size:14.5px;line-height:1.55}
.use{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 32px}.use>div{border-top:3px solid var(--ink);padding-top:10px}.use>div.no{border-top-color:var(--gray)}.use span{font-size:15px;color:var(--ink2)}.use b{display:block;font-size:21px;line-height:1.4}.use .no b{color:var(--ink2)}.use p{font-size:15px;color:var(--ink2);line-height:1.6;margin-top:4px}
.look{border-collapse:separate;border-spacing:3px;font-size:16px}.look th{font-weight:600;font-size:15px;text-align:center;padding:6px 14px;border:0;color:var(--ink)}.look tbody th,.look thead tr:last-child th:first-child{text-align:left;padding-left:0}.look th small{display:block;font-size:13.5px;font-weight:400;color:var(--ink2)}.look td{text-align:center;vertical-align:middle;padding:10px 20px;border:0;border-radius:6px;min-width:7.5em;font-weight:600}.look td{white-space:nowrap}.look td.me{box-shadow:inset 0 0 0 2px var(--ink)}.look thead td{min-width:0}
.ver{display:grid;gap:0}.ver>div{display:grid;grid-template-columns:3.4em 8em minmax(0,1fr);gap:2px 16px;align-items:baseline;padding:11px 0;border-bottom:1px solid var(--line);font-size:16px}.ver em{font-style:normal;font-size:14px;font-weight:600;text-align:center;border-radius:6px;padding:2px 0;background:var(--track);color:var(--ink2)}.ver em.no{background:none;box-shadow:inset 0 0 0 1.5px var(--hot);color:var(--ink)}.ver p{color:var(--ink2);font-size:15.5px;line-height:1.6}
@media(max-width:900px){.fun>div{grid-template-columns:minmax(0,1fr) 8.6em}.fun>div>b,.fun p{grid-column:1/-1}.fun .r::before{top:-1px;bottom:-1px}.tor{grid-template-columns:1fr}.tor .div{margin:4px 4.4em}.trio,.duo,.knobs{grid-template-columns:1fr}.cmap svg{min-width:820px}}
@media(max-width:620px){.use{grid-template-columns:1fr;gap:16px}.look td{min-width:0;padding:9px 8px;font-size:14.5px}.look th{padding:5px 6px;font-size:14px}.ver>div{grid-template-columns:3.4em 1fr}.ver>div>p{grid-column:1/-1}.res{grid-template-columns:1fr 1fr}.knobs{gap:16px}}
"""
HOT, COOL, GRAY, INK = "var(--hot)", "var(--cool)", "var(--gray2)", "var(--ink)"
DASH = {"代理變數": "8 5", "假設": "2 5"}
FAT, CLS = ' font-weight="700"', ' class="v"'


# ---------- 因果圖 ----------
def layers(m):
    """每個方塊放第幾欄：離 ROIC 幾步。繞回來的線（圈）不算步數。"""
    end = len(m.vars)
    links = [(e["a"], e["z"], e) for e in sorted(m.edges, key=lambda e: e["lag"])]
    links += [(m.at[k], end, dict(a=m.at[k], z=end, lag=0, sign=s, size=None, proof=SELF)) for k, s in (("營業利益", 1), ("投入資本", -1))]
    nxt, back, keep = {}, [], []

    def reach(a, z):
        todo, seen = [a], set()
        while todo:
            x = todo.pop()
            if x == z:
                return True
            if x not in seen:
                seen.add(x)
                todo += nxt.get(x, [])
        return False

    for a, z, e in links:
        if reach(z, a):
            back.append(e)
        else:
            nxt.setdefault(a, []).append(z)
            keep.append(e)
    rank = {}

    def deep(i):
        if i not in rank:
            rank[i] = 0 if i == end else 1 + max([deep(z) for z in nxt.get(i, [])], default=0)
        return rank[i]

    for i in range(end + 1):
        deep(i)
    top = max(rank.values())
    return {i: top - r for i, r in rank.items()}, keep, back, end


W = 1024


def width(n):
    """幾欄就多寬：方塊的寬度，和每一欄隔多遠。"""
    bw = min(150, (W - 20 - (n - 1) * 34) / n)
    return bw, (W - 20 - bw) / max(n - 1, 1)


def label(m, i, end, bw):
    """方塊裡的字：名稱一或兩行，下面是現在的數字；太窄就把單位放到下一行，不把字縮到看不清楚。"""
    v = m.vars[i] if i != end else None
    name, now = (v.name, show(m.Z[i], v.unit)) if v else ("ROIC", show(m.base["ROIC"][0], "%"))
    mark, room = "　↻" if v and v.stock else "", bw - 10
    parts = [name] if len(name) <= (9 if bw > 128 else 7) else cut(name, 2)
    fit = lambda ps: min(15, room / max(max(wide(x) for x in ps), 1))
    while fit(parts) < 11.5 and len(parts) < 3:
        parts = cut(name, len(parts) + 1)
    vals, vs = [now + mark], min(13.5, room / wide(now + mark))
    if vs < 12 and " " in now:
        num, unit = now.split(" ", 1)
        vals = [num, unit + mark]
        vs = min(13.5, room / max(wide(x) for x in vals))
    return dict(v=v, name=name, now=now, parts=parts, size=fit(parts),
                vals=vals, vs=vs, h=(54, 66, 84)[len(parts) - 1] + 16 * (len(vals) - 1))


def place(m):
    """排好每個方塊的位置。長的線中間插看不見的點，才繞得過別的方塊。"""
    col, keep, back, end = layers(m)
    n = max(col.values()) + 1
    cols, way = [[] for _ in range(n)], []
    for i in sorted(col):
        cols[col[i]].append(i)
    for k, e in enumerate(keep):
        path = [e["a"]] + [("d", k, c) for c in range(col[e["a"]] + 1, col[e["z"]])] + [e["z"]]
        for c, p in enumerate(path[1:-1], col[e["a"]] + 1):
            cols[c].append(p)
        way.append(path)
    left, right = {}, {}
    for path in way:
        for a, z in zip(path, path[1:]):
            right.setdefault(a, []).append(z)
            left.setdefault(z, []).append(a)
    bw = width(n)[0]
    tall = lambda x: 26 if isinstance(x, tuple) else max(74, label(m, x, end, bw)["h"] + 8)
    y = {}
    for c in cols:
        h = 0
        for x in c:
            y[x] = h + tall(x) / 2
            h += tall(x)
        for x in c:
            y[x] -= h / 2

    def cross():
        t = 0
        for c in range(n - 1):
            es = [(y[a], y[z]) for a in cols[c] for z in right.get(a, [])]
            t += sum((p[0] - q[0]) * (p[1] - q[1]) < 0 for i, p in enumerate(es) for q in es[i + 1:])
        return t

    def settle(c, want):
        """照想要的高度排，不重疊，順序不變。"""
        c.sort(key=lambda x: want[x])
        pos, blocks = [], []
        for x in c:
            blocks.append([[x], want[x], tall(x)])
            while len(blocks) > 1 and blocks[-2][1] + blocks[-2][2] / 2 > blocks[-1][1] - blocks[-1][2] / 2:
                (xs2, c2, h2), (xs1, c1, h1) = blocks.pop(), blocks.pop()
                h = h1 + h2
                mid = (c1 * h1 + c2 * h2) / h
                blocks.append([xs1 + xs2, mid, h])
        for xs, mid, h in blocks:
            t = mid - h / 2
            for x in xs:
                y[x] = t + tall(x) / 2
                t += tall(x)
        return pos

    best = None
    for k in range(24):
        for c in (cols if k % 2 else cols[::-1]):
            want = {}
            for x in c:
                near = (left if k % 2 else right).get(x, []) + ((left.get(x, []) + right.get(x, [])) if k > 11 else [])
                want[x] = sum(y[z] for z in near) / len(near) if near else y[x]
            settle(c, want)
        now = (cross(), sum(abs(y[a] - y[z]) for a in right for z in right[a]))
        if best is None or now < best[0]:
            best = (now, dict(y))
    return cols, best[1], way, keep, back, end


def cut(name, n):
    """名稱太長就分成兩行或三行，每一行差不多寬；數字和英文不從中間切開。"""
    ok = [i for i in range(1, len(name)) if not (name[i - 1].isascii() and name[i].isascii() and name[i - 1] != " " and name[i] != " ")]
    ways = [[name[a:b].strip() for a, b in zip((0, *at), (*at, len(name)))] for at in combinations(ok, n - 1)]
    ways = [w for w in ways if all(w)]
    return min(ways, key=lambda w: (max(wide(x) for x in w), abs(wide(w[0]) - wide(w[-1])))) if ways else [name]


def draw(m):
    cols, y, way, keep, back, end = place(m)
    bw, gap = width(len(cols))
    X = {x: 10 + c * gap for c, xs in enumerate(cols) for x in xs}
    text = {x: label(m, x, end, bw) for c in cols for x in c if not isinstance(x, tuple)}
    half = lambda x: max(68, text[x]["h"]) / 2 if x in text else 34
    lo = min(y[x] - half(x) for c in cols for x in c)
    Y = {x: y[x] - lo + 8 for x in y}
    H = max(Y[x] + half(x) for x in text) + 8
    big = max([e["size"] for e in keep + back if e["size"]] + [1e-12])
    thick = lambda e: 2 if e["size"] is None else 1.4 + 5.6 * e["size"] / big
    outs, ins = {}, {}
    for k, p in enumerate(way):
        outs.setdefault(p[0], []).append((Y[p[1]], k))
        ins.setdefault(p[-1], []).append((Y[p[-2]], k))
    port = {}
    for d, side in ((outs, 0), (ins, 1)):
        for x, es in d.items():
            es.sort()
            step = min(12, 40 / len(es))
            for i, (_, k) in enumerate(es):
                port[k, side] = Y[x] + (i - (len(es) - 1) / 2) * step
    line, mark = [], []
    minus = lambda x, y0, at: f'<g class="g" {at}><circle cx="{x:.0f}" cy="{y0:.0f}" r="8.5" fill="var(--panel)" stroke="var(--gray2)" stroke-width="1.3"/><text x="{x:.0f}" y="{y0 + 5:.0f}" font-size="15" font-weight="700" text-anchor="middle">−</text></g>'
    late = lambda e: f"晚 {e['lag']} {m.era}" if e["lag"] else ""
    for k, (e, p) in enumerate(zip(keep, way)):
        pts = [(X[p[0]] + bw, port[k, 0])] + [q for x in p[1:-1] for q in ((X[x] + 6, Y[x]), (X[x] + bw - 6, Y[x]))] + [(X[p[-1]] - 5, port[k, 1])]
        s = f"M{pts[0][0]:.0f} {pts[0][1]:.0f}"
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            h = (x2 - x1) / 2
            s += f"C{x1 + h:.0f} {y1:.0f} {x2 - h:.0f} {y2:.0f} {x2:.0f} {y2:.0f}"
        dash = DASH.get(e["proof"])
        at = f'data-a="{e["a"]}" data-z="{e["z"]}"'
        line.append(f'<path class="e" {at} d="{s}" stroke-width="{thick(e):.1f}"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""} marker-end="url(#ar)"/>')
        if e["sign"] < 0:
            mark.append(minus(pts[-1][0] - 17, pts[-1][1], at))
        if e["lag"]:
            (x1, y1), (x2, y2) = pts[0], pts[1]
            word = late(e).replace(" ", "\u2009")
            long, cx, cy = wide(word) * 11.5, (x1 + x2) / 2, (y1 + y2) / 2 - 7
            mark.append(f'<g class="g" {at}><rect x="{cx - long / 2:.1f}" y="{cy - 11:.0f}" width="{long:.1f}" height="14" rx="3" fill="var(--panel)"/><text x="{cx:.0f}" y="{cy:.0f}" font-size="11.5" text-anchor="middle" style="fill:var(--ink2)">{word}</text></g>')
    low = H
    for i, e in enumerate(back):  # 繞回來的線從下面走
        side = 13 + i * 6
        x1, y1, x2, y2 = X[e["a"]] + bw, Y[e["a"]] + 14, X[e["z"]], Y[e["z"]] + 14
        low = max(low, H + 26 + i * 24)
        at, dash, q = f'data-a="{e["a"]}" data-z="{e["z"]}"', DASH.get(e["proof"]), H + 14 + i * 24
        r = 9
        d = f"M{x1:.0f} {y1:.0f}H{x1 + side - r:.0f}Q{x1 + side:.0f} {y1:.0f} {x1 + side:.0f} {y1 + r:.0f}V{q - r:.0f}Q{x1 + side:.0f} {q:.0f} {x1 + side - r:.0f} {q:.0f}H{x2 - side + r - 4:.0f}Q{x2 - side - 4:.0f} {q:.0f} {x2 - side - 4:.0f} {q - r:.0f}V{y2 + r:.0f}Q{x2 - side - 4:.0f} {y2:.0f} {x2 - side + r - 4:.0f} {y2:.0f}H{x2 - 5:.0f}"
        line.append(f'<path class="e" {at} d="{d}" stroke-width="{thick(e):.1f}"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""} marker-end="url(#ar)"/>')
        mark.append(f'<g class="g" {at}><text x="{(x1 + x2) / 2:.0f}" y="{q - 6:.0f}" font-size="12.5" text-anchor="middle" style="fill:var(--ink2);paint-order:stroke;stroke:var(--panel);stroke-width:4px">繞回來{"，" + late(e) if e["lag"] else ""}</text></g>')
        if e["sign"] < 0:
            mark.append(minus(x2 - 17, y2, at))
    box = []
    for i in [x for c in cols for x in c if not isinstance(x, tuple)]:
        L = text[i]
        v, name, now, h = L["v"], L["name"], L["now"], L["h"]
        kind = "end" if not v or v.name in ("營收", "營業利益", "投入資本") else "mid" if v.tree else "own" if v.who == "公司決定" else "out"
        at = lambda y0, size, cls, x: f'<text{cls} x="{X[i] + bw / 2:.0f}" y="{y0:.0f}" font-size="{size:.1f}" text-anchor="middle"{"" if cls else FAT}>{escape(x)}</text>'
        t = "".join(at(Y[i] - h / 2 + 21 + j * 18, L["size"], "", x) for j, x in enumerate(L["parts"]))
        t += "".join(at(Y[i] + h / 2 - 10 - (len(L["vals"]) - 1 - j) * 16, L["vs"], CLS, x) for j, x in enumerate(L["vals"]))
        box.append(f'<g class="nd {kind}" data-i="{i}" tabindex="0" role="button" aria-label="{escape(name)}，{escape(now)}"><rect x="{X[i]:.0f}" y="{Y[i] - h / 2:.0f}" width="{bw:.0f}" height="{h}" rx="9"/>{t}</g>')
    svg = f'<svg viewBox="0 0 {W} {low + 6:.0f}" role="group" aria-label="因果圖，每一條也列在下面的表"><defs><marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--gray2)"/></marker></defs>{"".join(line + box + mark)}</svg>'
    keys = '<p class="sub">粗框是公司自己決定的，細框是外面決定的，灰底是算出來的，↻ 會一年一年累積。線愈粗，對 ROIC 影響愈大；實線有直接證據或本來就是算式，長虛線是代理變數，點線是假設；線上有 − 的，一個變多、另一個變少。</p>'
    return svg, keys, end


def info(m, end):
    """點方塊時出現的說明。"""
    out, eff = [], {r["v"].i: r for r in m.tornado}
    for v in m.vars:
        t = f"<p><b>{escape(v.name)}</b>　現在 {escape(show(m.Z[v.i], v.unit))}　{tag(v.proof if v.proof != SELF else '算式')}</p>"
        if v.tree:
            t += f"<p>怎麼算：{escape(v.rule)}</p>"
        else:
            r = eff.get(v.i)
            t += f"<p>{escape(v.who)}。" + (f"往壞 {escape(show(v.bad, v.unit))}，往好 {escape(show(v.good, v.unit))}；單獨變動，{m.what()}差 {m.gap(r['bad'])} 到 {m.gap(r['good'])}。" if r else "這裡固定不動。") + "</p>"
        out.append(t + (f"<p>{inl(v.why)}</p>" if v.why else ""))
    out.append(f"<p><b>ROIC</b>　現在 {show(m.base['ROIC'][0], '%')}</p><p>稅後營業利益 ÷ 平均投入資本。</p>")
    return out


# ---------- 線圖 ----------
def space(lines, room):
    """線的尾巴要留多寬，才放得下名稱和數字。"""
    return max(room, round(26 + 13.5 * max(wide(x) for name, _, _, _, end in lines for x in (name, end))))


def spot(ways, y, long, right, low):
    """底線的字放哪裡：沿著底線由左往右，上面優先，找第一個不碰到線的位置；都會碰到就挑最空的。"""
    def free(x, top):
        gap = 99
        for way in ways:
            for (x0, y0), (x1, y1) in zip(way, way[1:]):
                a, z = max(x, x0), min(x + long, x1)
                if a <= z:
                    ys = [y0 + (y1 - y0) * (q - x0) / ((x1 - x0) or 1) for q in (a, z)]
                    gap = min(gap, max(min(ys) - top - 14, top - max(ys)))
        return gap
    tops = [t for t in (y - 18, y + 4) if t > 0 and t + 14 < low]
    all_ = [(x, t) for x in range(10, max(11, round(right - long)), 8) for t in tops] or [(10, y - 18)]
    return next((c for c in all_ if free(*c) >= 4), None) or max(all_, key=lambda c: free(*c))


def curve(lines, n, era, fmt, w=340, h=210, room=92, span=None, floor=None, avoid=()):
    """lines：[(名稱, 每期的數字, 顏色, 虛線, 尾巴的字)]。名稱直接寫在線的尾巴。avoid 是底線的字也要避開的線。"""
    room = space(lines, room)
    vals = [v for _, ys, *_ in lines for v in ys if v is not None] + ([floor[0]] if floor else [])
    lo, hi = span or (min(vals), max(vals))
    pad = (hi - lo or abs(hi) or 1) * .08
    lo, hi = lo - pad, hi + pad
    X, Y = lambda t: 8 + t * (w - room - 8) / n, lambda v: 12 + (hi - v) / (hi - lo) * (h - 40)
    out = [f'<path d="M8 {h - 26}H{w - room}" stroke="var(--gray)"/>']
    out += [f'<text x="{X(t):.0f}" y="{h - 9}" font-size="12.5" text-anchor="{"start" if t == 0 else "middle"}" style="fill:var(--ink3)">{"現在" if t == 0 else f"第 {t} {era}" if t == n else t}</text>' for t in range(0, n + 1, max(1, n // 5))]
    if floor and lo < floor[0] < hi:
        out.append(f'<path d="M8 {Y(floor[0]):.0f}H{w - room}" stroke="var(--ink2)" stroke-dasharray="4 4"/>')
    tail = []
    for name, ys, color, dash, end in lines:
        pts = [(X(t), Y(v), v) for t, v in enumerate(ys) if v is not None]
        out.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y, _ in pts)}" fill="none" stroke="{color}" stroke-width="2.6" stroke-linejoin="round"{f" stroke-dasharray={chr(34)}6 4{chr(34)}" if dash else ""}/>')
        for t, (x, y, v) in enumerate(pts):
            when = f"第 {t} {era}" if t else "現在"
            out.append(f'<circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="{3.4 if t < len(pts) - 1 else 4.4}" fill="{color}" {tip(fmt(v), f"{name}，{when}")}/>')
        tail.append([pts[-1][1], name, end, color])
    if floor and lo < floor[0] < hi:
        ways = [[(X(t), Y(v)) for t, v in enumerate(ys) if v is not None] for ys in [x[1] for x in lines] + list(avoid)]
        x, top = spot(ways, Y(floor[0]), 12.5 * wide(floor[1]), w - room, h - 26)
        out.append(f'<text class="fl" x="{x}" y="{top + 12:.0f}" font-size="12.5">{escape(floor[1])}</text>')
    tail.sort(key=lambda x: x[0])
    for i in range(1, len(tail)):
        tail[i][0] = max(tail[i][0], tail[i - 1][0] + (35 if tail[i][2] else 17))
    over = max(0, tail[-1][0] - (h - 34)) if tail else 0
    for i in range(len(tail) - 1, -1, -1):  # 超出下緣就往上推
        lim = h - 34 if i == len(tail) - 1 else tail[i + 1][0] - (35 if tail[i + 1][2] else 17)
        tail[i][0] = min(tail[i][0], lim) if over else tail[i][0]
    for y0, name, end, color in tail:
        x = w - room + 9
        out.append(f'<rect x="{x}" y="{y0 - 5:.0f}" width="8" height="8" rx="2" fill="{color}"/><text x="{x + 12}" y="{y0 + 3:.0f}" font-size="13.5" font-weight="700">{escape(name)}</text>' + (f'<text x="{x + 12}" y="{y0 + 19:.0f}" font-size="13.5">{escape(end)}</text>' if end else ""))
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape("；".join(f"{a} {e}" for a, _, _, _, e in lines))}">{"".join(out)}</svg>'


def fmt(m):
    return (lambda v: show(v, "%")) if m.by == "ROIC" else (lambda v: show(v, m.money))


def floor(m, ys):
    """圖上的那條線：ROIC 是底線；看稅後營業利益時是現在的水準，虧錢的公司是不賺不賠。"""
    ys = [y for y in ys if y is not None]
    return (m.goal, m.mark.removeprefix("是")) if m.goal or min(ys) <= 0 <= max(ys) else None


# ---------- 各段 ----------
def tiles(m):
    a, z = m.base[m.by][0], m.base[m.by][-1]
    t, F = m.tornado[0] if m.tornado else None, fmt(m)
    label = "ROIC" if m.by == "ROIC" else m.by
    out = [("什麼都不變", f"{F(a)} → {F(z)}", f"{label}，現在到{m.end()}。" + ("光是照現在的步調走，就會往下。" if z < a * .97 else "光是照現在的步調走，就會往上。" if z > a * 1.03 else "照現在的步調走，頭尾差不多。") + (m.dip().lstrip("，") + "。" if m.dip() else ""))]
    if t:
        side = "bad" if abs(t["bad"] or 0) >= abs(t["good"] or 0) else "good"
        out.append((f"影響最大：{t['v'].name}", m.gap(t[side]), f"{'往壞' if side == 'bad' else '往好'}到 {show(getattr(t['v'], side), t['v'].unit)}，{m.what()}差這麼多。"))
    if m.stories:
        e = [s["end"] for s in m.stories if s["end"] is not None]
        out.append(("幾件事一起發生", f"{F(min(e))} ～ {F(max(e))}", f"三種情境，{m.what().rstrip()}。"))
    return '<div class="tiles">' + "".join(f'<div class="tile" style="cursor:default"><span>{escape(k)}</span><b style="font-size:29px">{escape(v)}</b><p>{escape(p)}</p></div>' for k, v, p in out) + "</div>"


def talk(m, *names):
    """news() 裡的幾句話。"""
    return "".join(f'<p class="read">{escape(x)}</p>' for t, xs in m.news() if t in names for x in xs)


def tornado(m):
    t = m.tornado
    if not t:
        return ""
    v = [r[k] for r in t for k in ("bad", "good") if r[k] is not None]
    twin = lambda r: bool(r["bad"] and r["good"]) and (r["bad"] < 0) == (r["good"] < 0)  # 往壞、往好都在同一邊
    both = lambda r: f"往壞 {m.gap(r['bad'])}、往好 {m.gap(r['good'])}"
    lo, hi = max(-min(v + [0]), 1e-9), max(max(v + [0]), 1e-9)
    k, z = 100 / (lo + hi), lo / (lo + hi) * 100
    edge = [max([wide(m.gap(d)) for d in v if d and (d < 0) == neg] + [wide(both(r)) - min(max(abs(r["bad"]), abs(r["good"])) * k, 100) * .2 for r in t if twin(r) and (r["bad"] < 0) == neg], default=.5) + .8 for neg in (False, True)]
    rows = []
    for r in t:
        x, bar, same = r["v"], "", twin(r)
        for side, color in (("bad", HOT), ("good", COOL)):
            d = r[side]
            if d:
                w, neg = abs(d) * k, d < 0
                bar += f'<i class="{"lo" if neg else "hi"}" style="{"right" if neg else "left"}:{100 - z if neg else z:.2f}%;width:{w:.2f}%;background:{color}{(";height:9px" + (";top:11px" if side == "good" else "")) if same else ""}"></i>'
                if same:  # 標籤只寫一次，放在比較長的那條外面
                    w = max(abs(r["bad"]), abs(r["good"])) * k
                if not same or side == "bad":
                    bar += f'<b style="{"right" if neg else "left"}:calc({(100 - z if neg else z) + w:.2f}% + 7px)">{both(r) if same else m.gap(d)}</b>'
        even = f"到 {show(r['even'][0], x.unit)}，剛好{m.mark}" if r["even"] else "單獨動，碰不到底線" if m.by == "ROIC" else "單獨動，不會" + m.over(m.base[m.by][-1] >= m.goal)
        span = "，".join(f"{w} {show(q, x.unit)}" for w, q in (("現在", x.now), ("往壞", x.bad), ("往好", x.good)) if q is not None)
        rows.append(f'<div class="tor"><b>{escape(x.name)}<small>{escape(span)}</small></b><div class="div" style="--z:{z:.2f}%;margin:4px {edge[0]:.1f}em 4px {edge[1]:.1f}em">{bar}</div><span>{escape(even)}</span></div>')
    return f'<div><h3>哪一件事影響最大</h3><div style="display:grid;gap:8px;margin-bottom:14px">{talk(m, "一次動一個")}</div>{legend([(f"往壞，{m.what()}差多少", HOT), ("往好", COOL)])}{"".join(rows)}</div>'


def moving(m):
    ps = m.paths[:3]
    if not ps:
        return ""
    F = lambda v: m.gap(v)
    v = [x for p in ps for ys in (p["stay"], p["once"]) for x in ys] + [0]
    span = min(v), max(v)
    out, lines = [], []
    for p in ps:
        c, word = (HOT, "壞") if p["side"] == "bad" else (COOL, "好")
        lines.append([(f"一直{word}", p["stay"], c, False, F(p["stay"][-1])), (f"只{word}一{m.era}", p["once"], GRAY, True, F(p["once"][-1]))])
    room = max(space(x, 92) for x in lines)
    for p, line in zip(ps, lines):
        word = "壞" if p["side"] == "bad" else "好"
        svg = curve(line, m.n, m.era, F, room=room, span=span)
        say = f"第 {p['seen']} {m.era}就看得到八成以上的影響。" if p["seen"] and p["seen"] < m.n else f"影響到{m.end()}還在擴大。"
        out.append(f'<div><h4>{escape(p["v"].name)}</h4>{svg}<p>{say}{f"只{word}一{m.era}也會留下痕跡。" if p["scar"] else f"只{word}一{m.era}，大致會回到原樣。"}</p></div>')
    what = " ROIC " if m.by == "ROIC" else m.by
    return f'<div><h3>壞一{m.era}，跟一直壞，差在哪</h3><p class="read" style="margin-bottom:16px">線是每一{m.era}的{what}跟「什麼都不變」差多少，三張圖同一個刻度。</p><div class="trio" style="--c:transparent">{"".join(out)}</div></div>'


def ring(m, text):
    real = m.real_loops[:2]
    if not real and not text:
        return ""
    out = "".join('<div class="loop" style="margin-top:12px">' + "<i>→</i>".join(f"<span>{escape(x)}</span>" for x in r["names"]) + f"<i>→ 回到{escape(r['names'][0])}，{r['kind']}</i></div>" for r in real)
    return f'<div><h3>最重要的一圈</h3>{text}{out}<div style="margin-top:12px">{talk(m, "會自己繞回來的圈")}</div></div>'


def stories(m):
    if not m.stories:
        return ""
    F, color = fmt(m), {"壞": HOT, "中": INK, "好": COOL}
    lines = [("不變", m.base[m.by], "var(--gray)", True, F(m.base[m.by][-1]))] + [(s["name"], s["out"][m.by], color.get(s["name"], INK), False, F(s["end"])) for s in m.stories if s["end"] is not None]
    svg = curve(lines, m.n, m.era, F, w=400, h=270, room=78, floor=floor(m, [x for _, y, _, _, _ in lines for x in y]))
    cards = []
    for s in m.stories:
        parts = "；".join(f"{v.name} {m.gap(x)}" for v, x in s["parts"][:3] if abs(x) > 1e-9)
        low = f"{m.turned(s)}。" if s["turn"] else ""
        cash = f"最缺錢是第 {s['when']} {m.era}，本業累計要多拿出 {show(-s['low'], m.money)}。" if s["low"] < 0 else ""
        cards.append(f'<div style="--c:{color.get(s["name"], INK)}"><h4>{escape(s["name"])}　{b.pct(s["p"])}</h4><p class="n">{F(s["end"])}<small>{m.end()}</small></p><p>{inl(s["how"])}</p>{f"<p style={chr(34)}margin-top:8px{chr(34)}><b>差在哪：</b>{escape(parts)}。</p>" if parts else ""}<p>{escape(low + cash)}</p></div>')
    rows = [("什麼都不變", m.base)] + [(s["name"], s["out"]) for s in m.stories]
    tables = "".join(f"<h4>{t}</h4>" + grid([{"情境": n, **{("現在" if i == 0 else f"第 {i} {m.era}"): show(x * k if x is not None else None, u) for i, x in enumerate(o[t2])}} for n, o in rows], "nums") for t, t2, u, k in (("ROIC", "ROIC", "%", 1), ("營業利益率", "營業利益率", "%", 1), ("年營收", "營收", m.money, m.per), ("投入資本", "投入資本", m.money, 1)))
    return f'<div><h3>幾件事一起發生會怎樣</h3><div class="duo"><div>{svg}</div><div style="display:grid;gap:10px">{talk(m, "什麼都不變")}{mean(m)}</div></div><div class="trio" style="margin-top:26px">{"".join(cards)}</div><div style="margin-top:18px">{fold("每一年的數字", tables)}</div></div>'


def future(m, d):
    """三種情境走到最後，每收 100 元留下多少、壓著多少。同一個刻度，藍的除以灰的就是 ROIC。"""
    xs = looks(d)
    if not xs or not m.stories or xs[-1].press <= 0:
        return ""
    x, out = xs[-1], []
    out.append((x.label, x.nop / x.rev * 100, x.press / x.rev * 100, x.nop / x.press))  # 現在用財報的數字，跟最上面那張圖一樣
    for name, o in [("不變", m.base)] + [(s["name"], s["out"]) for s in m.stories]:
        rev, nop, cap = o["營收"][-1] * m.per, o["稅後營業利益"][-1] * m.per, (o["投入資本"][-1] + o["投入資本"][-2]) / 2
        if rev <= 0 or cap <= 0:
            return ""
        out.append((name, nop / rev * 100, cap / rev * 100, o["ROIC"][-1]))
    top = max(max(abs(k), c) for _, k, c, _ in out) or 1
    bar = lambda v, color, t: f'<span><i style="width:calc((100% - 8.5em) * {max(abs(v), 0) / top:.4f});background:{color}"></i>{t}</span>'
    body = "".join(f'<div><b>{escape(n)}</b><div class="r">{bar(k, HOT if k < 0 else COOL, ("虧 " if k < 0 else "留下 ") + coin(abs(k)) + " 元")}{bar(c, "var(--gray)", f"壓著 {coin(c)} 元")}</div><span class="v">{b.pct(r)}</span></div>' for n, k, c, r in out)
    return f'<div><h3>推下去之後，兩堆錢各變多少</h3><p class="read" style="margin-bottom:6px">跟最上面同一種畫法：{m.end()}每收 100 元，留下多少、要壓著多少。藍的除以灰的，就是右邊的 ROIC。</p><div class="fut">{body}</div></div>'


def mean(m):
    x = m.mean and m.mean.get(m.by)
    return f'<p class="read">三種照機率加權，{m.what()}是 {fmt(m)(x)}。機率是人估的，拿來比大小就好。</p>' if x is not None and m.mean else ""


def tested(m):
    """拿過去試算：這個結構以前準不準。沒做過就不佔位置。"""
    if not m.past:
        return ""
    rows = [{"年度": r["year"], "模型算的營業利益率": b.pct(r["mine"], 1), "實際": b.pct(r["true"], 1), "差": points(r["mine"] - r["true"])} for r in m.past["rows"]]
    return f'<div><h3>拿過去試算，準不準</h3>{talk(m, "拿過去試算")}{fold("每一年差多少", grid(rows, "nums"))}</div>'


def details(m):
    one = {1: "＋", -1: "−", 0: "看不出來"}
    links = [{"因果": f"{m.vars[e['a']].name} → {m.vars[e['z']].name}", "方向": one[e["sign"]], "多久": f"晚 {e['lag']} {m.era}" if e["lag"] else "同一期", "剪掉這條，少掉的影響": m.gap(e["size"]).lstrip("+"), "證據": e["proof"]} for e in sorted(m.edges, key=lambda e: -e["size"])]
    move = [{"變數": v.name, "誰決定": v.who, "現在": show(v.now, v.unit), "往壞": show(v.bad, v.unit), "往好": show(v.good, v.unit), "範圍怎麼來": v.why, "證據": v.proof} for v in m.vars if not v.tree]
    rule = [{"變數": v.name, "怎麼算": v.rule, "現在": show(m.Z[v.i], v.unit), "為什麼": v.why, "證據": v.proof} for v in m.vars if v.tree]
    return fold("每個變數的數字和出處", grid(move, "stack")) + fold("每條算式", grid(rule, "stack")) + fold("每一條因果有多重要", grid(links, "stack"))


# ---------- 自己動動看 ----------
def engine(m):
    """網頁上的計算。公式跟 Python 用同一棵樹產生，兩邊結果要一樣。"""
    data = dict(n=m.n, per=m.per, tax=[m.tax, m.later], avg0=m.avg0, z=m.Z, ord=m.order, r=m.at["營收"], o=m.at["營業利益"], c=m.at["投入資本"])
    fs = ",".join(f"{v.i}:(V,Z,t)=>{code(v.tree, True)}" for v in m.vars if v.tree)
    return f"""const M={json.dumps(data)},F={{{fs}}};
const run=o=>{{const V=M.z.map((z,i)=>[z].concat(F[i]?[]:Array.from({{length:M.n}},(_,t)=>o[i]?o[i][Math.min(t,o[i].length-1)]:z)));for(let t=1;t<=M.n;t++)for(const i of M.ord)V[i][t]=F[i](V,M.z,t);
const nop=V[M.o].map((x,t)=>x>0?x*(1-M.tax[t?1:0]):x),C=V[M.c],avg=C.map((x,t)=>t?(x+C[t-1])/2:M.avg0||x);return{{V,nop,roic:nop.map((x,t)=>avg[t]>0?x*M.per/avg[t]:null),mar:V[M.o].map((x,t)=>x/V[M.r][t]),rev:V[M.r].map(x=>x*M.per)}}}};"""


UI = """
const $=i=>document.getElementById(i),neg=s=>s.replace('-','−'),num=(v,u)=>{if(v===null)return'–';if(u==='%')return neg((v*100).toFixed(1).replace(/\\.0$/,''))+'%';const a=Math.abs(v),d=a>=100?0:a>=10?1:a<1&&u==='元'?3:2;let t=v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});if(t.includes('.'))t=t.replace(/0+$/,'').replace(/\\.$/,'');if(t==='-0')t='0';return neg(t)+(u?(/^[\\x00-\\x7f]/.test(u)?'':' ')+u:'')};
const K=P.k,B=run({}),by=o=>P.roic?o.roic:o.nop,gap=v=>{if(!P.roic)return(v>0?'+':'')+num(v,P.u);const t=(v*100).toFixed(1).replace(/\\.0$/,'');return(+t>0?'+':'')+(t==='-0'?'0':neg(t))+' 點'};let O={},hold=true,pick='';
const val=(k,p)=>p<0?k.now+(k.bad-k.now)*-p/50:k.now+(k.good-k.now)*p/50;
const draw=()=>{const r=run(O),y=by(r),b=by(B),n=M.n;$('k0').textContent=num(y[n],P.roic?'%':P.u);$('k1').textContent=gap(y[n]-b[n]);$('k2').textContent=num(r.mar[n],'%');$('k3').textContent=num(r.rev[n],P.u);
const s=P.span,Y=v=>12+(s[1]-Math.min(s[1],Math.max(s[0],v)))/(s[1]-s[0])*(P.h-40),X=t=>8+t*(P.w-P.room-8)/n;$('kl').setAttribute('d','M'+y.map((v,t)=>v===null?'':X(t).toFixed(1)+' '+Y(v).toFixed(1)).filter(Boolean).join('L'));
K.forEach(k=>{const p=O[k.i];$('o'+k.i).textContent=p&&hold&&p[0]!==p[p.length-1]?num(p[0],k.u)+' → '+num(p[p.length-1],k.u):num(p?p[0]:k.now,k.u)});document.querySelectorAll('[data-s]').forEach(e=>e.setAttribute('aria-pressed',e.dataset.s===pick))};
K.forEach(k=>$('r'+k.i).addEventListener('input',e=>{const v=val(k,+e.target.value);if(+e.target.value===0)delete O[k.i];else O[k.i]=hold?[v]:[v,k.now];pick='';draw()}));
$('kh').addEventListener('change',e=>{hold=!e.target.checked;K.forEach(k=>{const p=+$('r'+k.i).value;if(p)O[k.i]=hold?[val(k,p)]:[val(k,p),k.now]});pick='';draw()});
document.querySelectorAll('[data-s]').forEach(e=>e.addEventListener('click',()=>{pick=e.dataset.s;O=JSON.parse(JSON.stringify(P.s[pick]||{}));K.forEach(k=>{const p=O[k.i],v=p?p[p.length-1]:k.now,d=v-k.now,w=(k.bad!==null&&d*(k.bad-k.now)>0)?-50*d/(k.bad-k.now):k.good!==null&&k.good!==k.now?50*d/(k.good-k.now):0;$('r'+k.i).value=Math.round(w)});draw()}));draw();
"""
MAP = """
const C=document.querySelector('.cmap'),I=JSON.parse(document.getElementById('ci').textContent),E=[...C.querySelectorAll('[data-a]')].map(n=>({n,a:+n.dataset.a,z:+n.dataset.z})),N=[...C.querySelectorAll('.nd')],D=document.getElementById('cd'),D0=D.innerHTML;let now=null;
const walk=(i,f,g)=>{const S=new Set([i]),Q=[i];while(Q.length){const x=Q.pop();E.forEach(e=>{if(e[f]===x){e.n.classList.add('on');if(!S.has(e[g])){S.add(e[g]);Q.push(e[g])}}})}return S};
const go=i=>{now=now===i?null:i;E.forEach(e=>e.n.classList.remove('on'));C.classList.toggle('has',now!==null);D.innerHTML=now===null?D0:I[now];const S=now===null?new Set():new Set([...walk(now,'a','z'),...walk(now,'z','a')]);N.forEach(n=>{const k=+n.dataset.i;n.classList.toggle('on',S.has(k));n.classList.toggle('pick',k===now)})};
N.forEach(n=>{const f=()=>go(+n.dataset.i);n.addEventListener('click',f);n.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();f()}})});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&now!==null)go(now)});
"""


def play(m):
    ks = [r["v"] for r in m.tornado][:8]
    if not ks:
        return "", ""
    F, room, w, h = fmt(m), 66, 400, 220
    ys = [v for v in m.base[m.by] + [x for over in (m.worst, m.best) for x in m.out(m.run(over))[m.by]] + [x for s in m.stories for x in s["out"][m.by]] if v is not None]
    pad = (max(ys) - min(ys) or 1) * .08
    span = [min(ys) - pad, max(ys) + pad]
    line = [("不變", m.base[m.by], "var(--gray)", True, F(m.base[m.by][-1]))]
    room = space(line, room)
    svg = curve(line, m.n, m.era, F, w=w, h=h, room=room, span=(min(ys), max(ys)), floor=floor(m, ys), avoid=[s["out"][m.by] for s in m.stories])
    line, at = f'<path id="kl" d="" fill="none" stroke="{INK}" stroke-width="3.4" stroke-linejoin="round"/>', '<text class="fl"'
    svg = svg.replace(at, line + at) if at in svg else svg.replace("</svg>", line + "</svg>")
    knob = "".join(f'''<label class="knob"><span>{escape(v.name)}</span><output id="o{v.i}">{escape(show(v.now, v.unit))}</output><input id="r{v.i}" type="range" min="{-50 if v.bad is not None else 0}" max="{50 if v.good is not None else 0}" value="0" aria-label="{escape(v.name)}"><small><span>往壞 {escape(show(v.bad, v.unit))}</span><span>往好 {escape(show(v.good, v.unit))}</span></small></label>''' for v in ks)
    btn = '<button type="button" data-s="">回到現在</button>' + "".join(f'<button type="button" data-s="{escape(s["name"])}">{escape(s["name"])}情境</button>' for s in m.stories)
    data = dict(k=[dict(i=v.i, now=v.now, bad=v.bad, good=v.good, u=v.unit) for v in ks], u=m.money, roic=m.by == "ROIC", span=span, w=w, h=h, room=room, s={s["name"]: s["over"] for s in m.stories})
    page = f'''<div class="try"><div><h3 style="margin:0">自己動動看</h3><p class="sub">拉桿往左是往壞，往右是往好，粗線會跟著變；灰虛線是什麼都不變。</p></div>
<div class="btns">{btn}<label style="font-size:15px;align-self:center;margin-left:6px"><input id="kh" type="checkbox" style="width:auto;height:auto;margin-right:6px">只變一{m.era}，之後回到現在</label></div>
<div class="duo"><div>{svg}</div><div class="res" style="grid-template-columns:1fr 1fr"><span><b id="k0"></b>{m.what().rstrip()}</span><span><b id="k1"></b>跟什麼都不變比</span><span><b id="k2"></b>營業利益率</span><span><b id="k3"></b>年營收</span></div></div>
<div class="knobs">{knob}</div></div>'''
    return page, "{" + engine(m) + f"const P={json.dumps(data, ensure_ascii=False)};" + UI + "}"


# ---------- 哪裡可能看錯 ----------
def trusted(m, d):
    """現在可以拿這份因果說什麼：方向、主角、幅度；五項審核和要補的收在下面。"""
    items, todo = review.review(m, d)
    uses = "".join(f'<div class="{"" if ok else "no"}"><span>{n}：{review.PLAIN[n]}</span><b>{review.USES[n][0 if ok else 1]}</b><p>{inl(say)}</p></div>' for n, ok, say in review.trust(m, todo))
    body = "".join(f'<div><em class="{"" if x.ok else "no"}">{"過" if x.ok else "要補"}</em><b>{escape(x.name)}</b><p>{inl(x.ask)}{inl(x.say)}。</p></div>' for x in items)
    lst = "".join(f"<li>{inl(f.text)}</li>" for f in todo)
    more = fold(f"五項審核過了 {sum(x.ok for x in items)} 項，要補的有 {len(todo)} 件", f'<div class="ver">{body}</div>' + (f'<h4 style="margin:20px 0 6px">要補的，越上面影響越大</h4><ol>{lst}</ol>' if lst else "")
                + '<p class="sub" style="margin-top:12px">程式只看得到影響的大小、證據的標籤和範圍寬不寬。過，只代表沒抓到問題；道理通不通、出處是不是真的那樣寫，還要人看。</p>')
    return f'<div id="trust"><h3>這份因果，現在可以拿來說什麼</h3><div class="use">{uses}</div><div style="margin-top:20px">{more}</div></div>'


def brief(m, d):
    """圖下面的一行：這張圖可以信到哪裡。"""
    todo = review.review(m, d)[1]
    return '<p class="sub">這張圖現在能拿來說什麼：' + "；".join(f'{review.PLAIN[n]}，<b>{review.USES[n][0 if ok else 1]}</b>' for n, ok, _ in review.trust(m, todo)) + '。<a href="#trust">為什麼</a></p>'


def funnel(m):
    """現在的範圍有多寬，一件一件弄清楚之後剩多寬。"""
    mid, sd, xs = review.learn(m)
    if not xs or not sd:
        return ""
    F, k, plus = fmt(m), 50 / (sd * 1.04), lambda v: m.gap(v).lstrip("+")
    row = lambda name, v, text, cls="": f'<div class="{cls}"><b>{name}</b><div class="r"><i style="left:{50 - v * k:.2f}%;width:{max(2 * v * k, .6):.2f}%"></i></div><span class="v">上下 {plus(v)}</span><p>{text}</p></div>'
    body = row("現在", sd, f"大約在 {review.to(F(mid - sd), F(mid + sd))}；什麼都不變是 {F(m.base[m.by][-1])}", "now")
    for i, (v, p, left, where, much) in enumerate(xs):
        text = "；".join(x for x in (inl(where), f"算變了：{inl(much)}" if much and much != b.TODO else "") if x) or "還沒列在要盯的變數"
        body += row(f"{'' if i else '看準'}{'再加上' if i else ''}「{escape(v.name)}」<small>占不確定的 {b.pct(p)}</small>", left, text)
    return f'<div><h3>先弄清楚哪一件，範圍縮最多</h3><p class="read" style="margin-bottom:6px">{m.what()}現在只說得出一個範圍。照這個順序去查，縮得最快。</p><div class="fun">{body}</div><p class="sub" style="margin-top:10px">這是最好的情況：要把那件事每一{m.era}都看準。查一次多半只排除其中一頭。算法是每一件事各有四分之一的機會往壞、四分之一往好，彼此不相干；真的一起壞的時候會更寬，所以只拿來排先後，不是預測。</p></div>'


def lookup(m):
    """最不確定的兩件事放在一起：拿到數字就對這張表。"""
    t = review.cross(m)
    if not t:
        return ""
    v, w, vs, ws, out = t
    F, now = fmt(m), m.base[m.by][0]
    flat = [o for r in out for o in r if o is not None]
    top, low = max(flat + [now]), min(flat + [now])
    def cell(o, me):
        if o is None:
            return "<td>–</td>"
        k = (o - now) / ((top - now) if o > now else (now - low) or 1) if o != now else 0
        paint = f"background:color-mix(in srgb,var(--{'cool' if k > 0 else 'hot'}) {abs(k) * 42:.0f}%,var(--panel))"
        return f'<td style="{paint}"{" class=me" if me else ""}>{F(o)}</td>'
    all_, tiny = [o - now for o in flat], m.tiny
    sure = "每一格都比現在低：要等的不是方向，是差多少。" if max(all_) < -tiny else "每一格都比現在高：要等的不是方向，是差多少。" if min(all_) > tiny else ""
    word = lambda t, x: "現在" if x == t.now else "往壞" if x == t.bad else "往好"
    head = "".join(f"<th>{show(y, w.unit)}<small>{word(w, y)}</small></th>" for y in ws)
    body = "".join(f"<tr><th>{show(x, v.unit)}<small>{word(v, x)}</small></th>{''.join(cell(o, x == v.now and y == w.now) for y, o in zip(ws, r))}</tr>" for x, r in zip(vs, out))
    return f'<div><h3>拿到數字，就對這張表</h3><p class="read" style="margin-bottom:12px">最不確定的兩件事放在一起，其他都停在現在。格子裡是{m.what().strip()}，現在是 {F(now)}：比它高是藍的，低是橘的。{sure}</p><div class="tbl"><table class="look"><thead><tr><td></td><th colspan="{len(ws)}">{escape(w.name)}</th></tr><tr><th>{escape(v.name)}</th>{head}</tr></thead><tbody>{body}</tbody></table></div></div>'


def rivals(m):
    other = m.doc.get("因果", OTHER)
    return f'<div><h3>同一件事，還有別種解釋嗎</h3>{grid(other["rows"], "stack")}{paras(other)}</div>' if other["rows"] else ""


# ---------- 給 page.py 用 ----------
def how(m, d, title):
    """錢是怎麼來的。回傳 (卡片, 網頁程式)。"""
    svg, keys, end = draw(m)
    say = json.dumps(info(m, end), ensure_ascii=False).replace("</", "<\\/")
    page, js = play(m)
    chart = f'<div><h3>錢是怎麼來的</h3><p class="read" style="margin-bottom:14px">從左邊的原因，一路推到右邊的 ROIC。點一個方塊，看它怎麼算、根據什麼、會帶動誰。</p><div class="cmap">{svg}</div>{keys}<div class="info" id="cd" style="margin-top:14px" aria-live="polite"></div></div><script type="application/json" id="ci">{say}</script>'
    return f'<section id="s4">{title}<div>{tiles(m)}<div style="margin-top:14px">{brief(m, d)}</div></div>{chart}{tornado(m)}{page}</section>', f"{js}{{{MAP}}}"


def after(m, d, text, more):
    """推下去會怎樣。more 是範本以外的小節，像對到哪些規律。"""
    F = fmt(m)
    a, z, ends = m.base[m.by][0], m.base[m.by][-1], [s["end"] for s in m.stories if s["end"] is not None]
    say = f"什麼都不變，{m.what()}{'還是' if F(a) == F(z) else '是'} {F(z)}" + (f"；三種情境從 {review.to(F(min(ends)), F(max(ends)))}" if ends else "")
    return f'<section id="after"><div><p class="name">推下去會怎樣</p><h2>{escape(say)}</h2></div>{stories(m)}{future(m, d)}{moving(m)}{ring(m, text)}{more}</section>'


def folds(m, proof):
    return f'<div>{fold("有證據的原因，一條一條看", proof) if proof else ""}{details(m)}</div>'


def watch(m):
    """接下來看什麼：要盯的變數。"""
    rows = []
    for x in m.watch:
        r, v = x["r"], x["v"]
        seen = "、".join(f"{n} {show(y, v.unit)}" for n, y in x["seen"])
        rows.append({"變數": v.name, "現在": show(x["now"], v.unit), **({f"下一{m.era}，三種情境各是多少": seen} if seen else {}), **{k: r[k] for k in list(r)[1:]}})
    return f'<div><h3>要盯的變數</h3>{grid(rows, "stack eye")}</div>' if rows else ""
