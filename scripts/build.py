#!/usr/bin/env python3
"""公司頁產生器：讀每一家的 .md，算數字和分數，把結果寫回 .md，再產生同名的 .html、總覽和查數字頁。

    python scripts/build.py             全部重算
    python scripts/build.py nvidia      一樣全部重算（頁面會互相比較），但只印這一家的提醒
    python scripts/build.py --check     只檢查產生的檔有沒有跟 .md 對上，不改檔

    companies/<公司>/<公司>.md      資料，唯一要改的檔
    companies/<公司>/<公司>.html    這家的頁面
    index.html、search.html         總覽、查數字
    companies/data.json、data.csv   整包資料
    companies/_local/               還有疑慮的公司，格式一樣，不進版控
    .internal/price.js              股價到哪裡才算便宜，等於目標價，只留在這台電腦

只用 Python 內建功能，不用安裝東西。評分規則的說明在 companies/README.md。門檻都是下面的常數，改這裡，所有檔會一起變。
"""
import functools
import hashlib
import json
import os
import pathlib
import re
import sys
from statistics import median

# ---------- 門檻 ----------
S, M, W, U = "強", "普通", "弱", "看不出來"
POINT = {S: 10, M: 5, W: 0, U: 0}
GRADES = [(80, "A", "優先深挖"), (65, "B", "值得深挖"),
          (50, "C", "先放觀察名單"), (35, "D", "現在不值得花時間"), (0, "E", "先跳過")]
SIDE_MIN = 20                      # 公司或價格任一邊低於這個分數，最高只到 C
MAX_UNKNOWN = 2                    # 看不出來的超過這個數，就先不分級
ROIC_HI, ROIC_MID = .15, .08       # 賺得多不多、多投錢多賺多少
SPREAD = [(5, 1), (10, 2), (20, 3)]  # 五年營業利益率高低差（點）→ 不確定性分數，再上去是 4
WIDTH = {1: 4, 2: 10, 3: 16}       # 壞情境的利益率至少要比現在低幾點
ODDS_HI, ODDS_MID = .50, .20       # 同規模公司做得到的比例
RETURN_EXTRA = .05                 # 每年比要求多賺幾點算強
LOSS_MID = -.40                    # 壞情境五年虧到這裡算普通，再多是弱
MULT_LO, MULT_HI = .7, 1.2         # 現在的倍數 ÷ 自己五年中位數
CPI_2015 = 1.4                     # 2015 到 2026 年美國物價約漲四成，只用來挑對照組

# 營收十年年均成長（扣掉通膨）的分布，單位 %。出處：Mauboussin 等，The Base Rate Book，2016，圖 4。
# 3.25 到 7 億那組原表的百分比加起來只有 89%，這裡用同一份報告的筆數表換算。
EDGES = [-25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, 35, 40, 45]
BASE = [
    (325, "營收不到 3.25 億美元", [0, 0, .2, .5, .7, 3.5, 16.7, 29.3, 20.4, 10.5, 6.2, 4.2, 2.7, 1.8, 1.1, 2.1]),
    (700, "營收 3.25 到 7 億美元", [0, 0, .1, .6, 1.8, 6.5, 27.2, 36, 16.7, 5.9, 2.8, 1.3, .7, .3, .1, .1]),
    (1250, "營收 7 到 12.5 億美元", [.2, .1, .2, .8, 2.2, 9.2, 31.9, 32.1, 14.8, 4.9, 2, 1.1, .3, .1, 0, 0]),
    (2000, "營收 12.5 到 20 億美元", [0, .1, .4, .7, 1.8, 9.8, 36.8, 31.2, 12.3, 4, 1.6, .7, .3, .1, .2, .1]),
    (3000, "營收 20 到 30 億美元", [0, .1, .1, .4, 2.6, 12.1, 40, 28.8, 9.8, 4.1, 1.1, .8, .1, .1, .1, 0]),
    (4500, "營收 30 到 45 億美元", [0, 0, 0, .8, 2.6, 15, 40.1, 28.1, 8.7, 3.2, .8, .4, 0, 0, 0, 0]),
    (7000, "營收 45 到 70 億美元", [0, .1, .1, 1, 4.1, 15.5, 40.8, 26.5, 7.7, 2.7, .8, .5, .2, 0, 0, 0]),
    (12000, "營收 70 到 120 億美元", [0, .1, .6, 1, 4.4, 18.5, 40.8, 25.1, 6.3, 2.1, .7, .3, .1, 0, 0, 0]),
    (25000, "營收 120 到 250 億美元", [0, .1, .5, 1.4, 5.7, 20.2, 41.7, 20.8, 6.3, 2.5, .6, .1, .1, 0, 0, .1]),
    (50000, "營收 250 億美元以上", [.1, .2, .8, 2.5, 9, 22.9, 37.1, 20.2, 5.8, 1.3, .2, 0, 0, 0, 0, 0]),
    (float("inf"), "營收 500 億美元以上", [0, .3, 1, 3.1, 9.8, 26.9, 37.8, 17.2, 3, .9, 0, 0, 0, 0, 0, 0]),
]
BEGIN, END = "<!-- 程式寫的，不要手改：開始 -->", "<!-- 程式寫的：結束 -->"
PREV, TTM = "去年同季", "近四季"
TODO = "還沒查"
EVIDENCE = ("直接證據", "代理變數", "假設")
DRIVERS = ("營收", "營業利益率", "投入資本")
KINDS = ("前景難判斷", "價值難估", "數字不好確認", "規則會變")
SIDES = ("支持", "反例", "看不出來")
WAYS = ("留兩個月營收的現金", "現金全扣")
STEPS = ("只有名字", "只有數字", "只有筆記", "11 月的舊整理", "整頁寫好，出處還沒補核", "整頁寫好，抽查過數字", "已評分")
# 有沒有疑慮：決定放 companies/ 還是 companies/_local/。每一種怎麼算、怎麼消掉，寫在 AGENTS.md「有沒有疑慮」
WORRY = ("要作者決定", "數據網站的數字", "出處還沒核對", "文字和表對不上", "看得出立場", "搬了別人的內容", "負面的事沒有官方文件")
CLEAR = re.compile(r"沒有，20\d\d-\d\d-\d\d 檢查")
# 第三方數據網站：整理好的股價、財報、估值和分析師統計，不能當出處
DATA_SITES = ("stockanalysis.com", "finviz.com", "zacks.com", "tikr.com", "webull.com", "macrotrends.net", "companiesmarketcap.com", "earningswhispers.com", "sec-api.io", "sacra.com", "marketbeat.com",
              "tradingview.com", "investing.com", "simplywall.st", "gurufocus.com", "statementdog.com", "uanalyze.com.tw", "goodinfo.tw", "fugle.tw", "wantgoo.com", "cmoney.tw")
UNSEEN = re.compile(r"搜尋摘要|搜尋摘錄|沒打開|沒開原文|AI 摘要|(?:還沒|沒有|未)核對")


# ---------- 讀 .md ----------
def clean(s):
    return re.sub(r"<!--.*?-->", "", s or "", flags=re.S).strip()


def num(s):
    t = clean(str(s or "")).replace(",", "").replace("−", "-").replace("＋", "+").replace("％", "%")
    m = re.match(r"^([+-]?\d+(?:\.\d+)?)\s*(%|點|倍)?$", t)
    return None if not m else float(m[1]) / (100 if m[2] == "%" else 1)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


