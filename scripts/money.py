"""把錢攤開來看。ROIC 的分子是一年流過的錢裡留下的那一份，分母是一直壓在裡面的錢；兩堆都是好幾種錢湊成的。

  looks  每一年的兩堆錢：分給誰、誰出的、變成了什麼
  tell   兩個時間點差在哪，寫成人看得懂的句子
  views  同一筆錢換一個地方算，ROIC 會差多少
  flows  這幾年的現金從哪裡來、去了哪裡

只算，不排版。數字全部來自資料檔的「原始數字」，算法跟 build.py 的 ROIC 一樣：留兩個月營收的現金當營運用，分母用期初和期末的平均。
"""
from typing import NamedTuple

import build as b

TTM, PREV = b.TTM, b.PREV
LIFE = 5         # 研發當成投資時，分幾年攤完
SMALL = .005     # 占營收不到 0.5% 的，併進別塊


class Part(NamedTuple):
    """一堆錢裡的一塊。kind 是這種錢的脾氣，決定顏色。"""
    name: str
    v: float
    kind: str


# 每一塊是什麼錢，滑過去會看到
WHAT = {
    "留下": "扣掉所有花費和稅，出錢的人可以分的。這就是 ROIC 的分子",
    "稅": "繳給政府的",
    "成本": "做出東西要花的。以前蓋廠、買機器的錢，也是一年攤一點進到這裡",
    "成本和費用": "公司沒有把成本和費用分開公布",
    "研發": "今年就算花掉，好處以後才來。它其實比較像投資",
    "銷售和管理": "找客戶、管公司花的錢",
    "其他費用": "上面沒有列到的營業費用",
    "研發和其他費用": "公司沒有單獨公布研發",
    "供應商先墊": "貨已經拿了，錢還沒付。不用付利息，所以不算進分母",
    "客戶先付和其他欠的": "客戶先付的錢、還沒付的薪水和稅，跟公司先付出去的互相抵掉之後，是別人先墊的。不用付利息，所以不算進分母",
    "股東": "股東放進來的，加上以前賺了沒有分掉的",
    "借款": "銀行和債主借的，要付利息，到期要還",
    "租賃": "租店、租廠、租機房，以後每個月要付的租金",
    "廠房設備": "用很多年，每年有一部分變成成本",
    "租來的資產": "租來用的店、廠、機房，跟自己買的一樣，每年有一部分變成成本",
    "存貨": "還沒賣掉的東西，賣掉那天才變成成本",
    "應收帳款": "東西賣了，錢還沒收到",
    "買公司多付的": "以前買別家公司，付得比對方帳面多的部分（商譽和無形資產）",
    "營運用的現金": "留兩個月營收的現金，付薪水和貨款用",
    "其他": "預付款、遞延稅、其他資產，扣掉其他欠款之後剩下的",
    "閒錢": "超過兩個月營收的現金。沒有在做本業，所以不算進分母",
    "投資別家": "買別家公司的股票。沒有在做本業，所以不算進分母",
    "以前虧掉的": "股東權益是負的：以前虧的，或還給股東的，比放進來的多",
}


class Look(NamedTuple):
    """一個時間點的兩堆錢，單位跟資料檔一樣。"""
    label: str
    rev: float
    take: list      # 分子：一年收進來的錢，分給誰
    src: list       # 分母：誰出的
    use: list       # 分母：變成了什麼
    free: float     # 不用付報酬的，在 src 最左邊
    press: float    # 投入資本（分母）
    nop: float      # 留下（分子）
    roic: float | None


def before(d, c):
    """算平均要用的上一期。"""
    order = d.years + ([PREV, TTM] if TTM in d.cols else [])
    i = order.index(c)
    return order[i - 1] if i and order[i - 1] in d.ic_keep else None


