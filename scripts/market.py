"""全台股的對照組：各產業每收 100 元留下幾元、壓著幾元，還有產業到底決定多少。

    python scripts/market.py    重新下載、重算，把結果寫回下面的 DATA

出處：金管會證期局的公開資料，政府資料開放授權條款第 1 版。上市和上櫃公司的綜合損益表、資產負債表（一般業，不含金融業）。
    https://data.gov.tw/dataset/91998、https://data.gov.tw/dataset/94853，下載點是證交所和櫃買中心的 OpenAPI
只存產業的中位數和統計結果，不存個別公司。每季財報出來之後重跑一次就好。

這裡是粗算，拿來看產業之間的樣子，不拿來評任何一家公司：
    留下＝營業利益扣稅；壓著＝總資產−流動負債，連閒錢和轉投資都算進去；報酬率＝留下÷壓著，未滿一年的換算成一年
"""
import json
import math
import pathlib
import pprint
import random
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import mean, median

SMALL = 5e5     # 年營收不到 5 億元的不算（單位是千元）
CROWD = 10      # 一個產業至少要有這麼多家
GOOD = .15      # 報酬率過這條線算賺得多，跟總覽用同一條

SOURCE = "https://data.gov.tw/dataset/91998"
TWSE, TPEX = "https://openapi.twse.com.tw/v1/opendata/", "https://www.tpex.org.tw/openapi/v1/mopsfin_"
URL = {"損益": (TWSE + "t187ap06_L_ci", TPEX + "t187ap06_O_ci"), "資產": (TWSE + "t187ap07_L_ci", TPEX + "t187ap07_O_ci"), "公司": (TWSE + "t187ap03_L", TPEX + "t187ap03_O")}
# 產業代碼，跟證交所的證券編碼清單對過
NAME = {"01": "水泥", "02": "食品", "03": "塑膠", "04": "紡織", "05": "電機機械", "06": "電器電纜", "08": "玻璃陶瓷", "09": "造紙", "10": "鋼鐵", "11": "橡膠", "12": "汽車", "14": "建材營造", "15": "航運",
        "16": "觀光餐旅", "18": "貿易百貨", "20": "其他", "21": "化學", "22": "生技醫療", "23": "油電燃氣", "24": "半導體", "25": "電腦週邊", "26": "光電", "27": "通信網路", "28": "電子零組件", "29": "電子通路",
        "30": "資訊服務", "31": "其他電子", "32": "文化創意", "33": "農業科技", "35": "綠能環保", "36": "數位雲端", "37": "運動休閒", "38": "居家生活"}

