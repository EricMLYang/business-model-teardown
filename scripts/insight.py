"""跨公司的計算，照三個目的分：看懂產業、挑想理解的公司、找好公司看股價。只算，不排版。

門檻和算法寫在 companies/README.md。亂數的起點固定，同一份資料每次算出來都一樣。
"""
import functools
import math
import random
import re
from itertools import combinations
from statistics import mean, median, pstdev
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


def turns(d, col):
    a = d.avg_keep.get(col)
    return d.g("營收", col) / a if a and a > 0 else None


over = lambda n: lambda d, col: None if d.g(n, col) is None or not d.g("營收", col) else d.g(n, col) / d.g("營收", col)
house = lambda d, col: tied(d, col, "廠房設備", "租賃資產")


def norm(d, f):
    """平常的樣子：五年中位數。不到三年就是 None。"""
    x = [v for v in (f(d, y) for y in d.fy) if v is not None]
    return median(x) if len(x) >= YEARS else None


# ---------- 一、看懂產業：產業之間、同產業之間，差在哪 ----------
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


# ---------- 一、看懂產業：拿掉產業標籤，照錢長什麼樣子分 ----------
ALIKE = .8                # 換了各種算法，八成以上都分在一起，才算同一組
CUTS = (5, 6, 7)          # 切成幾組都試過
PRESS = {"開根號": lambda x: [math.sqrt(max(v, 0)) for v in x], "取對數": lambda x: [math.log(max(v, 0) + .02) for v in x], "換成名次": lambda x: rank(x)}  # 免得一家特別大，就把整把尺帶走
SHAPE = [                 # 每收 100 元的七個數字：叫什麼, 特別高怎麼說, 特別低怎麼說
    ("毛利", "毛利高", "毛利低"), ("費用", "費用高", "費用低"), ("廠房和店面", "廠房店面多", "幾乎沒廠房"), ("存貨", "存貨多", "幾乎沒存貨"),
    ("客戶欠款", "客戶欠得多", "很快收到錢"), ("併購商譽", "買公司多", "幾乎沒買公司"), ("供應商先墊", "供應商墊得多", "供應商墊得少")]


def shape(c):
    """平常每收 1 元的樣子，照 SHAPE 的順序：五年中位數；不到三年的看近四季。只用每家都有公布的，研發不是每家都分開列。"""
    cost = lambda d, y: None if d.g("毛利", y) is None or d.mar.get(y) is None else max(over("毛利")(d, y) - d.mar[y], 0)
    fs = [over("毛利"), cost, house] + [lambda d, y, n=n: tied(d, y, n) for n in ("存貨", "應收帳款", "商譽和無形資產", "應付帳款")]
    return [next((v for v in (norm(c.d, f), f(c.d, TTM)) if v is not None), 0) for f in fs]


def flat(rows, how):
    """每一欄換成同一把尺：平均 0、標準差 1。"""
    cols = []
    for x in zip(*rows):
        x = PRESS[how](x)
        m, sd = mean(x), pstdev(x) or 1
        cols.append([(v - m) / sd for v in x])
    return [list(r) for r in zip(*cols)]


def ruler(X, n=2):
    """主成分：把好幾個數字壓成一兩把尺，盡量留住各家的差別。回傳 [(留住幾成, 每個數字占多少)]。"""
    p, out = len(X[0]), []
    C = [[sum(r[a] * r[z] for r in X) / len(X) for z in range(p)] for a in range(p)]
    whole = sum(C[k][k] for k in range(p))
    for _ in range(n):
        v = [1 / (k + 1) for k in range(p)]
        for _ in range(500):
            w = [sum(C[a][z] * v[z] for z in range(p)) for a in range(p)]
            size = math.sqrt(sum(x * x for x in w)) or 1
            w = [x / size for x in w]
            done = max(abs(x - y) for x, y in zip(v, w)) < 1e-10
            v = w
            if done:
                break
        big = max(v, key=abs)
        v = [x if big > 0 else -x for x in v]  # 方向固定，每次畫出來才一樣
        out.append((size / whole, v))
        C = [[C[a][z] - size * v[a] * v[z] for z in range(p)] for a in range(p)]
    return out


