#!/usr/bin/env python3
"""審核因果模型：有沒有雜訊、站不站得住、比財報多說了什麼、推不推得下去、先查什麼最划算。

    python scripts/review.py            全部公司，一家一列
    python scripts/review.py largan     這一家的五項，和先補哪幾件

標準寫在 .claude/skills/causal-review/。程式只看算得出來的那一半，所以「過」只代表程式沒抓到，不代表因果是對的；
道理通不通、證據是不是真的那樣寫、算不算洞察，要人看。只算，不排版；排版在 causal_page.py。只用 Python 內建功能。
"""
import math
import re
import sys
from typing import NamedTuple

import build as b
import causal as k
from money import halves

# ---------- 門檻：都是自己定的，拿 2026 年底的 34 家對過，說明在 causal-review 的 references/standard.md ----------
QUIET = .05      # 影響不到第一名的 5%，算雜訊
CORE, FEW = .80, 5   # 前五個變數要占到影響的八成
LEAN = .35       # 過去是哪一邊在動，跟模型差超過 35 點，算漏了一邊
GUESS = .20      # 靠假設撐著的影響超過兩成，要補證據
SOLID = .50      # 關係有直接證據的，至少要占影響的一半
FEELS = .03      # 什麼都不變，ROIC 自己差 3 點以上，算有慣性
RUSH = 3         # 什麼都不變，營收就變三倍以上，起點多半是衝最快的時候
RECORD = 1.25    # 什麼都不變，ROIC 就比歷史最高還多兩成五，要說為什麼
MISSED = .50     # 過去一年的變動，超過一半落在情境第 1 年的範圍外，範圍太窄
SEEN = .70       # 要盯的變數，至少要解釋七成的不確定
AHEAD = 1.25     # 第一名占的不確定，要比第二名多兩成五，才算分得出主角
PURSE = .50      # 從最壞到最好，五年累計的現金差半年以上賺的錢，就算不影響報酬也不是雜訊
SLACK = .25      # 三種情境走到的地方，比變數的範圍再遠兩成五，算範圍寫得比情境窄
ODDS = (.25, .50, .25)   # 往壞、現在、往好各多少機會，拿來估範圍有多寬。跟多數公司的三種情境一樣

ITEMS = ("只留重要的", "每一條站得住", "看得比財報深", "推得下去", "越看越準")
ASKS = ("拿掉哪一個，結論也不會變？", "數字有根據，關係也有根據嗎？", "只看財報的人，會不會也這樣說？", "從一件事開始，推得到五年後嗎？", "先弄清楚哪一件，範圍縮最多？")
RESULT = re.compile(r"(成長|成長率|毛利率|利潤率|利益率)$")   # 名字長這樣的是結果，後面還有原因
NONE = re.compile(r"沒有找到|還沒看到|還沒轉起來|沒有把(它|這一圈).{0,4}(畫成一圈|接起來)")   # 文字已經說清楚沒有圈，或為什麼沒放進模型
OKAY = "影響很小"      # 變數的「範圍怎麼來」寫了這四個字，代表是故意留著給人看的


class Fix(NamedTuple):
    """要補的一件事。weight 是 0 到 1，越大越先補：多半就是它牽動多少影響。size 有寫的，代表補之前差幾點不能引用。"""
    weight: float
    item: int
    text: str
    size: str = ""


class Item(NamedTuple):
    name: str
    ask: str
    ok: bool
    say: str


class Find(NamedTuple):
    """跟直覺不一樣的一件事。a、z 是擺在一起就看得出矛盾的兩個數字：(數字, 是什麼)。"""
    kind: str
    say: str
    loud: float     # 有多醒目，0 到 1
    a: tuple = ()
    z: tuple = ()


# ---------- 小工具 ----------
def to(a, z):
    """「a 到 z」。前面是數字或英文才空一格。"""
    return f"{a}{' ' if re.search(r'[0-9%A-Za-z]$', a) else ''}到 {z}"


def size(m):
    """每個變數占全部影響的幾成。"""
    whole = sum(r["size"] for r in m.tornado) or 1
    return [(r, r["size"] / whole) for r in m.tornado]


