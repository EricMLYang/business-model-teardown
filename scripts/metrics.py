"""可以查的數字：全部從各家「原始數字」表算出來。公司頁、總覽、查數字頁和 data 檔都用這一份，算法只寫在這裡。"""
import re
from statistics import median

import build as b

TTM, PREV = b.TTM, b.PREV
MED = "五年中位數"

# 程式自己看到就會提醒的門檻。只用來提醒「去看一下為什麼」，不算分
CASH_LOW = .6        # 帳面賺 100 元，收到的現金不到 60 元
CORE_LOW = .6        # 稅前賺的錢，本業不到六成
SHARES_UP = .05      # 五年股數多 5% 以上
DAYS_UP = 1.3        # 存貨或應收天數，一年拉長三成以上
CAPITAL_UP = .3      # 一年內投入資本多三成以上，利益卻沒跟上
TIMES_MAX = 1000      # 倍數超過這麼多，等於沒有本業獲利，不列

# ---------- 金額：直接抄，或加減一下。第三欄是拆開來看時用到哪些數字，1 是加、-1 是減 ----------
RAW = ["營收", "毛利", "研發", "銷售和管理", "營業利益", "稅前淨利", "所得稅", "淨利", "營業現金流", "資本支出", "併購", "買進別家股票", "股利", "買回庫藏股",
       "現金和短期債券", "投資別家公司的部位", "應收帳款", "存貨", "應付帳款", "廠房設備", "租賃資產", "商譽和無形資產", "借款", "一年內到期的借款", "租賃負債", "股東權益"]
SUMS = {
    "營業成本": ("營收 − 毛利", lambda g: less(g("營收"), g("毛利")), {"營收": 1, "毛利": -1}),
    "調整後營業利益": ("營業利益 ＋ 一次性費用", lambda g: plus(g("營業利益"), g("一次性費用") or 0), {"營業利益": 1, "一次性費用": 1}),
    "自由現金流": ("營業現金流 − 資本支出", lambda g: less(g("營業現金流"), g("資本支出")), {"營業現金流": 1, "資本支出": -1}),
    "還給股東的錢": ("股利 ＋ 買回庫藏股", lambda g: plus(g("股利"), g("買回庫藏股")), {"股利": 1, "買回庫藏股": 1}),
    "淨現金": ("現金和短期債券 − 借款，不含租賃", lambda g: less(g("現金和短期債券"), g("借款")), {"現金和短期債券": 1, "借款": -1}),
}
CAPITAL = {"借款": 1, "租賃負債": 1, "股東權益": 1, "現金和短期債券": -1, "投資別家公司的部位": -1}  # 投入資本，另外留兩個月營收的現金
# ---------- 比率：上面 ÷ 下面 ----------
RATIO = [  # 名稱, 單位, 上面, 下面, 白話
    ("ROIC", "%", "稅後營業利益", "平均投入資本", "投入 100 元，一年賺回幾元。投入資本＝借款＋租賃負債＋股東權益−現金−投資別家公司的部位，但留兩個月營收的現金當營運用"),
    ("ROIC（現金全扣）", "%", "稅後營業利益", "平均投入資本（現金全扣）", "同上，但帳上現金全部扣掉。只當參考；現金多的公司會高很多"),
    ("毛利率", "%", "毛利", "營收", "收 100 元，扣掉直接成本後剩幾元"),
    ("營業利益率", "%", "調整後營業利益", "營收", "收 100 元，本業賺幾元（稅前）。有一次性費用的已經加回"),
    ("稅後利益率", "%", "稅後營業利益", "營收", "收 100 元，本業稅後留下幾元"),
    ("資本週轉", "倍", "營收", "平均投入資本", "每 1 元投入資本，一年做幾元生意。稅後利益率 × 資本週轉＝ROIC"),
    ("研發占營收", "%", "研發", "營收", "收 100 元，花幾元做研發"),
    ("銷管占營收", "%", "銷售和管理", "營收", "收 100 元，花幾元在銷售和管理"),
    ("資本支出占營收", "%", "資本支出", "營收", "收 100 元，花幾元蓋廠買設備"),
    ("自由現金流占營收", "%", "自由現金流", "營收", "收 100 元，扣掉蓋廠後留下幾元現金"),
    ("現金轉換", "%", "營業現金流", "淨利", "帳面賺 100 元，實際收到幾元現金。長期遠低於 100，要看錢卡在哪"),
    ("本業占獲利", "%", "營業利益", "稅前淨利", "稅前賺的錢有多少來自本業。遠低於 100，代表靠投資或匯兌；高於 100，代表業外在虧"),
    ("還給股東的比例", "%", "還給股東的錢", "淨利", "賺 100 元，配息和買回自家股票用掉幾元"),
    ("借款占權益", "%", "借款", "股東權益", "股東每出 100 元，另外借了幾元，不含租賃"),
    ("到期借款占現金", "%", "一年內到期的借款", "現金和短期債券", "一年內要還的借款，是手上現金的幾成。超過 100 就要靠借新還舊或營運收現"),
    ("存貨天數", "天", "存貨", "營業成本", "手上的貨，照現在的速度幾天賣完"),
    ("應收天數", "天", "應收帳款", "營收", "賣出去之後，平均幾天收到錢"),
    ("應付天數", "天", "應付帳款", "營業成本", "進貨之後，平均幾天才付錢"),
]
GROWTH = [("營收成長", "營收", "營收比前一年多幾成。近四季是跟再前四季比"), ("營業利益成長", "調整後營業利益", "本業賺的錢比前一年多幾成；前一年虧錢就不算"), ("投入資本成長", "投入資本", "投進去的錢比前一年多幾成")]
CHANGE = [("ROIC 變化", "ROIC", "ROIC 比前一年多或少幾點"), ("毛利率變化", "毛利率", "毛利率比前一年多或少幾點"), ("營業利益率變化", "營業利益率", "營業利益率比前一年多或少幾點")]