class Doc:
    """把 .md 拆成 front（檔頭）和 sec[節][小節] = {text, head, rows}。"""

    def __init__(self, raw):
        self.raw, self.front, self.sec, self.finding = raw, {}, {}, {}
        m = re.match(r"---\n(.*?)\n---\n", raw, re.S)
        for line in (m[1].splitlines() if m else []):
            if ":" in line:
                k, v = line.split(":", 1)
                self.front[k.strip()] = clean(v)
        body = raw[m.end():] if m else raw
        body = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), "", body, flags=re.S)
        body = re.sub(r"<!--(?!=)(?:[^<]|<(?!!--)|<!--=.*?-->)*?-->", "", body, flags=re.S)
        sec = sub = None
        self.order, body = [], body + "\n"
        for line in body.splitlines():
            if line.startswith("## "):
                name, _, find = re.sub(r"^## *\d* *", "", line).partition("｜")
                sec, sub = clean(name), ""
                self.finding[sec] = clean(find)
                self.order.append((sec, ""))
                self.sec[sec] = {"": self.blank()}
            elif line.startswith("### ") and sec:
                sub = clean(line[4:])
                self.order.append((sec, sub))
                self.sec[sec][sub] = self.blank()
            elif sec:
                b = self.sec[sec][sub]
                b["raw"].append(line)
                if line.lstrip().startswith("|"):
                    c = [clean(x) for x in cells(line)]
                    if all(re.fullmatch(r":?-{2,}:?", x) for x in c):
                        continue
                    if b["head"] is None:
                        b["head"] = c
                    else:
                        b["rows"].append(dict(zip(b["head"], c + [""] * (len(b["head"]) - len(c)))))
                elif line.strip():
                    b["text"].append(clean(line))
        for x in (x for s in self.sec.values() for x in s.values()):  # 只寫「還沒查」的，當成還沒寫
            if x["text"] == [TODO] and not x["rows"]:
                x.update(text=[], raw=[], todo=True)

    @staticmethod
    def blank():
        return {"text": [], "head": None, "rows": [], "raw": []}

    def get(self, sec, sub=""):
        return self.sec.get(sec, {}).get(sub, self.blank())

    def lookup(self, sec, sub, key, n=1):
        """兩欄以上的表：用第一欄當名稱，拿第二欄。n 是第幾欄，從 0 數。"""
        for r in self.get(sec, sub)["rows"]:
            v = list(r.values())
            if v and v[0] == key:
                return v[n] if len(v) > n else ""
        return ""


# ---------- 數字怎麼寫 ----------
def pct(v, d=0):
    if v is None:
        return "–"
    t = f"{v * 100:,.{d}f}%"
    return t.lstrip("-") if not re.search(r"[1-9]", t) else t.replace("-", "−")


def yuan(v):
    return f"{round(v) + 0:,}".replace("-", "−")


def rate(g):
    """每年要成長多少；到 80% 還不夠，就只說 80%+。"""
    return "–" if g is None else "80%+" if g >= .8 else pct(g, 1)


def few(p):
    return "沒有一家" if p <= 0 else "不到 1% " if p < .01 else "幾乎都" if p > .99 else f"{'有' if p >= ODDS_HI else '只有'} {pct(p)} "


def must(g):
    """股價要求的成長，寫成一句話。"""
    return "算不出來" if g is None else f"每年要成長 {rate(g)}" if g > 0 else f"每年少 {pct(-g, 1)} 也夠" if g < 0 else "不成長也夠"


def signed(v, d=0):
    return "–" if v is None else ("+" if v > 0 else "") + pct(v, d)


class Unit:
    def __init__(self, s):
        s = s or "百萬美元"
        self.k = 1e8 if s.startswith("億") else 1e6 if s.startswith("百萬") else 1e3 if s.startswith("千") else 1
        self.cur = re.sub(r"^(百萬|千|億)", "", s) or "美元"

    def num(self, v):
        if v is None:
            return "–"
        if not v:
            return "0"
        y = v * self.k / 1e8
        a = abs(y)
        t = f"{y / 1e4:,.2f} 兆" if a >= 1e4 else f"{y:,.0f} 億" if a >= 100 else f"{y:,.1f} 億" if a >= 1 else f"{y * 100:,.0f} 百萬"
        return t.replace("-", "−")

    def __call__(self, v):
        return "–" if v is None else f"{self.num(v)}{self.cur}"