def guessed(v):
    """範圍的哪一頭是假設。標籤說的是現在的數字，兩頭常常另外假設，寫在「範圍怎麼來」。"""
    if v.proof == "假設":
        return {"bad", "good"}
    out = set()
    for s in re.split(r"[。；]", v.why):
        for x in re.finditer(r"(?<![不先])假設", s):
            left = s[:x.start()]
            ends = re.findall(r"往壞|往好", left)
            both = re.search(r"都是$|往壞.?往好是$", left)
            out |= {{"往壞": "bad", "往好": "good"}[e] for e in (ends if both else ends[-1:])}
    return out


def assumed(m):
    """靠假設撐著的影響：[(變數, 占全部影響的幾成, 哪一頭)]，大的在前。"""
    out = []
    for r, p in size(m):
        ends, eff = guessed(r["v"]), {e: abs(r[e] or 0) for e in ("bad", "good")}
        part = sum(eff[e] for e in ends) / (sum(eff.values()) or 1)
        if part:
            out.append((r["v"], p * part, "" if part > .99 else "往壞的那一頭" if "bad" in ends else "往好的那一頭"))
    return sorted(out, key=lambda t: -t[1])


def blind(m):
    """這把尺量不到的變數。改看稅後營業利益的公司，只動投入資本的變數怎麼變都是 0，不代表不重要。"""
    if m.by == "ROIC":
        return set()
    seen = m.under(m.at["營業利益"])
    return {v.i for v in m.vars if not v.tree and v.i not in seen}


def purse(m, v):
    """這個變數從最壞到最好，跑完之後累計留下的現金是多少到多少，和差得夠不夠多。"""
    xs = [m.out(m.run({v.i: [x]}))["留下的現金"][-1] for x in (v.bad, v.now, v.good) if x is not None]
    lo, hi, one = min(xs), max(xs), abs(m.base["稅後營業利益"][0])
    return lo, hi, hi - lo >= PURSE * one and hi - lo >= PURSE / 2 * max(abs(lo), abs(hi)) > 0


def reach(m, v):
    """範圍和三種情境合起來，這個變數最低、最高會走到哪裡。情境每年不同的取平均。回傳 (低, 高, 情境有沒有走得比範圍遠)。"""
    own = [x for x in (v.bad, v.now, v.good) if x is not None]
    far = []
    for s in m.stories:
        if v.i in s["over"]:
            p = s["over"][v.i]
            far.append(sum(p[min(t, len(p) - 1)] for t in range(m.n)) / m.n)
    lo, hi = min(own), max(own)
    gap = (hi - lo or abs(v.now)) * SLACK
    return min(own + far), max(own + far), any(x < lo - gap or x > hi + gap for x in far)


def rerank(m):
    """把範圍放寬到情境走到的地方，再排一次誰占的不確定最多。回傳 [(變數, 占幾成)]。"""
    lo, _, hi = ODDS
    out = []
    for v in m.vars:
        if v.tree:
            continue
        a, z, _ = reach(m, v)
        x, y = (m.diff({v.i: [t]}) or 0 for t in (a, z))
        out.append((v, lo * x * x + hi * y * y - (lo * x + hi * y) ** 2))
    whole = sum(t for _, t in out) or 1
    return sorted(((v, t / whole) for v, t in out), key=lambda t: -t[1])


def turning(m):
    """算式裡有沒有一圈會自己放大的。只看接上了沒有，不看大小：全部停在最壞時，有些圈剛好是 0。"""
    return any(x["sign"] > 0 and not x["book"] for x in m.loops)


def lean_past(d):
    """過去每年 ROIC 的變動，有幾成來自「留下的」。少於三次就不算。"""
    ys = [y for y in d.show if d.g("營收", y) and y in d.nop and d.avg_keep.get(y, 0) > 0]
    at = lambda y: (d.nop[y] / d.g("營收", y), d.avg_keep[y] / d.g("營收", y))
    got = [x for x in (halves(at(a), at(z)) for a, z in zip(ys, ys[1:])) if x]
    keep, press = (sum(abs(x[i]) for x in got) for i in (0, 1))
    return keep / (keep + press) if len(got) >= 3 and keep + press else None


def lean(m, r):
    """這個變數動起來，ROIC 的變動有幾成來自「留下的」。"""
    n = m.n
    at = lambda o: (o["稅後營業利益"][n] / o["營收"][n], (o["投入資本"][n] + o["投入資本"][n - 1]) / 2 / o["營收"][n])
    got = [x for v in (r["v"].bad, r["v"].good) if v is not None for x in [halves(at(m.base), at(m.out(m.run({r["v"].i: [v]}))))] if x]
    return tuple(sum(abs(x[i]) for x in got) for i in (0, 1)) if got else None


