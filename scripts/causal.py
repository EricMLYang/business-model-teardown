#!/usr/bin/env python3
"""因果模型：讀公司資料檔第 4 節的公式，算出動哪一個影響最大、多久看得到、幾件事一起發生會怎樣。

    python scripts/causal.py largan                      印出這家的結果
    python scripts/causal.py largan 毛利率=45%            先改幾個變數，看結果差多少
    python scripts/causal.py largan 毛利率=45%→47%→50%    每一期不一樣
    python scripts/causal.py largan --clues              從第 2 節算出可以拿來當變數的數字，和過去的高低

模型寫在 companies/<公司>/<公司>.md：第 4 節「模型：…」開頭的小節、第 6 節的三種情境、第 7 節要盯的變數。
只算，不排版；排版在 causal_page.py。怎麼寫、怎麼看結果，在 .claude/skills/causal-model/。只用 Python 內建功能。
"""
import re
import sys
from functools import cached_property
from itertools import combinations
from math import factorial

import build as b

# ---------- 門檻：都是自己定的，只決定要不要提醒 ----------
OFF = .03            # 起點跟第 2 節差超過 3%，要改
DRIFT = .05          # 公式算出來的現在，跟寫的現在差超過 5%，提醒
SOON = .8            # 影響出來八成，算已經看得到
SCAR = .25           # 只壞一期，最後還留著四分之一以上，算會留下來
MANY = 12            # 會變的東西超過這麼多，提醒先砍
WILD, THIN, HUGE = .6, .4, 1   # ROIC 高過或低過六成而且投入資本不到營收的四成，或 ROIC 高過 100%：分母太小，改看稅後營業利益
FAR = 8              # 要變動到寫的範圍的這麼多倍才碰得到底線，就當作碰不到
WATCH = (3, 5)       # 要盯的變數，三到五個

STOCK = "用股票付的"   # 模型裡有這個變數，算缺多少現金時就扣掉它：拿自己的股票去買公司，不用掏現金
OUT = ("營收", "營業利益", "投入資本")   # 每個模型都要算得出這三個，ROIC 由它們來
WHO = ("外部", "公司決定")
SELF = "定義"                           # 算式本來就成立，不用證據
PROOF = (SELF, *b.EVIDENCE)
WEAK = {"直接證據": 0, "代理變數": 1, "假設": 2}
FIX = "固定"            # 往壞、往好都寫固定：刻意不動它，不用提醒
# 壞情境從哪件事開始。用同一組說法，總覽才數得出哪幾家會一起壞：前五種是大環境，會同時打到好幾家；後面是各家自己的事
SHARED = ("AI 的錢停下來", "AI 搶走它的生意", "缺貨結束，庫存太多", "房貸管制變嚴", "店租和人工漲得比營收快")
STARTS = (*SHARED, "出口管制變嚴", "同業搶單或降價", "大客戶或供應商改條件", "新生意晚到", "客戶的新案變少", "自己出事")
SAME = ("", "不變", "現在", "–", "-", FIX)
SET, MOVE, LINK, BACK, STORY, OTHER, WATCHING = "模型：設定", "模型：會變的東西", "模型：怎麼連起來", "模型：拿過去試算", "模型：三種情境裡誰會變", "同一件事的別種解釋", "要盯的變數"
PARTS = (SET, MOVE, LINK, BACK, STORY, OTHER)   # 都在第 4 節
TTM = b.TTM


class Wrong(Exception):
    """寫錯的地方。訊息直接給人看。"""


# ---------- 讀公式 ----------
FLAT = str.maketrans("＋－−–＊×÷／（），、％", "+---**//(),,%")
CALL = {"前期": (1, 2), "現在": (1, 1), "最小": (2, 9), "最大": (2, 9), "次方": (2, 2)}


def tokens(text, names):
    s, i, out = text.translate(FLAT), 0, []
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue
        call = next((k for k in CALL if re.match(re.escape(k) + r"\s*\(", s[i:])), None)
        name = next((n for n in names if s.startswith(n, i)), None)
        m = re.match(r"\d+(?:\.\d+)?%?", s[i:])
        if name and len(name) > len(call or ""):
            out.append(("name", name))
        elif call:
            out.append(("call", call))
        elif m:
            out.append(("num", m[0]))
        elif s[i] in "+-*/(),":
            out.append((s[i], s[i]))
        else:
            bad = re.match(r"[^\s+\-*/(),]+", s[i:])[0]
            raise Wrong(f"公式裡的「{bad}」不是變數，也不是數字")
        i += len(out[-1][1])
    return out


def parse(text, names, at):
    """公式變成樹。葉子：("#", 數字)、("v", 變數)、("p", 變數, 幾期前)、("z", 變數)。"""
    toks, k = tokens(text, names), 0

    def look():
        return toks[k][0] if k < len(toks) else None

    def take(*want):
        nonlocal k
        if k >= len(toks):
            raise Wrong("公式沒寫完")
        t = toks[k]
        if want and t[0] not in want:
            raise Wrong(f"公式在「{t[1]}」這裡看不懂")
        k += 1
        return t

    def expr():
        a = term()
        while look() in ("+", "-"):
            a = (take()[0], a, term())
        return a

    def term():
        a = unary()
        while look() in ("*", "/"):
            a = (take()[0], a, unary())
        return a

    def unary():
        if look() == "-":
            take()
            return ("~", unary())
        kind, v = take("num", "name", "call", "(")
        if kind == "num":
            return ("#", float(v.rstrip("%")) / (100 if v.endswith("%") else 1))
        if kind == "name":
            return ("v", at[v])
        if kind == "(":
            a = expr()
            take(")")
            return a
        take("(")
        args = [expr()]
        while look() == ",":
            take()
            args.append(expr())
        take(")")
        lo, hi = CALL[v]
        if not lo <= len(args) <= hi:
            raise Wrong(f"「{v}」要放 {lo if lo == hi else f'{lo} 到 {hi}'} 個東西")
        if v in ("前期", "現在"):
            if args[0][0] != "v":
                raise Wrong(f"「{v}」裡面只能放一個變數名")
            if v == "現在":
                return ("z", args[0][1])
            n = args[1][1] if len(args) > 1 and args[1][0] == "#" else 1 if len(args) == 1 else 0
            if n < 1 or n != int(n):
                raise Wrong("「前期」的第二個要是整數，例如：前期(設備, 2)")
            return ("p", args[0][1], int(n))
        return ({"最小": "min", "最大": "max", "次方": "pow"}[v], *args)

    tree = expr()
    if k < len(toks):
        raise Wrong(f"公式在「{toks[k][1]}」這裡看不懂")
    return tree


def leaves(tree, kind):
    if tree[0] == kind:
        return {tree[1]}
    return set() if tree[0] in "#vpz" else set().union(*(leaves(x, kind) for x in tree[1:]))


def code(tree, js=False):
    """樹變成程式碼。Python 和網頁用同一棵樹，兩邊算出來要一樣。"""
    k, rest = tree[0], tree[1:]
    if k == "#":
        return repr(rest[0])
    if k == "v":
        return f"V[{rest[0]}][t]"
    if k == "p":
        return f"V[{rest[0]}][{'Math.' if js else ''}max(t-{rest[1]},0)]"
    if k == "z":
        return f"Z[{rest[0]}]"
    a = [code(x, js) for x in rest]
    if k == "~":
        return f"(-{a[0]})"
    if k in ("min", "max", "pow"):
        return f"{'Math.' if js else ''}{k}({','.join(a)})"
    return f"({a[0]}{k}{a[1]})"


def power(a, n):
    if a < 0 and n != int(n):
        raise ValueError
    return a ** n