# ---------- 算 ----------
class Data:
    """跟股價無關的部分只算一次。"""

    def __init__(self, doc):
        self.doc = doc
        t = doc.get("ROIC", "原始數字")
        self.cols = (t["head"] or [""])[1:]
        self.rows = {list(r.values())[0]: {h: num(r[h]) for h in self.cols} for r in t["rows"]}
        self.years = [c for c in self.cols if c not in (PREV, TTM)]
        self.u = Unit(doc.front.get("單位"))
        self.req = num(doc.lookup("股價和市場", "假設", "你要求每年賺")) or .10
        self.gt = num(doc.lookup("股價和市場", "假設", "十年之後的長期成長"))
        self.gt = .03 if self.gt is None else self.gt
        self.cpi = num(doc.lookup("股價和市場", "假設", "通膨"))
        self.cpi = .025 if self.cpi is None else self.cpi
        std = num(doc.front.get("法定稅率")) or .21
        g = self.g
        self.core, self.nop, self.mar, self.tax, self.own, self.ic_full, self.ic_keep = {}, {}, {}, {}, {}, {}, {}
        # 投入資本有兩種算法：留兩個月營收的現金當營運用（每一家都用這個），或現金全扣（只當參考）。這一頁用哪一種寫在檔頭
        self.keep = (doc.front.get("ROIC算法") or "").startswith("留")
        self.ic = self.ic_keep if self.keep else self.ic_full
        for c in self.cols:
            a = [g(k, c) for k in ("借款", "租賃負債", "股東權益", "現金和短期債券", "投資別家公司的部位")]
            if None not in a:
                self.ic_full[c] = a[0] + a[1] + a[2] - a[3] - a[4]
                if g("營收", c):
                    self.ic_keep[c] = self.ic_full[c] + min(max(a[3], 0), g("營收", c) / 6)
            if c in self.ic:
                self.own[c] = self.ic[c] - (g("商譽和無形資產", c) or 0)  # 不含併購買貴的部分
            b = [g(k, c) for k in ("應收帳款", "存貨", "應付帳款", "廠房設備", "租賃資產", "商譽和無形資產")]
            if None not in b:
                self.core[c] = b[0] + b[1] - b[2] + b[3] + b[4] + b[5]
            op, rev = g("營業利益", c), g("營收", c)
            if op is None or not rev:
                continue
            op += g("一次性費用", c) or 0
            pre, tx = g("稅前淨利", c), g("所得稅", c)
            r = tx / pre if pre and tx is not None and pre > 0 else None
            self.tax[c] = r if r is not None and .05 <= r <= .40 else std
            self.nop[c] = op * (1 - self.tax[c]) if op > 0 else op
            self.mar[c] = op / rev
        self.avg_full, self.roic_full = self.back(self.ic_full)
        self.avg_keep, self.roic_keep = self.back(self.ic_keep)
        self.avg, self.roic = (self.avg_keep, self.roic_keep) if self.keep else (self.avg_full, self.roic_full)
        self.fy = [c for c in self.years if c in self.nop][-5:]
        # 剛出年報時近四季就是最近一年，表和圖不重複放
        z = self.fy[-1] if self.fy else None
        twin = TTM in self.nop and (self.nop[TTM], self.ic.get(TTM)) == (self.nop.get(z), self.ic.get(z))
        self.show = self.fy + ([TTM] if TTM in self.nop and not twin else [])
        r = [self.roic[c] for c in self.fy if c in self.roic]
        self.med = median(r) if len(r) >= 3 else None
        self.worst = min(r) if r else None
        x = []
        for i, c in enumerate(self.years):
            if c in self.nop and c in self.own:
                base = (self.own[c] + self.own.get(self.years[i - 1], self.own[c])) / 2 if i else self.own[c]
                x.append(self.nop[c] / base if base > 0 else 9)
        self.med_own = median(x[-5:]) if len(x) >= 3 else None  # 新投入的錢大概賺多少
        m = [self.mar[c] for c in self.fy]
        self.m_lo, self.m_hi, self.m_med = (min(m), max(m), median(m)) if len(m) >= 3 else (None,) * 3
        self.spread = None if self.m_lo is None else (self.m_hi - self.m_lo) * 100
        self.risk = None if self.spread is None else next((k for lim, k in SPREAD if self.spread < lim), 4)
        # 增量
        self.inc = self.inc1 = None
        if len(self.fy) >= 2 and self.fy[0] in self.ic and self.fy[-1] in self.ic:
            a, z = self.fy[0], self.fy[-1]
            self.inc = self.grow(self.nop[a], self.nop[z], self.ic[a], self.ic[z])
        if PREV in self.nop and TTM in self.nop and PREV in self.ic and TTM in self.ic:
            self.inc1 = self.grow(self.nop[PREV], self.nop[TTM], self.ic[PREV], self.ic[TTM])
        fr = [c for c in self.fy if g("稀釋股數", c)]
        now = g("稀釋股數", TTM) or (g("稀釋股數", fr[-1]) if fr else None)
        self.dilute = now / g("稀釋股數", fr[0]) - 1 if fr and now else None
        self.judge = {r["項目"]: r for r in doc.get("總分", "要人判斷的兩項")["rows"] if "項目" in r}
        self.flags = self.find_flags()
        self.scen = []
        for r in doc.get("股價和市場", "三種情境")["rows"]:
            v = [num(r.get(k)) for k in ("機率", "五年後營收", "五年後營業利益率", "五年後倍數", "一次性損失")]
            if None not in v[:4]:
                self.scen.append(dict(name=r.get("情境", ""), p=v[0], rev=v[1], mar=v[2], mult=v[3], loss=v[4] or 0, why=r.get("怎麼發生", "")))
        mk = lambda k: num(doc.lookup("股價和市場", "市場資料", k))
        self.price, self.shares = mk("股價"), mk("流通股數")
        self.hi52, self.chg = mk("52 週最高"), mk("過去一年漲跌")
        hist = lambda k: [x for x in (num(y) for y in re.split(r"[、,，/ ]+", doc.lookup("股價和市場", "市場資料", k))) if x]
        self.h_rev, self.h_op = hist("過去五年底的營收倍數"), hist("過去五年底的營業利益倍數")
        fx = num(doc.front.get("一美元換多少")) or 1
        rev = g("營收", TTM)
        usd = rev * self.u.k / 1e6 / fx / CPI_2015 if rev else None
        self.peer = next((b for b in BASE if usd is not None and usd < b[0]), None)

    def g(self, k, c):
        return self.rows.get(k, {}).get(c)

    def back(self, ic):
        """平均投入資本（期初和期末各半）和 ROIC。"""
        avg, out = {}, {}
        order = self.years + ([PREV, TTM] if TTM in self.cols else [])
        for i, c in enumerate(order):
            if c not in self.nop or c not in ic or c == PREV:
                continue
            p = order[i - 1] if i else None
            avg[c] = (ic[p] + ic[c]) / 2 if p in ic else ic[c]
            if avg[c] > 0:
                out[c] = self.nop[c] / avg[c]
        return avg, out

    @staticmethod
    def grow(n0, n1, c0, c1):
        dn, dc = n1 - n0, c1 - c0
        return dict(dn=dn, dc=dc, big=c0 > 0 and dc / c0 >= .2, r=dn / dc if dc > 0 else None, up=dn / abs(n0) if n0 else None)

    def find_flags(self):
        out = []
        for r in self.doc.get("總分", "紅旗")["rows"]:
            v = list(r.values()) + ["", "", ""]
            out.append(dict(name=v[0], on=v[1] == "有", why=v[2]))
        due, cash, ocf = self.g("一年內到期的借款", TTM), self.g("現金和短期債券", TTM), self.g("營業現金流", TTM)
        if None not in (due, cash):
            out.append(dict(name="短期可能還不出錢", on=due > cash and (ocf or 0) <= 0,
                            why=f"一年內到期 {self.u(due)}，手上現金和短期債券 {self.u(cash)}，近四季營業現金流 {self.u(ocf)}"))
        last = [c for c in self.show if c in self.roic][-2:]
        if self.med is not None and len(last) == 2:
            a, z = (self.roic[c] for c in last)
            out.append(dict(name="ROIC 長期低於資金成本，而且還在變差", on=self.med < ROIC_MID and z < a,
                            why=f"五年中位數 {pct(self.med)}，{last[0]} {pct(a)}，{last[1]} {pct(z)}"))
        return out

    # 股價的要求：要讓持有人每年賺 req，本業利益十年每年要成長多少
    def implied(self, ev, req, margin):
        rev = self.g("營收", TTM)
        if not rev or margin is None or margin <= 0:
            return None
        n0 = rev * margin * (1 - self.tax[TTM])
        back = min(.5, max(req, self.med_own or 0))  # 新投入的錢賺多少：五年中位數，不含商譽，最多算 50%

        def value(gr):
            n, v = n0, 0
            for y in range(1, 11):
                x = n * (1 + gr)
                v += (x - max(x - n, 0) / back) / (1 + req) ** y
                n = x
            return v + n * (1 + self.gt) * (1 - self.gt / back) / (req - self.gt) / (1 + req) ** 10

        lo, hi = -.5, .8
        if ev <= value(lo):
            return lo
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if value(mid) < ev else (lo, mid)
        return lo

    def odds(self, real):
        """同規模公司十年年均成長（扣掉通膨）達到 real 的比例。"""
        if self.peer is None or real is None:
            return None
        x, tot = real * 100, 0
        lows, highs = [-60] + EDGES, EDGES + [60]
        for lo, hi, w in zip(lows, highs, self.peer[2]):
            tot += w * min(1, max(0, (hi - x) / (hi - lo)))
        return tot / sum(self.peer[2])

    def netfin(self):
        return (self.g("現金和短期債券", TTM) or 0) + (self.g("投資別家公司的部位", TTM) or 0) - (self.g("借款", TTM) or 0) - (self.g("租賃負債", TTM) or 0)

    def future(self, rev5, mar5, mult, loss):
        """五年後股東手上的價值＝本業價值＋現在的淨現金和投資＋這五年留下的現金−一次性損失。"""
        r0, m0, t = self.g("營收", TTM), self.mar[TTM], self.tax[TTM]
        k = max(self.own.get(TTM, 0) / r0, 0)  # 每多一塊營收要多投入多少，不含商譽
        cash, prev = 0, r0
        for y in range(1, 6):
            r = r0 * (rev5 / r0) ** (y / 5)
            op = r * (m0 + (mar5 - m0) * y / 5)
            cash += op * (1 - t if op > 0 else 1) - max(r - prev, 0) * k
            prev = r
        return max(max(rev5 * mar5 * (1 - t), 0) * mult + self.netfin() + cash - loss, 0)

    def score(self, price=None, req=None, rev=1, mar=0, mult=1, moat=0, boss=0):
        price, req = price or self.price, req or self.req
        it, x = [], {}

        def add(name, side, lev, why):
            it.append(dict(name=name, side=side, lev=lev, pt=POINT[lev], why=why))

        lev = lambda v, hi, mid: U if v is None else S if v >= hi else M if v >= mid else W
        # 公司
        free = sum(self.avg.get(c, 1) <= 0 < self.nop[c] for c in self.fy) >= 3  # 不用自己出資本就能賺錢
        add("賺得多不多", "公司", S if free else lev(self.med, ROIC_HI, ROIC_MID),
            "投入資本是負的：靠客戶和供應商的錢就夠運轉，ROIC 算不出來，直接算強" if free else
            "五年 ROIC 不夠算中位數" if self.med is None else f"五年 ROIC 中位數 {pct(self.med)}（15% 以上算強，8% 以上算普通）")
        i = self.inc
        if not i:
            add("多投錢，多賺多少", "公司", U, "少了五年前或最近一年的數字")
        elif i["big"]:
            add("多投錢，多賺多少", "公司", lev(i["r"], ROIC_HI, ROIC_MID), f"五年多投入 {self.u(i['dc'])}，一年多賺 {self.u(i['dn'])}，等於每 100 元多賺 {yuan(i['r'] * 100)} 元")
        else:
            l = U if i["up"] is None else S if i["up"] >= .2 else M if i["up"] >= -.05 else W
            add("多投錢，多賺多少", "公司", l, f"投入資本五年沒增加兩成，改看利益：五年變動 {signed(i['up'])}")
        j = self.judge.get("搶不搶得走", {})
        step = lambda l, k: [W, M, S][min(2, max(0, [W, M, S].index(l) + k))] if k and l in (S, M, W) else l
        l = step(j.get("判定") if j.get("判定") in POINT else U, moat)
        add("搶不搶得走", "公司", l, j.get("理由") or "還沒判斷")
        j = self.judge.get("管理層可不可信", {})
        l = step(j.get("判定") if j.get("判定") in POINT else U, boss)
        if any(f["on"] for f in self.flags[:1]):
            l = W
        elif l == S and (self.dilute or 0) > .02:
            l = M
        add("管理層可不可信", "公司", l, (j.get("理由") or "還沒判斷") + ("" if self.dilute is None else f"。五年股數 {signed(self.dilute)}"))
        add("好不好預測", "公司", {1: S, 2: M, 3: M, 4: W}.get(self.risk, U),
            "營業利益率不夠五年" if self.risk is None else f"營業利益率五年內從 {pct(self.m_lo)} 到 {pct(self.m_hi)}，差 {self.spread:.0f} 點，不確定性 {self.risk} 分（最高 4）")
        # 價格
        cap = price * self.shares if price and self.shares else None
        ok = cap and TTM in self.mar and TTM in self.ic
        x["cap"] = cap
        g = p = None
        if ok:
            x["ev"] = cap - self.netfin()
            x["base_margin"] = min(self.mar[TTM], self.m_med if self.m_med is not None else self.mar[TTM])
            g = self.implied(x["ev"], req, x["base_margin"])
            p = self.odds(None if g is None else g - self.cpi)
            x["implied_now"] = self.implied(x["ev"], req, self.mar[TTM])
        x["implied"], x["odds"] = g, p
        if ok and g is None:
            add("股價的要求高不高", "價格", W, "正常年景本業不賺錢，現在的股價全靠以後翻身")
        else:
            add("股價的要求高不高", "價格", lev(p, ODDS_HI, ODDS_MID), "少了股價或財報數字" if p is None else
                f"要每年賺 {pct(req)}，本業利益十年平均每年要成長 {rate(g)}；同規模公司{few(p)}做到過" if p < ODDS_HI else
                f"要每年賺 {pct(req)}，本業利益十年平均每年成長 {pct(g, 1)} 就夠；同規模公司有 {pct(p)} 做到過")
        x["scen"], ret, bad = [], None, None
        if ok and self.scen:
            for s in self.scen:
                end = self.future(s["rev"] * rev, s["mar"] + mar, s["mult"] * mult, s["loss"])
                x["scen"].append(dict(s, end=end, hundred=end / cap * 100, ret=(end / cap) ** .2 - 1))
            if abs(sum(s["p"] for s in self.scen) - 1) < .001:
                e = sum(s["p"] * s["end"] for s in x["scen"])
                ret = (e / cap) ** .2 - 1
                x["mean"] = e / cap * 100
            bad = min(s["hundred"] for s in x["scen"]) / 100 - 1
        x["ret"], x["bad"] = ret, bad
        add("合理猜測賺多少", "價格", lev(ret, req + RETURN_EXTRA, req), "少了情境或股價" if ret is None else f"三種情境加權，每年約賺 {pct(ret, 1)}；你要求 {pct(req)}，{pct(req + RETURN_EXTRA)} 以上算強")
        add("看錯會虧多少", "價格", lev(bad, 0, LOSS_MID), "少了情境或股價" if bad is None else f"壞情境下，現在的 100 元五年後剩 {100 * (1 + bad):.0f} 元")
        use = "營收" if self.risk == 4 else "營業利益"
        h = self.h_rev if use == "營收" else self.h_op
        den = self.g("營收", TTM) if use == "營收" else self.g("營業利益", TTM)
        cur = r = None
        if ok and h and den and den > 0:
            cur = (cap + (self.g("借款", TTM) or 0) + (self.g("租賃負債", TTM) or 0) - (self.g("現金和短期債券", TTM) or 0)) / den
            r = cur / median(h)
        x["mult"], x["mult_med"], x["mult_use"] = cur, median(h) if h else None, use
        add("比自己平常貴嗎", "價格", U if r is None else S if r <= MULT_LO else M if r <= MULT_HI else W,
            "少了過去的倍數" if r is None else f"整家公司現在值{use}的 {cur:.1f} 倍，自己五年中位數是 {median(h):.1f} 倍")
        # 情緒：越冷分數越高
        sig, hot, cold = [], 0, 0
        if price and self.hi52:
            d = price / max(self.hi52, price) - 1
            sig.append(f"離一年高點 {pct(d)}")
            hot, cold = hot + (d >= -.10), cold + (d <= -.30)
        if price and self.price and self.chg is not None:
            c = price / (self.price / (1 + self.chg)) - 1
            sig.append(f"一年漲跌 {signed(c)}")
            hot, cold = hot + (c >= .50), cold + (c <= -.20)
        x["sig"], x["hot"], x["cold"] = sig, hot, cold
        add("市場情緒熱不熱", "價格", U if len(sig) < 2 else W if hot >= 2 else S if cold >= 2 else M,
            "少了市場資料" if len(sig) < 2 else "、".join(sig) + ("：偏冷，已經有很多人放棄" if cold >= 2 else "：太熱" if hot >= 2 else "：不冷不熱"))
        co, pr = (sum(a["pt"] for a in it if a["side"] == k) for k in ("公司", "價格"))
        n = next(k for k, gr in enumerate(GRADES) if co + pr >= gr[0])
        red = [f["name"] for f in self.flags if f["on"]]
        capped = (red or min(co, pr) < SIDE_MIN) and n < 2
        n = 2 if capped else n
        unk = sum(a["lev"] == U for a in it)
        grade, label = GRADES[n][1:] if unk <= MAX_UNKNOWN else ("–", f"還有 {unk} 項看不出來，先不分級")
        return dict(items=it, co=co, pr=pr, total=co + pr, grade=grade, label=label, red=red, capped=capped, unknown=unk, price=price, req=req, rated=bool(cap) and unk <= MAX_UNKNOWN, **x)

    def shake(self):
        """一次只換一個假設，看總分會變成多少。"""
        q = self.req
        t = [(f"你要求每年賺 {pct(q - .01)}", dict(req=q - .01)), (f"你要求每年賺 {pct(q + .01)}", dict(req=q + .01)),
             ("三種情境的營收都少兩成", dict(rev=.8)), ("三種情境的營收都多兩成", dict(rev=1.2)),
             ("營業利益率都少 5 點", dict(mar=-.05)), ("營業利益率都多 5 點", dict(mar=.05)),
             ("五年後的倍數都少兩成", dict(mult=.8)), ("五年後的倍數都多兩成", dict(mult=1.2)),
             ("「搶不搶得走」判低一級", dict(moat=-1)), ("「搶不搶得走」判高一級", dict(moat=1)),
             ("「管理層可不可信」判低一級", dict(boss=-1)), ("「管理層可不可信」判高一級", dict(boss=1))]
        return [(n, self.score(**k)) for n, k in t]

    def factors(self):
        """每個看不準的地方，往壞和往好會讓五年後的價值差多少（跟「中」情境比）。"""
        mid = next((s for s in self.scen if s["name"] == "中"), None)
        out = []
        for r in self.doc.get("看不準的地方")["rows"]:
            f = dict(name=r.get("因子", ""), kind=r.get("哪一種", ""), why=r.get("為什麼看不準", ""), on=r.get("影響", ""),
                     bad=r.get("往壞", ""), good=r.get("往好", ""), when=r.get("什麼時候會知道", ""), lo=None, hi=None)
            if mid and TTM in self.mar and TTM in self.ic:
                z = self.future(mid["rev"], mid["mar"], mid["mult"], mid["loss"])
                for key, side in (("lo", "bad"), ("hi", "good")):
                    v = num(f[side])
                    if v is None or not z:
                        continue
                    a = [mid["rev"], mid["mar"], mid["mult"], mid["loss"]]
                    if f["on"] == "營收":
                        a[0] *= 1 + v
                    elif f["on"] == "營業利益率":
                        a[1] += v / 100
                    elif f["on"] == "倍數":
                        a[2] *= 1 + v
                    elif f["on"] == "一次性損失":
                        a[3] += v
                    else:
                        continue
                    f[key] = self.future(*a) / z - 1
            out.append(f)
        return sorted(out, key=lambda f: -((abs(f["lo"] or 0)) + abs(f["hi"] or 0)))

    def steps(self):
        """股價是現在的 30% 到 250% 時，各是幾分。"""
        if not hasattr(self, "_steps"):
            self._steps = [(i, self.score(price=self.price * i / 100)) for i in range(30, 251)]
        return self._steps

    def ladder(self):
        """股價在哪一段，總分是多少。"""
        if not self.price or not self.shares:
            return []
        out = []
        for i, s in self.steps():
            k = (s["total"], s["grade"])
            if not out or out[-1]["k"] != k:
                out.append(dict(k=k, lo=self.price * i / 100))
            out[-1]["hi"] = self.price * (i + 1) / 100
        return out