def lean_model(m):
    got = [x for r in m.tornado for x in [lean(m, r)] if x]
    keep, press = (sum(x[i] for x in got) for i in (0, 1))
    return keep / (keep + press) if keep + press else None


def side(m, r):
    """這個變數主要動哪一堆錢：留下的、壓著的、兩邊。"""
    x = lean(m, r)
    if not x or not sum(x):
        return ""
    p = x[0] / sum(x)
    return "留下的" if p >= .8 else "壓著的" if p <= .2 else "兩邊"


def spread(m):
    """不確定有多大：每個變數各有往壞、不變、往好三種可能，彼此不相干。
    回傳 (中間在哪, 上下多少, [(變數, 占幾成)])；上下是一個標準差，大約三次有兩次落在裡面。"""
    lo, _, hi = ODDS
    out, mid = [], m.base[m.by][-1]
    for r in m.tornado:
        x, y = r["bad"] or 0, r["good"] or 0
        one = lo * x + hi * y
        mid += one
        out.append((r["v"], lo * x * x + hi * y * y - one * one))
    whole = sum(v for _, v in out)
    return mid, math.sqrt(whole), sorted(((v, x / whole) for v, x in out), key=lambda t: -t[1]) if whole else []


def learn(m, top=4):
    """一件一件弄清楚，範圍會縮到多少。回傳 (中間, 上下, [(變數, 占不確定的幾成, 它五年都看準之後剩上下多少, 去哪裡看, 看到多少)])。"""
    mid, sd, parts = spread(m)
    seen, left, out = covered(m), 1, []
    for v, p in parts[:top]:
        left = max(left - p, 0)
        w = seen.get(v.i)
        out.append((v, p, sd * math.sqrt(left), w["r"].get("什麼時候、去哪裡看", "") if w else "", w["r"].get("跨過多少就是變了", "") if w else ""))
    return mid, sd, out


def cross(m):
    """最不確定的兩件事一起看：各走到往壞、現在、往好，最後會是多少。回傳 (直的變數, 橫的變數, 直的值, 橫的值, 結果)。"""
    parts = spread(m)[2]
    if len(parts) < 2:
        return None
    v, w = parts[0][0], parts[1][0]
    vs, ws = ([x for x in (t.bad, t.now, t.good) if x is not None] for t in (v, w))
    return v, w, vs, ws, [[m.out(m.run({v.i: [x], w.i: [y]}))[m.by][-1] for y in ws] for x in vs]


def covered(m):
    """{變數: 盯它的那一列}。盯的是算出來的東西，就算它底下的原因也盯到了。"""
    out = {}
    for w in m.watch:
        for i in {w["v"].i} | (m.under(w["v"].i) if w["v"].tree else set()):
            out.setdefault(i, w)
    for w in m.watch:
        out[w["v"].i] = w
    return out


def relation(m):
    """因果關係（不算本來就成立的算式）有幾成是直接證據，照影響加權；和還沒有直接證據的裡面最大的一條。"""
    links = [x for x in m.edges if x["proof"] != k.SELF and x["size"] > 0]
    whole = sum(x["size"] for x in links)
    weak = [x for x in links if x["proof"] != "直接證據"]
    return (1 - sum(x["size"] for x in weak) / whole, max(weak, key=lambda x: x["size"], default=None)) if whole else (None, None)


def outside(m, d):
    """過去每一年營業利益率的變動，有幾次落在情境第 1 年的範圍外。回傳 (掉得比壞的多, 升得比好的多, 總共幾次)。

    再變一次就會打破歷史紀錄的不算：現在就在最高點的公司，往下掉是回到平常，過去往上的那幾次不能拿來說「好」寫得太保守。
    """
    x = [s["out"]["營業利益率"][m.per] for s in m.stories] + [m.base["營業利益率"][0]]
    ys = [y for y in d.years if d.mar.get(y) is not None]
    if None in x or len(x) < 2 or len(ys) < 4:
        return None
    lo, hi = min(x[:-1]) - x[-1], max(x[:-1]) - x[-1]
    step, past = [d.mar[z] - d.mar[a] for a, z in zip(ys, ys[1:])], [d.mar[y] for y in ys]
    return sum(s < lo and x[-1] + s >= min(past) for s in step), sum(s > hi and x[-1] + s <= max(past) for s in step), len(step)