def pile(d, c):
    """一個時間點的資產負債，拆成一塊一塊。"""
    g = lambda k: d.g(k, c) or 0
    cash, kept = g("現金和短期債券"), min(max(g("現金和短期債券"), 0), d.g("營收", c) / 6)
    x = {"供應商先墊": g("應付帳款"), "股東": g("股東權益"), "借款": g("借款"), "租賃": g("租賃負債"), "廠房設備": g("廠房設備"), "租來的資產": g("租賃資產"),
         "存貨": g("存貨"), "應收帳款": g("應收帳款"), "買公司多付的": g("商譽和無形資產"), "營運用的現金": kept, "閒錢": cash - kept, "投資別家": g("投資別家公司的部位")}
    x["其他"] = sum(x[k] for k in ("供應商先墊", "股東", "借款", "租賃")) - sum(x[k] for k in ("廠房設備", "租來的資產", "存貨", "應收帳款", "買公司多付的", "營運用的現金", "閒錢", "投資別家"))
    return x


def take(d, c):
    """一年收進來的錢分給誰。虧錢的時候沒有「留下」，加起來會比營收多。"""
    g = lambda k: d.g(k, c)
    rev, op, nop = g("營收"), d.mar[c] * g("營收"), d.nop[c]
    gp, rd, sg, spent = g("毛利"), g("研發"), g("銷售和管理"), rev - op
    if gp is None:
        out = [Part("成本和費用", spent - (rd or 0), "gone"), Part("研發", rd or 0, "later")]
    else:
        rest = gp - (rd or 0) - (sg or 0) - op  # 成本、研發、銷售和管理以外的
        apart = rd is not None or g("其他營業費用") is not None or sg is None
        if rest < 0:  # 一次性的費用公司算在銷售和管理裡，已經加回利益，這裡也要拿掉
            sg, rest = (sg or 0) + rest, 0
        out = [Part("成本", rev - gp, "gone"), Part("研發", rd or 0, "later"), Part("銷售和管理", sg or 0, "gone"), Part("其他費用" if apart else "研發和其他費用", rest, "gone")]
    head = [Part("留下", nop, "keep"), Part("稅", op - nop, "tax")] if op > 0 else []
    return head + [p for p in out if p.v > rev * SMALL]


def looks(d):
    """每一年，和近四季。分母是期初和期末的平均，跟 ROIC 的算法一樣。"""
    out = []
    for c in d.show:
        if c not in d.avg_keep:
            continue
        p, x = before(d, c), pile(d, c)
        if p:
            y = pile(d, p)
            x = {k: (v + y[k]) / 2 for k, v in x.items()}
        rev, other = d.g("營收", c), x["其他"]
        free = x["供應商先墊"] + max(-other, 0)
        src = [Part("供應商先墊", x["供應商先墊"], "free"), Part("客戶先付和其他欠的", max(-other, 0), "free"), Part("股東", max(x["股東"], 0), "own"), Part("借款", x["借款"], "debt"), Part("租賃", x["租賃"], "rent")]
        use = [Part("廠房設備", x["廠房設備"], "slow"), Part("租來的資產", x["租來的資產"], "slow2"), Part("買公司多付的", x["買公司多付的"], "past"), Part("存貨", x["存貨"], "fast"), Part("應收帳款", x["應收帳款"], "fast2"),
               Part("營運用的現金", x["營運用的現金"], "cash"), Part("其他", max(other, 0), "cash"), Part("以前虧掉的", max(-x["股東"], 0), "idle"), Part("閒錢", x["閒錢"], "idle"), Part("投資別家", x["投資別家"], "idle")]
        thin = lambda xs: [q for q in xs if q.v > rev * SMALL]
        out.append(Look("現在" if c == TTM else c, rev, take(d, c), thin(src), thin(use), free, d.avg_keep[c], d.nop[c], d.roic_keep.get(c)))
    return out