BEFORE = {key for _, key, _ in GROWTH + CHANGE if key != "ROIC"} | {"投入資本"}  # 這些多留一欄「去年同季」

GROUP = {
    "賺得好不好": ["ROIC", "稅後利益率", "資本週轉", "毛利率", "營業利益率", "ROIC（現金全扣）", "研發占營收", "銷管占營收"],
    "有沒有長大": ["營收成長", "營業利益成長", "投入資本成長", "ROIC 變化", "毛利率變化", "營業利益率變化"],
    "賺的是不是真的": ["現金轉換", "本業占獲利", "自由現金流", "自由現金流占營收", "營業現金流", "淨利"],
    "錢卡在哪": ["存貨天數", "應收天數", "應付天數", "現金週轉天數", "存貨", "應收帳款", "應付帳款"],
    "撐不撐得住": ["淨現金", "到期借款占現金", "借款占權益", "現金和短期債券", "借款", "一年內到期的借款", "租賃負債", "股東權益"],
    "錢用到哪": ["資本支出", "資本支出占營收", "研發", "併購", "買進別家股票", "還給股東的錢", "還給股東的比例", "股利", "買回庫藏股", "股數"],
    "規模和其他": ["營收", "營收（億美元）", "毛利", "營業成本", "銷售和管理", "營業利益", "一次性費用", "調整後營業利益", "稅率", "稅後營業利益", "稅前淨利", "所得稅", "投入資本", "平均投入資本", "平均投入資本（現金全扣）", "留著營運的現金", "投資別家公司的部位", "廠房設備", "租賃資產", "商譽和無形資產"],
    "股價": ["本業獲利倍數", "平常的獲利倍數", "股價要求的成長", "同規模做到過", "市值", "本業價值"],
    "評分": ["總分", "公司分", "價格分", "完整度"],
}
# 別的講法。查數字頁打這些字也找得到
ALIAS = {
    "ROIC": "投入資本報酬率 資本報酬率 投報率 賺回多少 報酬率", "ROIC（現金全扣）": "現金全扣", "毛利率": "gross margin", "營業利益率": "營益率 operating margin", "稅後利益率": "稅後營業利益率 每收100元留下 留下幾元",
    "資本週轉": "週轉 周轉 資本周轉 資本週轉率 轉得快", "研發占營收": "研發比重 研發率 研發占比", "銷管占營收": "銷管費用率 銷管比重", "資本支出占營收": "資本支出比重 資本密集度", "現金轉換": "現金轉換率 獲利含金量 收到現金 有沒有變成現金",
    "本業占獲利": "本業占比 本業比重 是不是本業 業外", "還給股東的比例": "配發率 股東回饋", "借款占權益": "負債比 槓桿 負債權益比", "到期借款占現金": "到期壓力 短債 短期償債", "存貨天數": "庫存天數 存貨週轉天數 庫存", "應收天數": "收款天數 應收帳款天數",
    "應付天數": "付款天數 應付帳款天數", "現金週轉天數": "現金循環 ccc", "營收成長": "營收年增 營收成長率 年增率 成長率 成長", "營業利益成長": "獲利成長 利益成長", "營收": "營業額 revenue 規模", "營收（億美元）": "美元營收 換成美元",
    "自由現金流": "fcf", "營業現金流": "營運現金流 ocf", "資本支出": "capex", "淨利": "稅後淨利 獲利", "淨現金": "淨負債", "一年內到期的借款": "短期借款", "股數": "稀釋股數 流通股數", "完整度": "完整度審核", "總分": "分數 評分 等級",
    "現金和短期債券": "現金", "商譽和無形資產": "商譽", "銷售和管理": "銷管費用", "研發": "研發費用", "股東權益": "淨值", "稅後營業利益": "nopat", "稅率": "實際稅率", "還給股東的錢": "回饋股東", "本業獲利倍數": "估值 貴不貴 本益比 ev/nopat 倍數", "平常的獲利倍數": "估值 正常年景", "股價要求的成長": "隱含成長 市場期待", "同規模做到過": "基本率 base rate", "本業價值": "企業價值 ev", "毛利": "gross profit", "營業利益": "營益",
}