def merge(X, cuts=CUTS):
    """由近到遠一對一對併起來（華德法），回傳切成幾組時各是誰。"""
    box, mid, out = {k: [k] for k in range(len(X))}, {k: x[:] for k, x in enumerate(X)}, {}
    far = lambda a, z: len(box[a]) * len(box[z]) / (len(box[a]) + len(box[z])) * sum((p - q) ** 2 for p, q in zip(mid[a], mid[z]))
    while len(box) > min(cuts):
        a, z = min(combinations(sorted(box), 2), key=lambda t: far(*t))
        n, k = len(box[a]), len(box[z])
        mid[a] = [(p * n + q * k) / (n + k) for p, q in zip(mid[a], mid.pop(z))]
        box[a] += box.pop(z)
        if len(box) in cuts:
            out[len(box)] = [x[:] for x in box.values()]
    return out


class Alike(NamedTuple):
    axis: dict      # {公司: 在主要那把尺上的位置}
    load: list      # 那把尺：[(哪個數字, 占多少)]，由大到小
    share: tuple    # 第一、第二把尺各留住幾成差別
    luck: tuple     # 數字打散重算，碰巧最多能留住幾成
    groups: list    # [[公司]]：換了各種算法都在一起的
    alone: list     # 找不到長得像的
    pairs: tuple    # 同產業有幾對, 其中長得像的, 長得像的共有幾對, 其中跨產業的
    tie: float      # 那把尺和 ROIC 的排名相關
    ways: int       # 試了幾種分法
    spot: dict      # {公司: 七個數字各排在全部公司的哪裡，0 到 1}
    near: dict      # {兩家: 有多像，0 是最像的一對，1 是最不像的}


@functools.lru_cache(None)
def alike(pool):
    """照錢長什麼樣子分，不看產業。

    自動分群很容易換個算法就換一批人，所以三種壓法、拿掉任何一個數字、切成五到七組，全部試過，八成以上都分在一起的才算一組。
    """
    who = [c for c in pool if known(c)]
    if len(who) < 2 * FEW:
        return None
    rows = [shape(c) for c in who]
    n, p = len(who), len(SHAPE)
    same, ways = [[0] * n for _ in who], 0
    for how in PRESS:
        for skip in (None, *range(p)):
            for part in merge(flat([[v for k, v in enumerate(r) if k != skip] for r in rows], how)).values():
                ways += 1
                for g in part:
                    for a in g:
                        for z in g:
                            same[a][z] += 1
    box = [[k] for k in range(n)]
    while True:
        close, a, z = max((min(same[x][y] for x in box[a] for y in box[z]), -a, -z) for a, z in combinations(range(len(box)), 2))
        if close < ALIKE * ways:
            break
        box[-a] += box.pop(-z)
    X = flat(rows, "換成名次")
    (s1, v1), (s2, _) = ruler(X)
    rnd, luck = random.Random(0), []
    for _ in range(200):
        luck.append([s for s, _ in ruler(flat([*zip(*(rnd.sample(x, n) for x in zip(*rows)))], "換成名次"))])
    axis = {c: sum(x * w for x, w in zip(r, v1)) for c, r in zip(who, X)}
    field = lambda c: {g for g, _ in c.groups if g != "還沒分類"}
    pair = [(field(who[a]) & field(who[z]), any(a in g and z in g for g in box)) for a, z in combinations(range(n), 2)]
    got = [(axis[c], at(c, "ROIC")) for c in who if at(c, "ROIC") is not None]
    top = lambda g: -max(at(who[k], "ROIC") or -9 for k in g)
    gap = sorted((math.dist(X[a], X[z]), a, z) for a, z in combinations(range(n), 2))
    near = {frozenset((who[a], who[z])): k / (len(gap) - 1) for k, (_, a, z) in enumerate(gap)}
    return Alike(axis, sorted(((name, w) for (name, *_), w in zip(SHAPE, v1)), key=lambda t: -t[1]), (s1, s2), tuple(max(x) for x in zip(*luck)),
                 [sorted((who[k] for k in g), key=lambda c: -(at(c, "ROIC") or -9)) for g in sorted(box, key=lambda g: (-len(g), top(g))) if len(g) > 1], [who[g[0]] for g in box if len(g) == 1],
                 (sum(bool(f) for f, _ in pair), sum(bool(f) and s for f, s in pair), sum(s for _, s in pair), sum(s and not f for f, s in pair)), corr(*(rank(x) for x in zip(*got))), ways,
                 {c: [(v - .5) / n for v in x] for c, x in zip(who, zip(*(rank(x) for x in zip(*rows))))}, near)