# ---------- 兩個時間點差在哪 ----------
def halves(a, z):
    """ROIC 的變動拆成兩半：每收 1 元留下的、每收 1 元壓著的。a、z 是（留下, 壓著）；兩種先後順序各算一次再平均。"""
    (p, q), (r, s) = a, z
    if min(q, s) <= 0:
        return None
    return ((r - p) / q + (r - p) / s) / 2, (p / s - p / q + r / s - r / q) / 2


def coin(v):
    """幾元，照大小決定要不要小數。"""
    return (f"{v:,.0f}" if abs(v) >= 9.95 else f"{v:.1f}".removesuffix(".0")).replace("-", "−").replace("−0", "0" if abs(v) < .05 else "−0")


def point(v):
    t = f"{abs(v) * 100:.1f}" if abs(v) < .0995 else f"{abs(v) * 100:.0f}"
    return t.removesuffix(".0")


def moved(a, z, skip=()):
    """哪一塊變最多。a、z 是 [(名稱, 每收 100 元幾元)]。"""
    x, y = dict(a), dict(z)
    diff = {k: y.get(k, 0) - x.get(k, 0) for k in {**x, **y} if k not in skip}
    return sorted(diff.items(), key=lambda t: -abs(t[1]))


def per(look, parts):
    return [(p.name, p.v / look.rev * 100) for p in parts]


def tell(a, z, u):
    """{模式: (分子的句子, 分母的句子, 合起來)}。a 是以前，z 是現在，u 是單位。"""
    ka, kz, pa, pz = a.nop / a.rev * 100, z.nop / z.rev * 100, a.press / a.rev * 100, z.press / z.rev * 100
    way = lambda x, y, up="變多", down="變少": up if y > x else down
    pad = lambda x: x if x == "現在" else f"{x} "

    def because(parts, want):
        """跟著同一個方向動、變最多的那一兩塊。want 是正的，找變多的；負的找變少的。"""
        xs = [(k, v) for k, v in parts if v * want > 0 and abs(v) >= max(.5, abs(want) * .25)][:2]
        return "、".join(f"{k}{'多' if v > 0 else '少'}了 {coin(abs(v))} 元" for k, v in xs)

    money = lambda x, y: f"{coin(x)} 元變成 {coin(y)} 元"
    top = f"每收 100 元，{'留下' if min(ka, kz) >= 0 else '留下（負的是虧）'}從 {money(ka, kz)}" if abs(kz - ka) >= .5 else f"每收 100 元留下的差不多，都在 {coin(kz)} 元上下"
    why = because(moved(per(a, a.take), per(z, z.take), ("留下",)), ka - kz)  # 留下變多，是因為別的變少
    top += f"，主要是{why}" if why and abs(kz - ka) >= .5 else ""
    low = f"每收 100 元，壓著的從 {money(pa, pz)}" if abs(pz - pa) >= .5 else f"每收 100 元壓著的差不多，都在 {coin(pz)} 元上下"
    free = [(k, -v) for k, v in moved(per(a, a.src), per(z, z.src), ("股東", "借款", "租賃"))]  # 別人先墊的變多，分母就變少
    use = moved(per(a, a.use), per(z, z.use), ("閒錢", "投資別家", "以前虧掉的"))
    lead = sorted(use + free, key=lambda t: -abs(t[1]))
    xs = [(k, v) for k, v in lead if v * (pz - pa) > 0 and abs(v) >= max(.5, abs(pz - pa) * .25)][:2]
    say = "、".join(f"{k}{'多' if (v > 0) != (k in ('供應商先墊', '客戶先付和其他欠的')) else '少'}了 {coin(abs(v))} 元" for k, v in xs)
    low += f"，主要是{say}" if say and abs(pz - pa) >= .5 else ""
    h = halves((ka, pa), (kz, pz))
    one100 = lambda v: f"{'虧' if v < 0 else '留下'} {coin(abs(v))} 元"
    if min(a.nop, z.nop) < 0:  # 虧錢的時候，壓得愈多 ROIC 反而愈好看，拆成幾點沒有意義
        end = ("還在虧，" + ("但虧得變少" if kz > ka else "而且虧得變多") if z.nop < 0 and a.nop < 0 else "從賺變成虧" if z.nop < 0 else "從虧變成賺") + f"：每收 100 元，從{one100(ka)}變成{one100(kz)}"
    elif h is None:
        end = "分母是負的：別人先墊的錢，比生意要用的還多，所以 ROIC 沒有意義" if pz <= 0 else f"{pad(a.label)}的分母是負的，算不出 ROIC，沒辦法直接比"
    elif abs(sum(h)) < .01:
        end = f"ROIC 差不多，都在 {b.pct(z.nop / z.press)} 上下"
    else:
        end = f"ROIC 從 {b.pct(a.nop / a.press)} 變成 {b.pct(z.nop / z.press)}"
        one = lambda x, t: f"{t}{'拉高' if x > 0 else '拉低'} {point(x)} 點"
        end += f"：{one(h[0], '留下' + way(ka, kz))}，{one(h[1], '壓著' + way(pa, pz))}" if min(abs(x) for x in h) >= .005 else f"，幾乎都是因為{'留下' + way(ka, kz) if abs(h[0]) > abs(h[1]) else '壓著' + way(pa, pz)}"
    dn, dc = z.nop - a.nop, z.press - a.press
    much = lambda v: f"{'虧' if v < 0 else ''} {u(abs(v))}"
    amt = f"一年留下的從{much(a.nop)}變成{much(z.nop)}", f"壓著的從 {u(a.press)}變成 {u(z.press)}，{'多' if dc >= 0 else '少'}了 {u(abs(dc))}"
    if min(a.nop, z.nop) <= 0:
        both = "有一頭在虧錢，新放進去的錢賺多少，沒辦法分開算"
    elif dc > 0 and dc >= .1 * abs(a.press) and a.press > 0:
        new, old = dn / dc, a.nop / a.press
        both = f"新放進去的錢，每 100 元一年{'多' if new >= 0 else '少'}賺 {coin(abs(new) * 100)} 元；原本的每 100 元賺 {coin(old * 100)} 元。" + ("新的比舊的差" if new < old - .01 else "新的比舊的好" if new > old + .01 else "新舊差不多")
    elif dc <= 0:
        both = f"壓著的錢變少，賺的{'還變多' if dn > 0 else '也變少'}"
    else:
        both = "壓著的錢沒有多多少，新舊沒辦法分開比"
    return dict(per=(top, low, end), amt=(*amt, both))