# ---------- 模型說得出、財報表面看不到的事 ----------
def finds(m):
    """[Find]，醒目的排前面。總覽和公司頁都用這一份。"""
    o, by, out = m.base[m.by], "ROIC " if m.by == "ROIC" else m.by, []
    last = m.what().strip()
    a, z, gap = o[0], o[-1], " " if m.by == "ROIC" else ""
    move = abs(z - a) if m.by == "ROIC" else abs(z / a - 1) if a else 0
    if move >= (FEELS if m.by == "ROIC" else .2) and m.base["營收"][-1] < RUSH * m.base["營收"][0]:
        out.append(Find("自己會動", f"什麼都不變，{by}也會從 {m.val(a)}{gap}{'升到' if z > a else '降到'} {m.val(z)}", min(1, move * (5 if m.by == "ROIC" else 1)), (m.val(a), "現在"), (m.val(z), last)))
    skip = blind(m)
    for r, p in size(m):
        v, x, y = r["v"], r["bad"], r["good"]
        worst = max(abs(x or 0), abs(y or 0))
        if v.i in skip:
            continue
        if r["size"] < QUIET * m.tornado[0]["size"] and (c := purse(m, v))[2]:
            t, cash = "幾乎沒差" if worst < m.tiny / 2 else f"最多差 {m.gap(worst).lstrip('+')}", to(k.show(c[0], m.money), k.show(c[1], m.money))
            out.append(Find("決定要多少錢，不決定報酬", f"「{v.name}」從最壞到最好，{m.what()}{t}；{m.n} {m.era}累計留下的現金卻從 {cash}", .62 + .08 * (c[1] - c[0]) / (c[1] - c[0] + max(abs(c[0]), abs(c[1]))), (cash, f"{m.n} {m.era}留下的現金"), (t, last)))
        elif r["size"] < QUIET * m.tornado[0]["size"] and re.search(r"成長|展店|設備|資本支出|交屋|訂單|存貨|應收", v.name):
            t = "幾乎沒差" if worst < m.tiny / 2 else f"最多差 {m.gap(worst).lstrip('+')}"
            out.append(Find("大家會看，其實不重要", f"「{v.name}」從最壞到最好，{m.what()}{t}", .6, (to(k.show(v.bad, v.unit), k.show(v.good, v.unit)) if None not in (v.bad, v.good) else "最壞到最好", v.name), (t, last)))
        elif None not in (x, y) and (x > m.tiny and y <= 0 or y < -m.tiny and x >= 0):
            up, dx = (v.bad < v.now, x) if x > m.tiny else (v.good < v.now, y)
            out.append(Find("多了反而不好", f"「{v.name}」{'變少' if up else '變多'}，{by}反而{m.say(dx)}", .5 + min(.4, abs(dx) * 4) if m.by == "ROIC" else .7, ("變少" if up else "變多", v.name), (m.gap(dx), last)))
        elif m.by == "ROIC" and p >= .1:
            for val, dx in ((v.bad, x), (v.good, y)):
                if val is None or dx is None or abs(dx) < .005:
                    continue
                n0, n1 = m.base["稅後營業利益"][-1], m.out(m.run({v.i: [val]}))["稅後營業利益"][-1]
                if n0 > 0 and (n1 - n0) * dx < 0 and abs(n1 / n0 - 1) >= .03:
                    out.append(Find("賺得多，報酬反而低", f"「{v.name}」一直是 {k.show(val, v.unit)}，一年{'多' if n1 > n0 else '少'}賺 {b.pct(abs(n1 / n0 - 1))}，ROIC 卻{'多' if dx > 0 else '少'} {m.gap(dx)[1:]}", .5 + p, (b.signed(n1 / n0 - 1), "一年賺的錢"), (m.gap(dx), last)))
                    break
    for r in m.tornado[:4]:
        if r["even"] and r["even"][1] and r["v"].proof != "假設":
            v, x = r["v"], r["even"][0]
            reach_ = [y for y in (v.bad, v.good, v.now) if y is not None]
            out.append(Find("一個數字就翻過來", f"「{v.name}」一直停在 {k.show(x, v.unit)}，{m.what()}就{m.over(o[-1] >= m.goal, True)}", .5 + .4 * max(0, 1 - abs(x - v.now) / ((max(reach_) - min(reach_)) or 1)), (k.show(v.now, v.unit), f"{v.name}，現在"), (k.show(x, v.unit), "一直停在這裡就翻過來")))
            break
    for p in m.paths[:3]:
        if p["scar"] and p["left"] >= .5 and p["side"] == "bad" and abs(p["once"][-1]) >= m.tiny:
            out.append(Find("壞一年就回不來", f"「{p['v'].name}」只壞一{m.era}，{m.end()}還{m.say(p['once'][-1])}", .4))
            break
    for x in m.real_loops[:1]:
        out.append(Find("會自己繞回來", "→".join([*x["names"], x["names"][0]]) + f"：{x['kind']}", .5))
    return sorted(out, key=lambda t: -t.loud)