# ---------- 檢查 ----------
class Shape:
    """範本的骨架：檔頭有哪些欄、每一節有哪些小節、每張表的欄和固定的列。範本改了，這裡就跟著改。"""

    def __init__(self, raw):
        t = Doc(raw)
        self.front, self.order = list(t.front), t.order
        body = re.split(r"^#{2,3} ", raw, flags=re.M)[1:]
        self.may = {k for k, x in zip(t.order, body) if "沒有就刪掉這一小節" in x}
        self.head = {k: t.get(*k)["head"] for k in t.order if t.get(*k)["head"]}
        self.keys = {k: v for k in t.order for v in [[list(r.values())[0] for r in t.get(*k)["rows"]]] if any(v)}

    def check(self, doc):
        out, name = [], lambda k: "「" + "／".join(x for x in k if x) + "」"
        if list(doc.front) != self.front:
            lack, more = [k for k in self.front if k not in doc.front], [k for k in doc.front if k not in self.front]
            out.append("檔頭跟範本不同：" + ("，".join(f"{t} {'、'.join(x)}" for t, x in (("少了", lack), ("多了", more)) if x) or "順序不一樣"))
        for k in self.order:
            if k not in doc.order and k not in self.may:
                out.append(f"少了{name(k)}")
        for k in doc.order:
            if k not in self.order:
                out.append(f"範本沒有{name(k)}")
        same = [k for k in doc.order if k in self.order]
        if same != [k for k in self.order if k in same]:
            out.append("節或小節的順序跟範本不同，或有重複")
        for k in same:
            x, want = doc.get(*k), self.head.get(k)
            if want and x["head"] and x["head"] != want and k != ("ROIC", "原始數字"):  # 這張表的年份每家不同
                out.append(f"{name(k)}的欄位要是：{'、'.join(want)}")
            elif k in self.keys and x["head"] and [list(r.values())[0] for r in x["rows"]] != self.keys[k]:
                out.append(f"{name(k)}的列要跟範本一樣：{'、'.join(self.keys[k])}")
            if x["rows"] and TODO in x["text"]:
                out.append(f"{name(k)}已經有表了，把「{TODO}」刪掉")
        for k, ok in (("ROIC算法", WAYS), ("進度", STEPS), ("status", ("draft", "read"))):
            if doc.front.get(k) not in ok:
                out.append(f"檔頭的{k}只能寫：{'；'.join(ok)}")
        w = doc.front.get("疑慮", "")
        if not CLEAR.fullmatch(w) and not set(w.split("、")) <= set(WORRY):
            out.append(f"檔頭的疑慮只能寫「沒有，2026-12-30 檢查」這種寫法，或下面幾種：{'、'.join(WORRY)}")
        if not all(re.fullmatch(r"[^／、]+／[^／、]+", x) for x in doc.front.get("分類", "").split("、")):
            out.append("檔頭的分類要寫成「產業／位置」，好幾個用頓號隔開")
        return out