# ---------- 同一筆錢，換一個地方算 ----------
def views(d):
    """[(怎麼算, ROIC, 差幾點, 說明)]，用最近一個完整年度。第一列是照這一頁的算法。"""
    if not d.fy or d.roic_keep.get(d.fy[-1], -1) < 0:  # 虧錢的不比，負的報酬換算法沒有意思
        return "", []
    c, p = d.fy[-1], before(d, d.fy[-1])
    mid = lambda f: (f(c) + f(p)) / 2 if p else f(c)
    g = lambda k: mid(lambda y: d.g(k, y) or 0)
    nop, cap, rev = d.nop[c], d.avg_keep[c], d.g("營收", c)
    out = [("照這一頁的算法", nop, cap, "留下 ÷ 壓著的錢")]
    out.append(("供應商不再先墊", nop, cap + g("應付帳款"), "貨到就付錢，這一塊要自己出"))
    ys = d.fy[-LIFE:]
    rd = [d.g("研發", y) for y in ys]
    if len(ys) == LIFE and None not in rd and rd[-1] > rev * .01:  # 研發分五年攤：今年花的先算 1/5，剩下的留在分母
        left = lambda xs: sum(x * (LIFE - 1 - i) / LIFE for i, x in enumerate(reversed(xs)))
        out.append((f"研發當成投資，分 {LIFE} 年攤", nop + (rd[-1] - sum(rd) / LIFE) * (1 - d.tax[c]), cap + (left(rd) + left(rd[:-1])) / 2, "今年的費用變少，分母多出還沒攤完的研發"))
    out.append(("買公司多付的不算", nop, cap - g("商譽和無形資產"), "假設這些生意都是自己長出來的"))
    out.append(("閒錢也算進來", nop, cap + mid(lambda y: pile(d, y)["閒錢"]), "放著沒用的現金，也是出錢的人的錢"))
    base = nop / cap
    rows = [(n, x / y, x / y - base, t) for n, x, y, t in out if y > 0]
    return c, rows[:1] + [r for r in rows[1:] if abs(r[2]) >= .005]