# ---------- 五項 ----------
def keep(m, d):
    t, fix = size(m), []
    tot, few = 0, 0
    for _, p in t:
        tot, few = tot + p, few + 1
        if tot >= CORE:
            break
    skip = blind(m)
    noise = [r["v"] for r, _ in t if r["size"] < QUIET * m.tornado[0]["size"] and r["v"].i not in skip and OKAY not in r["v"].why and not purse(m, r["v"])[2]]
    if noise:
        fix.append(Fix(.1 + .05 * len(noise), 0, f"{'、'.join(f'「{v.name}」' for v in noise)}幾乎不影響結果，也不影響要多少現金：併進別的，或在「範圍怎麼來」寫「{OKAY}」和為什麼，當成結論告訴人"))
    if few > FEW:
        fix.append(Fix(.3, 0, f"要 {few} 個變數才湊得到八成影響，看不出誰是主角：把同一類的合起來"))
    was, now = lean_past(d), lean_model(m) if m.by == "ROIC" else None
    if None not in (was, now) and abs(was - now) > LEAN:
        lost = "壓著的錢" if was < now else "留下的錢"
        share = lambda x: b.pct(1 - x if was < now else x)
        fix.append(Fix(abs(was - now), 0, f"過去 ROIC 的變動有 {share(was)} 來自{lost}，模型的變數只有 {share(now)} 在動那一邊：少了一個會動{lost}的原因", f"少了會動{lost}的原因"))
    return f"{len(t)} 個會變的東西，前 {few} 個占了 {b.pct(tot)} 的影響", fix


def stand(m, d):
    t, fix = size(m), []
    thin = assumed(m)
    guess, soft = sum(p for _, p, _ in thin), {v.i: p for v, p, _ in thin}
    sure = sum(p - soft.get(r["v"].i, 0) for r, p in t if r["v"].proof == "直接證據")
    if guess > GUESS:
        who = "、".join(f"「{v.name}」{e}" for v, p, e in thin if p >= .03)
        fix.append(Fix(guess, 1, f"{b.pct(guess)} 的影響靠假設撐著：{who}。找得到官方數字就換掉，找不到就寫清楚看到什麼算錯", f"{b.pct(guess)} 的影響靠假設"))
    solid, weak = relation(m)
    if solid is not None and solid < SOLID:
        fix.append(Fix((1 - solid) * .6, 1, f"關係只有 {b.pct(solid)} 有直接證據。最大的一條是「{m.vars[weak['a']].name}」帶動「{m.vars[weak['z']].name}」，還只是{weak['proof']}：數字對，不代表關係對"))
    rows = [r for r in d.doc.get("因果", k.OTHER)["rows"] if r.get("另一種解釋")]
    bare = [r for r in rows if r.get("看什麼分得出來", "") in ("", b.TODO)]
    if not rows or bare:
        fix.append(Fix(.4, 1, "還沒寫別種解釋" if not rows else f"有 {len(bare)} 個別種解釋沒寫看什麼分得出來"))
    return f"有直接證據的：數字 {b.pct(sure)}，關係 " + ("都是算式" if solid is None else b.pct(solid)) + "，照影響大小算", fix