def looks_like(A, g, few=3):
    """這幾家共同的樣子：只講每一家都站在同一邊的，離中間最遠的先講。"""
    got = []
    for k, (_, high, less) in enumerate(SHAPE):
        x = [A.spot[c][k] - .5 for c in g]
        if min(x) >= .1 or max(x) <= -.1:
            got.append((-min(map(abs, x)), k, high if x[0] > 0 else less))
    return "、".join(t for _, k, t in sorted(sorted(got)[:few], key=lambda t: t[1]))


# ---------- 二、挑想理解的公司：特色 ----------
class Trait(NamedTuple):
    """一種特色：現在過線就算有；五年中位數也過線，才算平常就這樣。"""
    key: str
    name: str
    line: float
    sign: int      # 1 是越高越特別，-1 是越低越特別
    unit: str      # 元：每收 100 元幾元；%；倍
    get: object    # (d, 欄) → 數字
    ask: str       # 拆這種公司，先問什麼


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


def trait(c, t):
    """（現在, 平常, 平常也過線嗎）；現在沒過線就是 None。"""
    if not known(c):
        return None
    now = t.get(c.d, TTM)
    if now is None or t.sign * now < t.sign * t.line:
        return None
    u = norm(c.d, t.get)
    return now, u, u is not None and t.sign * u >= t.sign * t.line


low = lambda c: (at(c, "ROIC") or 0)
has = lambda c, key: any(trait(c, t) for t in TRAITS if t.key == key)


# ---------- 二、挑想理解的公司：說不通的事 ----------
WIDE, CLOSE = 3, .25       # 錢長得像（全部配對裡最像的四分之一），ROIC 卻差三倍以上，才值得問
SWING, STEP = 2, .10      # 換一種算法，ROIC 差兩倍、而且差 10 點以上才列


class Puzzle(NamedTuple):
    """一件說不通的事。a、z 是擺在一起就看得出矛盾的兩個數字：(數字, 是什麼)。"""
    who: tuple      # 哪幾家，主角在前
    a: tuple
    z: tuple
    say: str
    loud: float     # 有多醒目，0 到 1
    tag: str        # 接在公司名字後面的短字


class Kind(NamedTuple):
    """一種反直覺，出現在好幾家身上就值得當成規律去查。"""
    name: str
    ask: str        # 拆的時候先問什麼
    model: bool     # 財報上就看得到，還是要用因果模型往後推才看得到
    items: list


def yuan(v):
    """每收 100 元裡的幾元。"""
    t = f"{abs(v) * 100:.0f}" if abs(v) >= .0995 else f"{abs(v) * 100:.1f}"
    return ("虧 " if v < 0 else "") + t + " 元"


def then(name, rest):
    """名字後面接話，英文名字才空一格。"""
    return name + (" " if name[-1:].isascii() else "") + rest


def back_(c):
    return "虧錢" if c.d.nop[TTM] < 0 else b.pct(at(c, "ROIC")) if at(c, "ROIC") is not None else "–"