# ---------- 數字怎麼寫 ----------
def number(s, unit):
    """讀一格數字。單位是 % 的，寫 47.2% 或 47.2 都可以。"""
    t = b.clean(s).translate(FLAT).replace(",", "").replace("+", "").replace(" ", "")
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)(%?)(\D*)", t)
    if not m or m[3] and m[3] != unit.replace(" ", ""):
        raise Wrong(f"「{b.clean(s)}」不是數字")
    if m[2] and unit != "%":
        raise Wrong(f"「{b.clean(s)}」有 %，單位卻寫「{unit or '空白'}」")
    return float(m[1]) / (100 if unit == "%" else 1)


def steps(s, unit):
    """45%→47%→50% 是第 1、2、3 期，之後維持最後一個。"""
    return [number(x, unit) for x in re.split(r"→|->", b.clean(s))]


def trim(t):
    return re.sub(r"(\.\d*?)0+(?=\D|$)", lambda m: m[1].rstrip("."), t, count=1) if "." in t else t


def show(v, unit=""):
    if v is None:
        return "–"
    if unit == "%":
        return trim(b.pct(v, 1))
    a = abs(v)
    t = trim(f"{v:,.{0 if a >= 100 else 1 if a >= 10 else 3 if a < 1 and unit == '元' else 2}f}").replace("-", "−")
    return f"{'0' if t == '−0' else t}{' ' if unit and unit[0].isascii() is False and t else ''}{unit}".strip()


def points(v, d=1):
    """差幾點。"""
    return "–" if v is None else f"{'+' if round(v * 100, d) > 0 else ''}{trim(f'{v * 100:.{d}f}')} 點".replace("-", "−").replace("−0 點", "0 點")


# ---------- 模型 ----------
class Var:
    def __init__(self, name, unit, why, proof, now=None, who="", rule="", bad=None, good=None):
        self.name, self.unit, self.why, self.proof, self.now, self.who, self.rule, self.bad, self.good = name, unit, why, proof, now, who, rule, bad, good
        self.tree = self.f = None
        self.fix = False
        self.same = self.past = self.base = frozenset()

    @property
    def stock(self):
        """會累積：公式用到自己的前期。"""
        return self.i in self.past


