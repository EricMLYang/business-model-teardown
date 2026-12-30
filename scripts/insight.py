"""跨公司的計算，照四個目的分：看懂生意差在哪、挑想深入的公司、等好公司變便宜、看什麼會弄壞它。只算，不排版。

門檻和算法寫在 companies/README.md。亂數的起點固定，同一份資料每次算出來都一樣。
"""
import functools
import math
import random
import re
from itertools import combinations
from statistics import mean, median
from typing import NamedTuple

import build as b

TTM = b.TTM
GOOD = b.ROIC_HI          # 過這條線算賺得多，跟評分用同一條
YEARS = 3                 # 至少要有三個年度，才談得上「年年」和「平常」
FIRM, LOOSE = .85, .50    # 排名留住多少算很穩、算會變
FEW = 8                   # 少於 8 家就不算排名


def at(c, n, col=TTM):
    return c.v.get(n, {}).get(col)


def cal(d, col):
    """年度標籤換成曆年，各公司才排得在一起。例：FY26 到 2026 年 1 月底，算 2025 年。"""
    if col == TTM:
        return 9999
    return 2000 + int(re.sub(r"\D", "", col)[-2:]) - (int(d.doc.front.get("年度結束月") or 12) <= 6)


def known(c):
    """有沒有近四季的財報數字可以算。"""
    return TTM in c.d.avg_keep


# ---------- 一、看懂生意差在哪 ----------
SAME, FAR = .10, 2        # ROIC 差一成以內算差不多，留下的錢差兩倍以上算做法不同
CLEAR = 1.5               # 另一邊也差到 1.5 倍，才值得多講一句


def tied(d, col, *names):
    """這一年平均壓在某幾項上的錢，每收 1 元幾元。跟 ROIC 的分母一樣，期初和期末各半。"""
    order, rev = [*d.years, b.PREV, TTM], d.g("營收", col)
    if not rev or all(d.g(n, col) is None for n in names):
        return None
    i = order.index(col)
    first = order[i - 1] if i and order[i - 1] in d.ic_keep else col
    return sum((d.g(n, first) or 0) + (d.g(n, col) or 0) for n in names) / 2 / rev


def hundred(c):
    """每收 1 元：毛利、費用、留下幾元，壓著幾元、壓在哪。ROIC＝留下÷壓著。"""
    d = c.d
    rev, gross = d.g("營收", TTM), d.g("毛利", TTM)
    gm = None if gross is None else gross / rev
    part = {"廠房和店面": tied(d, TTM, "廠房設備", "租賃資產"), "存貨": tied(d, TTM, "存貨"), "併購商譽": tied(d, TTM, "商譽和無形資產"), "客戶欠款": tied(d, TTM, "應收帳款")}
    return dict(keep=d.nop[TTM] / rev, press=d.avg_keep[TTM] / rev, gm=gm, cost=None if gm is None else gm - d.mar[TTM], part={k: v or 0 for k, v in part.items()})


def apart(hi, lo):
    """兩家的 ROIC 差在哪。

    main 差得比較多的那一邊；item 那一邊差最多的一項，和兩家各是多少；
    side 另一邊：兩家各是多少，same 代表也往同一個方向拉開，差不到 CLEAR 倍就是 None。
    """
    x, y = hundred(hi), hundred(lo)
    far = lambda k: max(x[k], y[k]) / min(x[k], y[k]) if min(x[k], y[k]) > 0 else math.inf
    main = "keep" if far("keep") >= far("press") else "press"
    if main == "keep":
        gap = {} if None in (x["gm"], y["gm"]) else {"毛利": (x["gm"], y["gm"], x["gm"] - y["gm"]), "費用": (x["cost"], y["cost"], y["cost"] - x["cost"])}
    else:
        gap = {k: (v, y["part"][k], y["part"][k] - v) for k, v in x["part"].items()}
    item = max(gap, key=lambda k: gap[k][2]) if gap else None
    rest = "press" if main == "keep" else "keep"
    helps = x["press"] < y["press"] if rest == "press" else x["keep"] > y["keep"]
    return dict(main=main, a=x[main], z=y[main], item=(item, *gap[item][:2]) if item and gap[item][2] > 0 else None,
                side=(rest, x[rest], y[rest], helps) if far(rest) >= CLEAR else None)