def deep(m, d):
    got, fix, (top, p) = finds(m), [], size(m)[0]
    if RESULT.search(top["v"].name):
        fix.append(Fix(p, 2, f"影響最大的「{top['v'].name}」（{b.pct(p)}）是結果，不是原因：再往回拆一層，是誰的決定讓它變"))
    said = d.doc.finding.get("因果", "")
    if not said:
        fix.append(Fix(.5, 2, "第 4 節的標題還沒寫結論：用模型算出來的一件事當標題"))
    return got[0][1] if got else said or "還沒有", fix


def onward(m, d):
    fix, rev, r = [], m.base["營收"], m.base["ROIC"]
    if rev[0] > 0 and rev[-1] / rev[0] >= RUSH:
        fix.append(Fix(.9, 3, f"什麼都不變，營收 {m.n} {m.era}就變 {rev[-1] / rev[0]:.1f} 倍：起點是衝最快的時候，不能當平常。往下掉要寫進「中」情境", "起點是衝最快的時候"))
    best = max((x for y, x in d.roic.items() if y != b.PREV), default=None)
    if m.by == "ROIC" and best and r[-1] and r[-1] > max(best * RECORD, best + FEELS):
        fix.append(Fix(.5, 3, f"什麼都不變，ROIC 就升到 {b.pct(r[-1])}，比歷史最高的 {b.pct(best)} 還高：說清楚為什麼以前做不到", "推出來的比歷史最高還高"))
    miss = outside(m, d)
    if miss and (miss[0] + miss[1]) / miss[2] > MISSED:
        way = "、".join(f"{n} 次{t}" for n, t in ((miss[0], "掉得比「壞」多"), (miss[1], "升得比「好」多")) if n)
        fix.append(Fix(sum(miss[:2]) / miss[2] * .5, 3, f"過去 {miss[2]} 次一年的利潤率變動，有 {way}：情境第 1 年的範圍太窄，要拉開", "第 1 年的範圍太窄"))
    ring = " ".join(d.doc.get("因果", "最重要的一圈")["text"])
    if ring and not NONE.search(ring) and not turning(m):
        fix.append(Fix(.35, 3, "文字寫了會自己放大的一圈，模型裡卻沒有轉起來，好壞兩頭都會低估：接起來，或寫「沒有把它畫成一圈」和原因", "會自己放大的那一圈沒接上"))
    a, z = spread(m)[2][:1], rerank(m)[:1]
    if a and z and a[0][0].i != z[0][0].i:
        v = z[0][0]
        lo, hi, _ = reach(m, v)
        own = [x for x in (v.bad, v.now, v.good) if x is not None]
        fix.append(Fix(z[0][1] * .6, 3, f"「{v.name}」在三種情境裡走到 {to(k.show(lo, v.unit), k.show(hi, v.unit))}，範圍只寫 {to(k.show(min(own), v.unit), k.show(max(own), v.unit))}。照情境重算，它才是第一名（{b.pct(z[0][1])}）：兩邊要一致", "範圍寫得比情境窄"))
    if not m.past:
        fix.append(Fix(.05, 3, "還沒拿過去試算，不知道這個結構以前準不準"))
    s = {x["name"]: x for x in m.stories}
    return ("、".join(f"{n} {m.val(s[n]['end'])}" for n in ("壞", "中", "好") if n in s) + f"（{m.end()}）") if s else "還沒寫三種情境", fix


def surer(m, d):
    mid, sd, parts = spread(m)
    fix, seen = [], covered(m)
    if not parts:
        return "沒有會變的東西", fix
    got = sum(p for v, p in parts if v.i in seen)
    if got < SEEN:
        v, p = next((v, p) for v, p in parts if v.i not in seen)
        fix.append(Fix(1 - got, 4, f"要盯的變數只解釋 {b.pct(got)} 的不確定：補上「{v.name}」（{b.pct(p)}）"))
    dull = [w["v"].name for w in m.watch if w["r"].get("跨過多少就是變了", "") in ("", b.TODO)]
    if dull:
        fix.append(Fix(.15, 4, f"{'、'.join(f'「{n}」' for n in dull)}沒寫跨過多少才算變了"))
    top = seen.get(parts[0][0].i)
    if top and top["r"].get("跨過多少就是變了", "") not in ("", b.TODO) and not re.search(r"\d|[一二兩三四五六七八九]成|一半|虧|負", top["r"]["跨過多少就是變了"]):
        fix.append(Fix(.3, 4, f"最該先弄清楚的「{parts[0][0].name}」，跨過多少沒有寫成數字：「{b.clean(top['r']['跨過多少就是變了'])}」"))
    if top and re.search(r"沒有(揭露|公布|公開)|沒揭露", " ".join(top["r"].values())):
        fix.append(Fix(.3, 4, f"最該先弄清楚的「{parts[0][0].name}」，公司沒有公布：找一個會跟著它動、看得到的數字代替"))
    late = [w["v"].name for w in m.watch if not re.search(r"每|單季|半年|20\d\d|年報|季報|公告", w["r"].get("什麼時候、去哪裡看", ""))]
    if late:
        fix.append(Fix(.15, 4, f"{'、'.join(f'「{n}」' for n in late)}沒寫什麼時候看得到"))
    v, p = parts[0]
    return f"{m.end()}大約在 {to(m.val(mid - sd), m.val(mid + sd))}；「{v.name}」一件就占不確定的 {b.pct(p)}", fix