class Causal:
    """一家公司的模型：讀進來、檢查、算完。只要有「要改」的，就只檢查不算。"""

    def __init__(self, d, name="", look=True):
        """d 是 build.Data。look=False 只求算得出來，不檢查寫得好不好。"""
        self.d, self.doc, self.name, self.err, self.warn = d, d.doc, name, [], []
        put = lambda k: b.clean(self.doc.lookup("因果", SET, k))
        self.per = {"年": 1, "季": 4}.get(put("一期"), 0)
        if not self.per:
            self.err.append("設定的一期只能寫：年、季")
        self.n = int(b.num(put("跑幾期")) or 0)
        if not 2 <= self.n <= 40:
            self.err.append("設定的跑幾期要是 2 到 40")
        self.line = b.num(put("底線"))
        if self.line is None:
            self.err.append("設定的底線要寫一個百分比，例如 10%")
        self.start = put("壞情境的起因")
        if self.start not in STARTS:
            self.err.append(f"設定的壞情境的起因只能寫：{'、'.join(STARTS)}")
        self.tax = d.tax.get(TTM)
        self.later = b.num(put("稅率"))  # 近四季的稅率不正常時，以後改用這個；寫「近四季」就一直用近四季的
        if put("稅率") not in ("", TTM) and (self.later is None or not 0 <= self.later < 1):
            self.err.append(f"設定的稅率要寫「{TTM}」或一個百分比，例如 20%")
        self.later = self.tax if self.later is None else self.later
        if self.tax is None or TTM not in d.ic:
            self.err.append("第 2 節沒有近四季的營業利益和投入資本，模型沒有起點可以對帳")
        self.era = "年" if self.per == 1 else "季"
        self.read()
        if not self.err:
            self.connect()
        if not self.err:
            self.try_run()
        self.ok = not self.err
        if self.ok and look:
            self.check()

    # ---------- 讀表 ----------
    def cell(self, r, k, name, unit, f=number):
        try:
            return None if b.clean(r.get(k)) in SAME else f(r[k], unit)
        except Wrong as e:
            self.err.append(f"「{name}」的{k}：{e}")

    def read(self):
        self.vars, doc = [], self.doc
        for r in doc.get("因果", MOVE)["rows"]:
            name, unit = r.get("變數", ""), r.get("單位", "")
            if not name:
                continue
            get = lambda k: self.cell(r, k, name, unit)
            v = Var(name, unit, r.get("範圍怎麼來", ""), r.get("證據", ""), get("現在"), r.get("誰決定", ""), "", get("往壞"), get("往好"))
            v.fix = FIX in (r.get("往壞"), r.get("往好"))
            if v.now is None:
                self.err.append(f"「{name}」要寫現在是多少")
            if v.who not in WHO:
                self.err.append(f"「{name}」的誰決定只能寫：{'、'.join(WHO)}")
            self.vars.append(v)
        for r in doc.get("因果", LINK)["rows"]:
            name, unit = r.get("變數", ""), r.get("單位", "")
            if not name:
                continue
            v = Var(name, unit, r.get("為什麼", ""), r.get("證據", ""), self.cell(r, "現在", name, unit), rule=r.get("怎麼算", ""))
            if not v.rule:
                self.err.append(f"「{name}」要寫怎麼算")
            self.vars.append(v)
        names = [v.name for v in self.vars]
        for i, v in enumerate(self.vars):
            v.i = i
            if names.count(v.name) > 1 and names.index(v.name) == i:
                self.err.append(f"「{v.name}」寫了兩次")
            if re.search(r"[+\-*/(),%→]", v.name.translate(FLAT)) or v.name in CALL:
                self.err.append(f"「{v.name}」不能當名稱：名稱不能有 + − × ÷ 括號 逗號 %，也不能跟「前期、現在、最小、最大、次方」一樣")
            if v.proof not in (PROOF if v.rule else b.EVIDENCE):
                self.err.append(f"「{v.name}」的證據只能寫：{'、'.join(PROOF if v.rule else b.EVIDENCE)}")
            elif v.proof in b.EVIDENCE[:2] and not re.search(r"\[\d+\]|第 2 節", v.why):
                self.err.append(f"「{v.name}」寫了{v.proof}，要附出處編號，例如 [1]；從原始數字算的寫「第 2 節」")
        self.at = {n: i for i, n in enumerate(names)}
        for k in OUT:
            if k not in self.at:
                self.err.append(f"模型要算得出「{k}」")

    # ---------- 接起來 ----------
    def connect(self):
        long = sorted(self.at, key=len, reverse=True)
        for v in self.vars:
            if not v.rule:
                continue
            try:
                v.tree = parse(v.rule, long, self.at)
            except Wrong as e:
                self.err.append(f"「{v.name}」：{e}")
                continue
            v.same, v.past, v.base = (leaves(v.tree, k) for k in "vpz")
            v.f = eval(f"lambda V,Z,t:{code(v.tree)}", {"min": min, "max": max, "pow": power, "__builtins__": {}})  # 只會有上面 code() 寫出來的東西
        if self.err:
            return
        for v in self.vars:
            if v.stock and v.now is None:
                self.err.append(f"「{v.name}」會累積，要寫現在是多少")
        self.order = self.sort(lambda v: v.same, "同一期互相決定，在其中一個公式裡改用「前期(…)」")
        self.order0 = self.sort(lambda v: v.same | v.past | v.base if v.now is None else (), "繞成一圈，至少要有一個寫出現在是多少")

    def sort(self, need, why):
        """照先後排好要算的變數。"""
        done, path, out = set(), [], []

        def visit(i):
            if i in done:
                return
            if i in path:
                raise Wrong("、".join(f"「{self.vars[x].name}」" for x in path[path.index(i):]) + why)
            path.append(i)
            for x in sorted(need(self.vars[i])):
                visit(x)
            path.pop()
            done.add(i)
            out.append(i)

        try:
            for v in self.vars:
                visit(v.i)
        except Wrong as e:
            self.err.append(str(e))
        return [i for i in out if self.vars[i].tree]

    # ---------- 跑 ----------
    def run(self, over=None, cut=None, n=None, start=None):
        """over：{變數: [第 1 期, 第 2 期, …]}，最後一個往後一直用。
        cut：{(原因, 結果): 那個原因照原本的走法}，等於把這條因果剪斷。
        start：第 0 期改用這些數字，試算過去的時候用。"""
        n, over, cut, at0 = n or self.n, over or {}, cut or {}, self.order0
        V = []
        for v in self.vars:
            p, first = over.get(v.i), v.now if start is None else start.get(v.i, None if v.tree else v.now)
            V.append([first] + ([None] * n if v.tree else [p[min(t, len(p)) - 1] if p else v.now for t in range(1, n + 1)]))
        Z = self.Z if hasattr(self, "Z") else [x[0] for x in V]
        if start is not None:
            at0 = self.sort(lambda v: v.same | v.past if V[v.i][0] is None else (), "繞成一圈，試算的表要多寫一個第一年的數字")
        for t in range(n + 1):
            for i in at0 if t == 0 else self.order:
                if t == 0 and V[i][0] is not None:
                    continue
                v, W = self.vars[i], V
                hit = [k for k in cut if k[1] == i]
                if hit:
                    W = list(V)
                    for k in hit:
                        W[k[0]] = cut[k]
                try:
                    V[i][t] = v.f(W, Z, t)
                except ZeroDivisionError:
                    raise Wrong(f"第 {t} 期算「{v.name}」時除以 0")
                except (ValueError, OverflowError):
                    raise Wrong(f"第 {t} 期的「{v.name}」算不出來，檢查次方")
                if t == 0 and Z is not getattr(self, "Z", None):
                    Z[i] = V[i][0]
        return V

    def out(self, V):
        """營收、營業利益、投入資本，換成要看的結果。"""
        rev, op, ic = (V[self.at[k]] for k in OUT)
        nop = [x * (1 - (self.later if t else self.tax)) if x > 0 else x for t, x in enumerate(op)]
        avg = [self.avg0 if self.avg0 else ic[0]] + [(a + z) / 2 for a, z in zip(ic, ic[1:])]
        cash, left, paid = [0], 0, V[self.at[STOCK]] if STOCK in self.at else [0] * len(ic)
        for t in range(1, len(ic)):
            left += nop[t] - (ic[t] - ic[t - 1] - paid[t])
            cash.append(left)
        return {"ROIC": [x * self.per / a if a > 0 else None for x, a in zip(nop, avg)], "稅後營業利益": nop, "營業利益率": [x / r if r else None for x, r in zip(op, rev)],
                "營收": rev, "營業利益": op, "投入資本": ic, "留下的現金": cash}

    def try_run(self):
        d, self.avg0, self.money = self.d, None, self.vars[self.at["營收"]].unit
        k = b.Unit(self.money).k
        same = lambda x: None if x is None else x * d.u.k / k  # 第 2 節的單位換成模型的
        self.real = {}
        for c in d.cols:
            rev, mar = d.g("營收", c), d.mar.get(c)
            self.real[c] = {"營收": same(rev), "營業利益": None if mar is None else same(rev * mar), "投入資本": same(d.ic.get(c)), "ROIC": d.roic.get(c)}
        self.avg0, self.net = same(d.avg[TTM]), same(d.netfin())
        try:
            V = self.run()
        except Wrong as e:
            self.err.append(str(e))
            return
        self.Z, self.V = [x[0] for x in V], V
        self.base = self.out(V)
        for k in OUT:
            mine, true = self.Z[self.at[k]] * (1 if k == "投入資本" else self.per), self.real[TTM][k]
            if abs(mine - true) > OFF * max(abs(true), abs(self.real[TTM]["營收"]) * .1):  # 幾乎打平的公司，差一點點就會超過 3%，所以改跟營收的一成比
                self.err.append(f"起點對不上：模型的「{k}」是 {show(mine, self.money)}，第 2 節的近四季是 {show(true, self.money)}")
        a, z = self.base["ROIC"][0], self.base["ROIC"][-1]
        thin = self.Z[self.at["投入資本"]] < THIN * self.Z[self.at["營收"]] * self.per
        self.by = "稅後營業利益" if a is None or z is None or abs(a) > (WILD if thin else HUGE) else "ROIC"
        now = self.base[self.by][0]
        # 要守的線：看 ROIC 時是底線；看稅後營業利益時，賺錢的公司看會不會比現在少，虧錢的看會不會轉正
        self.goal, self.mark = (self.line, f"是底線 {show(self.line, '%')}") if self.by == "ROIC" else (now, "跟現在賺得一樣多") if now > 0 else (0, "不賺不賠")
        self.fine = now >= self.goal
        # 差多少以下就當作沒差：ROIC 是 0.2 點，金額是現在或最後一期的 1%
        self.tiny = .002 if self.by == "ROIC" else max(abs(now), abs(self.base[self.by][-1])) * .01

    # ---------- 量結果 ----------
    def last(self, over=None, cut=None):
        """跑完看最後一期。"""
        return self.out(self.run(over, cut))[self.by][-1]

    def diff(self, over=None, cut=None):
        x = self.last(over, cut)
        return None if x is None else x - self.base[self.by][-1]

    def gap(self, v, d=1):
        """結果差多少，寫成字。"""
        return points(v, d) if self.by == "ROIC" else "–" if v is None else ("+" if v > 0 else "") + show(v, self.money)

    def say(self, v):
        """多幾點、少幾點。"""
        t = self.gap(v)
        return t if v is None or t[0] not in "+−" else ("多 " if t[0] == "+" else "少 ") + t[1:]

    @cached_property
    def moves(self):
        return [v for v in self.vars if not v.tree and (v.bad is not None or v.good is not None)]

    @cached_property
    def worst(self):
        return {v.i: [v.bad] for v in self.moves if v.bad is not None}

    @cached_property
    def best(self):
        return {v.i: [v.good] for v in self.moves if v.good is not None}

    @cached_property
    def tornado(self):
        """一次只動一個，影響由大到小。"""
        out = []
        allbad = self.diff(self.worst)
        for v in self.moves:
            r = dict(v=v, bad=self.diff({v.i: [v.bad]}) if v.bad is not None else None, good=self.diff({v.i: [v.good]}) if v.good is not None else None)
            r["size"] = abs(r["bad"] or 0) + abs(r["good"] or 0)
            up, dn = self.diff({v.i: [v.now * 1.1]}), self.diff({v.i: [v.now * .9]})
            r["ten"] = abs(up - dn) / 2 if v.now and None not in (up, dn) else None  # 同樣動一成
            keep = {k: x for k, x in self.worst.items() if k != v.i}
            back = self.diff(keep)
            r["save"] = back - allbad if v.bad is not None and None not in (back, allbad) else None  # 全部都壞時，只把它救回來
            r["even"] = self.even(v)
            out.append(r)
        return sorted(out, key=lambda r: -r["size"])

    def even(self, v):
        """要變成多少，最後一期才會剛好在底線（看稅後營業利益時是不賺不賠）。回傳（數字, 在不在寫的範圍裡）；怎麼變都碰不到是 None。"""
        f = lambda x: (lambda y: None if y is None else y - self.goal)(self.last({v.i: [x]}))
        known = [x for x in (v.now, v.bad, v.good) if x is not None]
        grow = re.search(r"成長|變動|漲|增|減", v.name)
        lo = None if min(known) < 0 else 0
        lo = -1 if grow and v.unit == "%" else lo
        hi = 1 if v.unit == "%" and max(known) <= 1 and not grow else None
        a = f(v.now)
        if a is None:
            return None
        step, got = max(abs(x - v.now) for x in known) or abs(v.now) / 2 or 1, []
        for side in (-1, 1):
            x0, y0 = v.now, a
            for k in range(1, 13):
                x = v.now + side * step * 1.6 ** (k - 1)
                x = max(x, lo) if side < 0 and lo is not None else min(x, hi) if side > 0 and hi is not None else x
                try:
                    y = f(x)
                except Wrong:
                    break
                if y is None:
                    break
                if (y > 0) != (y0 > 0):
                    for _ in range(50):
                        m = (x0 + x) / 2
                        ym = f(m)
                        if ym is None:
                            break
                        x0, x = (x0, m) if (ym > 0) != (y0 > 0) else (m, x)
                    got.append((x0 + x) / 2)
                    break
                if x in (lo, hi):
                    break
                x0, y0 = x, y
        if not got:
            return None
        x = min(got, key=lambda x: abs(x - v.now))
        if abs(x - v.now) > FAR * step:  # 遠到不會發生，跟碰不到一樣
            return None
        return x, min(known) <= x <= max(known)

    @cached_property
    def paths(self):
        """影響最大的幾個：只壞一期，跟從此一直壞，每一期差多少。"""
        out = []
        for r in self.tornado:
            v, side = r["v"], "bad" if r["bad"] is not None else "good"
            x = getattr(v, side)
            base = self.base[self.by]
            pick = lambda p: [None if a is None or z is None else a - z for a, z in zip(self.out(self.run({v.i: p}))[self.by], base)]
            once, stay = pick([x, v.now]), pick([x])
            if None in once or None in stay or not any(stay):
                continue
            end, top = stay[-1], max(stay, key=abs)
            seen = next((t for t in range(1, self.n + 1) if end and all(y / end >= SOON for y in stay[t:])), None)
            left = once[-1] / top if top else 0
            out.append(dict(v=v, side=side, once=once, stay=stay, seen=seen, left=left, scar=left >= SCAR))
        return out

    @cached_property
    def edges(self):
        """每一條因果：方向、晚幾期、多重要。重要的算法：每個變數一次動一個，剪斷這條之後，影響少了多少。跟長條同一把尺。"""
        out, up = [], {v.i: self.under(v.i) | {v.i} for v in self.vars}
        tries = [(r["v"].i, x, d) for r in self.tornado for x, d in ((r["v"].bad, r["bad"]), (r["v"].good, r["good"])) if d is not None]
        for v in self.vars:
            for a in sorted((v.same | v.past) - {v.i}):
                lag = 0 if a in v.same else min(x[2] for x in walk(v.tree) if x[0] == "p" and x[1] == a)
                size = sum(abs(d - e) for i, x, d in tries if i in up[a] for e in [self.diff({i: [x]}, {(a, v.i): self.V[a]})] if e is not None) / 2
                out.append(dict(a=a, z=v.i, lag=lag, sign=self.slope(a, v), size=size, proof=v.proof))
        return out

    def slope(self, a, v):
        """a 變多，v 變多還是變少。先動一點點，沒反應再動兩成（有門檻的公式要動夠多才有反應）。"""
        t, base = 1, self.V[a]
        for part in (.001, .2, -.2):
            W = list(self.V)
            step = [x * part if x else part for x in base]
            W[a] = [x + s for x, s in zip(base, step)]
            try:
                y = v.f(W, self.Z, t) - v.f(self.V, self.Z, t)
            except (ZeroDivisionError, ValueError, OverflowError):
                continue
            if abs(y) > 1e-12:
                return 1 if (y > 0) == (step[t] > 0) else -1
        return 0

    @cached_property
    def loops(self):
        """會自己繞回來的圈。＋ 是愈滾愈大（往上往下都會），− 是自己踩煞車。"""
        nxt, found = {}, []
        for e in self.edges:
            nxt.setdefault(e["a"], []).append(e)

        def go(first, path):
            for e in nxt.get(path[-1]["z"] if path else first, []):
                if e["z"] == first:
                    found.append(path + [e])
                elif e["z"] > first and all(e["z"] != p["z"] for p in path) and len(path) < 9 and len(found) < 60:
                    go(first, path + [e])

        for v in self.vars:
            go(v.i, [])
        out, whole = [], self.diff(self.worst) if self.worst else None
        for p in found:
            sign = 1
            for e in p:
                sign *= e["sign"]
            if not sign or whole is None:
                continue
            # 一圈剪哪裡都行，但剪到主線會連別的影響一起剪掉，所以取影響最小的那一刀：至少差這麼多
            cuts = [x for e in p for x in [self.diff(self.worst, {(e["a"], e["z"]): self.V[e["a"]]})] if x is not None]
            if not cuts:
                continue
            without = min(cuts, key=lambda x: abs(whole - x))
            worse = abs(whole) > abs(without)
            kind = "會自己放大" if sign > 0 else "會把這一年的缺口帶到下一年" if worse else "會自己踩煞車"
            out.append(dict(names=[self.vars[e["a"]].name for e in p], sign=sign, worse=worse, kind=kind, lag=sum(e["lag"] for e in p), whole=whole, without=without, size=abs(whole - without),
                            book=all(self.vars[e["z"]].proof == SELF for e in p)))
        return sorted(out, key=lambda x: (x["book"], -x["size"]))

    @property
    def real_loops(self):
        """值得講的圈：不只是帳上的加加減減，而且影響夠大。"""
        return [x for x in self.loops if not x["book"] and x["size"] > max(.005 if self.by == "ROIC" else 0, abs(x["whole"]) * .1)]

    @cached_property
    def doubts(self):
        """最該先查清楚的：影響大、證據弱的排前面。"""
        out = [dict(what=v.name, how="數字和範圍", proof=v.proof, size=r["size"] / 2, v=v) for r in self.tornado for v in [r["v"]]]
        row = {}
        for e in self.edges:
            if e["proof"] != SELF:
                row.setdefault(e["z"], []).append(e)
        out += [dict(what=self.vars[z].name, how="由「" + "、".join(self.vars[e["a"]].name for e in es) + "」決定", proof=self.vars[z].proof, size=max(e["size"] for e in es), v=self.vars[z]) for z, es in row.items()]
        out = [x for x in out if WEAK.get(x["proof"]) and x["size"] > (.001 if self.by == "ROIC" else 0)]
        return sorted(out, key=lambda x: -x["size"] * WEAK[x["proof"]])

    # ---------- 情境 ----------
    @cached_property
    def stories(self):
        rows, table = self.doc.get("股價和市場", "三種情境")["rows"], self.doc.get("因果", STORY)["rows"]
        out = []
        for r in rows if table else ():
            name = r.get("情境", "")
            over = {}
            for x in table:
                v = self.at.get(x.get("變數", ""))
                if v is None or b.clean(x.get(name)) in SAME:
                    continue
                over[v] = steps(x[name], self.vars[v].unit)
            V = self.run(over)
            o = self.out(V)
            low = min(o["留下的現金"])
            out.append(dict(name=name, p=b.num(r.get("機率")), how=r.get("怎麼發生", ""), over=over, V=V, out=o, end=o[self.by][-1],
                            parts=self.share(over), turn=next((t for t in range(1, self.n + 1) if ((9 if o[self.by][t] is None else o[self.by][t]) >= self.goal - abs(self.goal) * .001) != self.fine), None),
                            low=low, when=o["留下的現金"].index(low)))
        return out

    def share(self, over):
        """這個情境跟「什麼都不變」的差，每個變數各占多少。每種先後順序都算一次再平均，加起來剛好等於總差。"""
        ks = list(over)
        if not ks or self.last(over) is None:
            return []
        if len(ks) > 8:  # 太多就用「只有它」和「只少它」的平均
            whole = self.diff(over)
            got = [(k, ((self.diff({k: over[k]}) or 0) + whole - (self.diff({x: over[x] for x in ks if x != k}) or 0)) / 2) for k in ks]
        else:
            m = len(ks)
            val = {s: self.diff({k: over[k] for k in s}) or 0 for n in range(m + 1) for s in combinations(ks, n)}
            got = [(k, sum(factorial(len(s)) * factorial(m - len(s) - 1) / factorial(m) * (val[tuple(x for x in ks if x in s or x == k)] - val[s]) for s in val if k not in s)) for k in ks]
        return sorted(((self.vars[k], x) for k, x in got), key=lambda t: -abs(t[1]))

    @cached_property
    def mean(self):
        """照機率加權。機率是人估的，這個數字只用來比大小。"""
        s = self.stories
        if not s or any(x["p"] is None or x["end"] is None for x in s):
            return None
        return {k: sum(x["p"] * x["out"][k][-1] for x in s) for k in ("ROIC", "稅後營業利益", "營收") if all(x["out"][k][-1] is not None for x in s)}

    @cached_property
    def watch(self):
        """要盯的變數，和每個情境第一期會看到的數字：最早分得出好壞的排前面。"""
        out = []
        for r in self.doc.get("接下來看什麼", WATCHING)["rows"]:
            i = self.at.get(r.get("變數", ""))
            if i is None:
                continue
            v, seen = self.vars[i], [(s["name"], s["V"][i][1]) for s in self.stories]
            x = [y for _, y in seen]
            out.append(dict(r=r, v=v, now=self.Z[i], seen=seen, far=(max(x) - min(x)) / (abs(self.Z[i]) or 1) if x else 0))
        return out

    @cached_property
    def pair(self):
        """影響最大的兩個一起動，結果會是多少。"""
        two = [r["v"] for r in self.tornado if r["v"].bad is not None and r["v"].good is not None][:2]
        if len(two) < 2:
            return None
        a, z = two
        grid = lambda v: sorted({v.bad, v.now, v.good, (v.bad + v.now) / 2, (v.now + v.good) / 2}, key=lambda x: (x - v.bad) / ((v.good - v.bad) or 1))
        xs, ys = grid(a), grid(z)
        return a, z, xs, ys, [[self.last({a.i: [x], z.i: [y]}) for x in xs] for y in ys]

    # ---------- 拿過去試算 ----------
    @cached_property
    def past(self):
        """把當年的變數放進模型，看算出來的跟實際差多少。"""
        t = self.doc.get("因果", BACK)
        cols = (t["head"] or [""])[1:]
        if len(cols) < 3 or not t["rows"]:
            return None
        start, over = {}, {}
        for r in t["rows"]:
            name = list(r.values())[0]
            i = self.at.get(name)
            if i is None:
                self.err.append(f"試算表的「{name}」不在模型裡")
                return None
            v, got = self.vars[i], [self.cell(r, c, name, self.vars[i].unit) for c in cols]
            if got[0] is not None:
                start[i] = got[0]
            if not v.tree:
                if None in got:
                    self.err.append(f"試算表的「{name}」每一年都要有數字")
                    return None
                over[i] = got[1:]
        for v in self.vars:
            if v.stock and v.i not in start:
                if v.name == "投入資本" and self.real.get(cols[0], {}).get("投入資本") is not None:
                    start[v.i] = self.real[cols[0]]["投入資本"]
                    continue
                self.err.append(f"試算表要寫「{v.name}」第一年的數字，它會累積")
                return None
        try:
            V = self.run(over, n=len(cols) - 1, start=start)
        except Wrong as e:
            self.err.append(f"試算過去：{e}")
            return None
        rows = []
        for t, c in enumerate(cols):
            real = self.real.get(c)
            if not real or not real["營收"] or real["營業利益"] is None:
                continue
            rev, op, ic = (V[self.at[k]][t] for k in OUT)
            rows.append(dict(year=c, mine=op / rev if rev else None, true=real["營業利益"] / real["營收"], rev=(rev, real["營收"]), ic=(ic, real["投入資本"])))
        use = [r for r in rows if r["mine"] is not None]
        if len(use) < 3:
            return None
        miss = sum(abs(r["mine"] - r["true"]) for r in use[1:]) / (len(use) - 1)
        lazy = sum(abs(z["true"] - a["true"]) for a, z in zip(use, use[1:])) / (len(use) - 1)  # 什麼都不想，直接猜跟前一年一樣
        way = sum((z["mine"] - a["mine"]) * (z["true"] - a["true"]) > 0 for a, z in zip(use, use[1:]))
        return dict(rows=use, miss=miss, lazy=lazy, way=way, n=len(use) - 1)

    # ---------- 檢查 ----------
    def check(self):
        w, e = self.warn, self.err
        doc, name = self.doc, lambda i: f"「{self.vars[i].name}」"
        used = set().union(*(v.same | v.past | v.base for v in self.vars))
        reach, todo = set(), [self.at[k] for k in (*OUT, STOCK) if k in self.at]
        while todo:
            i = todo.pop()
            if i not in reach:
                reach.add(i)
                todo += self.vars[i].same | self.vars[i].past | self.vars[i].base
        for v in self.vars:
            if v.i not in reach:
                w.append(f"「{v.name}」沒有接到營收、營業利益或投入資本，等於沒作用")
            if not v.tree and not v.fix and v.bad is None and v.good is None:
                w.append(f"「{v.name}」沒寫往壞和往好，敏感性不會算到它")
            if v.tree and not v.past and v.now is not None:  # 用到前期的，起點那一期沒有前一期可以算
                x = v.f(self.V, self.Z, 0)
                if v.now and abs(x / v.now - 1) > DRIFT:
                    w.append(f"「{v.name}」寫的現在是 {show(v.now, v.unit)}，公式算出來是 {show(x, v.unit)}")
            if v.tree and hidden(v.tree):
                w.append(f"「{v.name}」的公式裡藏了 {'、'.join(f'{x:g}' for x in hidden(v.tree))}：拉出來當變數，才看得到它的影響")
            if v.tree:
                try:
                    u = unit(v.tree, self.vars)
                    if u is not None and u != plain(v.unit) and u != ANY:
                        w.append(f"「{v.name}」的單位寫「{v.unit}」，公式算出來是「{u or '倍數或 %'}」")
                except Wrong as x:
                    w.append(f"「{v.name}」：{x}")
        for r in self.tornado:
            v = r["v"]
            if max(r["bad"] or 0, -(r["good"] or 0)) < self.tiny or "反而" in v.why:  # 影響太小的不提；說明過為什麼相反的也不提
                continue
            if (r["bad"] or 0) > 1e-9 and (r["good"] or 0) <= 0:
                w.append(f"「{v.name}」往壞反而變好：方向寫反了，或者模型裡有你沒想到的效果，要說清楚")
            elif (r["bad"] or 0) > 1e-9 or (r["good"] or 0) < -1e-9:
                w.append(f"「{v.name}」有一邊的方向跟往壞、往好相反，太多太少可能都不好，要說清楚")
        if all(self.vars[i].tree for i in self.under(self.at["投入資本"])):
            w.append("「投入資本」不跟著任何會變的東西動，等於成長不用花錢，ROIC 會太漂亮")
        span = {round(abs(x / v.now - 1), 3) for v in self.moves for x in (v.bad, v.good) if v.now and x is not None}
        if len(self.moves) > 2 and len(span) == 1:
            w.append(f"每個範圍都是 ±{b.pct(span.pop())}，看起來是隨手填的。範圍要從過去的高低、同業或公司說過的話來")
        if len(self.moves) > MANY:
            w.append(f"會變的東西有 {len(self.moves)} 個，太多了。先把影響最小的固定住：{'、'.join(r['v'].name for r in self.tornado[MANY:])}")
        # 情境：故事和機率在第 6 節，哪些變數跟著變在第 4 節
        rows, table = doc.get("股價和市場", "三種情境")["rows"], doc.get("因果", STORY)
        names = [r.get("情境") for r in rows]
        for x in table["rows"]:
            i = self.at.get(x.get("變數", ""))
            if i is None:
                e.append(f"情境的「{x.get('變數')}」不在模型裡")
            elif self.vars[i].tree:
                e.append(f"情境的「{x['變數']}」是算出來的，要改的是它的原因")
            else:
                for n in names:
                    self.cell(x, n, x["變數"], self.vars[i].unit, steps)
        if table["rows"] and names != table["head"][1:]:
            e.append(f"情境的名稱和順序，第 4 節和第 6 節要一樣：{'、'.join(names)}")
        if e:
            self.ok = False
            return
        for s in self.stories:
            if s["p"] is None:
                e.append(f"第 6 節「{s['name']}」情境沒寫機率")
            if not s["how"]:
                w.append(f"第 6 節「{s['name']}」情境沒寫怎麼發生")
            if len(s["over"]) == 1:
                w.append(f"「{s['name']}」情境只動一個變數，那是敏感性。情境要寫幾件會一起發生的事")
        if self.stories and not e:
            if abs(sum(s["p"] for s in self.stories) - 1) > .001:
                e.append("三種情境的機率加起來不是 100%")
            for r, s in zip(rows, self.stories):
                for k in ("營收", "營業利益率"):
                    if b.num(r.get(f"五年後{k}")) is None and self.five(s, k) is not None:
                        w.append(f"第 6 節「{s['name']}」的五年後{k}寫成 –<!--={s['name']}情境的五年後{k}-->，程式就會填")
        # 要盯的變數
        rows = [r for r in doc.get("接下來看什麼", WATCHING)["rows"] if r.get("變數")]
        for r in rows:
            if r["變數"] not in self.at:
                e.append(f"要盯的「{r['變數']}」不在模型裡")
        if rows and not WATCH[0] <= len(rows) <= WATCH[1]:
            w.append(f"要盯的變數有 {len(rows)} 個，三到五個就好")
        got = {r["變數"] for r in rows}
        for r in self.tornado[:2]:
            if rows and r["v"].name not in got and not any(self.vars[self.at[g]].tree and r["v"].i in self.under(self.at[g]) for g in got if g in self.at):
                w.append(f"「{r['v'].name}」影響排前兩名，卻沒列在要盯的變數裡")
        self.past  # 試算表寫錯的也要在這裡抓到
        self.ok = not e

    def five(self, s, k):
        """情境走到第五年的營收（第 2 節的單位）或營業利益率。模型不到五年就沒有。"""
        t = 5 * self.per
        if t > self.n:
            return None
        x = s["out"][k][t]
        return x if k == "營業利益率" else x * self.per * b.Unit(self.money).k / self.d.u.k

    def under(self, i):
        """往回找：這個變數由哪些東西決定。"""
        got, todo = set(), [i]
        while todo:
            v = self.vars[todo.pop()]
            for x in v.same | v.past:
                if x not in got:
                    got.add(x)
                    todo.append(x)
        return got

    # ---------- 用說的 ----------
    def end(self):
        return f"第 {self.n} {self.era}"

    def what(self):
        """最後一期的 ROIC，或稅後營業利益。"""
        return f"{self.end()}的 ROIC " if self.by == "ROIC" else f"{self.end()}的{self.by}"

    def val(self, v):
        return show(v, "%") if self.by == "ROIC" else show(v, self.money)

    def turned(self, s):
        """這個情境哪一期越過底線（或不賺不賠）。"""
        return f"第 {s['turn']} {self.era}{self.over(self.fine)}" if s["turn"] else ""

    def over(self, above, full=False):
        """從線的哪一邊越過去，怎麼說。"""
        if self.by == "ROIC":
            return ("跌破" if above else "回到") + "底線" + (f" {show(self.line, '%')}" if full else "")
        return ("賺得比現在少" if above else "賺得比現在多") if self.goal else ("又開始虧錢" if above else "開始賺錢")

    def dip(self):
        """什麼都不變的那條線，中間有沒有先掉再回來，或先升再掉。"""
        y = [x for x in self.base[self.by] if x is not None]
        gap = .01 if self.by == "ROIC" else abs(y[0]) * .1
        lo, hi = min(y), max(y)
        if lo < min(y[0], y[-1]) - gap:
            return f"，中間第 {y.index(lo)} {self.era}會先掉到 {self.val(lo)}"
        if hi > max(y[0], y[-1]) + gap:
            return f"，中間第 {y.index(hi)} {self.era}會先升到 {self.val(hi)}"
        return ""

    def news(self):
        """給頁面和終端機共用的幾句話：[(小標, [句子])]。"""
        o, t, out = self.base, self.tornado, []
        a, z = o[self.by][0], o[self.by][-1]
        flat = abs(z - a) < (.005 if self.by == "ROIC" else abs(a) * .02)
        by = "ROIC " if self.by == "ROIC" else self.by
        big = self.base["ROIC"][0] is not None and self.base["ROIC"][0] > HUGE
        note = "" if self.by == "ROIC" else f"ROIC 現在是 {show(self.base['ROIC'][0], '%')}，再高或低一點都看不出差別，所以這裡改看稅後營業利益。" if big else "投入資本很小，或算出來是負的，ROIC 會變成沒有意義的數字，所以這裡改看稅後營業利益。"
        go = f"到{self.end()}還是差不多，{self.val(z)}" if flat else f"會從 {self.val(a)}{' ' if self.by == 'ROIC' else ''}{'升到' if z > a else '降到'}{self.end()}的 {self.val(z)}"
        out.append(("什麼都不變", [f"從近四季的平均開始，變數全部停住不動，{by}{go}{self.dip()}。{note}"]))
        if t:
            x, say = t[0], []
            side = lambda r, k: f"{'往壞' if k == 'bad' else '往好'}到 {show(getattr(r['v'], k), r['v'].unit)}，{self.say(r[k])}"
            say.append(f"影響最大的是「{x['v'].name}」：{'；'.join(side(x, k) for k in ('bad', 'good') if x[k] is not None)}（{self.what().strip()}，跟什麼都不變比）。")
            ten = max((r for r in t if r["ten"] is not None), key=lambda r: r["ten"], default=None)
            if ten and ten is not x and ten["ten"] >= self.tiny:
                say.append(f"同樣都動一成，最敏感的是「{ten['v'].name}」（{self.gap(ten['ten']).lstrip('+')}）；它沒排第一，是因為可能變動的範圍比較小。")
            hit = [r for r in t if r["even"] and r["even"][1]]
            go = self.over(z >= self.goal, True)
            if hit:
                say.append(f"只動一個就會{go}的有：" + "、".join(f"「{r['v'].name}」到 {show(r['even'][0], r['v'].unit)}" for r in hit) + "。")
            else:
                say.append(f"在寫的範圍裡，沒有哪一個能單獨讓它{go}。")
            whole, parts = self.diff(self.worst), sum(r["bad"] or 0 for r in t)
            if whole and parts and len(self.worst) > 1:
                k = whole / parts
                say.append(f"全部一起往壞，{self.say(whole)}" + (f"，比一個一個加起來（{self.gap(parts)}）{'更糟' if k > 1.1 else '輕一點'}。" if abs(k - 1) > .1 else "，跟一個一個加起來差不多。"))
            out.append(("一次動一個", say))
        if self.paths:
            say = []
            for p in self.paths[:3]:
                v = p["v"]
                when = f"第 {p['seen']} {self.era}就看得到八成以上" if p["seen"] and p["seen"] < self.n else f"到{self.end()}還在擴大"
                say.append(f"「{v.name}」{'變壞' if p['side'] == 'bad' else '變好'}：一直這樣的話，{when}；只有一{self.era}的話，{self.end()}" + (f"還留著 {self.gap(p['once'][-1])}。" if p["scar"] else "大致回到原樣。"))
            out.append(("多久看得到", say))
        real = self.real_loops
        if real:
            say = []
            for x in real[:3]:
                say.append("→".join([*x["names"], x["names"][0]]) + f"：{x['kind']}。全部一起往壞時，有這一圈是 {self.gap(x['whole'])}，沒有是 {self.gap(x['without'])}，{'至少多傷' if x['worse'] else '至少擋掉'} {self.gap(x['size']).lstrip('+')}。")
            out.append(("會自己繞回來的圈", say))
        if self.stories:
            say = []
            for s in self.stories:
                top = "、".join(f"「{v.name}」{self.gap(x)}" for v, x in s["parts"][:2] if abs(x) >= self.tiny / 2)
                say.append(f"{s['name']}（{b.pct(s['p'])}）：{self.what().rstrip()} {self.val(s['end'])}" + (f"，主要來自{top}" if top else "") + (f"，{self.turned(s)}" if s["turn"] else "") + "。")
                if s["low"] < 0:
                    say[-1] += f"最缺錢是第 {s['when']} {self.era}，本業累計要多拿出 {show(-s['low'], self.money)}" + (f"，手上的現金和投資扣掉借款、租賃後是 {show(self.net, self.money)}。" if self.net is not None else "。")
            if self.mean and self.by in self.mean:
                say.append(f"照機率加權是 {self.val(self.mean[self.by])}。機率是人估的，拿來比大小就好。")
            out.append(("幾件事一起發生", say))
        if self.past:
            p = self.past
            out.append(("拿過去試算", [f"營業利益率平均差 {points(p['miss']).lstrip('+')}；什麼都不想、直接猜跟前一年一樣，平均差 {points(p['lazy']).lstrip('+')}。{p['n']} 次變動，方向對了 {p['way']} 次。" + ("模型沒有比亂猜好，結構還要改。" if p["miss"] >= p["lazy"] else "")]))
        if self.doubts:
            out.append(("最該先查清楚", [f"「{x['what']}」{x['how']}：現在是{x['proof']}，牽動 {self.gap(x['size']).lstrip('+')}。" for x in self.doubts[:3]]))
        return out

    def lines(self):
        """寫回 .md 的那一段，也是終端機印的。"""
        if not self.ok:
            return ["模型還不能跑，先改「要改」列的那幾項。", ""]
        p = []
        for t, xs in self.news():
            p += [f"**{t}**", "", *[f"- {x}" for x in xs], ""]
        if self.tornado:
            p += [f"**一次動一個，{self.what()}差多少**", "", b.table(["變數", "現在", "往壞", "往好", "往壞差", "往好差", "同樣動一成", f"到多少會剛好{self.mark}"], [
                [r["v"].name, *[show(x, r["v"].unit) for x in (r["v"].now, r["v"].bad, r["v"].good)], self.gap(r["bad"]), self.gap(r["good"]), self.gap(r["ten"]).lstrip("+"), show(r["even"][0], r["v"].unit) if r["even"] else "碰不到"] for r in self.tornado]), ""]
        if self.stories:
            row = lambda n, o: [n, *[self.val(x) for x in o[self.by]], show(o["營業利益率"][-1], "%"), show(o["營收"][-1] * self.per, self.money)]
            p += ["**三種情境**", "", b.table(["情境", f"現在的{' ROIC' if self.by == 'ROIC' else self.by}", *[f"第 {t} {self.era}" for t in range(1, self.n + 1)], "最後的營業利益率", "最後的年營收"], [row("什麼都不變", self.base)] + [row(s["name"], s["out"]) for s in self.stories]), ""]
        return p