# ---------- 這幾年的現金 ----------
def flows(d):
    """這幾年加起來，現金從哪裡來、去了哪裡。兩邊一樣長；公司沒公布的列在 lack。"""
    ys = [y for y in d.fy if d.g("營業現金流", y) is not None]
    if len(ys) < 3:
        return None
    tot = lambda k: sum(abs(d.g(k, y) or 0) for y in ys)
    lack = [k for k in ("資本支出", "併購", "買進別家股票", "股利", "買回庫藏股") if all(d.g(k, y) is None for y in ys)]
    ocf = sum(d.g("營業現金流", y) for y in ys)
    p = before(d, ys[0]) or ys[0]  # 有前一年年底的帳，才算得出第一年借還多少
    step = lambda k: (d.g(k, ys[-1]) or 0) - (d.g(k, p) or 0)
    debt, cash = step("借款"), step("現金和短期債券")
    src = [Part("本業收到的", max(ocf, 0), "keep"), Part("多借的", max(debt, 0), "debt"), Part("用掉以前的現金", max(-cash, 0), "idle")]
    use = [Part("本業燒掉的", max(-ocf, 0), "bad"), Part("蓋廠、買設備", tot("資本支出"), "slow"), Part("買公司", tot("併購"), "past"), Part("買別家股票", tot("買進別家股票"), "fast"),
           Part("還債", max(-debt, 0), "debt"), Part("股利", tot("股利"), "pay"), Part("買回自家股票", tot("買回庫藏股"), "pay2"), Part("留著的現金", max(cash, 0), "idle")]
    gap = sum(x.v for x in use) - sum(x.v for x in src)
    (src if gap > 0 else use).append(Part("其他", abs(gap), "cash"))
    whole = sum(x.v for x in src)
    thin = lambda xs: [x for x in xs if x.v > whole * SMALL]
    return dict(years=(ys[0], ys[-1]), src=thin(src), use=thin(use), whole=whole, ocf=ocf, lack=lack,
                back=tot("股利") + tot("買回庫藏股"), put=tot("資本支出") + tot("併購") + tot("買進別家股票"), n=len(ys))


FLOW = {
    "本業收到的": "營業現金流：賣東西收到的，扣掉付出去的",
    "多借的": "借款的餘額比開始時多了這麼多",
    "用掉以前的現金": "手上的現金和短期債券變少了",
    "本業燒掉的": "營業現金流是負的：做生意付出去的比收到的多",
    "蓋廠、買設備": "資本支出，會進到分母的廠房設備",
    "買公司": "併購，多半會變成分母裡「買公司多付的」",
    "買別家股票": "投資別家公司，不算進分母",
    "還債": "借款的餘額比開始時少了這麼多",
    "股利": "直接發給股東的現金",
    "買回自家股票": "公司拿現金買回自己的股票，剩下的股東每一股分到比較多",
    "留著的現金": "手上的現金和短期債券變多了",
    "其他": "倒推出來的：發行新股、賣掉資產或股票、付掉的租金（有些會計準則把租金放在這裡）、匯率，和公司沒有單獨列的項目",
}