@functools.cache
def shape():
    return Shape((HOME / "_template" / "scorecard.md").read_text(encoding="utf-8"))


def needs(d):
    """審核標準的 15 項：有沒有寫（不是寫得好不好）。"""
    doc, g = d.doc, d.g
    qa = lambda k: doc.lookup("商業本質", "問答", k) not in ("", "還沒查")
    row = lambda *ks: all(sum(g(k, c) is not None for c in d.years) >= 5 for k in ks)
    seg, peer = doc.get("商業本質", "錢從哪個事業來")["rows"], doc.get("商業本質", "跟誰比")["rows"]
    return [("誰付錢", qa("誰付錢，為什麼付")), ("錢從哪個事業來", len(seg) >= 1 and all(all(r.values()) for r in seg)),
            ("錢花在哪", None not in (g("毛利", TTM), g("銷售和管理", TTM), g("營收", TTM), g("營業利益", TTM))),
            ("營收為什麼變", qa("營收為什麼變")), ("為什麼搶不走", qa("為什麼搶不走")),
            ("投入的錢賺回多少", len(d.fy) >= 5 and TTM in d.roic), ("一次性的錢", qa("一次性的錢")),
            ("賺到的是不是現金", row("淨利", "營業現金流", "資本支出")),
            ("撐不撐得住", None not in (g("一年內到期的借款", TTM), g("現金和短期債券", TTM))),
            ("錢用到哪、歸誰", row("股利", "買回庫藏股", "併購", "稀釋股數")), ("說到做到沒", qa("說到做到沒")),
            ("跟誰搶", len(peer) >= 3), ("靠誰活", qa("靠誰活")), ("往哪長", qa("往哪長")),
            ("什麼會弄壞它", len(doc.get("看不準的地方")["rows"]) >= 3)]