def has(doc):
    return bool(doc.get("因果", LINK)["rows"])


def five(d):
    """第 6 節三種情境的五年後營收和營業利益率：正文寫 –<!--=壞情境的五年後營收-->，程式填。"""
    out = {f"{n}情境的五年後{k}": "–" for n in ("壞", "中", "好") for k in ("營收", "營業利益率")}
    if has(d.doc):
        m = Causal(d, look=False)
        try:
            for s in m.stories if m.ok else ():
                for k in ("營收", "營業利益率"):
                    x = m.five(s, k)
                    out[f"{s['name']}情境的五年後{k}"] = "–" if x is None else b.pct(x, 1) if k == "營業利益率" else f"{x:,.0f}".replace("-", "−")
        except Wrong:
            pass
    return out


# ---------- 單位對不對 ----------
ANY = "?"


UNITS = {0, 1, 2, 4, 12, 30, 52, 360, 365}   # 換算用的數字，不算藏起來的假設


def hidden(tree):
    """公式裡直接寫死的數字，換算用的不算。"""
    return [x[1] for x in walk(tree) if x[0] == "#" and x[1] not in UNITS and not re.fullmatch(r"1(\.0)?e[+-]\d+|10*(\.0)?|0?\.0*1", f"{x[1]!r}")]