def same_money(pool):
    """錢長得像，報酬差好幾倍。每一組挑一對：在全部的配對裡算像的，而且報酬差最多。"""
    got, A = [], alike(tuple(pool))
    for g in A.groups if A else ():
        best = None
        for a, z in combinations(g, 2):  # g 已經照 ROIC 由高到低排
            lose = z.d.nop[TTM] <= 0
            if low(a) >= b.ROIC_MID and A.near[frozenset((a, z))] <= CLOSE and (lose or low(a) >= WIDE * low(z)):
                far = 1 if lose else min(1, math.log(low(a) / low(z)) / math.log(30))
                best = max(best or (0,), (far, -A.near[frozenset((a, z))], a, z), key=lambda t: t[:2])
        if best:
            far, _, a, z = best
            x, y = hundred(a), hundred(z)
            say = lambda c, v: then(c.name, f"{'留下 ' if v['keep'] >= 0 else ''}{yuan(v['keep'])}，" + (f"壓著 {yuan(v['press'])}" if v["press"] > 0 else "不用自己壓錢"))
            got.append(Puzzle((a, z), (back_(a), f"{a.name} ROIC"), (back_(z), f"{z.name} ROIC"), f"平常都是{looks_like(A, (a, z))}。現在每收 100 元，{say(a, x)}；{say(z, y)}", far, f"{back_(a)} 對 {back_(z)}".replace("對 虧", "對虧")))
    return got


def other_way(pool):
    """報酬一樣，做法相反。"""
    got = []
    for a, z in twins(pool):
        x, y = hundred(a), hundred(z)
        got.append(Puzzle((a, z), (yuan(x["keep"]), f"{a.name}每收 100 元留下"), (yuan(y["keep"]), f"{z.name}每收 100 元留下"),
                          f"ROIC 都在 {b.pct((low(a) + low(z)) / 2)} 上下：{then(a.name, '只壓著')} {yuan(x['press'])}，靠轉得快；{then(z.name, '壓著')} {yuan(y['press'])}", min(1, y["keep"] / x["keep"] / 6), f"留下 {yuan(x['keep']).removesuffix(' 元')} 對 {yuan(y['keep'])}"))
    return got


def recount(pool):
    """同一筆生意，換一種算法，報酬差好幾倍。"""
    import money
    got = []
    for c in pool:
        year, rows = money.views(c.d)
        far = [(abs(math.log(r / rows[0][1])), n, r, t) for n, r, gap, t in rows[1:] if r > 0 and rows[0][1] > 0 and abs(gap) >= STEP and not n.startswith("供應商")]
        if far and max(far)[0] >= math.log(SWING):
            k, n, r, t = max(far)
            got.append(Puzzle((c,), (b.pct(rows[0][1]), f"{year} 的 ROIC"), (b.pct(r), n), t, min(1, k / math.log(8)), f"{b.pct(rows[0][1])} → {b.pct(r)}"))
    return got


def self_move(pool, up):
    """什麼都不變，報酬自己會動。"""
    got = []
    for c in modeled(pool):
        x = drift(c)
        if x and (x[1] - x[0]) * (1 if up else -1) >= DRIFT:
            a, z, earn, put = x
            say = "本業從虧錢變賺錢" if a < 0 < z else f"獲利{more(earn)}，投入的錢{more(put)}" if None not in (earn, put) else ""
            got.append(Puzzle((c,), (b.pct(a), "ROIC，現在"), (b.pct(z), "五年後"), say, min(1, abs(z - a) * 3), f"{b.pct(a)} → {b.pct(z)}"))
    return got


more = lambda v: f"{'多' if v >= 0 else '少'} {b.pct(abs(v))}"


def told(pool, *kinds):
    """各家模型自己看到的，一家一件。"""
    import review
    got = []
    for c in modeled(pool):
        xs = [f for f in review.finds(c.model) if f.kind in kinds and f.a]
        if xs:
            also = [n for f in xs[1:] for n in re.findall(r"^「(.+?)」", f.say)]
            got.append(Puzzle((c,), xs[0].a, xs[0].z, xs[0].say + (f"。「{'」「'.join(also)}」也是" if also else ""), xs[0].loud, re.match(r"「(.+?)」", xs[0].say)[1]))
    return got


def odd(pool, f, a, z, tag):
    """跟常識相反的。離常識愈遠的排前面：看後面那個數字。"""
    got = [Puzzle((c,), a(c), z(c), "", abs(hundred(c)["keep"]), tag(c)) for c in pool if known(c) and f(c)]
    top = max((p.loud for p in got), default=1) or 1
    return [p._replace(loud=.5 * p.loud / top) for p in got]