def review(m, d):
    """五項各過不過，和要補的事，最該先補的排前面。"""
    out, todo = [], []
    for i, f in enumerate((keep, stand, deep, onward, surer)):
        say, fix = f(m, d)
        # 還沒拿過去試算的先不算沒過：2026 年底沒有一家做過，全部不過就看不出差別
        out.append(Item(ITEMS[i], ASKS[i], not [x for x in fix if "拿過去試算" not in x.text], say))
        todo += fix
    return out, sorted(todo, key=lambda x: -x.weight)


USES = {"方向": ("說得準", "說不準"), "主角": ("分得出來", "分不出來"), "幅度": ("可以引用", "先不要引用")}
PLAIN = {"方向": "往上還是往下", "主角": "哪件事最重要", "幅度": "差幾點"}   # 給沒讀過標準的人看的說法


def trust(m, todo):
    """現在可以拿它說什麼：往上還是往下、哪一件事最重要、差幾點。回傳 [(哪一樣, 可不可以, 為什麼)]。"""
    now, base, by = m.base[m.by][0], m.base[m.by][-1], "ROIC " if m.by == "ROIC" else m.by
    ends = [s["end"] for s in m.stories if s["end"] is not None]
    way = {1 if x - now > m.tiny else -1 if x - now < -m.tiny else 0 for x in (*ends, base)}
    if ends and way in ({1}, {-1}):
        nop = [o["稅後營業利益"][-1] for o in (*(s["out"] for s in m.stories), m.base)]
        old = m.base["稅後營業利益"][0]
        both = m.by == "ROIC" and min(nop) < old < max(nop)  # ROIC 會掉，不代表賺的錢會變少
        out = [("方向", True, f"三種情境和什麼都不變，{by}都比現在{'高' if way == {1} else '低'}" + (f"。這只說得準 ROIC：一年賺的錢可能是 {to(k.show(min(nop), m.money), k.show(max(nop), m.money))}，現在是 {k.show(old, m.money)}" if both else ""))]
    else:
        out = [("方向", False, f"往上往下都有可能：{m.end()}從 {to(m.val(min(ends)), m.val(max(ends)))}，現在是 {m.val(now)}" if ends else "還沒寫三種情境")]
    mid, sd, parts = spread(m)
    if not parts:
        return out
    (v, p), q, far = parts[0], parts[1][1] if len(parts) > 1 else 0, rerank(m)[0]
    if v.i in {v.i for v, _, e in assumed(m) if not e}:
        out.append(("主角", False, f"第一名「{v.name}」兩頭都是假設，換個數字排名就會變"))
    elif far[0].i != v.i:
        out.append(("主角", False, f"照寫的範圍是「{v.name}」；照三種情境走到的地方，第一名變成「{far[0].name}」（{b.pct(far[1])}）"))
    elif p < q * AHEAD:
        out.append(("主角", False, f"「{v.name}」和「{parts[1][0].name}」差不多，占不確定的 {b.pct(p)} 和 {b.pct(q)}"))
    else:
        out.append(("主角", True, f"「{v.name}」占不確定的 {b.pct(p)}" + (f"，第二名 {b.pct(q)}" if q else "")))
    why = [x.size for x in todo if x.size]
    out.append(("幅度", not why, "、".join(why) if why else f"{m.end()}大約 {to(m.val(mid - sd), m.val(mid + sd))}"))
    return out