def plain(u):
    return "" if u in ("%", "倍", "") else u


def unit(tree, vs):
    """公式算出來是什麼單位。看不出來是 None，純數字是 ANY。單位不同的東西相加會報錯。"""
    k = tree[0]
    if k == "#":
        return None if hidden(tree) else ANY  # 藏起來的數字可能帶著單位，看不出來
    if k in "vpz":
        return plain(vs[tree[1]].unit)
    a = [unit(x, vs) for x in tree[1:]]
    if k == "~":
        return a[0]
    if k in ("+", "-", "min", "max"):
        got = {x for x in a if x not in (None, ANY)}
        if len(got) > 1:
            raise Wrong(f"把單位不同的東西加在一起或拿來比：{'、'.join(sorted(x or '倍數或 %' for x in got))}")
        return None if None in a else got.pop() if got else ANY
    if k == "*":
        real = [x for x in a if x not in ("", ANY)]
        return None if None in a or len(real) > 1 else real[0] if real else "" if "" in a else ANY
    if k == "/":
        x, y = a
        return None if None in a else x if y in ("", ANY) else "" if x == y else None
    return "" if a[0] in ("", ANY) else None


def walk(tree):
    yield tree
    if tree[0] not in "#vpz":
        for x in tree[1:]:
            yield from walk(x)