def problems(d):
    err, warn, twice, g, doc = [], [], [], d.g, d.doc
    for c in d.cols:
        v = [g(k, c) for k in ("毛利", "研發", "銷售和管理", "其他營業費用", "營業利益")]
        if None not in (v[0], v[2], v[4]) and (v[1] is not None or v[3] is not None):  # 研發含在成本裡、不另外列的，留白
            gap = v[0] - (v[1] or 0) - v[2] - (v[3] or 0) - v[4]
            if abs(gap) > max(2, abs(v[4]) * .005):
                err.append(f"{c}：毛利減掉費用不等於營業利益，差 {gap:,.0f}")
        if d.price and d.scen and c in d.ic and c in d.core and d.ic[c] and abs(d.core[c] / d.ic[c] - 1) >= .2:
            twice.append(f"{c} {signed(d.core[c] / d.ic[c] - 1)}")
    if twice and "從資產那" not in " ".join(str(x) for x in doc.get("ROIC", "看這些數字要知道").values()):
        warn.append(f"投入資本兩種算法差超過兩成，要在「看這些數字要知道」寫明原因：{'、'.join(twice)}")
    if d.scen and abs(sum(s["p"] for s in d.scen) - 1) > .001:
        err.append("三種情境的機率加起來不是 100%")
    if d.scen and d.risk and TTM in d.mar:
        lo, hi, now = min(s["mar"] for s in d.scen), max(s["mar"] for s in d.scen), d.mar[TTM]
        need_lo = d.m_lo if d.risk == 4 else min(d.m_lo, now - WIDTH[d.risk] / 100)
        need_hi = d.m_hi if d.risk == 4 else max(d.m_hi, now)
        why = {r.get("情境"): r.get("怎麼發生", "") for r in doc.get("股價和市場", "三種情境")["rows"]}  # 有理由不照做的，寫了就不再提醒
        if lo > need_lo + .0005 and "沒有壓到" not in why.get("壞", ""):
            warn.append(f"壞情境的營業利益率 {pct(lo)} 太樂觀，至少要低到 {pct(need_lo)}")
        if hi < need_hi - .0005 and "回不到" not in why.get("好", ""):
            warn.append(f"好情境的營業利益率 {pct(hi)} 太保守，至少要高到 {pct(need_hi)}")
    for r in doc.get("因果")["rows"]:
        if r.get("證據") not in EVIDENCE:
            err.append(f"因果「{r.get('原因')} → {r.get('推動')}」的證據要寫：{'、'.join(EVIDENCE)}")
    names = {r.get("原因") for r in doc.get("因果")["rows"]} | set(DRIVERS)
    for r in doc.get("因果")["rows"]:
        if r.get("推動") not in names:
            err.append(f"因果：「{r.get('推動')}」要是營收、營業利益率、投入資本，或表裡另一個原因")
    for r in doc.get("看不準的地方")["rows"]:
        if r.get("哪一種") not in KINDS:
            err.append(f"看不準「{r.get('因子')}」的種類要寫：{'、'.join(KINDS)}")
        for side in ("往壞", "往好"):
            v = clean(r.get(side, "")).rstrip()
            if r.get("影響") in ("營收", "倍數") and num(v) and (not v.endswith(("%", "％")) or abs(num(v)) >= 1):
                err.append(f"看不準「{r.get('因子')}」的{side}寫「{v}」：影響{r.get('影響')}要寫百分比，例如 −13%")
            if r.get("影響") == "營業利益率" and v.endswith(("%", "％")):
                err.append(f"看不準「{r.get('因子')}」的{side}寫「{v}」：影響營業利益率要寫點數，例如 −2")
    for r in doc.get("因果", "對到哪些規律")["rows"]:
        if r.get("支持、反例或看不出來") not in SIDES:
            err.append(f"規律「{r.get('規律')}」的第二欄要寫：{'、'.join(SIDES)}")
    for k in ("搶不搶得走", "管理層可不可信"):
        j = d.judge.get(k, {})
        if j.get("判定") and j["判定"] not in POINT:
            err.append(f"「{k}」的判定寫「{j['判定']}」，只能寫：{'、'.join(POINT)}")
        if j.get("判定") in (S, M, W) and not re.search(r"\d", j.get("理由", "")):
            warn.append(f"「{k}」的理由裡沒有數字")
    text = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), "", doc.raw, flags=re.S).split("\n## ")
    src = next((t for t in text if re.match(r"\d* *來源", t)), "")
    have = set(re.findall(r"^(\d+)\.", src, re.M))
    used = set(re.findall(r"\[(\d+)\](?!\()", "\n## ".join(t for t in text if t is not src)))
    err += [f"文中引用 [{n}]，來源清單沒有" for n in sorted(used - have, key=int)]
    warn += [f"來源 [{n}] 沒有被引用" for n in sorted(have - used, key=int)]
    return err, warn


# ---------- 寫回 .md ----------
def keys(d, s):
    """正文裡可以自動更新的數字：寫成 198%<!--=近四季ROIC-->，程式會換掉前面的數字。"""
    i, i1 = d.inc or {}, d.inc1 or {}
    r = d.roic.get(TTM)
    k = {"總分": str(s["total"]), "等級": s["grade"], "公司分": str(s["co"]), "價格分": str(s["pr"]),
         "近四季ROIC": pct(r), "近四季每百元賺": None if r is None else f"{r * 100:,.0f}", "ROIC中位數": pct(d.med),
         "五年增量": pct(i.get("r")), "近一年增量": pct(i1.get("r")), "要求報酬": pct(s["req"]), "隱含成長": rate(s["implied"]),
         "做到過的比例": pct(s["odds"]), "加權報酬": pct(s["ret"], 1), "壞情境剩": None if s["bad"] is None else f"{100 * (1 + s['bad']):.0f}",
         "現在倍數": None if s["mult"] is None else f"{s['mult']:.1f}", "平常倍數": None if s["mult_med"] is None else f"{s['mult_med']:.1f}",
         "資本一年變幾倍": f"{d.ic[TTM] / d.ic[PREV]:.1f}" if TTM in d.ic and d.ic.get(PREV) else None,
         "利益一年變幾倍": f"{d.nop[TTM] / d.nop[PREV]:.1f}" if TTM in d.nop and d.nop.get(PREV) else None,
         "毛利率": pct(d.g("毛利", TTM) / d.g("營收", TTM)) if d.g("毛利", TTM) and d.g("營收", TTM) else None,
         "營業利益率": pct(d.mar.get(TTM))}
    k["中情境剩"] = next((f"{x['hundred']:.0f}" for x in s["scen"] if x["name"] == "中"), None)
    a = [d.ic.get(c, 0) + (d.g("投資別家公司的部位", c) or 0) for c in (PREV, TTM)]
    k["含投資ROIC"] = pct(d.nop[TTM] / (sum(a) / 2)) if TTM in d.nop and all(a) else None
    return {a: b or "–" for a, b in k.items()}


def refresh(raw, k):
    miss = []

    def sub(m):
        if m[2] not in k:
            miss.append(m[2])
            return m[0]
        return f"{k[m[2]]}<!--={m[2]}-->"

    return re.sub(r"(−?[\d.,]+%?\+?|[A-E]|–)<!--=([^>]+?)-->", sub, raw), miss


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def summary_lines(d, s):
    tests = [t["total"] for _, t in d.shake()] + [s["total"]]
    return min(tests), max(tests)


