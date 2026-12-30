"""查數字頁 search.html，和給 Excel、程式用的 data.csv、data.json。數字都來自 metrics.values()，這裡只負責找和排。

search.html 裡面放沒有疑慮的公司；companies/_local/search.js 有的話，就改用那裡面的全部公司。"""
import csv
import io
import json
import re
from html import escape

import build as b
import metrics as m
from page import CSS

SAY = "每個數字都從各家 .md 的「原始數字」表算出來。比率是小數（0.355 就是 35.5%），金額單位是億、用公司自己的幣別。年份是曆年；近四季各家的截止日不同，看「最近一季」。去年同季只留給成長率當比較的基準。"

# 查數字頁一打開看到的範例：(分組, [(想問什麼, 打什麼)])。查不到東西的會自動藏起來
EXAMPLES = [
    ("問一個數字", [("群聯的存貨天數，這幾年怎麼變", "群聯 存貨天數"), ("Palantir 2025 年毛利率多少", "Palantir 毛利率 2025"), ("一家公司的全部數字", "聯亞"), ("兩家放在一起看", "安碁資訊 中華資安")]),
    ("比較同產業", [("光通訊誰的毛利率高，穩不穩", "光通訊 毛利率"), ("差距來自利潤率，還是資金轉得快", "台灣資訊服務 ROIC 稅後利益率 資本週轉"), ("記憶體的存貨，現在算多還是少", "記憶體 存貨天數"), ("換成美元，誰的生意最大", "營收（億美元） 最高 10")]),
    ("照條件篩選", [("ROIC 高，但帳面賺的沒收到現金", "ROIC>15 現金轉換<60"), ("獲利大半不是本業", "本業占獲利<60"), ("一年內要還的錢，比手上現金多", "到期借款占現金>100"), ("這一年毛利率掉最多的", "毛利率變化 最低 10"), ("錢投得快，利益卻沒跟上", "投入資本成長>30 營業利益成長<30"), ("程式看到異常的公司", "警訊")]),
    ("找內容", [("哪幾家提到缺貨", "缺貨"), ("2027 年有哪些判斷會到期", "判斷 2027"), ("哪幾家還沒查「說到做到沒」", "還缺 說到做到沒")]),
]


# ---------- 整理成一包 ----------
def short(x):
    return float(f"{x:.6g}")


def market(code):
    return "台股" if re.fullmatch(r"\d{4}", code) else "美股" if re.fullmatch(r"[A-Z]{1,5}", code) else "其他市場" if re.search(r"\d", code) or "." in code or "-" in code else "未上市"


def pack(pool, at):
    """一份資料，data.json、data.csv 和查數字頁都用它。at 是 data 檔放在哪個資料夾。"""
    cat = [{k: v for k, v in dict(名稱=x["n"], 分組=x["grp"], 單位=x["u"], 白話=x["how"], 別名=x["alias"], 上=x.get("top"), 下=x.get("low"), 加減=x.get("add"), 跟前一期比=x.get("now")).items() if v} for x in m.catalog()]
    names = [x["名稱"] for x in cat]
    years = sorted({p for c in pool for t in c.v.values() for p in t if p.isdigit()})
    out = []
    for c in sorted(pool, key=lambda c: c.name):
        f = c.d.doc.front
        code = f.get("代號", "")
        out.append(dict(
            檔名=c.slug, 名稱=c.name, 疑慮=c.worry, 英文名=f.get("公司", ""), 代號=code, 市場=market(code), 分類=[list(g) for g in c.groups], 幣別=c.d.u.cur, 一美元換多少=b.num(f.get("一美元換多少")) or 1,
            最近一季=f.get("最近一季", ""), 財報原檔=f.get("財報原檔", ""), 進度=f.get("進度", "") or "已評分", 作者讀過=f.get("status") == "read", 等級=c.s["grade"] if c.rated else "", 結論=m.plain(c.d.doc.finding.get("總分", "")),
            還缺=[n for n, ok in b.needs(c.d) if not ok], 警訊=[list(x) for x in m.alerts(c.d, c.v)], 判斷=[list(x) for x in m.calls(c.d)],
            數字={n: {p: short(c.v[n][p]) for p in [*years, m.PREV, m.TTM, m.MED] if p in c.v[n]} for n in names if c.v.get(n)}))
    return dict(說明=SAY, 期間=[*years, m.PREV, m.TTM, m.MED], 指標=cat, 公司=out, _=pool, 在=at)


def to_json(data):
    """一家一段、一個指標一行，改了什麼用 git diff 看得出來。"""
    line = lambda x: json.dumps(x, ensure_ascii=False)
    firms = []
    for c in data["公司"]:
        head = ",\n".join(f"   {line(k)}: {line(v)}" for k, v in c.items() if k != "數字")
        nums = ",\n".join(f"    {line(k)}: {line(v)}" for k, v in c["數字"].items())
        firms.append("  {\n" + head + ',\n   "數字": {\n' + nums + "\n   }\n  }")
    return "{\n" + f' "說明": {line(data["說明"])},\n "期間": {line(data["期間"])},\n "指標": [\n  ' + ",\n  ".join(map(line, data["指標"])) + '\n ],\n "公司": [\n' + ",\n".join(firms) + "\n ]\n}\n"


def to_csv(data):
    """一列一個指標，直接用 Excel 打開。百分比寫成 35.5，不是 0.355。"""
    ps = [p for p in data["期間"] if p != m.PREV]
    unit = {x["名稱"]: x["單位"] for x in data["指標"]}
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["公司", "代號", "產業", "位置", "幣別", "指標", "單位", *ps, "最近一季", "進度"])
    for c in data["公司"]:
        for n, t in c["數字"].items():
            k = 100 if unit[n] in ("%", "點") else 1
            w.writerow([c["名稱"], c["代號"], "、".join(dict.fromkeys(g for g, _ in c["分類"])), "、".join(z for _, z in c["分類"] if z), c["幣別"], n, unit[n], *[f"{t[p] * k:.6g}" if p in t else "" for p in ps], c["最近一季"], c["進度"]])
    return "\ufeff" + buf.getvalue()