# ---------- 從公司資料檔找可以當變數的數字 ----------
CLUES = ("營收成長", "毛利率", "研發占營收", "銷管占營收", "營業利益率", "資本支出占營收", "資本週轉", "存貨天數", "應收天數", "應付天數", "ROIC")


def clues(d, v, name):
    """從第 2 節的原始數字算。"""
    import metrics as m
    end = int(b.num(d.doc.front.get("年度結束月")) or 12)
    cols, g, y = d.show, d.g, lambda x: None if x is None else x * d.u.k / 1e8
    at = lambda k, c: v.get(k, {}).get(c if c == TTM else m.year(c, end))
    say = lambda k, x: "–" if x is None else b.pct(x, 1) if k not in ("資本週轉", "存貨天數", "應收天數", "應付天數") else f"{x:.2f}" if k == "資本週轉" else f"{x:.0f}"
    rows = []
    for k in CLUES:
        x = [at(k, c) for c in cols]
        if any(q is not None for q in x):
            got = [q for q in x if q is not None]
            rows.append([k, *[say(k, q) for q in x], say(k, min(got)), say(k, max(got))])
    ratio = lambda f: [None if None in (g("營收", c), f(c)) or not g("營收", c) else f(c) / g("營收", c) for c in cols]
    for k, f in (("廠房設備占營收", lambda c: g("廠房設備", c)), ("投入資本占營收", lambda c: d.ic.get(c)), ("扣掉廠房的資本占營收", lambda c: None if None in (d.ic.get(c), g("廠房設備", c)) else d.ic[c] - g("廠房設備", c)), ("併購占營收", lambda c: g("併購", c))):
        x = ratio(f)
        got = [q for q in x if q is not None]
        if got and any(got):
            rows.append([k, *["–" if q is None else b.pct(q, 1) for q in x], b.pct(min(got), 1), b.pct(max(got), 1)])
    out = [f"{name}：從第 2 節算出來的數字。範圍寫「第 2 節，過去五年最低和最高」就有出處。", "", b.table(["", *cols, "最低", "最高"], rows), ""]
    big = [("營收", lambda c: g("營收", c)), ("營業利益（加回一次性）", lambda c: None if d.mar.get(c) is None or g("營收", c) is None else d.mar[c] * g("營收", c)), ("投入資本", lambda c: d.ic.get(c)), ("廠房設備", lambda c: g("廠房設備", c)), ("商譽和無形資產", lambda c: g("商譽和無形資產", c)), ("資本支出", lambda c: g("資本支出", c)), ("併購", lambda c: g("併購", c))]
    out += [b.table([f"億{d.u.cur}", *cols], [[k, *["–" if f(c) is None else f"{y(f(c)):,.4g}" if abs(y(f(c))) < 1000 else f"{y(f(c)):,.0f}" for c in cols]] for k, f in big]), ""]
    ys = [c for c in d.years if g("營收", c)]
    three = [((g("營收", ys[i + 3]) / g("營收", ys[i])) ** (1 / 3) - 1, ys[i], ys[i + 3]) for i in range(len(ys) - 3)]
    if three:
        lo, hi = min(three), max(three)
        out.append(f"- 營收連續三年平均成長：最低 {b.pct(lo[0], 1)}（{lo[1]} 到 {lo[2]}），最高 {b.pct(hi[0], 1)}（{hi[1]} 到 {hi[2]}）。會一直用五年的成長率，範圍用這個，不要用單一年的高低。")
    ms = [c for c in d.years if d.mar.get(c) is not None]
    step = sorted((abs(d.mar[z] - d.mar[a]), a, z) for a, z in zip(ms, ms[1:]))
    if len(step) > 1:
        out.append(f"- 營業利益率一年的變動：中間那次 {points(step[len(step) // 2][0])[1:]}，最大 {points(step[-1][0])[1:]}（{step[-1][1]} 到 {step[-1][2]}）。情境第 1 年的壞和好要拉開到這麼寬，除非公司已經預告了第 1 年的數字。")
    a, z = d.fy[0] if d.fy else None, TTM
    if a and None not in (g("毛利", a), g("毛利", z), g("營收", a), g("營收", z)):
        dr, dg = g("營收", z) - g("營收", a), g("毛利", z) - g("毛利", a)
        if dr > 0:
            out.append(f"- {a} 到近四季，營收多 {d.u(dr)}，毛利{'多' if dg >= 0 else '少'} {d.u(abs(dg))}：每多收 100 元，成本多 {100 - dg / dr * 100:.0f} 元。固定成本高的公司，這個數字會比平均成本率低。")
        dc, dn = d.ic.get(z, 0) - d.ic.get(a, 0), d.nop.get(z, 0) - d.nop.get(a, 0)
        out.append(f"- 同一段時間，投入資本{'多' if dc >= 0 else '少'} {d.u(abs(dc))}" + (f"（每多收 100 元，多投入 {dc / dr * 100:.0f} 元）" if dr > 0 else "") + f"，稅後營業利益{'多' if dn >= 0 else '少'} {d.u(abs(dn))}。")
    if TTM in d.nop and TTM in d.ic:
        out += [f"- 模型的起點要對上：營收 {d.u(g('營收', z))}，營業利益 {d.u(g('營收', z) * d.mar[z])}（{b.pct(d.mar[z], 1)}），投入資本 {d.u(d.ic[z])}，稅率 {b.pct(d.tax[z], 1)}，去年同季投入資本 {d.u(d.ic.get(b.PREV))}。",
                f"- 投入資本的組成：應收 {d.u(g('應收帳款', z))}、存貨 {d.u(g('存貨', z))}、應付 −{d.u(g('應付帳款', z))}、廠房設備 {d.u(g('廠房設備', z))}、租賃 {d.u(g('租賃資產', z))}、商譽和無形 {d.u(g('商譽和無形資產', z))}" + (f"、留兩個月營收的現金 {d.u(min(max(g('現金和短期債券', z) or 0, 0), g('營收', z) / 6))}" if d.keep else "") + "，加起來不等於投入資本的部分是其他資產和負債。"]
    return "\n".join(out)