def fields(pool):
    """同產業、算得出數字的公司：[(產業, [ROIC 由高到低])]，家數多的在前。一家可以在好幾個產業。"""
    box = {}
    for c in pool:
        if known(c):
            for g in dict.fromkeys(g for g, _ in c.groups if g != "還沒分類"):
                box.setdefault(g, []).append(c)
    order = lambda c: -(at(c, "ROIC") if at(c, "ROIC") is not None else -9)
    return sorted(((g, sorted(v, key=order)) for g, v in box.items() if len(v) > 1), key=lambda x: (-len(x[1]), x[0]))


def ends(who):
    """這一組拿哪兩家來比：最高的，和有賺錢的裡面最低的；都在虧就拿虧的。"""
    win = [c for c in who if c.d.nop[TTM] > 0]
    return who[0], (win[-1] if len(win) > 1 else who[-1])


def twins(pool, top=2):
    """ROIC 差不多，做法完全不同：不同產業、ROIC 差一成以內、留下的錢差兩倍以上。回傳 [(轉得快的, 留得多的)]。"""
    ok = [(c, hundred(c)) for c in pool if known(c) and c.d.nop[TTM] > 0 and (at(c, "ROIC") or 0) >= b.ROIC_MID / 2]
    got = []
    for (a, x), (z, y) in combinations(ok, 2):
        r = sorted((at(a, "ROIC"), at(z, "ROIC")))
        far = max(x["keep"], y["keep"]) / min(x["keep"], y["keep"])
        if r[1] <= r[0] * (1 + SAME) and far >= FAR and not {g for g, _ in a.groups} & {g for g, _ in z.groups}:
            got.append((far, (a, z) if x["keep"] < y["keep"] else (z, a)))
    out, used = [], set()
    for _, pair in sorted(got, key=lambda x: -x[0]):
        if not used & set(pair) and len(out) < top:
            out.append(pair)
            used |= set(pair)
    return sorted(out, key=lambda p: -at(p[0], "ROIC"))


WORDS = {"keep": r"毛利|利潤|利益|費用|成本|獲利|賺|虧|折舊|攤銷", "press": r"投入資本|併購|收購|買|蓋|設備|辦公室|商譽|機器|機房|存貨|庫存|店面|租"}


def reason(c, side):
    """這家自己寫的結論裡，最能解釋這一邊的那一句。"""
    said = [c.d.doc.finding.get(k, "") for k in ("總分", "ROIC", "商業本質", "因果")]
    return max(said, key=lambda t: len(set(re.findall(WORDS[side], t))))


# ---------- 二、挑想深入的公司 ----------
class Trait(NamedTuple):
    """一種特色：現在過線就算有；五年中位數也過線，才算平常就這樣。"""
    key: str
    name: str
    line: float
    sign: int      # 1 是越高越特別，-1 是越低越特別
    unit: str      # 元：每收 100 元幾元；%；倍
    get: object    # (d, 欄) → 數字
    ask: str       # 拆這種公司，先問什麼


def turns(d, col):
    a = d.avg_keep.get(col)
    return d.g("營收", col) / a if a and a > 0 else None


over = lambda n: lambda d, col: None if d.g(n, col) is None or not d.g("營收", col) else d.g(n, col) / d.g("營收", col)
house = lambda d, col: tied(d, col, "廠房設備", "租賃資產")
TRAITS = [
    Trait("keep", "特別賺錢", .20, 1, "元", lambda d, col: d.nop[col] / d.g("營收", col) if col in d.nop else None, "景氣變差時，這個利潤守得住嗎？"),
    Trait("gm", "毛利高", .60, 1, "%", over("毛利"), "客戶為什麼不換掉它？換一次要多痛？"),
    Trait("roic", "ROIC 高", .30, 1, "%", lambda d, col: d.roic_keep.get(col), "這麼好賺，為什麼還沒被搶走？"),
    Trait("light", "資產輕", .05, -1, "元", house, "不用自己出錢買設備，那是誰出的？"),
    Trait("heavy", "資產重", .50, 1, "元", house, "蓋好之後用不滿，怎麼辦？"),
    Trait("fast", "週轉快", 4, 1, "倍", turns, "憑什麼轉得比別人快？是誰先墊錢？"),
    Trait("lab", "研發重", .20, 1, "元", over("研發"), "研發停一年，會少掉什麼？"),
    Trait("buy", "併購多", .50, 1, "元", lambda d, col: tied(d, col, "商譽和無形資產"), "買來的生意，賺回付出去的錢了嗎？"),
]


def norm(d, f):
    """平常的樣子：五年中位數。不到三年就是 None。"""
    x = [v for v in (f(d, y) for y in d.fy) if v is not None]
    return median(x) if len(x) >= YEARS else None