def less(a, z):
    return None if a is None or z is None else a - z


def plus(a, z):
    return None if a is None or z is None else a + z


def year(c, end):
    """會計年度換成曆年，比較時才對得齊：六月以前結束的，大部分日子在前一年。"""
    y = int(re.search(r"\d+", c)[0])
    y += 2000 if y < 100 else 0
    return str(y - 1 if end <= 6 else y)


def catalog():
    """每個數字的名稱、單位、算法。"""
    ratio = {r[0]: r for r in RATIO}
    out = []
    for grp, names in GROUP.items():
        for n in names:
            m = dict(n=n, grp=grp, alias=ALIAS.get(n, "").split(), u="億", how="財報上的數字")
            if n in ratio:
                _, m["u"], m["top"], m["low"], m["how"] = ratio[n]
            elif n in SUMS:
                m["how"], m["add"] = SUMS[n][0], SUMS[n][2]
            elif n == "投入資本":
                m["add"] = {**CAPITAL, "留著營運的現金": 1}
            elif n == "現金週轉天數":
                m["add"] = {"存貨天數": 1, "應收天數": 1, "應付天數": -1}
            m["u"] = {"股數": "億股", "營收（億美元）": "億美元", "現金週轉天數": "天", "總分": "分", "公司分": "分", "價格分": "分", "完整度": "項", "稅率": "%", "本業獲利倍數": "倍", "平常的獲利倍數": "倍", "股價要求的成長": "%", "同規模做到過": "%"}.get(n, m["u"])
            m["how"] = {"稅後營業利益": "調整後營業利益扣稅。實際稅率不正常時用法定稅率", "投入資本": "借款＋租賃負債＋股東權益−現金−投資別家公司的部位，留兩個月營收的現金", "平均投入資本": "期初和期末投入資本的平均",
                        "平均投入資本（現金全扣）": "期初和期末的平均，現金全部扣掉", "股數": "稀釋後的股數；台股用期末發行股數", "營收（億美元）": "用公司 .md 檔頭的匯率換算，只用來比大小", "現金週轉天數": "存貨天數＋應收天數−應付天數：錢付出去到收回來要幾天",
                        "本業獲利倍數": "本業價值 ÷ 近四季稅後營業利益：照現在的價錢，要幾年的本業獲利才買得回整家公司。本業虧錢，或超過 1,000 倍的不列", "平常的獲利倍數": "同上，但獲利改用五年中位數的營業利益率算。跟上面差很多，代表現在不是平常的年份",
                        "股價要求的成長": "要每年賺到你要求的報酬，本業利益十年平均每年得成長多少", "同規模做到過": "同規模的公司裡，十年平均長得這麼快的有幾成，扣掉通膨", "市值": "股價 × 流通股數", "本業價值": "市值＋借款＋租賃負債−現金−投資別家公司的部位",
                        "總分": "滿分 100，還沒填股價的沒有", "公司分": "公司好不好，滿分 50", "價格分": "價格好不好，滿分 50", "完整度": "15 個該回答的問題寫了幾個，只看有沒有寫",
                        "稅率": "所得稅 ÷ 稅前淨利。低於 5% 或高於 40% 時改用法定稅率", "留著營運的現金": "兩個月的營收，或手上全部現金，取比較小的那個", "一次性費用": "已經算進營業利益、以後不會每年發生的費用。空的代表還沒逐年查"}.get(n, m["how"])
            for name, key, how in GROWTH:
                if n == name:
                    m.update(u="%", how=how, now=key)
            for name, key, how in CHANGE:
                if n == name:
                    m.update(u="點", how=how, now=key)
            out.append(m)
    return out