def worth(d, s):
    """現在的股價代表什麼。"""
    if not s["cap"]:
        return []
    return ["**現在的股價代表什麼**", "",
            f"- 市值 {d.u(s['cap'])}；扣掉淨現金和投資，本業值 {d.u(s.get('ev'))}。",
            f"- 要每年賺 {pct(s['req'])}，本業利益十年平均{must(s['implied'])}" + (f"（用營業利益率 {pct(s.get('base_margin'))} 起算；照近四季的 {pct(d.mar.get(TTM))} 起算是 {rate(s.get('implied_now'))}）。" if s["implied"] != s.get("implied_now") else "。"),
            f"- 扣掉通膨後，{d.peer[1]}的公司{few(s['odds'])}做到過。" if s["odds"] is not None else "- 對照組算不出來。", ""]


def told(model, d):
    """因果模型算出來的，和審核的結果。"""
    if not model:
        return []
    import review
    return model.lines() + (review.lines(model, d) if model.ok else [])


def block(d, s, err, warn, model=None):
    u, g = d.u, d.g
    lo, hi = summary_lines(d, s)
    fill = needs(d)
    p = [BEGIN, "",
         f"**等級 {s['grade']}，{s['total']} 分**（滿分 100；換幾個假設是 {lo} 到 {hi} 分）：{s['label']}。公司 {s['co']}／50，價格 {s['pr']}／50。", ""]
    if s["red"]:
        p += [f"有紅旗，最高只到 C：{'；'.join(s['red'])}。", ""]
    if s["unknown"]:
        p += [f"有 {s['unknown']} 項看不出來，先算 0 分，補齊後最多再加 {s['unknown'] * 10} 分。", ""]
    p += ["等級說的是「照現在的價格，值不值得花時間研究」，不是買賣建議，也沒有回測過。" + ("" if d.doc.front.get("status") == "read" else "這份是 Agent 填的草稿，作者還沒讀過。"), "",
          table(["項目", "哪一邊", "判定", "分數", "依據"], [[a["name"], a["side"], a["lev"], a["pt"], a["why"]] for a in s["items"]]), ""]
    cols = d.show
    if cols:
        p += ["**ROIC 怎麼來的**", "", table(["", *cols], [
            ["分子：稅後營業利益", *[u.num(d.nop[c]) for c in cols]], ["分母：平均投入資本", *[u.num(d.avg.get(c)) for c in cols]],
            ["ROIC", *[pct(d.roic.get(c)) for c in cols]], ["每 100 元營收留下幾元", *[f"{d.nop[c] / g('營收', c) * 100:.0f}" for c in cols]],
            ["每 1 元資本做幾元生意", *[f"{g('營收', c) / d.avg[c]:.1f}" if d.avg.get(c, 0) > 0 else "–" for c in cols]]]), ""]
        for t, i in ((f"五年增量（{d.fy[0]} 到 {d.fy[-1]}）" if d.fy else "", d.inc), ("最近一年增量", d.inc1)):
            if i:
                p.append(f"- {t}：多投入 {u(i['dc'])}，一年多賺 {u(i['dn'])}" + (f"，等於 {pct(i['r'])}。" if i["r"] is not None and i["big"] else "。投入資本沒增加兩成，不算比例。"))
        p.append("")
    p += worth(d, s)
    if s["cap"]:
        if s["scen"]:
            p += [table(["情境", "機率", "五年後營收", "營業利益率", "倍數", "100 元變成", "每年"],
                        [[x["name"], pct(x["p"]), u(x["rev"]), pct(x["mar"]), f"{x['mult']:g}", f"{x['hundred']:.0f} 元", signed(x["ret"], 1)] for x in s["scen"]]), ""]
        p += [table(["股價", "總分", "等級"], [[f"{r['lo']:,.0f} 到 {r['hi']:,.0f}", r["k"][0], r["k"][1]] for r in d.ladder()]), ""]
    f = d.factors()
    if f:
        p += ["**看不準的地方，影響由大到小**（跟「中」情境比，五年後的價值差多少）", "",
              table(["因子", "哪一種", "往壞", "往好"], [[a["name"], a["kind"], signed(a["lo"]), signed(a["hi"])] for a in f]), ""]
    p += told(model, d)
    miss = [n for n, ok in fill if not ok]
    p.append(f"**完整度 {len(fill) - len(miss)}／{len(fill)}**（只看有沒有寫，不看寫得好不好）" + (f"，還缺：{'、'.join(miss)}。" if miss else "。"))
    p += [""] + [f"- 要改：{e}" for e in err] + [f"- 注意：{w}" for w in warn] + ([""] if err or warn else []) + [END]
    return "\n".join(p)


def brief(d, s, v, err, warn, model=None):
    """還沒評分的公司：不印一整排「看不出來」，改放看得懂的數字。"""
    import metrics as m
    from page import STAGE, TILE
    u, cols = d.u, d.show
    lack = "、".join(a["name"] for a in s["items"] if a["lev"] == U)
    p = [BEGIN, "", "**還沒評分**：" + (f"有股價了，但還看不出來的有「{lack}」" if s["cap"] else "少了股價，和要人判斷的兩項") + "，所以不分級。" + STAGE.get(d.doc.front.get("進度", ""), ("", ""))[1] + ("" if d.doc.front.get("status") == "read" else "這份是 Agent 填的草稿，作者還沒讀過。"), ""]
    if cols:
        end = int(num(d.doc.front.get("年度結束月")) or 12)
        at = lambda n, c: v.get(n, {}).get(c if c == TTM else m.year(c, end))
        show = lambda n, x: "–" if x is None else f"{x:.1f} 倍" if n == "資本週轉" else u.num(x * 1e8 / u.k) if n in ("淨現金", "稅後營業利益", "平均投入資本") else pct(x)
        p += [table(["", *cols], [[n, *[show(n, at(n, c)) for c in cols]] for n in [*TILE, "稅後營業利益", "平均投入資本"]]), ""]
    p += worth(d, s)
    al = m.alerts(d, v)
    if al:
        p += ["**程式從數字看到，值得問一句為什麼**", "", *[f"- {n}：{t}" for n, t in al], ""]
    fill = needs(d)
    p += told(model, d)
    miss = [n for n, ok in fill if not ok]
    p.append(f"**完整度 {len(fill) - len(miss)}／{len(fill)}**（只看有沒有寫，不看寫得好不好）" + (f"，還缺：{'、'.join(miss)}。" if miss else "。"))
    p += [""] + [f"- 要改：{e}" for e in err] + [f"- 注意：{w}" for w in warn] + ([""] if err or warn else []) + [END]
    return "\n".join(p)


# ---------- 主程式 ----------
ROOT = pathlib.Path(__file__).resolve().parent.parent
HOME = ROOT / "companies"      # 沒有疑慮的公司，一家一個資料夾
LOCAL = HOME / "_local"        # 還有疑慮的公司，格式一樣，不進版控
WHOLE = ("overview.js", "search.js", "data.json", "data.csv")   # 程式寫在 _local/ 的整包：全部公司，含有疑慮的
PRICE = ".internal/price.js"   # 股價到哪裡才算便宜，等於目標價，只留在這台電腦


def sheets(folder):
    """資料檔跟資料夾同名：companies/tsmc/tsmc.md。同一個資料夾裡的 README.md 是作者深挖時寫的，不歸這裡管。"""
    return sorted(p for p in folder.glob("*/*.md") if p.stem == p.parent.name and not p.stem.startswith("_"))


def link(path, start):
    return os.path.relpath(path, start).replace(os.sep, "/")