def puzzles(pool):
    """[Kind]，每一種裡面醒目的排前面。沒有公司的那一種不列。"""
    keep, gm, roic = (lambda c: (yuan(hundred(c)["keep"]), "每收 100 元留下")), (lambda c: (b.pct(at(c, "毛利率")), "毛利率")), (lambda c: (back_(c), "ROIC"))
    built = lambda c: (yuan(house(c.d, TTM)), "每收 100 元，壓在廠房設備的")
    fast = lambda c: (f"{turns(c.d, TTM):.1f} 倍", "投入 1 元，一年做幾元生意")
    lose = lambda c: (yuan(hundred(c)["keep"]), "每收 100 元")
    out = [
        Kind("錢長得像，報酬差好幾倍", "長得這麼像，差在哪一步？", False, same_money(pool)),
        Kind("什麼都不變，報酬自己往下", "哪一筆已經花掉的錢，還沒算進來？", True, self_move(pool, False)),
        Kind("大家盯的數字，不決定報酬", "那它決定什麼？真正決定報酬的是哪一個？", True, told(pool, "決定要多少錢，不決定報酬", "大家會看，其實不重要")),
        Kind("賺得更多，報酬卻更低", "多賺的那一塊，花了多少錢才換到？", True, told(pool, "賺得多，報酬反而低", "多了反而不好")),
        Kind("換一種算法，報酬差好幾倍", "哪一種算法，才是這門生意真正的報酬？", False, recount(pool)),
        Kind("報酬一樣，做法相反", "兩種做法，哪一種比較難被搶走？", False, other_way(pool)),
        Kind("什麼都不變，報酬自己往上", "是真的變好，還是投入的錢自己變少？", True, self_move(pool, True)),
        Kind("一個數字就翻過來", "它現在離那條線多遠，誰決定它？", True, told(pool, "一個數字就翻過來")),
        Kind("要一直蓋，還是很賺", "憑什麼蓋了就用得滿？", False, odd(pool, lambda c: has(c, "heavy") and has(c, "keep"), built, keep, lambda c: f"廠房壓 {built(c)[0]}，留下 {keep(c)[0]}")),
        Kind("毛利很高，本業卻虧錢", "錢花去哪了，停得下來嗎？", False, odd(pool, lambda c: has(c, "gm") and c.d.nop[TTM] < 0, gm, lose, lambda c: f"毛利 {gm(c)[0]}，{lose(c)[0]}")),
        Kind("沒什麼資產、轉得又快，還是不賺", "那錢被誰拿走了？", False, odd(pool, lambda c: has(c, "light") and has(c, "fast") and 0 < low(c) < b.ROIC_MID, fast, roic, lambda c: f"一年轉 {fast(c)[0]}，ROIC {back_(c)}")),
        Kind("毛利不高，ROIC 卻有兩位數", "薄利怎麼變成高報酬？", False, odd(pool, lambda c: (at(c, "毛利率") or 1) < .35 and low(c) >= .10, gm, roic, lambda c: f"毛利 {gm(c)[0]}，ROIC {back_(c)}")),
    ]
    return [k._replace(items=sorted(k.items, key=lambda p: -p.loud)) for k in out if k.items]


def start_with(kinds, top=6):
    """先拆哪幾家：一種反直覺挑最醒目的一件，公司和產業都不重複。回傳 [(Kind, Puzzle)]。"""
    out, used, field = [], set(), set()
    for k in kinds:
        for p in k.items:
            g = p.who[0].groups[0][0]
            if len(out) < top and not used & set(p.who) and g not in field:
                out.append((k, p))
                used |= set(p.who)
                field.add(g)
                break
    return out


# ---------- 三、找好公司，看股價 ----------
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


COUNTED = ["壞情境也撐得住", "中情境就撐得住", "要好情境才撐得住", "連好情境都不夠"]   # 現在的股價算進了哪一種情境
RUN = 1.5                 # 每年要長一倍半以上，就當作撐不住