def values(d, s):
    """{數字名稱: {期間: 值}}。比率用小數，金額用億（原幣別），期間是曆年、近四季和五年中位數。"""
    end = int(b.num(d.doc.front.get("年度結束月")) or 12)
    k = d.u.k / 1e8
    order = d.years + ([PREV, TTM] if TTM in d.cols else [])
    raw = {}
    for i, c in enumerate(order):
        g = lambda name, c=c: d.g(name, c)
        x = {n: g(n) for n in [*RAW, "一次性費用"]}
        x.update({n: f(g) for n, (_, f, _) in SUMS.items()})
        x["稅後營業利益"], x["投入資本"] = d.nop.get(c), d.ic_keep.get(c)
        x["平均投入資本"], x["平均投入資本（現金全扣）"] = d.avg_keep.get(c), d.avg_full.get(c)
        if c in d.ic_keep:
            x["留著營運的現金"] = d.ic_keep[c] - d.ic_full[c]
        x = {n: v * k for n, v in x.items() if v is not None}
        for n, u, top, low, _ in RATIO:
            a, z = x.get(top), x.get(low)
            if a is not None and z is not None and z > 0 and not (u == "天" and a == 0):  # 沒有存貨的公司，不列 0 天
                x[n] = a / z * (365 if u == "天" else 1)
        if c in d.tax:
            x["稅率"] = d.tax[c]
        if all(n in x for n in ("存貨天數", "應收天數", "應付天數")):
            x["現金週轉天數"] = x["存貨天數"] + x["應收天數"] - x["應付天數"]
        if g("稀釋股數") is not None:
            x["股數"] = g("稀釋股數") * k
        fx = b.num(d.doc.front.get("一美元換多少")) or 1
        if "營收" in x:
            x["營收（億美元）"] = x["營收"] / fx
        p = raw.get(order[i - 1]) if i else None
        if p and c != PREV:
            for n, key, _ in GROWTH:
                if p.get(key, 0) > 0 and key in x:
                    x[n] = x[key] / p[key] - 1
            for n, key, _ in CHANGE:
                # 去年同季沒有期初，ROIC 用期末算；兩期算法不同，不比
                if key in x and key in p and not (key == "ROIC" and c == TTM):
                    x[n] = x[key] - p[key]
        raw[c] = x
    if TTM in raw and d.fy:
        last = raw.get(d.fy[-1], {})
        if "ROIC" in raw[TTM] and "ROIC" in last and TTM in d.show:
            raw[TTM]["ROIC 變化"] = raw[TTM]["ROIC"] - last["ROIC"]  # 近四季的 ROIC 跟最近一個完整年度比
        elif TTM not in d.show and "ROIC 變化" in last:
            raw[TTM]["ROIC 變化"] = last["ROIC 變化"]
    out = {}
    for c, x in raw.items():
        if c == PREV:
            continue
        for n, v in x.items():
            out.setdefault(n, {})[TTM if c == TTM else year(c, end)] = v
        if c == TTM:  # 成長率要跟再前四季比，留著給人查怎麼算的
            for n, v in raw.get(PREV, {}).items():
                if n in BEFORE and n in x:
                    out[n][PREV] = v
    five = [year(c, end) for c in d.fy]
    for n, t in out.items():
        got = [t[y] for y in five if y in t]
        if len(got) >= 3 and not n.endswith("變化"):
            t[MED] = median(got)
    fill = b.needs(d)
    out["完整度"] = {TTM: sum(ok for _, ok in fill)}
    if s["cap"]:
        new = {"市值": s["cap"] * k, "本業價值": s["ev"] * k if "ev" in s else None, "股價要求的成長": s["implied"], "同規模做到過": s["odds"]}
        if "ev" in s:
            usual = d.g("營收", TTM) * d.m_med * (1 - d.tax[TTM]) if d.m_med else 0  # 近四季的營收，配上五年中位數的利益率
            new.update({n: s["ev"] / x for n, x in (("本業獲利倍數", d.nop[TTM]), ("平常的獲利倍數", usual)) if x * TIMES_MAX > s["ev"]})
        out.update({n: {TTM: x} for n, x in new.items() if x is not None})
    if s["rated"]:
        out.update({"總分": {TTM: s["total"]}, "公司分": {TTM: s["co"]}, "價格分": {TTM: s["pr"]}})
    return out