# 程式寫的，不要手改：開始
DATA = {'term': '2026 年前三季',
 'n': 1667,
 'share': {'gm': 0.212, 'back': 0.087},
 'same': 0.0814,
 'cross': 0.086,
 'margin': 0.73,
 'good': 300,
 'good_in': 28,
 'over': {'gm60': 0.048, 'keep20': 0.102},
 'fields': [('資訊服務', 39, 0.248, 0.0559, 0.5029, 0.1461, 0.0899, 0.1889),
            ('數位雲端', 29, 0.4009, 0.0996, 0.8912, 0.1449, 0.0458, 0.213),
            ('電子通路', 36, 0.1068, 0.0246, 0.3066, 0.1117, 0.0321, 0.2245),
            ('其他電子', 83, 0.2543, 0.081, 0.927, 0.1109, 0.0229, 0.1817),
            ('半導體', 181, 0.3789, 0.1308, 1.3084, 0.0945, 0.0368, 0.1519),
            ('綠能環保', 39, 0.2318, 0.0681, 1.327, 0.0844, 0.0076, 0.1337),
            ('文化創意', 14, 0.4574, 0.0872, 1.069, 0.0839, 0.0094, 0.1852),
            ('建材營造', 76, 0.2665, 0.1393, 1.7364, 0.0774, 0.0322, 0.1443),
            ('電器電纜', 17, 0.1558, 0.0579, 1.1827, 0.0749, 0.0212, 0.1014),
            ('電腦週邊', 107, 0.2287, 0.0518, 0.7274, 0.0723, 0.0138, 0.1753),
            ('化學', 39, 0.2241, 0.0777, 1.2013, 0.0668, 0.0237, 0.1149),
            ('航運', 33, 0.2334, 0.1286, 2.0943, 0.0626, 0.031, 0.0984),
            ('油電燃氣', 12, 0.1556, 0.0892, 1.39, 0.0605, 0.0325, 0.0806),
            ('運動休閒', 26, 0.2109, 0.048, 0.9168, 0.0562, 0.0164, 0.0879),
            ('電子零組件', 195, 0.2243, 0.0544, 0.992, 0.0559, 0.0109, 0.1193),
            ('觀光餐旅', 40, 0.3645, 0.0364, 0.6924, 0.0558, 0.0109, 0.1367),
            ('通信網路', 74, 0.245, 0.0428, 0.9516, 0.0552, 0.0076, 0.1159),
            ('生技醫療', 110, 0.4049, 0.0889, 1.5519, 0.0533, 0.0059, 0.1006),
            ('其他', 78, 0.253, 0.077, 1.3187, 0.053, 0.0255, 0.095),
            ('居家生活', 33, 0.3494, 0.0476, 0.756, 0.0507, 0.0416, 0.0949),
            ('食品', 33, 0.2778, 0.0699, 1.1215, 0.0506, 0.0146, 0.086),
            ('鋼鐵', 48, 0.1277, 0.051, 1.0115, 0.0489, 0.0223, 0.0903),
            ('橡膠', 10, 0.2216, 0.0637, 1.4037, 0.0486, 0.0183, 0.071),
            ('汽車', 42, 0.2288, 0.0481, 1.2727, 0.0427, 0.005, 0.0771),
            ('電機機械', 100, 0.2317, 0.049, 1.2336, 0.0348, -0.0003, 0.095),
            ('貿易百貨', 13, 0.4161, 0.0189, 0.9949, 0.019, -0.0121, 0.0343),
            ('紡織', 40, 0.1525, 0.0159, 1.1995, 0.0133, -0.0085, 0.0593),
            ('光電', 98, 0.207, 0.0146, 1.4421, 0.0075, -0.0295, 0.0714),
            ('塑膠', 22, 0.082, -0.0042, 1.6547, -0.0021, -0.0296, 0.0231)]}
# 程式寫的：結束


def surprise(least=30):
    """毛利低很多、報酬率反而高很多的兩個產業。家數太少的不拿來比。"""
    big = [x for x in DATA["fields"] if x[1] >= least]
    return max(((a, z) for a in big for z in big if a[2] < z[2] and a[5] > z[5] > 0), key=lambda p: (p[1][2] - p[0][2]) * (p[0][5] - p[1][5]))


def load(url):
    """用系統的 curl 下載：有些電腦的 Python 沒裝憑證庫，curl 會照常驗證網站的憑證。"""
    return json.loads(subprocess.run(["curl", "-sSf", "--max-time", "90", url], capture_output=True, check=True).stdout)


def num(x):
    return float(x) if x not in ("", None) else None


def firms(get=load):
    """每家一列：{代號: {ind, gm, keep, press, back}}，都是每收 1 元的比例。"""
    pick = lambda r, *ks: next((r[k] for k in ks if k in r), None)
    code = lambda r: pick(r, "公司代號", "SecuritiesCompanyCode")
    with ThreadPoolExecutor() as pool:
        got = dict(zip([u for us in URL.values() for u in us], pool.map(get, [u for us in URL.values() for u in us])))
    rows = {k: {code(r): r for u in us for r in got[u]} for k, us in URL.items()}
    out, when = {}, set()
    for k, r in rows["損益"].items():
        z = rows["資產"].get(k)
        rev, gross, op = (num(r.get(n)) for n in ("營業收入", "營業毛利（毛損）淨額", "營業利益（損失）"))
        ind = NAME.get(pick(rows["公司"].get(k, {}), "產業別", "SecuritiesIndustryCode"))
        if not z or not ind or not rev or rev <= 0 or None in (gross, op):
            continue
        q = int(pick(r, "季別", "Season"))
        when.add((int(pick(r, "年度", "Year")) + 1911, q))
        year = rev * 4 / q
        pre, tax = num(r.get("稅前淨利（淨損）")) or 0, num(r.get("所得稅費用（利益）")) or 0
        t = tax / pre if pre > 0 and .05 <= tax / pre <= .40 else .20
        keep, press = op * (1 - t) if op > 0 else op, num(z["資產總計"]) - num(z["流動負債"])
        if year >= SMALL and press > 0:
            out[k] = dict(ind=ind, gm=gross / rev, keep=keep / rev, press=press / year, back=keep * 4 / q / press)
    return out, max(when)