def trait(c, t):
    """（現在, 平常, 平常也過線嗎）；現在沒過線就是 None。"""
    if not known(c):
        return None
    now = t.get(c.d, TTM)
    if now is None or t.sign * now < t.sign * t.line:
        return None
    u = norm(c.d, t.get)
    return now, u, u is not None and t.sign * u >= t.sign * t.line


def shortlist(pool):
    """一種特色先拆一家，產業不重複。先求每種特色都有人，再求有賺錢，最後才比誰離門檻最遠。

    現在和平常取比較不特別的那個來比，免得挑到剛好碰上好年份的。
    """
    pick = []
    for t in TRAITS:
        x = {}
        for c in pool:
            got = trait(c, t)
            if got and got[2]:
                x[c] = min(abs(math.log(max(v, 1e-4) / t.line)) for v in got[:2])
        top = max(x.values(), default=1) or 1
        pick.append([(c, v / top) for c, v in sorted(x.items(), key=lambda kv: -kv[1])])

    @functools.lru_cache(None)
    def best(k, used):
        if k == len(pick):
            return 0, ()
        out = (lambda r: (r[0], (None, *r[1])))(best(k + 1, used))  # 這種特色找不到不重複的，就空著
        for c, v in pick[k]:
            g = c.groups[0][0]
            if g not in used:
                s, rest = best(k + 1, used | {g})
                s += v + 100 + 10 * (c.d.nop[TTM] > 0)
                if s > out[0] + 1e-9:
                    out = (s, (c, *rest))
        return out

    return [(t, c) for t, c in zip(TRAITS, best(0, frozenset())[1]) if c]


low = lambda c: (at(c, "ROIC") or 0)
has = lambda c, key: any(trait(c, t) for t in TRAITS if t.key == key)
ODD = [  # 跟直覺相反的：叫什麼, 誰算, 先問什麼
    ("要一直蓋，還是很賺", lambda c: has(c, "heavy") and has(c, "keep"), "憑什麼蓋了就用得滿？"),
    ("毛利很高，本業卻虧錢", lambda c: has(c, "gm") and c.d.nop[TTM] < 0, "錢花去哪了，停得下來嗎？"),
    ("沒什麼資產，轉得又快，還是不賺", lambda c: has(c, "light") and has(c, "fast") and 0 < low(c) < b.ROIC_MID, "那錢被誰拿走了？"),
    ("毛利不高，ROIC 卻有兩位數", lambda c: (at(c, "毛利率") or 1) < .35 and low(c) >= .10, "薄利怎麼變成高報酬？"),
]


# ---------- 三、等好公司變便宜 ----------
ALMOST = .12              # ROIC 到這裡，算差一點就過線
CASH, DEBT = .80, 3       # 收得到的現金至少是淨利的八成；淨負債不超過三年的本業獲利


def passed(d, line=GOOD):
    """每個年度和近四季，ROIC 有沒有過線。自己不用出資本就賺錢的那年算過。"""
    return {c: d.nop[c] > 0 and (d.avg_keep[c] <= 0 or d.roic_keep[c] >= line) for c in [*d.fy, TTM] if c in d.avg_keep}


def steady(d, line=GOOD):
    """年年都過線。"""
    p = passed(d, line)
    return len(p) > YEARS and TTM in p and all(p.values())


def usual(d):
    """ROIC 平常的位置：五年中位數。"""
    return norm(d, lambda d, c: d.roic_keep.get(c))


PILES = [
    ("股價要求不高", "先弄清楚市場在怕什麼"),
    ("股價要求還太高", "等，或等它長得比預期快"),
    ("還沒有股價", "補了股價才知道"),
    ("現在過線，但不是每年", "看是不是剛好碰到好年份"),
    ("差一點過線", "看 ROIC 有沒有在變好"),
]


def pile(c):
    """這家在哪一堆；離好公司還遠的，或沒有財報數字，就是 None。"""
    d, s = c.d, c.s
    if not known(c):
        return None
    if steady(d):
        return 2 if s["odds"] is None else 0 if s["odds"] >= b.ODDS_HI else 1
    return 3 if passed(d)[TTM] else 4 if low(c) >= ALMOST else None


def doubts(c):
    """好公司也要看的三件事，有問題才列出來。"""
    d, out = c.d, []
    ys = [y for y in d.fy if None not in (d.g("淨利", y), d.g("營業現金流", y))]
    ni, cash = sum(d.g("淨利", y) for y in ys), sum(d.g("營業現金流", y) for y in ys)
    if ni > 0 and cash / ni < CASH:
        out.append(f"{len(ys)} 年賺的錢只有 {b.pct(cash / ni)} 變成現金")
    debt = sum(d.g(k, TTM) or 0 for k in ("借款", "租賃負債")) - (d.g("現金和短期債券", TTM) or 0)
    if d.nop[TTM] > 0 and debt / d.nop[TTM] > DEBT:
        out.append(f"淨負債是 {debt / d.nop[TTM]:.1f} 年的本業獲利")
    up = at(c, "營業利益成長")
    if up is not None and up < 0:
        out.append(f"本業利益比前一年少 {b.pct(-up)}")
    return out