def alerts(d, v):
    """程式從數字看到、值得問一句為什麼的地方。"""
    at = lambda n, c=TTM: v.get(n, {}).get(c)
    out, cash, core = [], at("現金轉換"), at("本業占獲利")
    if cash is not None and cash < CASH_LOW:
        out.append(("獲利沒變成現金", f"近四季帳面賺 {d.u(d.g('淨利', TTM))}，" + (f"營業活動卻流出 {d.u(-d.g('營業現金流', TTM))}" if cash < 0 else f"只收到 {d.u(d.g('營業現金流', TTM))} 現金")))
    if core is not None and core < CORE_LOW:
        out.append(("獲利大半不是本業", f"近四季稅前淨利 {d.u(d.g('稅前淨利', TTM))}，本業只有 {d.u(d.g('營業利益', TTM))}"))
    due = at("到期借款占現金")
    if due is not None and due > 1:
        out.append(("一年內要還的比現金多", f"一年內到期 {d.u(d.g('一年內到期的借款', TTM))}，手上現金和短期債券 {d.u(d.g('現金和短期債券', TTM))}"))
    if d.dilute is not None and SHARES_UP < d.dilute < 2:  # 變成三倍以上多半是改面額或改組，不是稀釋
        out.append(("股數變多", f"從 {d.fy[0]} 到現在，股數 {b.signed(d.dilute)}，舊股東的一份變小"))
    order = [c for c in (PREV, TTM) if c in d.cols]
    for n, top, low in (("存貨天數", "存貨", "營業成本"), ("應收天數", "應收帳款", "營收")):
        days = []
        for c in order:
            a, z = d.g(top, c), d.g("營收", c) if low == "營收" else less(d.g("營收", c), d.g("毛利", c))
            days.append(a / z * 365 if a and z and z > 0 else None)
        if len(days) == 2 and None not in days and days[1] > 20 and days[1] > days[0] * DAYS_UP:
            out.append((f"{n}拉長", f"一年內從 {days[0]:.0f} 天變成 {days[1]:.0f} 天"))
    if all(c in d.ic_keep and c in d.nop for c in order) and len(order) == 2 and d.ic_keep[PREV] > 0:
        up = d.ic_keep[TTM] / d.ic_keep[PREV] - 1
        if up > CAPITAL_UP and d.nop[TTM] < d.nop[PREV] * (1 + up):
            now = "還在虧錢" if d.nop[TTM] < 0 else f"稅後營業利益{'少了' if d.nop[TTM] < d.nop[PREV] else '只多'} {b.pct(abs(d.nop[TTM] / d.nop[PREV] - 1))}" if d.nop[PREV] > 0 else "利益還沒跟上"
            out.append(("錢投得比賺得快", f"一年內投入資本多 {b.pct(up)}，{now}"))
    return out