def still(c, name):
    """照這個情境走完五年，之後五年每年還要長多少，才撐得住現在的股價。

    算法跟第 6 節的「股價的要求」一樣，只是前五年換成模型自己算出來的現金。走到第五年還在虧，或長再快也不夠，都是 inf；沒有股價是 None。
    """
    d, m = c.d, c.model
    if not c.s["cap"] or c not in modeled([c]):
        return None
    o = next(s["out"] for s in m.stories if s["name"] == name)
    r, gt, ev, cash, n5 = d.req, d.gt, c.s["ev"] * d.u.k / b.Unit(m.money).k, o["留下的現金"], o["稅後營業利益"][-1]
    if n5 <= 0:
        return math.inf
    back = min(.5, max(r, d.med_own or 0))
    first = sum((cash[t] - cash[t - 1]) / (1 + r) ** t for t in range(1, len(cash)))

    def worth(g):
        n, v = n5, first
        for y in range(len(cash), 11):
            x = n * (1 + g)
            v += (x - max(x - n, 0) / back) / (1 + r) ** y
            n = x
        return v + n * (1 + gt) * (1 - gt / back) / (r - gt) / (1 + r) ** 10

    lo, hi = -.5, RUN
    if ev >= worth(hi):
        return math.inf
    for _ in range(50 if ev > worth(lo) else 0):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if worth(mid) < ev else (lo, mid)
    return lo


def counted(c):
    """現在的股價算進了哪一種情境：0 到 3，照 COUNTED；沒有股價是 None。撐得住，是之後五年要的成長，同規模的公司有一半做得到。"""
    x = [still(c, n) for n in ("壞", "中", "好")]
    return None if None in x else next((k for k, g in enumerate(x) if g <= half(c.d)), 3)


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


# ---------- 二和三都會用：把各家第 4 節的模型放在一起 ----------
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
    """情境的範圍夠不夠寬：拿過去真的發生過的變動，跟「壞到好」比。回傳 (一年, 五年, 幾家算得出 ROIC, 比壞情境還慘的公司, 幾次不能比)。
    前兩個是 [(實際差多少, 壞, 好)]。一年：每家每一年的營業利益率變動，對情境的第 1 年。五年：最早那年到近四季，對情境的最後一年。
    一年的只比「現在再來一次，還在過去走過的高低之間」的：現在就在最高點的公司，過去往上的那幾次不能拿來說「好」寫得太保守。
    比壞情境還慘的公司看 ROIC：主要是不是投入的錢變多、變多的是不是買公司。"""
    one, five, roic, worse, skip = [], [], 0, [], 0
    for c in modeled(pool):
        m, d = c.model, c.d

        def gap(k, t):
            x = [s["out"][k][t] for s in m.stories] + [m.base[k][0]]
            return None if None in x else (min(x[:-1]) - x[-1], max(x[:-1]) - x[-1])
        got = lambda f: [y for y in d.years if f.get(y) is not None]
        ys = got(d.mar)
        now, past, lim = m.base["營業利益率"][0], [d.mar[y] for y in ys], gap("營業利益率", m.per)
        if lim and past:
            step = [d.mar[z] - d.mar[a] for a, z in zip(ys, ys[1:])]
            can = [x for x in step if min(past) <= now + x <= max(past)]
            one, skip = one + [(x, *lim) for x in can], skip + len(step) - len(can)
        if len(ys) > YEARS:
            five.append((d.mar[TTM] - d.mar[ys[0]], *gap("營業利益率", -1)))
        ys, g = got(d.roic), gap("ROIC", -1)
        if len(ys) > YEARS and g and d.roic.get(TTM) and d.roic[ys[0]]:
            roic += 1
            if d.roic[TTM] - d.roic[ys[0]] < g[0]:
                earn, spent = split(d, ys[0])
                more, paid = (g_(TTM) - g_(ys[0]) for g_ in (d.ic.get, lambda y: d.g("商譽和無形資產", y) or 0))
                worse.append((c, spent < earn, more > 0 and paid > more / 2))
    return one, five, roic, worse, skip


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