def half(d, want=b.ODDS_HI):
    """同規模的公司裡，剛好有一半做得到的成長（通膨加回來）。"""
    if d.peer is None:
        return None
    lo, hi = -.3, .8
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if d.odds(mid - d.cpi) >= want else (lo, mid)
    return lo


def price_at(c, grow):
    """股價到多少，要求的成長剛好是 grow。算不出來就是 None。"""
    d, m = c.d, c.s.get("base_margin")
    if not c.s["cap"] or not m or m <= 0 or grow is None:
        return None
    lo, hi = 0, c.s["cap"] * 50
    for _ in range(70):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if d.implied(mid, d.req, m) < grow else (lo, mid)
    p = (lo + d.netfin()) / d.shares
    return p if p > 0 else None


def luck(pool, line=GOOD, times=2000):
    """把每一年的 ROIC 在公司之間打散重排，看碰巧能有幾家年年過線。回傳（實際幾家, 碰巧平均幾家, 碰巧也有這麼多的機率）。"""
    who = [{cal(c.d, y): ok for y, ok in passed(c.d, line).items()} for c in pool if known(c)]
    who = [p for p in who if len(p) > YEARS]
    real = sum(all(p.values()) for p in who)
    cols = {}
    for i, p in enumerate(who):
        for c, ok in p.items():
            cols.setdefault(c, []).append((i, ok))
    rnd, got = random.Random(0), []
    for _ in range(times):
        bad = set()
        for x in cols.values():
            oks = [ok for _, ok in x]
            rnd.shuffle(oks)
            bad.update(i for (i, _), ok in zip(x, oks) if not ok)
        got.append(len(who) - len(bad))
    return real, mean(got), sum(g >= real for g in got) / times


# ---------- 四、看什麼會弄壞它：把各家第 4 節的模型放在一起 ----------
DRIFT = .03               # 什麼都不變，最後 ROIC 自己差 3 點以上，才算會動
LEVERS = [                # 影響最大的變數是哪一種：叫什麼, 名字長什麼樣, 要看什麼。由上往下，先符合的算
    ("拿多少錢去買", r"併購|資本支出|買資產", "下一筆併購或資本支出花多少"),
    ("花 1 元換到多少", r"^每元|^每投資|^每多一元", "新花的錢，隔年換到多少營收"),
    ("多收的錢留下多少", r"留下|利益率|利潤率|開支|幾個人", "營收變多時，營業利益有沒有跟著多"),
    ("賣多少、賣多貴", r"", "訂單、用量和價錢"),
]


def modeled(pool):
    """寫了模型、算得完、三種情境都有的。"""
    return [c for c in pool if c.model and c.model.ok and {"壞", "中", "好"} <= {s["name"] for s in c.model.stories}]


def end(c, name):
    """這個情境走到最後的 ROIC。"""
    return next(s["out"]["ROIC"][-1] for s in c.model.stories if s["name"] == name)


def together(pool):
    """壞情境從同一件事開始的放一起，家數多的在前。"""
    out = {}
    for c in modeled(pool):
        out.setdefault(c.model.start, []).append(c)
    low = lambda c: -9 if c.roic is None else c.roic
    return sorted(((k, sorted(v, key=low, reverse=True)) for k, v in out.items()), key=lambda x: (-len(x[1]), x[0]))


def drift(c):
    """什麼都不變時的 ROIC：現在, 最後, 稅後營業利益變多少, 投入的錢變多少。分母太小、改看金額的不算。"""
    m = c.model
    a, z, p, q = m.base["ROIC"][0], m.base["ROIC"][-1], m.base["稅後營業利益"][0], m.base["稅後營業利益"][-1]
    if m.by != "ROIC" or None in (a, z):
        return None
    grow = q / p - 1 if p > 0 else None
    return a, z, grow, None if grow is None or z <= 0 or a <= 0 else (1 + grow) * a / z - 1


def lever(c):
    """影響最大的變數，和它是哪一種。"""
    r = c.model.tornado[0]
    return next(i for i, (_, look, _) in enumerate(LEVERS) if re.search(look, r["v"].name)), r