# ---------- 頁面 ----------
MORE = """
main{max-width:1240px}.nav div{max-width:1240px}[hidden]{display:none!important}
.box{position:relative}.box input{width:100%;font:inherit;font-size:22px;color:var(--ink);background:var(--panel);border:2px solid var(--ink);border-radius:12px;padding:14px 20px}
.read2{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:15px;color:var(--ink2);min-height:34px}
.tk{display:inline-flex;align-items:center;gap:8px;font:inherit;font-size:15px;background:var(--track);color:var(--ink);border:0;border-radius:8px;padding:4px 10px;cursor:pointer}.tk small{color:var(--ink3);font-size:13.5px}.tk:hover{background:var(--ink);color:var(--panel)}.tk:hover small{color:inherit}
.eg{display:grid;grid-template-columns:repeat(4,1fr);gap:28px 30px}.eg h3{border-bottom:1.5px solid var(--ink);padding-bottom:6px}
.eg button{display:block;width:100%;text-align:left;font:inherit;color:var(--ink);background:none;border:0;border-bottom:1px solid var(--line);padding:11px 0;cursor:pointer;font-size:16px;line-height:1.45}.eg button:hover b{text-decoration:underline;text-underline-offset:3px}.eg button b{display:block;font-weight:600}.eg button span{font-size:14px;color:var(--ink3)}
.bar2{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;justify-content:space-between}
.act{display:flex;flex-wrap:wrap;gap:8px}.act button,.act a,.act select{font:inherit;font-size:15px;color:var(--ink);background:none;border:1.5px solid var(--gray2);border-radius:8px;padding:4px 12px;cursor:pointer;text-decoration:none;line-height:1.6}.act button:hover,.act a:hover{background:var(--bg)}
.t{width:100%;font-size:15.5px}.t th button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;font-weight:600;text-align:inherit}.t th button:hover{color:var(--ink);text-decoration:underline}.t th[aria-sort] button{color:var(--ink)}.t th[aria-sort=descending] button::after{content:" ↓"}.t th[aria-sort=ascending] button::after{content:" ↑"}
.t th:not(:first-child),.t td:not(:first-child){text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.t th:first-child,.t td:first-child{position:sticky;left:0;background:var(--panel);z-index:1;min-width:8.5em}
.t td{padding:9px 14px 9px 0}.t td:first-child a{font-weight:600;text-decoration:none}.t td:first-child a:hover{text-decoration:underline}.t td small{display:block;color:var(--ink3);font-size:13.5px;line-height:1.4;font-weight:400}
.t td.on{font-weight:700}.t tr.sec td{padding-top:26px;font-weight:700;font-size:17px;border-bottom:1.5px solid var(--ink)}
.t .txt{text-align:left!important;white-space:normal!important}
.v{font:inherit;color:inherit;background:none;border:0;padding:2px 0;cursor:pointer;font-variant-numeric:tabular-nums}.v:hover{text-decoration:underline;text-decoration-color:var(--gray);text-underline-offset:4px}
.b{position:relative;width:230px;min-width:150px}.b i{position:absolute;top:11px;height:18px;background:var(--gray);border-radius:0 4px 4px 0}.b i.neg{border-radius:4px 0 0 4px}.b u{position:absolute;top:4px;bottom:4px;border-left:1px solid var(--gray)}.b i.me{background:var(--ink)}
.hero2{display:grid;grid-template-columns:auto 1fr;gap:20px 48px;align-items:end}.hero2 .n{font-size:76px;line-height:1;font-weight:700}.hero2 .n small{font-size:20px;margin-left:6px;color:var(--ink3);font-weight:600}
.hit2{padding:13px 0;border-bottom:1px solid var(--line);display:grid;grid-template-columns:11em 1fr;gap:2px 22px;font-size:16px}.hit2 a{font-weight:600;text-decoration:none}.hit2 a:hover{text-decoration:underline}.hit2 small{display:block;color:var(--ink3);font-size:14px;font-weight:400}.hit2 span{color:var(--ink2)}mark{background:color-mix(in srgb,var(--hot) 24%,var(--panel));color:inherit;border-radius:3px;padding:0 2px}
.list{columns:3;column-gap:32px;font-size:15.5px}.list div{break-inside:avoid;padding:5px 0}.list button{font:inherit;font-weight:600;color:var(--ink);background:none;border:0;padding:0;cursor:pointer;text-align:left}.list button:hover{text-decoration:underline}.list span{display:block;color:var(--ink3);font-size:14px;line-height:1.5}.list h3{margin:18px 0 4px;break-after:avoid}.list h3:first-child{margin-top:0}
dialog{border:0;border-radius:14px;padding:0;width:min(620px,calc(100vw - 24px));background:var(--panel);color:var(--ink);box-shadow:0 18px 60px rgb(0 0 0/.35)}dialog::backdrop{background:rgb(0 0 0/.45)}
.dg{padding:28px 32px 30px;display:grid;gap:18px}.dg h2{font-size:22px}.dg .n{font-size:44px;font-weight:700;line-height:1.15}.dg .x{position:absolute;right:14px;top:12px;font:inherit;font-size:22px;line-height:1;background:none;border:0;color:var(--ink2);cursor:pointer;padding:8px}
.fx{display:grid;gap:0}.fx div{display:grid;grid-template-columns:2.2em 1fr auto;gap:12px;padding:10px 0;border-bottom:1px solid var(--line);align-items:baseline;font-size:16.5px}.fx div:first-child{border-top:1px solid var(--line)}.fx b{font-variant-numeric:tabular-nums}.fx em{font-style:normal;color:var(--ink3);text-align:center;font-weight:700}.fx button{font:inherit;color:inherit;background:none;border:0;padding:0;text-align:left;cursor:pointer;text-decoration:underline;text-decoration-color:var(--gray);text-underline-offset:4px}
@media(max-width:1000px){.eg{grid-template-columns:1fr 1fr}.list{columns:2}}
@media(max-width:620px){.eg{grid-template-columns:1fr}.list{columns:1}.box input{font-size:18px;padding:12px 14px}.hero2{grid-template-columns:1fr}.hero2 .n{font-size:56px}.hit2{grid-template-columns:1fr}.b{width:110px;min-width:90px}.dg{padding:24px 20px}.t th:first-child,.t td:first-child{min-width:6.5em}}
"""