def lines(m, d):
    """寫回資料檔的那幾行：讀 .md 的人和 Agent 都看得到現在能信到哪裡。"""
    got, todo = review(m, d)
    bad = [x.name for x in got if not x.ok]
    return ["**審核**（程式看得到的那一半，標準在 `.claude/skills/causal-review/`）", "",
            *[f"- {n}（{PLAIN[n]}）{USES[n][0 if ok else 1]}：{say}。" for n, ok, say in trust(m, todo)],
            f"- 五項過了 {len(got) - len(bad)} 項" + (f"，要補的是「{'」「'.join(bad)}」。" if bad else "。") + (f"先補：{todo[0].text}。" if bad else ""), ""]


# ---------- 主程式 ----------
def cards():
    return [c for c in (b.Card(p) for f in (b.HOME, b.LOCAL) for p in b.sheets(f)) if c.model and c.model.ok]


def main(args):
    names = [a for a in args if not a.startswith("-")]
    if not names:
        rows, miss = [], [0] * len(ITEMS)
        for c in cards():
            got, todo = review(c.model, c.d)
            miss = [n + (not x.ok) for n, x in zip(miss, got)]
            can = "、".join(n for n, ok, _ in trust(c.model, todo) if ok) or "都還不能"
            rows.append((sum(x.ok for x in got), c.name, [c.name, *["過" if x.ok else "要補" for x in got], can, todo[0].text if todo else "–"]))
        print(b.table(["公司", *ITEMS, "可以引用的", "先補這一件"], [r for *_, r in sorted(rows, key=lambda x: (-x[0], x[1]))]))
        print(f"\n{len(rows)} 家裡，要補的有：" + "、".join(f"{n} {x} 家" for n, x in zip(ITEMS, miss)) + "。這只是程式看得到的，道理和證據還要人看。")
        return 0
    path = next((f / names[0] / f"{names[0]}.md" for f in (b.HOME, b.LOCAL) if (f / names[0] / f"{names[0]}.md").exists()), None)
    if not path:
        sys.exit(f"找不到 {names[0]} 的資料檔")
    c = b.Card(path)
    if not c.model or not c.model.ok:
        sys.exit(f"{c.name}還沒有算得動的模型，先照 .claude/skills/causal-model/ 建一個")
    got, todo = review(c.model, c.d)
    print(f"# {c.name}：五項過了 {sum(x.ok for x in got)} 項\n")
    print(b.table(["", "要問的", "", "程式看到的"], [[x.name, x.ask, "過" if x.ok else "要補", x.say] for x in got]))
    print("\n**現在可以拿它說什麼**\n")
    print(b.table(["", "", "為什麼"], [[n, USES[n][0 if ok else 1], say] for n, ok, say in trust(c.model, todo)]))
    if todo:
        print("\n**先補這幾件，越上面影響越大**\n")
        print("\n".join(f"{i}. {x.text}（{ITEMS[x.item]}）" for i, x in enumerate(todo, 1)))
    print("\n**模型說得出、財報表面看不到的事**：挑得出一件值得講的，才算有洞察\n")
    print("\n".join(f"- {x.kind}：{x.say}" for x in finds(c.model)) or "- 還沒有")
    m = c.model
    mid, sd, xs = learn(m)
    print(f"\n**先弄清楚哪一件最划算**：{m.what()}大約在 {to(m.val(mid - sd), m.val(mid + sd))}，上下 {m.gap(sd).lstrip('+')}；什麼都不變是 {m.val(m.base[m.by][-1])}\n")
    print(b.table(["照這個順序", "占不確定", f"它 {m.n} {m.era}都看準之後，剩上下", "去哪裡看", "跨過多少就是變了"], [[v.name, b.pct(p), m.gap(x).lstrip("+"), w or "還沒列在要盯的變數", n or "–"] for v, p, x, w, n in xs]))
    print("\n查一次多半只排除其中一頭，縮不了這麼多；這張表只用來排先後。")
    if (t := cross(m)):
        v, w, vs, ws, out = t
        print(f"\n**拿到數字就對這張表**：{m.what().strip()}，其他都停在現在\n")
        print(b.table([f"{v.name} ＼ {w.name}", *(k.show(y, w.unit) for y in ws)], [[k.show(x, v.unit), *(m.val(o) for o in r)] for x, r in zip(vs, out)]))
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.modules.setdefault("review", sys.modules["__main__"])
    sys.exit(main(sys.argv[1:]))