def split(d, y):
    """ROIC 從 y 年到近四季差幾點，拆成兩份：賺得多少、投入的錢多少。兩種先後順序各算一次再平均。"""
    keep = lambda k: d.mar[k] * (1 - d.tax[k])
    a, z, p, q = keep(y), keep(TTM), keep(y) / d.roic[y], keep(TTM) / d.roic[TTM]
    return ((z - a) / p + (z - a) / q) / 2, (a / q - a / p + z / q - z / p) / 2


def wide(pool):
    """情境的範圍夠不夠寬：拿過去真的發生過的變動，跟「壞到好」比。回傳 [(實際差多少, 壞, 好)]，和 ROIC 比壞情境還慘的公司：主要是不是投入的錢變多、變多的是不是買公司。
    一年：每家每一年的營業利益率變動，對情境的第 1 年。五年：最早那年到近四季，對情境的最後一年。"""
    one, five, roic, worse = [], [], 0, []
    for c in modeled(pool):
        m, d = c.model, c.d

        def gap(k, t):
            x = [s["out"][k][t] for s in m.stories] + [m.base[k][0]]
            return None if None in x else (min(x[:-1]) - x[-1], max(x[:-1]) - x[-1])
        got = lambda f: [y for y in d.years if f.get(y) is not None]
        ys = got(d.mar)
        one += [(d.mar[z] - d.mar[a], *gap("營業利益率", m.per)) for a, z in zip(ys, ys[1:])]
        if len(ys) > YEARS:
            five.append((d.mar[TTM] - d.mar[ys[0]], *gap("營業利益率", -1)))
        ys, g = got(d.roic), gap("ROIC", -1)
        if len(ys) > YEARS and g and d.roic.get(TTM) and d.roic[ys[0]]:
            roic += 1
            if d.roic[TTM] - d.roic[ys[0]] < g[0]:
                earn, spent = split(d, ys[0])
                more, paid = (g_(TTM) - g_(ys[0]) for g_ in (d.ic.get, lambda y: d.g("商譽和無形資產", y) or 0))
                worse.append((c, spent < earn, more > 0 and paid > more / 2))
    return one, five, roic, worse

# ---------- 哪些數字靠得住 ----------
LAGS = (1, 2, 3)
WATCH = ["毛利率", "資本週轉", "研發占營收", "銷管占營收", "營業利益率", "ROIC", "資本支出占營收", "自由現金流占營收", "現金轉換", "營收成長", "營業利益成長", "投入資本成長"]


def corr(x, y):
    mx, my = mean(x), mean(y)
    a, z = sum((i - mx) ** 2 for i in x), sum((j - my) ** 2 for j in y)
    return sum((i - mx) * (j - my) for i, j in zip(x, y)) / math.sqrt(a * z) if a and z else 0


def rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i])
    out, i = [0] * len(x), 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            out[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def series(pool, n):
    """每家每個年度的數字，照曆年排。"""
    return [{cal(c.d, y): c.v[n][y] for y in c.d.fy if c.v.get(n, {}).get(y) is not None} for c in pool]


def held(rows, lag):
    """隔幾年之後，各家的排名留住多少（等級相關，照家數加權）。1 是完全沒變，0 是重新洗牌。"""
    top = tot = most = 0
    for y in sorted({y for r in rows for y in r}):
        pair = [(r[y], r[y + lag]) for r in rows if y in r and y + lag in r]
        if len(pair) >= FEW:
            x, z = zip(*pair)
            top += corr(rank(x), rank(z)) * len(pair)
            tot += len(pair)
            most = max(most, len(pair))
    return (top / tot, most) if tot else (None, 0)


def lasting(pool, times=300):
    """每個指標的排名能維持多久，由穩到不穩。"""
    out, rnd = [], random.Random(0)
    for n in WATCH:
        rows = [r for r in series(pool, n) if len(r) > 1]
        got = [held(rows, k) for k in LAGS]
        if any(v is None for v, _ in got):
            continue
        # 抽樣重算，看這個數字會晃多少
        draw = sorted(v for v in (held(rnd.choices(rows, k=len(rows)), LAGS[-1])[0] for _ in range(times)) if v is not None)
        avg = mean(v for v, _ in got)
        out.append(dict(name=n, held=[v for v, _ in got], n=got[-1][1], avg=avg, lo=draw[int(len(draw) * .05)], hi=draw[int(len(draw) * .95)], tier=0 if avg >= FIRM else 1 if avg >= LOOSE else 2))
    return sorted(out, key=lambda x: (x["tier"], -x["avg"]))