JS = r"""
const D=window.ALL||JSON.parse(document.getElementById('data').textContent),EG=JSON.parse(document.getElementById('eg').textContent);
const C=D.公司,M=Object.fromEntries(D.指標.map(x=>[x.名稱,x])),TTM='近四季',PREV='去年同季',MED='五年中位數';
const YEARS=D.期間.filter(p=>/^\d+$/.test(p)),COLS=[...YEARS,TTM,MED];
const MAIN=['ROIC','稅後利益率','資本週轉','毛利率','營業利益率','營收成長','現金轉換','淨現金'];
const $=id=>document.getElementById(id);
const el=(tag,at={},...kids)=>{const e=document.createElement(tag);for(const[k,v]of Object.entries(at)){if(v==null||v===false)continue;if(k==='class')e.className=v;else if(k.startsWith('on'))e.addEventListener(k.slice(2),v);else if(k==='style')e.style.cssText=v;else e.setAttribute(k,v===true?'':v)}for(const x of kids.flat(9))if(x!=null&&x!==false)e.append(x);return e};

// ---------- 數字怎麼寫 ----------
const nf=(x,d)=>x.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}).replace(/^-(?=[0.,]*$)/,'').replace('-','−');
function money(x){const a=Math.abs(x);return a<.005?'0':a>=1e4?nf(x/1e4,2)+' 兆':a>=100?nf(x,0)+' 億':a>=1?nf(x,1)+' 億':nf(x*100,0)+' 百萬'}
function fmt(n,x){if(x==null)return'–';const u=M[n].單位,v=x*100;
 return u==='%'?nf(v,Math.abs(v)>=100?0:1)+'%':u==='點'?(v>0?'+':'')+nf(v,1)+' 點':u==='億'||u==='億美元'?money(x):u==='倍'?nf(x,2):u==='億股'?nf(x,Math.abs(x)<1?3:1)+' 億股':u==='天'?nf(x,0)+' 天':nf(x,0)}
const plain=(n,x)=>x==null?'':+(x*(M[n].單位==='%'||M[n].單位==='點'?100:1)).toPrecision(6);
const val=(c,n,p)=>c.數字[n]?.[p];
const isMoney=n=>M[n].單位==='億';
const cmp=(c,n,p)=>{const x=val(c,n,p);return x==null?null:isMoney(n)?x/c.一美元換多少:x}; // 不同幣別，換成美元再比大小
const cur=c=>c.幣別==='美元'?'美元':c.幣別==='新台幣'?'台幣':c.幣別;

// ---------- 看懂打的字 ----------
const low=s=>s.toLowerCase().replace(/[！-～]/g,c=>String.fromCharCode(c.charCodeAt(0)-65248)).replace(/　/g,' ').replace(/臺/g,'台');
const tight=s=>low(s).replace(/\s+/g,'');
const KEYS=[];const key=(s,kind,v)=>{s=tight(s||'');if(s)KEYS.push({s,kind,v})};
C.forEach(c=>{[c.名稱,c.名稱.replace(/-KY.*$/,''),c.英文名,c.代號,c.檔名,c.檔名.replace(/-/g,'')].forEach(x=>key(x,'公司',c));(c.代號.match(/^\d{4,6}(?=[.-])/)||[]).forEach(x=>key(x,'公司',c))});
D.指標.forEach(x=>[x.名稱,...(x.別名||[])].forEach(s=>key(s,'數字',x.名稱)));
new Set(C.flatMap(c=>c.分類.flatMap(([g,z])=>[g,z]))).forEach(g=>{if(g&&g!=='還沒分類')key(g,'產業',g)});
['台股','美股','其他市場','未上市'].forEach(x=>key(x,'市場',x));key('台灣','市場','台股');key('美國','市場','美股');
YEARS.forEach(y=>key(y,'期間',y));for(let y=+YEARS.at(-1)+1;y<+YEARS.at(-1)+8;y++)key(String(y),'期間',String(y));[TTM,'ttm','最近','現在','最新'].forEach(x=>key(x,'期間',TTM));[MED,'中位數','五年','平常'].forEach(x=>key(x,'期間',MED));
{const d=new Date().getFullYear();[['去年',d-1],['前年',d-2]].forEach(([w,y])=>key(w,'期間',String(y)))}
[['最高',-1],['最大',-1],['最多',-1],['最低',1],['最小',1],['最少',1]].forEach(([w,v])=>key(w,'排序',v));
[['判斷','判斷'],['到期','判斷'],['接下來看什麼','判斷'],['還缺','還缺'],['缺什麼','還缺'],['沒查','還缺'],['警訊','警訊'],['異常','警訊'],['紅旗','警訊']].forEach(([w,v])=>key(w,'找',v));
['的','是多少','多少','哪一家','哪家','哪些','哪幾家','誰','和','跟','與','比較','公司','有沒有','怎麼變','是','嗎','呢','家','有','在','會','年','裡','請問','目前','這幾年','？','?','、','，',',','。','vs'].forEach(x=>KEYS.push({s:x,kind:'略'}));
const seen=new Map();KEYS.forEach(k=>{const id=k.s;if(!seen.has(id)||(seen.get(id).kind==='公司'&&k.kind!=='公司'&&k.kind!=='略'))seen.set(id,k)});
const DICT=[...seen.values()].sort((a,z)=>z.s.length-a.s.length);
const latin=/[a-z0-9]/;
function match(t,i,k){let j=i;for(let n=0;n<k.length;n++){while(n&&t[j]===' ')j++;if(t[j]!==k[n])return 0;j++}
 if(latin.test(k[0])&&i&&latin.test(t[i-1]))return 0;if(latin.test(k.at(-1))&&j<t.length&&latin.test(t[j]))return 0;return j}
const OPS={'>':'>','<':'<','>=':'≥','<=':'≤','≥':'≥','≤':'≤','大於':'>','超過':'>','高於':'>','小於':'<','低於':'<','不到':'<','少於':'<'};
const SOLID=['公司','數字'],edge=(t,j)=>j>=t.length||/[\s，、,。？?><≥≤]/.test(t[j])||DICT.some(k=>match(t,j,k.s));
function parse(q){const t=low(q),out=[];let i=0,rest='',from=0;
 const flush=()=>{const w=rest.trim();if(w)out.push({kind:'字',v:w,a:from,z:from+rest.length});rest=''};
 while(i<t.length){if(t[i]===' '){flush();i++;continue}
  const last=out.at(-1);
  if(!rest&&last?.kind==='數字'){const m=t.slice(i).match(/^(>=|<=|>|<|≥|≤|大於|超過|高於|小於|低於|不到|少於)?\s*(-?\d[\d,]*(?:\.\d+)?)\s*(%|天|倍|億|點|分)?\s*(以上|以下)?/);
   if(m&&(m[1]||m[4])){last.kind='條件';last.op=m[4]?(m[4]==='以上'?'≥':'≤'):OPS[m[1]];last.x=+m[2].replace(/,/g,'');last.z=i+m[0].length;i=last.z;continue}}
  if(!rest&&last?.kind==='排序'){const m=t.slice(i).match(/^(\d+)(?=\s|$|家|名)/);if(m){last.top=+m[1];last.z=i+m[0].length;i=last.z;continue}}
  let hit=null;for(const k of DICT){const j=match(t,i,k.s);if(!j)continue;if(k.kind==='略'&&rest)break;
   if(!SOLID.includes(k.kind)&&k.kind!=='略'&&(rest||!edge(t,j)))continue; // 「客製晶片」「記憶體漲價」是一個詞，不拆成產業加別的字
   hit={...k,j};break}
  if(hit&&!(rest&&hit.s.length<2)){flush();if(hit.kind!=='略')out.push({kind:hit.kind,v:hit.v,a:i,z:hit.j});i=hit.j;continue}
  if(!rest)from=i;rest+=t[i];i++}
 flush();
 // 剩下的字：像公司名或數字名的一部分，就當成它；都不是才去找內文
 const more=[];for(const k of out){if(k.kind!=='字'||k.v.length<2){more.push(k);continue}
  const w=tight(k.v),co=C.filter(c=>tight(c.名稱).includes(w)||(w.length>2&&tight(c.英文名).includes(w)));
  if(co.length&&co.length<4){co.forEach(c=>more.push({...k,kind:'公司',v:c}));continue}
  const me=D.指標.filter(x=>tight(x.名稱).includes(w)).map(x=>x.名稱);
  if(me.length&&me.length<7)me.forEach(n=>more.push({...k,kind:'數字',v:n})); // 數字名稱的一部分：數字和內文都找
  more.push(k)}
 return more}
function plan(q){const k=parse(q),of=(...n)=>k.filter(x=>n.includes(x.kind)),uniq=a=>[...new Set(a)];
 const named=uniq(of('公司').map(x=>x.v)),grp=of('產業').map(x=>x.v),mk=of('市場').map(x=>x.v);
 let who=named.length?named:C.filter(c=>(!grp.length||c.分類.some(([g,z])=>grp.includes(g)||grp.includes(z)))&&(!mk.length||mk.includes(c.市場)));
 const conds=of('條件'),ord=of('排序')[0],ps=uniq(of('期間').map(x=>x.v)),p=ps[0]||TTM;
 for(const c of conds)who=who.filter(x=>{const v=val(x,c.v,p);if(v==null)return false;const a=plain(c.v,v);return c.op==='>'?a>c.x:c.op==='<'?a<c.x:c.op==='≥'?a>=c.x:a<=c.x});
 return{k,named,grp,mk,who,conds,ord,p,ps,mets:uniq(of('數字','條件').map(x=>x.v)),find:of('找')[0]?.v,words:of('字').map(x=>x.v)}}

// ---------- 畫 ----------
let now=null,sortBy=null; // now：現在這張表，給複製和下載用
const link=(c,at='')=>el('a',{href:c.連結+(at?'#'+at:'')},c.名稱);
const grpOf=c=>[...new Set(c.分類.map(x=>x[0]))].filter(x=>x!=='還沒分類').join('、');
const num=(c,n,p)=>{const x=val(c,n,p);return x==null?'–':el('button',{class:'v',type:'button',title:'看怎麼算的',onclick:()=>trace(c,n,p)},fmt(n,x))};
const card=(...k)=>el('section',{},...k);
const title=(s,h,note)=>el('div',{},el('p',{class:'name'},s),el('h2',{},h),note?el('p',{class:'sub',style:'margin-top:6px'},note):null);
const acts=()=>el('div',{class:'act'},el('button',{type:'button',onclick:copy},'複製，貼到 Excel'),el('button',{type:'button',onclick:save},'下載 CSV'));
const mixed=(who,ns)=>ns.some(isMoney)&&new Set(who.map(c=>c.幣別)).size>1;
const tail=(who,ns)=>mixed(who,ns)?'金額是各家自己的幣別；排序和長條先換成美元。':'';
function table(head,rows,raw){now=raw;return el('div',{class:'tbl'},el('table',{class:'t'},el('thead',{},el('tr',{},head)),el('tbody',{},rows)))}
const th=(t,k,on)=>el('th',{'aria-sort':sortBy?.k===k?(sortBy.d<0?'descending':'ascending'):null,class:on?'on':null},k==null?t:el('button',{type:'button',onclick:()=>{sortBy={k,d:sortBy?.k===k?-sortBy.d:-1};draw()}},t));
const order=(who,f,d)=>[...who].sort((a,z)=>{const x=f(a),y=f(z);return x==null?(y==null?a.名稱.localeCompare(z.名稱,'zh-Hant'):1):y==null?-1:typeof x==='string'?d*x.localeCompare(y,'zh-Hant'):d*(x-y)});
function bars(who,f){const xs=who.map(f).filter(x=>x!=null).sort((a,z)=>z-a);let top=Math.max(0,...xs),bot=Math.min(0,...xs);
 if(xs.length>3&&xs[0]>3*xs[1])top=xs[1]*1.3;if(xs.length>3&&xs.at(-1)<3*xs.at(-2)&&xs.at(-2)<0)bot=xs.at(-2)*1.3; // 一家特別大時截短，別家才看得出差別
 const k=94/((top-bot)||1),z=-bot*k;return(c,me)=>{const x=f(c);if(x==null)return el('td',{class:'b'});const w=(Math.min(Math.max(x,bot),top)-0)*k;
  return el('td',{class:'b','aria-hidden':'true'},el('u',{style:`left:${z}%`}),el('i',{class:(x<0?'neg ':'')+(me?'me':''),style:`left:${x<0?z+w:z}%;width:${Math.max(Math.abs(w),.6)}%`}))}}

// 一個數字，很多家，每一年
function byYear(P,n){const cols=COLS.filter(p=>P.who.some(c=>val(c,n,p)!=null)),at=cols.includes(P.p)?P.p:cols.includes(TTM)?TTM:cols.at(-1);
 const s=sortBy&&(cols.includes(sortBy.k)||sortBy.k==='名')?sortBy:{k:at,d:P.ord?P.ord.v:-1};sortBy=s;
 let who=P.who.filter(c=>cols.some(p=>val(c,n,p)!=null)),none=P.who.length-who.length;if(!who.length)return card(title('沒有數字',`${n}：這些公司都算不出來`,'可能是沒有公開財報，或財報裡沒有這一項。'));
 who=order(who,c=>s.k==='名'?c.名稱:cmp(c,n,s.k),s.d);if(P.ord)who=who.filter(c=>val(c,n,at)!=null).slice(0,P.ord.top||10);
 const bp=s.k==='名'?at:s.k,b=bars(who,c=>cmp(c,n,bp)),mid=p=>{const a=who.map(c=>val(c,n,p)).filter(x=>x!=null).sort((x,y)=>x-y);return a.length<3?null:a.length%2?a[a.length>>1]:(a[a.length/2-1]+a[a.length/2])/2};
 const rows=who.map(c=>el('tr',{},el('td',{},link(c),el('small',{},grpOf(c)||c.代號)),b(c,P.named.includes(c)),cols.map(p=>el('td',{class:p===bp?'on':null},num(c,n,p)))));
 if(!isMoney(n)&&who.length>=3)rows.push(el('tr',{},el('td',{},'這幾家的中位數'),el('td',{}),cols.map(p=>el('td',{class:p===bp?'on':null},fmt(n,mid(p))))));
 return card(el('div',{class:'bar2'},title(`${who.length} 家公司，長條是${bp}`,n,M[n].白話),acts()),
  table([th('公司','名'),el('th',{},''),cols.map(p=>th(p,p,p===bp))],rows,{name:n,head:['公司','代號','幣別',...cols.map(p=>`${n} ${p}（${M[n].單位}）`)],rows:who.map(c=>[c.名稱,c.代號,c.幣別,...cols.map(p=>plain(n,val(c,n,p)))])}),
  el('p',{class:'sub'},[tail(who,[n]),none?`另外 ${none} 家算不出來，沒有列。`:'','點數字看怎麼算的，點欄名換排序。'].join('')))}

// 好幾個數字，很多家，同一個期間
function byMetric(P,ns){const p=P.p;let who=P.who.filter(c=>ns.some(n=>val(c,n,p)!=null)),none=P.who.length-who.length;
 if(!who.length)return card(title('沒有符合的公司','沒有一家同時符合這些條件','放寬條件，或換一個期間試試。'));
 const s=sortBy&&(ns.includes(sortBy.k)||sortBy.k==='名')?sortBy:{k:ns[0],d:P.ord?P.ord.v:-1};sortBy=s;
 who=order(who,c=>s.k==='名'?c.名稱:cmp(c,s.k,p),s.d);if(P.ord)who=who.slice(0,P.ord.top||10);
 const rows=who.map(c=>el('tr',{},el('td',{},link(c),el('small',{},grpOf(c)||c.代號)),ns.map(n=>el('td',{class:s.k===n?'on':null},num(c,n,p)))));
 return card(el('div',{class:'bar2'},title(P.conds.length?`符合條件的 ${who.length} 家`:`${who.length} 家公司`,P.conds.length?P.conds.map(c=>`${c.v} ${c.op} ${c.x}${M[c.v].單位==='億'?' 億':M[c.v].單位}`).join('，'):p+'的數字'),el('div',{class:'act'},picker(P),acts())),
  table([th('公司','名'),ns.map(n=>th(n,n,s.k===n))],rows,{name:p,head:['公司','代號','幣別',...ns.map(n=>`${n} ${p}（${M[n].單位}）`)],rows:who.map(c=>[c.名稱,c.代號,c.幣別,...ns.map(n=>plain(n,val(c,n,p)))])}),
  el('p',{class:'sub'},[tail(who,ns),none&&!P.conds.length?`另外 ${none} 家沒有這些數字，沒有列。`:'','點數字看怎麼算的，點欄名換排序。'].join('')))}
const picker=P=>el('select',{'aria-label':'期間',onchange:e=>{const t=P.k.find(x=>x.kind==='期間');let q=$('q').value;q=t?q.slice(0,t.a)+e.target.value+q.slice(t.z):q.trim()+' '+e.target.value;go(q)}},[TTM,...[...YEARS].reverse(),MED].map(p=>el('option',{value:p,selected:p===P.p},p)));

// 一家公司：全部數字，或指定的幾個
function oneFirm(c,only){const cols=COLS.filter(p=>D.指標.some(x=>val(c,x.名稱,p)!=null)),rows=[],raw=[];
 if(!cols.length)return card(title(c.英文名||c.代號,c.名稱,'這家還沒有財報數字。'),el('p',{class:'go'},el('a',{href:c.連結},'看這家的頁面')));
 let g='';for(const x of D.指標){const n=x.名稱;if(only&&!only.includes(n)||!cols.some(p=>val(c,n,p)!=null))continue;
  if(x.分組!==g&&!only){g=x.分組;rows.push(el('tr',{class:'sec'},el('td',{colspan:cols.length+1},g)))}
  rows.push(el('tr',{},el('td',{title:x.白話},n),cols.map(p=>el('td',{class:p===TTM?'on':null},num(c,n,p)))));raw.push([n,x.單位,...cols.map(p=>plain(n,val(c,n,p)))])}
 return card(el('div',{class:'bar2'},title([c.英文名,c.代號,c.最近一季].filter(Boolean).join('｜'),c.名稱,c.結論),el('div',{class:'act'},el('a',{href:c.連結},'看整頁'),acts())),
  table([el('th',{},c.幣別==='美元'?'金額是美元':'金額是'+c.幣別),cols.map(p=>el('th',{},p))],rows,{name:c.名稱,head:['指標','單位',...cols],rows:raw}),el('p',{class:'sub'},'點數字看怎麼算的。'))}

// 一家、一個數字：直接回答
function answer(P,c,n){const p=val(c,n,P.p)!=null?P.p:[TTM,...[...YEARS].reverse()].find(y=>val(c,n,y)!=null);
 if(!p)return card(title(c.名稱,`${n}：算不出來`,M[n].白話),el('p',{class:'read'},c.數字.投入資本?.[TTM]<=0&&/ROIC|週轉/.test(n)?'投入資本是負的，沒有分母可以除。通常是客戶先付錢，或帳上大多是現金。':'這家沒有公開財報，或財報裡沒有這一項。'));
 const x=val(c,n,p),g=grpOf(c).split('、')[0],mates=C.filter(k=>k.分類.some(y=>y[0]===g)&&val(k,n,p)!=null),r=order(mates,k=>cmp(k,n,p),-1).indexOf(c)+1,md=val(c,n,MED);
 const facts=[p!==P.p?`${P.p}沒有這個數字，改看${p}。`:'',md!=null&&p!==MED?`五年中位數 ${fmt(n,md)}。`:'',g&&mates.length>2?`${g} ${mates.length} 家裡由高到低排第 ${r}。`:''].join('');
 const f=fmt(n,x),unit=isMoney(n)?cur(c):'';
 return[card(el('div',{class:'hero2'},el('div',{},el('p',{class:'name'},`${c.名稱}・${n}・${p}`),el('p',{class:'n'},f,unit?el('small',{},unit):null)),el('div',{},el('p',{class:'read'},M[n].白話+'。'+facts),el('div',{class:'act',style:'margin-top:12px'},el('button',{type:'button',onclick:()=>trace(c,n,p)},'怎麼算的'),el('a',{href:c.連結},'看整頁'),g&&mates.length>1?el('button',{type:'button',onclick:()=>go(`${g} ${n}`)},`跟${g}比`):null)))),
  oneFirm(c,[n,...rel(n)])]}
const rel=n=>{const x=M[n];return[x.上,x.下,...Object.keys(x.加減||{}),x.跟前一期比,...(n==='ROIC'?['稅後利益率','資本週轉']:[])].filter(Boolean)};

// 並排：欄是公司
function side(P){const who=P.named,ns=P.mets.length?P.mets:[...MAIN,'存貨天數','應收天數','到期借款占現金','研發占營收','資本支出占營收','還給股東的比例','營收（億美元）'],p=P.p;
 const rows=ns.filter(n=>who.some(c=>val(c,n,p)!=null)).map(n=>el('tr',{},el('td',{title:M[n].白話},n,el('small',{class:'txt'},M[n].白話.split(/。|，/)[0])),who.map(c=>el('td',{},num(c,n,p)))));
 return card(el('div',{class:'bar2'},title(p,who.map(c=>c.名稱).join('、')),el('div',{class:'act'},picker(P),acts())),
  table([el('th',{},''),who.map(c=>el('th',{},link(c)))],rows,{name:'並排',head:['指標','單位',...who.map(c=>c.名稱)],rows:ns.map(n=>[n,M[n].單位,...who.map(c=>plain(n,val(c,n,p)))])}),el('p',{class:'sub'},tail(who,ns)+'點數字看怎麼算的。'))}

// 找字、判斷、還缺、警訊
const lit=(t,ws)=>{const out=[];let i=0;const l=low(t);while(i<t.length){let b=-1,w='';for(const x of ws){const j=l.indexOf(x,i);if(j>=0&&(b<0||j<b)){b=j;w=x}}if(b<0){out.push(t.slice(i));break}out.push(t.slice(i,b),el('mark',{},t.slice(b,b+w.length)));i=b+w.length}return out};
function words(P){const ws=P.words,hits=[];for(const c of P.who)for(const[at,lab,t]of c.文字){const l=low(t);if(ws.every(w=>l.includes(w)))hits.push([c,at,lab,t])}
 const firms=new Set(hits.map(h=>h[0]));now={name:'內文',head:['公司','段落','內容'],rows:hits.map(h=>[h[0].名稱,h[2],h[3]])};
 if(!hits.length)return card(title('內文',`沒有一段同時提到「${ws.join('」「')}」`,'換短一點的字，或只留一個詞。'));
 return card(el('div',{class:'bar2'},title(`${firms.size} 家公司，${hits.length} 段`,`提到「${ws.join('」「')}」的地方`),acts()),el('div',{},hits.slice(0,120).map(([c,at,lab,t])=>el('div',{class:'hit2'},el('div',{},link(c,at),el('small',{},lab)),el('span',{},lit(t,ws))))),hits.length>120?el('p',{class:'sub'},`只列前 120 段，多打一個詞可以縮小範圍。`):null)}
const day=t=>{const m=t.match(/(20\d\d)\s*[年/-]\s*(\d{1,2})?(?:\s*[月/-]\s*(\d{1,2}))?/);return m?`${m[1]}-${(m[2]||'12').padStart(2,'0')}-${(m[3]||(/下旬|底/.test(t)?'28':'01')).padStart(2,'0')}`:'9999'};
function calls(P){const yr=P.ps.find(p=>/^\d/.test(p)),ws=P.words,rows=[];
 for(const c of P.who)for(const x of c.判斷)if((!yr||x[0].includes(yr))&&ws.every(w=>low(x.join(' ')).includes(w)))rows.push([day(x[0]),c,x]);rows.sort((a,z)=>a[0].localeCompare(z[0]));
 if(!rows.length)return card(title('判斷','沒有符合的判斷'));
 return card(el('div',{class:'bar2'},title(`${rows.length} 條，照日期排`,yr?`${yr} 年會到期的判斷`:'會到期的判斷','看到「算錯」那一欄的事，就代表判斷錯了。'),acts()),
  table([el('th',{},'時間'),['公司','看什麼','把握','看到什麼就算錯'].map(t=>el('th',{class:'txt'},t))],rows.map(([,c,x])=>el('tr',{},el('td',{},x[0]),el('td',{class:'txt'},link(c,'s7')),el('td',{class:'txt'},x[1]),el('td',{class:'txt'},x[2]),el('td',{class:'txt'},x[3]))),{name:'判斷',head:['時間','公司','看什麼','把握','看到什麼就算錯'],rows:rows.map(([,c,x])=>[x[0],c.名稱,x[1],x[2],x[3]])}))}
function lacks(P){const all=[...new Set(C.flatMap(c=>c.還缺))],raw=low($('q').value),ask=all.filter(n=>tight(raw).includes(tight(n))),who=order(P.who.filter(c=>c.還缺.length&&ask.every(n=>c.還缺.includes(n))),c=>c.還缺.length,1);
 return card(el('div',{class:'bar2'},title(`${who.length} 家公司`,ask.length?`還沒查「${ask.join('」「')}」的公司`:'15 個該回答的問題，各家還缺什麼','只看有沒有寫，不看寫得好不好。缺得少的排前面。'),acts()),
  table([el('th',{},'公司'),el('th',{},'寫了'),el('th',{class:'txt'},'還缺')],who.map(c=>el('tr',{},el('td',{},link(c)),el('td',{},`${15-c.還缺.length}／15`),el('td',{class:'txt'},c.還缺.join('、')))),{name:'還缺',head:['公司','寫了','還缺'],rows:who.map(c=>[c.名稱,15-c.還缺.length,c.還缺.join('、')])}))}
function alarms(P){const ws=P.words,rows=P.who.flatMap(c=>c.警訊.filter(x=>ws.every(w=>low(x.join()).includes(w))).map(x=>[c,x])),by={};rows.forEach(r=>(by[r[1][0]]??=[]).push(r));
 if(!rows.length)return card(title('警訊','這些公司沒有碰到任何一條線'));
 return card(el('div',{class:'bar2'},title(`${new Set(rows.map(r=>r[0])).size} 家公司，${rows.length} 件`,'程式從數字看到，值得問一句為什麼','不一定是壞事，是提醒你去看原因。'),acts()),
  table([el('th',{},'看到什麼'),el('th',{class:'txt'},'公司'),el('th',{class:'txt'},'數字')],Object.values(by).flatMap(g=>g.map(([c,x],i)=>el('tr',{},el('td',{},i?'':x[0]),el('td',{class:'txt'},link(c)),el('td',{class:'txt'},x[1])))),{name:'警訊',head:['看到什麼','公司','數字'],rows:rows.map(([c,x])=>[x[0],c.名稱,x[1]])}))}

// ---------- 這個數字怎麼來的 ----------
function parts(c,n,p){const x=M[n],v=(k,q=p)=>[k,q,val(c,k,q)],prev=p===TTM?PREV:String(p-1);
 if(p===MED)return{say:'最近五個完整年度，由小到大排，取中間那個',rows:YEARS.slice().reverse().filter(y=>val(c,n,y)!=null).slice(0,5).map(y=>['',...v(n,y)])};
 if(x.上)return{rows:[['',...v(x.上)],[x.單位==='天'?'÷':'÷',...v(x.下)]],end:x.單位==='天'?'再乘 365 天':''};
 if(x.加減)return{rows:Object.entries(x.加減).map(([k,s],i)=>[s>0?(i?'＋':''):'−',...v(k)]).filter(r=>r[3]!=null)};
 if(n==='稅後營業利益'){const o=val(c,'調整後營業利益',p);return{rows:[['',...v('調整後營業利益')],o>0?['扣',...v('稅率')]:null].filter(Boolean),end:o>0?'':'本業虧錢，不扣稅'}}
 if(n==='平均投入資本'){const a=v('投入資本',prev);return a[2]==null?{rows:[['',...v('投入資本')]],end:'前一年沒有資料，直接用年底的'}:{rows:[['',...a],['＋',...v('投入資本')]],end:'除以 2'}}
 if(x.跟前一期比){const k=x.跟前一期比,ys=YEARS.filter(y=>val(c,k,y)!=null),q=n==='ROIC 變化'&&p===TTM?ys.at(val(c,k,ys.at(-1))===val(c,k,TTM)?-2:-1):prev; // 剛出年報時近四季就是最近一年，要跟前一年比
return{rows:[['',...v(k)],[x.單位==='點'?'−':'÷',...v(k,q)]],end:x.單位==='點'?'':'再減 1'}}
 if(n==='營收（億美元）')return{rows:[['',...v('營收')]],end:`除以 ${c.一美元換多少}（一美元換多少）`};
 return null}
function filing(c,p){const u=c.財報原檔;if(!u)return'';if(/^\d+$/.test(p)&&/SYEAR=\d+&SSEASON=\d/.test(u))return u.replace(/SYEAR=\d+&SSEASON=\d/,`SYEAR=${p}&SSEASON=4`);return u}
let trail=[];
function trace(c,n,p,back){if(!back)trail=[];const x=val(c,n,p),t=parts(c,n,p),raw=!t&&!['分','項'].includes(M[n].單位),src=p===MED?'':filing(c,p);
 const box=el('div',{class:'dg'},el('button',{class:'x',type:'button','aria-label':'關閉',onclick:()=>$('dg').close()},'×'),
  el('div',{},el('p',{class:'name'},`${c.名稱}・${p===PREV?'再前四季':p}`),el('h2',{},n),el('p',{class:'n'},fmt(n,x)),el('p',{class:'sub'},M[n].白話)),
  t?el('div',{},el('h3',{},t.say||'怎麼算的'),el('div',{class:'fx'},t.rows.map(([s,k,q,y])=>el('div',{},el('em',{},s),y!=null&&parts(c,k,q)?el('button',{type:'button',onclick:()=>{trail.push([c,n,p]);trace(c,k,q,true)}},(k===n?'':k)+(q!==p?(k===n?q:`（${q===PREV?'再前四季':q}）`):'')):el('span',{},(k===n?q:k)+(q!==p&&k!==n?`（${q===PREV?'再前四季':q}）`:'')),el('b',{},fmt(k,y))))),t.end?el('p',{class:'sub',style:'margin-top:8px'},t.end+'。'):null):raw?el('p',{class:'read'},'這是財報上的數字，不是算出來的。'):null,
  el('div',{class:'act'},trail.length?el('button',{type:'button',onclick:()=>{const b=trail.pop();trace(...b,true)}},'← 回上一個'):null,el('a',{href:c.連結+'#raw'},'原始數字表'),src?el('a',{href:src,target:'_blank',rel:'noopener'},'官方財報'):null));
 $('dg').replaceChildren(box);if(!$('dg').open)$('dg').showModal()}
$('dg').addEventListener('click',e=>{if(e.target===$('dg'))$('dg').close()});

// ---------- 複製、下載 ----------
const flat=(q,f)=>[now.head,...now.rows].map(r=>r.map(f).join(q)).join('\n');
async function copy(e){const t=flat('\t',x=>String(x).replace(/\s+/g,' ')),b=e.currentTarget;let ok=true;try{await navigator.clipboard.writeText(t)}catch{const a=el('textarea',{},t);document.body.append(a);a.select();ok=document.execCommand('copy');a.remove()}
 const o=b.textContent;b.textContent=ok?'複製好了':'複製不了，改用下載';setTimeout(()=>b.textContent=o,1600)}
function save(){const t='\ufeff'+flat(',',x=>/[",\n]/.test(x)?`"${String(x).replace(/"/g,'""')}"`:x),a=el('a',{href:URL.createObjectURL(new Blob([t],{type:'text/csv'})),download:`${now.name}.csv`});a.click();URL.revokeObjectURL(a.href)}

// ---------- 主流程 ----------
function results(q){const P=plan(q),one=P.named.length===1?P.named[0]:null,out=[];if(!P.k.length)return{P,out};
 if(P.find==='判斷')return{P,out:[calls(P)]};if(P.find==='還缺')return{P,out:[lacks(P)]};if(P.find==='警訊')return{P,out:[alarms(P)]};
 if(P.mets.length){if(one&&!P.conds.length)out.push(P.mets.length===1?answer(P,one,P.mets[0]):oneFirm(one,P.mets));
  else if(P.named.length>1&&P.mets.length>1)out.push(side(P));else out.push(P.mets.length===1&&!P.conds.length?byYear(P,P.mets[0]):byMetric(P,P.conds.length&&P.mets.length===1&&P.mets[0]!=='ROIC'?[...P.mets,'ROIC']:P.mets))}
 else if(!P.words.length){if(one)out.push(oneFirm(one));else if(P.named.length>1)out.push(side(P));else if(P.grp.length||P.mk.length||P.ps.length)out.push(byMetric(P,MAIN))}
 if(P.words.length)out.push(words(P));return{P,out:out.flat()}}
let was=null;
function draw(){const q=$('q').value;if(q!==was){sortBy=null;was=q}const{P,out}=results(q);paint(q,P,out)}
function paint(q,P,out){const label={條件:k=>`${k.v} ${k.op} ${k.x}`,公司:k=>k.v.名稱,排序:k=>(k.v<0?'最高':'最低')+(k.top?` ${k.top} 家`:''),字:k=>`「${k.v}」`};
 $('got').replaceChildren(...(P.k.length?['我看成：',...P.k.map(k=>el('button',{class:'tk',type:'button',title:'拿掉這個',onclick:()=>go((q.slice(0,k.a)+' '+q.slice(k.z)).replace(/\s+/g,' ').trim())},el('small',{},k.kind==='字'?'內文找':k.kind),(label[k.kind]||(x=>x.v))(k),el('small',{},'×')))]:['打公司、數字名稱、產業，或直接打一個詞。可以混著打，用空白隔開。']));
 $('home2').hidden=!!P.k.length;$('out').replaceChildren(...out);history.replaceState(null,'',q.trim()?'#'+encodeURIComponent(q.trim()):location.pathname+location.search)}
function go(q){$('q').value=q;draw();scrollTo({top:0})}
$('q').addEventListener('input',draw);
document.addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement!==$('q')&&!$('dg').open){e.preventDefault();$('q').focus();$('q').select()}if(e.key==='Escape'&&document.activeElement===$('q'))go('')});
addEventListener('hashchange',()=>{const q=decodeURIComponent(location.hash.slice(1));if(q!==$('q').value.trim())go(q)});
// 範例和指標清單
const some=q=>{const{P,out}=results(q);return out.length&&!(P.words.length&&!P.who.some(c=>c.文字.some(x=>P.words.every(w=>low(x[2]).includes(w)))))&&P.who.some(c=>P.mets.every(n=>val(c,n,P.p)!=null))&&(P.named.length>1||P.named.length===1||P.mets.length===0||P.who.filter(c=>val(c,P.mets[0],P.p)!=null).length>(P.conds.length?0:1))};
$('eg2').append(...EG.map(([g,xs])=>[g,xs.filter(x=>some(x[1]))]).filter(x=>x[1].length).map(([g,xs])=>el('div',{},el('h3',{},g),xs.map(([t,q])=>el('button',{type:'button',onclick:()=>go(q)},el('b',{},t),el('span',{},q))))));
{let g='';for(const x of D.指標){if(x.分組!==g){g=x.分組;$('all').append(el('h3',{},g))}$('all').append(el('div',{},el('button',{type:'button',onclick:()=>go(x.名稱)},x.名稱),el('span',{},x.白話)))}}
$('cnt').textContent=`${C.length} 家公司，${C.filter(c=>c.數字.營收).length} 家有財報數字`;['csv','json'].forEach(x=>$(x).href=D.在+'data.'+x);
sortBy=null;$('q').value=decodeURIComponent(location.hash.slice(1));draw();if(matchMedia('(hover:hover)').matches)$('q').focus();
"""