# ---------- 主程式 ----------
def main(args):
    names = [a for a in args if not a.startswith("--") and "=" not in a]
    if len(names) != 1:
        sys.exit(__doc__)
    path = next((f / names[0] / f"{names[0]}.md" for f in (b.HOME, b.LOCAL) if (f / names[0] / f"{names[0]}.md").exists()), None)
    if not path:
        sys.exit(f"找不到 {names[0]} 的資料檔。先照 companies/README.md 建一份，至少填第 2 節，模型的起點要跟它對帳")
    card = b.Card(path)
    m = card.model
    if "--clues" in args or not m:
        print(("" if m else "第 4 節還沒有模型。先看下面的數字，再照範本填「模型：…」那幾個小節。\n\n") + clues(card.d, card.v, card.name))
        return 0
    if not m.ok:
        print(f"{m.name}的模型還不能跑，要改 {len(m.err)} 個地方：")
        print("\n".join(f"  - {x}" for x in m.err + m.warn))
        return 1
    over = {}
    for a in (a for a in args if "=" in a):
        k, x = a.split("=", 1)
        i = m.at.get(k.strip())
        if i is None:
            sys.exit(f"模型裡沒有「{k}」。能改的有：{'、'.join(v.name for v in m.vars if not v.tree)}")
        if m.vars[i].tree:
            sys.exit(f"「{k}」是算出來的，要改它的原因：{'、'.join(m.vars[x].name for x in sorted(m.under(i)) if not m.vars[x].tree)}")
        try:
            over[i] = steps(x, m.vars[i].unit)
        except Wrong as e:
            sys.exit(f"「{k}」：{e}")
    if not over:
        print("\n".join(m.lines() + [f"- 注意：{x}" for x in m.warn]))
        return 0
    try:
        o = m.out(m.run(over))
    except Wrong as e:
        sys.exit(str(e))
    rows = [[f"{k}{t}", *[show(x, u) for x in q[k]]] for k, u in (("ROIC", "%"), ("營業利益率", "%"), ("營收", m.money), ("稅後營業利益", m.money), ("投入資本", m.money)) for t, q in (("，改了之後", o), ("，什麼都不變", m.base))]
    print("改了：" + "，".join(f"{m.vars[i].name} {show(m.vars[i].now, m.vars[i].unit)} → {'→'.join(show(x, m.vars[i].unit) for x in p)}" for i, p in over.items()) + "\n")
    print(b.table(["", "現在", *[f"第 {t} {m.era}" for t in range(1, m.n + 1)]], rows))
    print(f"\n{m.what()}差 {m.gap(m.diff(over))}。" + "".join(f"「{v.name}」占 {m.gap(x)}。" for v, x in m.share(over) if len(over) > 1))
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