def place(raw, front, worry, local):
    """疑慮和放的資料夾要對得上：沒有疑慮的放 companies/，有疑慮的放 companies/_local/。"""
    if local:
        return [] if worry else ["沒有疑慮了，把整個資料夾移到 companies/"]
    body = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), "", raw, flags=re.S)
    out = [f"還有疑慮（{'、'.join(worry)}），把整個資料夾移到 companies/_local/，改好再移回來"] if worry else []
    site = sorted({h for h in re.findall(r"https?://(?:www\.)?([^/)\s]+)", body) if h.endswith(DATA_SITES)})
    if site:
        out.append(f"出處用了數據網站：{'、'.join(site)}")
    out += [f"寫著「{x}」：打開原文核對，或整句拿掉" for x in sorted(set(UNSEEN.findall(body)))]
    if re.search(r"\n\| 營收 \| [^\n]*\d", body) and not front.get("財報原檔"):
        out.append("有財報數字，檔頭的財報原檔卻沒寫網址")
    return out


class Card:
    """一家公司：讀進來、算好、該寫回 .md 的內容也準備好。"""

    def __init__(self, path):
        import causal
        import metrics
        self.path, self.slug, self.dir, self.local = path, path.stem, path.parent, LOCAL in path.parents
        self.raw = path.read_text(encoding="utf-8")
        if BEGIN not in self.raw or END not in self.raw:
            sys.exit(f"{path.name} 少了程式要寫的區塊，從 companies/_template/scorecard.md 把那兩行標記貼回來")
        d = Data(Doc(self.raw))
        new, miss = refresh(self.raw, {**keys(d, d.score()), **causal.five(d)})
        self.d = d = Data(Doc(new))
        w = d.doc.front.get("疑慮", "")
        self.worry = d.worry = [] if CLEAR.fullmatch(w) else [x for x in w.split("、") if x]
        d.up = link(ROOT, self.dir) + "/"  # 頁面要連回最外層的總覽和查數字
        self.s = s = d.score()
        self.v = metrics.values(d, s)
        self.err, self.warn = problems(d)
        self.err += shape().check(d.doc) + place(new, d.doc.front, self.worry, self.local) + [f"正文用了不認得的自動數字：{x}" for x in miss]
        self.rated = s["rated"]
        f = d.doc.front
        self.name = f.get("中文名") or f.get("公司") or self.slug
        self.model = m = causal.Causal(d, self.name) if causal.has(d.doc) else None  # 第 4 節有寫模型才有
        if m:
            self.err += [f"模型：{x}" for x in m.err]
            self.warn += [f"模型：{x}" for x in m.warn]
        text = block(d, s, self.err, self.warn, m) if self.rated else brief(d, s, self.v, self.err, self.warn, m)
        self.new = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), lambda _: text, new, flags=re.S)
        self.full = " ".join(x for x in dict.fromkeys((f.get("公司"), f.get("代號"))) if x and x != self.name)
        self.groups = metrics.groups(d)
        self.roic = self.v.get("ROIC", {}).get(TTM)
        self.stage = "已評分" if self.rated else f.get("進度") or "還沒評分"

    def href(self, start=None):
        """從某個資料夾連到這家的頁面；沒寫就是從最外層。"""
        return link(self.path.with_suffix(".html"), start or ROOT)


def peers(card, pool):
    """同產業、算得出 ROIC 的公司，連同自己。"""
    out = []
    for grp in dict.fromkeys(g for g, _ in card.groups):
        who = [c for c in pool if any(g == grp for g, _ in c.groups) and c.roic is not None]
        if grp != "還沒分類" and card in who and len(who) > 1:
            out.append((grp, [(c.name, None if c is card else c.href(card.dir), c.roic) for c in who]))
    return out


def files(public, local):
    """該有的檔：{從最外層算的路徑: 內容}。總覽、查數字和資料檔只放沒有疑慮的公司，全部公司的那一份放 _local/。"""
    import finder
    import overview
    from page import render
    out, every = {}, public + local
    for c in every:
        rel = link(c.path, ROOT)
        out[rel] = c.new
        out[rel[:-2] + "html"] = render(c.d, c.s, c.err, c.warn, c.path.name, hashlib.sha256(c.new.encode()).hexdigest()[:12], c.v, peers(c, every if c.local else public), c.model)
    data = finder.pack(public, "companies/")
    out["index.html"], out["search.html"] = overview.render(public), finder.render(data)
    out["companies/data.json"], out["companies/data.csv"] = finder.to_json(data), finder.to_csv(data)
    readme = HOME / "README.md"
    out["companies/README.md"] = re.sub(re.escape(BEGIN) + ".*?" + re.escape(END), lambda _: overview.listing(public), readme.read_text(encoding="utf-8"), flags=re.S)
    out[PRICE] = overview.private(every)
    if local:  # 最外層的 index.html 和 search.html 看到這兩個 .js，就會改用全部公司
        data = finder.pack(every, "companies/_local/")
        out["companies/_local/overview.js"], out["companies/_local/search.js"] = overview.extra(every), finder.extra(data)
        out["companies/_local/data.json"], out["companies/_local/data.csv"] = finder.to_json(data), finder.to_csv(data)
    return out


def main(args):
    look = "--check" in args
    only = {pathlib.Path(a).stem for a in args if not a.startswith("--")}
    public, local = ([Card(p) for p in sheets(f)] for f in (HOME, LOCAL))
    if not public:
        sys.exit("還沒有公司。做法看 companies/README.md。")
    lost = only - {c.slug for c in public + local}
    if lost:
        sys.exit(f"找不到：{'、'.join(sorted(lost))}")
    both = {c.slug for c in public} & {c.slug for c in local}
    if both:
        sys.exit(f"companies/ 和 companies/_local/ 都有：{'、'.join(sorted(both))}。留一個就好")
    bad = 0
    for c in public + local:
        if c.err or (c.slug in only if only else c.rated):
            print(f"{c.name}：" + (f"{c.s['grade']}，{c.s['total']} 分（公司 {c.s['co']}，價格 {c.s['pr']}）" if c.rated else "還沒評分") + f"，完整度 {sum(ok for _, ok in needs(c.d))}／15")
            for t, xs in (("要改", c.err), ("注意", c.warn)):
                for x in xs:
                    print(f"  {t}：{x}")
        bad += bool(c.err)
    want, off = files(public, local), []
    for name, text in want.items():
        p = ROOT / name
        if look and (name == PRICE or LOCAL in p.parents) and not p.exists():
            continue  # 剛下載的電腦還沒有只留在本機的檔，不算沒對上
        if (p.read_text(encoding="utf-8") if p.exists() else None) != text:
            off.append(name)
            if not look:
                p.parent.mkdir(exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
    # _local/ 裡已經沒有公司，卻還留著上次的整包：網頁會改用那一份舊的，所以要清掉
    stale = [p for n in WHOLE for p in [LOCAL / n] if not local and p.exists()]
    for p in stale:
        off.append(link(p, ROOT))
        if not look:
            p.unlink()
    # 公司資料夾裡，.md 不見了卻還有 .html 的
    old = [link(p, ROOT) for f in (HOME, LOCAL) for p in f.glob("*/*.html") if p.stem == p.parent.name and link(p, ROOT) not in want]
    print(f"沒有疑慮 {len(public)} 家，還有疑慮 {len(local)} 家（companies/_local/，不進版控）。" + (("全部對上" if not off else f"沒對上 {len(off)} 個檔，請重跑一次 scripts/build.py：{'、'.join(off[:8])}") if look else f"更新 {len(off)} 個檔，從最外層的 index.html 開始看"))
    if old:
        print(f"  注意：{'、'.join(old)} 沒有對應的 .md，可以刪掉")
    return 1 if bad or (look and off) else 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.modules.setdefault("build", sys.modules["__main__"])  # 其他檔 import build 時用同一份
    sys.exit(main(sys.argv[1:]))