def pack_js(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def slim(data):
    """頁面要用的：加上連結和內文，內文給全文搜尋用。"""
    pool = {c.slug: c for c in data["_"]}
    firms = [dict(c, 連結=pool[c["檔名"]].href(), 文字=[list(x) for x in m.texts(pool[c["檔名"]].d)]) for c in data["公司"]]
    return pack_js(dict(期間=data["期間"], 指標=data["指標"], 在=data["在"], 公司=firms))


def extra(data):
    return f"window.ALL={slim(data)};\n"


def render(data):
    return f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>查數字</title><style>{CSS}{MORE}</style></head><body>
<nav class="nav" aria-label="頁面"><div><a href="index.html">← 全部公司</a><b>查數字</b></div></nav>
<main><section style="gap:16px"><div><h1>問一個數字</h1></div>
<div class="box"><input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="例如：群聯 存貨天數" aria-label="要查什麼"></div><div id="got" class="read2" aria-live="polite"></div></section>
<div id="out" style="display:grid;gap:16px"></div>
<div id="home2" style="display:grid;gap:16px"><section><div><p class="name" id="cnt"></p><h2>可以這樣問</h2></div><div id="eg2" class="eg"></div></section>
<section><div><p class="name">點一個就能比全部公司</p><h2>有哪些數字</h2></div><div id="all" class="list"></div></section>
<section><div><p class="name">給 Excel 和程式用</p><h2>整包資料</h2></div><div class="act"><a id="csv" href="companies/data.csv" download>data.csv，用 Excel 打開</a><a id="json" href="companies/data.json" download>data.json，給程式或 AI 讀</a></div><p class="sub read">{escape(SAY)}</p></section></div></main>
<dialog id="dg"></dialog><script type="application/json" id="data">{slim(data)}</script><script type="application/json" id="eg">{pack_js(EXAMPLES)}</script><script src="companies/_local/search.js"></script><script>{JS}</script></body></html>
'''