def rank(x):
    out = [0] * len(x)
    for p, i in enumerate(sorted(range(len(x)), key=lambda i: x[i])):
        out[i] = p
    return out


def share(rows, key, times=100):
    """知道是哪個產業，能猜到多少名次的差別。扣掉碰巧會有的部分。"""
    x, mid = rank([r[key] for r in rows]), (len(rows) - 1) / 2
    total = sum((v - mid) ** 2 for v in x)

    def part(x):
        box = defaultdict(list)
        for r, v in zip(rows, x):
            box[r["ind"]].append(v)
        return sum(len(v) * (mean(v) - mid) ** 2 for v in box.values()) / total

    rnd = random.Random(0)
    luck = mean(part(rnd.sample(x, len(x))) for _ in range(times))
    return (part(x) - luck) / (1 - luck)


def gap(rows, key, same, times=100000):
    """隨便挑兩家，差多少（中位數）。same：同產業，或跨產業。"""
    rnd, box, out = random.Random(0), defaultdict(list), []
    for r in rows:
        box[r["ind"]].append(r)
    while len(out) < times:
        a = rnd.choice(rows)
        z = rnd.choice(box[a["ind"]] if same else rows)
        if a is not z and (a["ind"] == z["ind"]) == same:
            out.append(abs(a[key] - z[key]))
    return median(out)


def study(all_, when):
    size = defaultdict(int)
    for r in all_.values():
        size[r["ind"]] += 1
    rows = [r for r in all_.values() if size[r["ind"]] >= CROWD]
    box = defaultdict(list)
    for r in rows:
        box[r["ind"]].append(r)
    q = lambda x, p: sorted(x)[min(int(len(x) * p), len(x) - 1)]
    fields = [(g, len(v), *(round(median(r[k] for r in v), 4) for k in ("gm", "keep", "press", "back")), round(q([r["back"] for r in v], .25), 4), round(q([r["back"] for r in v], .75), 4)) for g, v in box.items()]
    # 賺錢的公司，報酬率的高低有多少來自留下、多少來自壓著
    win = [(math.log(r["keep"]), -math.log(r["press"])) for r in rows if r["keep"] > 0]
    back = [a + z for a, z in win]
    m, k = mean(back), mean(a for a, _ in win)
    fine = [r for r in rows if r["back"] >= GOOD]
    return dict(term=f"{when[0]} 年" + {1: "第一季", 2: "上半年", 3: "前三季", 4: "全年"}[when[1]], n=len(rows), share={x: round(share(rows, x), 3) for x in ("gm", "back")},
                same=round(gap(rows, "back", True), 4), cross=round(gap(rows, "back", False), 4), margin=round(sum((b - m) * (a - k) for b, (a, _) in zip(back, win)) / sum((b - m) ** 2 for b in back), 3),
                good=len(fine), good_in=len({r["ind"] for r in fine}), over={"gm60": round(mean(r["gm"] >= .60 for r in all_.values()), 4), "keep20": round(mean(r["keep"] >= .20 for r in all_.values()), 4)},
                fields=sorted(fields, key=lambda x: -x[5]))


def main():
    sys.dont_write_bytecode = True
    rows, when = firms()
    data = study(rows, when)
    me = pathlib.Path(__file__)
    a, z = "# 程式寫的，不要手改：開始\n", "# 程式寫的：結束\n"
    text = me.read_text(encoding="utf-8")
    new = "DATA = " + pprint.pformat(data, width=200, sort_dicts=False) + "\n"
    me.write_text(re.sub(re.escape(a) + "DATA = .*?" + re.escape(z), lambda _: a + new + z, text, count=1, flags=re.S), encoding="utf-8")
    # 粗算靠不靠得住：跟 repo 裡逐家查過的台股比
    import build as b
    from insight import corr
    got = [(rows[k]["back"], c.roic) for c in map(b.Card, b.sheets(b.HOME)) for k in [c.d.doc.front.get("代號")] if k in rows and c.roic is not None]
    print(f"{data['term']}，{data['n']} 家，{len(data['fields'])} 個產業。跟 repo 裡 {len(got)} 家台股細算的 ROIC 比，排名相關 {corr(*(rank(x) for x in zip(*got))):.2f}")


if __name__ == "__main__":
    main()