def plain(t):
    """拿掉引用編號、連結和粗體，只留字。"""
    t = re.sub(r" ?(\[\d+\](?!\())+", "", b.clean(t))
    t = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", t)
    return t.replace("**", "").replace("`", "")


ANCHOR = {"總分": "s1", "ROIC": "s2", "商業本質": "s3", "因果": "s4", "看不準的地方": "s5", "股價和市場": "s6", "接下來看什麼": "s7"}
SKIP = {("ROIC", "原始數字"), ("股價和市場", "市場資料"), ("股價和市場", "假設"), ("總分", "要人判斷的兩項")}


def texts(d):
    """全文搜尋用：[(頁面上的位置, 這一段叫什麼, 文字)]。你的看法和來源不放進來。"""
    out = []
    for sec, subs in d.doc.sec.items():
        if sec in ("你的看法", "來源"):
            continue
        to = ANCHOR.get(sec, "more")
        if d.doc.finding.get(sec):
            out.append((to, sec, plain(d.doc.finding[sec])))
        for sub, t in subs.items():
            if (sec, sub) in SKIP:
                continue
            for x in t["text"]:
                out.append((to, sub or sec, plain(re.sub(r"^(- |\d+\. )", "", x))))
            for r in t["rows"]:
                v = [plain(x) for x in r.values()]
                if not any(v[1:]) or v[1] in ("還沒查", "沒有"):
                    continue
                if sec == "因果" and not sub:
                    down = r.get("方向") in ("−", "-", "－")
                    out.append((to, "因果", f"{v[0]} ↑ → {v[1]} {'↓' if down else '↑'}：{v[3] if len(v) > 3 else ''}"))
                else:
                    out.append((to, sub or sec, "｜".join(x for x in v if x)))
    return [x for x in out if x[2]]


def calls(d):
    """會到期的判斷：[(時間, 看什麼, 把握, 看到什麼就算錯)]。"""
    out = []
    for r in d.doc.get("接下來看什麼")["rows"]:
        wrong = next((r[k] for k in r if "錯" in k), "")
        out.append((plain(r.get("時間", "")), plain(r.get("看什麼", "")), plain(r.get("把握", "")), plain(wrong)))
    return [x for x in out if x[1]]


def groups(d):
    """分類：「產業／位置」，用頓號隔開。"""
    out = [tuple((x.split("／") + [""])[:2]) for x in (d.doc.front.get("分類") or "").split("、") if x.strip()]
    return [(a.strip(), z.strip()) for a, z in out] or [("還沒分類", "")]
