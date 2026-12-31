"""把 build.py 算好的結果排成一頁 .html。只排版，不算分。

最上面是總結。下面照想事情的順序分五塊，每一塊回答一個問題，名字跟 method/README.md 的三個角度一樣：
因果和推論 → 現在賺不賺 → 能賺多久 → 最後歸誰 → 市場相信什麼。資料檔的節和順序不變，這裡只是換個順序排。
"""
import json
import re
from html import escape
from itertools import permutations
from statistics import median
from urllib.parse import quote

import build as b
import metrics as m

TTM, PREV = b.TTM, b.PREV

CSS = """
:root{color-scheme:light dark;--bg:#e9eaec;--panel:#fff;--ink:#16181a;--ink2:#42484d;--ink3:#5d646a;--line:#d6d9dc;--track:#e2e4e7;--gray:#a7aeb4;--gray2:#737b81;--hot:#d9480f;--cool:#1f6fd0;--on:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#0d0e0f;--panel:#17191b;--ink:#f1f2f3;--ink2:#c6cbcf;--ink3:#9aa1a7;--line:#303438;--track:#2b2f33;--gray:#5d656b;--gray2:#8b9399;--hot:#e8692a;--cool:#3f93ee;--on:#0d0e0f}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:68px;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.75 -apple-system,BlinkMacSystemFont,"PingFang TC","Noto Sans TC","Microsoft JhengHei",sans-serif;line-break:strict;overflow-wrap:anywhere}
a{color:inherit;text-decoration-color:var(--gray);text-underline-offset:3px}
a:hover{text-decoration-color:currentColor}
:focus-visible{outline:3px solid var(--cool);outline-offset:3px;border-radius:4px}
p,ul,dl,dd,h1,h2,h3{margin:0}
.nav{position:sticky;top:0;z-index:5;background:var(--ink);color:var(--bg)}
.nav div{max-width:1120px;margin:auto;padding:0 20px;display:flex;align-items:center;gap:22px;height:52px;overflow-x:auto;scrollbar-width:none;white-space:nowrap;font-size:15px}
.nav b{font-size:16px}.nav a{text-decoration:none;opacity:.78}.nav a:hover{opacity:1}
main{max-width:1120px;margin:0 auto;padding:20px 20px 64px;display:grid;gap:16px}
section{background:var(--panel);border-radius:14px;padding:44px 48px;display:grid;gap:36px;min-width:0}
section>*,.two>*{min-width:0}
.name{font-size:15px;color:var(--ink3);font-weight:600}
h1{font-size:42px;line-height:1.25;font-weight:700;text-wrap:balance}
h2{font-size:29px;line-height:1.35;font-weight:700;text-wrap:balance}
h3{font-size:18px;line-height:1.5;font-weight:700;margin-bottom:12px}
.sub{font-size:15px;color:var(--ink3);line-height:1.65}
.read{max-width:42em;text-wrap:pretty}
.two{display:grid;grid-template-columns:1fr 1fr;gap:36px 52px}
sup{font-size:12.5px;line-height:0;margin-left:2px}sup a{text-decoration:none;color:var(--ink3);padding:4px 2px}sup a:hover{color:var(--ink);text-decoration:underline}
.top{display:grid;grid-template-columns:auto 1fr;gap:20px 52px;align-items:start}
.grade{display:grid;grid-template-columns:auto auto;gap:0 20px;align-items:center;justify-content:start}
.grade .l{font-size:190px;line-height:.86;font-weight:700;letter-spacing:-.03em}
.grade .n{font-size:58px;line-height:1.05;font-weight:700}.grade .n small{font-size:18px;font-weight:600;color:var(--ink3);margin-left:4px}
.grade .t{font-size:19px;font-weight:700;line-height:1.45;max-width:9em}
.lead{font-size:18.5px;line-height:1.85}
.flag{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;background:color-mix(in srgb,var(--hot) 9%,var(--panel));border-radius:10px;padding:16px 20px}
.flag i{width:12px;height:12px;border-radius:50%;background:var(--hot);margin-top:9px}
.flag p{font-size:16px}
.scale{padding-top:34px}
.scale .bar{position:relative;display:flex;gap:2px;height:20px}
.scale .bar span{background:var(--track)}.scale .bar span:first-child{border-radius:5px 0 0 5px}.scale .bar span:nth-child(5){border-radius:0 5px 5px 0}
.scale .bar .on{background:var(--gray)}
.scale .band{position:absolute;top:0;height:20px;background:var(--hot);opacity:.32}
.scale .pin{position:absolute;top:-8px;width:4px;height:36px;margin-left:-2px;background:var(--hot);border-radius:2px;box-shadow:0 0 0 2px var(--panel)}
.scale .pin b{position:absolute;bottom:38px;left:50%;transform:translateX(-50%);white-space:nowrap;font-size:16px}
.scale .key{display:flex;gap:2px;margin-top:12px;font-size:14px;line-height:1.5;color:var(--ink3)}
.scale .key>span{padding-right:8px}.scale .key .rg{white-space:nowrap}.scale .key b{color:var(--ink);font-size:16px;display:block}
.side{display:flex;align-items:baseline;justify-content:space-between;border-bottom:2px solid var(--ink);padding-bottom:8px}
.side h3{margin:0;font-size:20px}.side b{font-size:20px}
.it{padding:16px 0;border-bottom:1px solid var(--line);display:grid;grid-template-columns:1fr auto;gap:4px 16px}
.it b{font-size:17px}.it p{grid-column:1/-1;font-size:15.5px;line-height:1.65;color:var(--ink2)}
.lv{display:flex;align-items:center;gap:10px;font-weight:700;font-size:16px;white-space:nowrap}
.lv i{display:flex;gap:2px}.lv i u{width:22px;height:10px;background:var(--track)}.lv i u:first-child{border-radius:3px 0 0 3px}.lv i u:last-child{border-radius:0 3px 3px 0}.lv i u.f{background:var(--ink)}
.lv em{width:9px;height:9px;border-radius:50%;background:var(--hot)}
.tag{display:inline-block;font-size:13.5px;line-height:1.4;color:var(--ink2);background:var(--track);border-radius:5px;padding:2px 8px;font-weight:500;white-space:nowrap;vertical-align:2px}
.big{font-size:46px;font-weight:700;line-height:1.15}.big small{font-size:18px;font-weight:600;margin-left:4px}
.fact p:not(.big){font-size:15.5px;line-height:1.6;color:var(--ink2)}
.chart{position:relative}
.cols{display:grid;grid-auto-flow:column;grid-auto-columns:1fr}
.withref .cols{margin-right:92px}
.col{display:block;text-align:center}
.plot{position:relative;display:flex;justify-content:center;gap:2px}
.plot .c{position:relative;width:24px;height:100%}.plot .c.s{width:17px}
.plot .c i{position:absolute;left:0;right:0;border-radius:4px 4px 0 0;background:var(--fill,var(--ink))}
.plot .c i.neg{border-radius:0 0 4px 4px}
.plot .c b{position:absolute;left:50%;transform:translateX(-50%);font-size:15px;line-height:20px;white-space:nowrap}
.withref .plot .c b{background:var(--panel);padding:0 3px;z-index:2}
.plot .c.s b{transform:none;left:0}.plot .c.s:first-child b{left:auto;right:0}
.col .x{display:block;font-size:14px;color:var(--ink3);border-top:1px solid var(--gray);padding-top:6px;line-height:1.35}
.col:hover .plot i,.col:focus-visible .plot i,.hit:hover,.hit:focus-visible{filter:brightness(1.14)}
.ref{position:absolute;left:0;right:0;border-top:1.5px dashed var(--ink2);z-index:1;pointer-events:none}
.ref b{position:absolute;right:0;top:-3.1em;width:86px;font-size:14px;line-height:1.4;text-align:left;font-weight:600;color:var(--ink2)}
.legend{display:flex;flex-wrap:wrap;gap:4px 20px;font-size:15px;color:var(--ink2);margin-bottom:10px;line-height:1.5}
.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:7px;vertical-align:-1px}
.tbl{overflow-x:auto;margin:0 -4px;padding:0 4px}
table{border-collapse:collapse;width:100%;font-size:15.5px;line-height:1.55}
th{text-align:left;font-weight:600;color:var(--ink3);font-size:14px;border-bottom:1.5px solid var(--ink);padding:8px 14px 8px 0;white-space:nowrap;vertical-align:bottom}
td{padding:12px 14px 12px 0;border-bottom:1px solid var(--line);vertical-align:top}
.nums td:not(:first-child),.nums th:not(:first-child){text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.nums td:first-child{white-space:nowrap}
.nums tr.hl td{font-weight:700}
.qa{display:grid;grid-template-columns:1fr 1fr;gap:28px 52px}
.qa h3{margin-bottom:4px;font-size:17px}.qa p{font-size:16px;color:var(--ink2)}
.type{font-size:23px;font-weight:700;line-height:1.5}
.loop{display:flex;flex-wrap:wrap;align-items:center;gap:10px;font-weight:700;font-size:16px}
.loop span{border:1.5px solid var(--ink);border-radius:8px;padding:6px 14px}.loop i{font-style:normal;color:var(--ink3)}
svg{display:block;width:100%;height:auto}svg text{font-family:inherit;fill:var(--ink)}
.cause{display:grid;grid-template-columns:17.5em 1fr 6.5em 4.8em;gap:4px 24px;padding:16px 0;border-bottom:1px solid var(--line);align-items:baseline}
.cause .when{font-size:15px;color:var(--ink3);white-space:nowrap}
.cause b{font-size:16.5px}.cause p{font-size:16px;color:var(--ink2)}
.unk{padding:24px 0;border-bottom:1px solid var(--line);display:grid;grid-template-columns:1fr 1.25fr;gap:10px 44px;align-items:start}
.unk:first-of-type{padding-top:0}.unk h3{margin:0 0 4px;font-size:19px}
.div{position:relative;height:24px;margin:8px 4.4em 12px;background:linear-gradient(var(--gray),var(--gray)) var(--z) 0/1.5px 100% no-repeat}
.div i{position:absolute;top:2px;height:20px}.div .lo{background:var(--hot);border-radius:4px 0 0 4px}.div .hi{background:var(--cool);border-radius:0 4px 4px 0}
.div b{position:absolute;top:0;line-height:24px;font-size:16px;white-space:nowrap}
.unk dl{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;font-size:15.5px;line-height:1.65}.unk dt{color:var(--ink3);white-space:nowrap}.unk dd{color:var(--ink2)}
.scn{display:grid;gap:22px;position:relative}
.scn .row{display:grid;grid-template-columns:8.5em 1fr;gap:4px 18px;align-items:center}
.scn .row>b{font-size:17px}.scn .row>b small{font-weight:500;color:var(--ink3);font-size:15px;margin-left:6px}
.scn .r{position:relative;height:24px}.scn .r i{position:absolute;left:0;top:0;height:24px;border-radius:0 4px 4px 0}
.scn .r b{position:absolute;line-height:24px;font-size:17px;white-space:nowrap;padding-left:10px}
.scn .r u{position:absolute;top:-7px;bottom:-7px;border-left:1.5px dashed var(--ink2);z-index:1}
.scn p{grid-column:2;font-size:15.5px;color:var(--ink2);line-height:1.6}
.dots{position:relative;height:92px;margin:0 14px}
.dots .ax{position:absolute;left:-14px;right:-14px;top:46px;border-top:1px solid var(--gray)}
.dots i{position:absolute;top:40px;width:13px;height:13px;margin-left:-6.5px;border-radius:50%;background:var(--gray2);box-shadow:0 0 0 2px var(--panel)}
.dots i.now{width:19px;height:19px;margin-left:-9.5px;top:37px;background:var(--hot)}
.dots b{position:absolute;font-size:15px;line-height:1.4;white-space:nowrap;transform:translateX(-50%)}
.dots u{position:absolute;top:28px;height:38px;border-left:1.5px dashed var(--ink2)}
.mood{display:grid;gap:14px}.mood div{display:grid;grid-template-columns:1fr auto;gap:2px 16px;align-items:center}
.mood b{font-size:16px}.mood span{display:flex;gap:2px}.mood span i{font-style:normal;font-size:14.5px;padding:4px 14px;background:var(--track);color:var(--ink3)}
.mood span i:first-child{border-radius:6px 0 0 6px}.mood span i:last-child{border-radius:0 6px 6px 0}.mood span i.on{background:var(--ink);color:var(--panel);font-weight:700}
.fl{fill:var(--ink2);paint-order:stroke;stroke:var(--panel);stroke-width:5px;stroke-linejoin:round}
.try .fl{stroke:var(--bg)}
.try{background:var(--bg);border-radius:12px;padding:26px 30px;display:grid;gap:16px}
.try input{width:100%;accent-color:var(--hot);height:28px;margin:0}
.try output{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}.try output b{display:block;font-size:30px;line-height:1.25;color:var(--ink)}.try output span{font-size:15px;color:var(--ink2);line-height:1.5}
.try button{font:inherit;font-size:15px;color:var(--ink);background:none;border:1.5px solid var(--gray2);border-radius:8px;padding:5px 14px;cursor:pointer;justify-self:start}
ul{padding-left:1.2em}li{margin:6px 0;font-size:16px;color:var(--ink2)}
details{border-top:1px solid var(--line)}details:last-child{border-bottom:1px solid var(--line)}
summary{cursor:pointer;font-weight:600;font-size:16px;padding:14px 0}details[open] summary{margin-bottom:4px}details>div{padding-bottom:20px}
ol.src{padding-left:2em;margin:0}ol.src li{font-size:15.5px}
.done{display:flex;flex-wrap:wrap;gap:8px}.done span{font-size:14.5px;border-radius:6px;padding:3px 11px;background:var(--track)}.done .no{background:none;box-shadow:inset 0 0 0 1.5px var(--hot)}
.foot{font-size:14px;color:var(--ink3);line-height:1.7}
#tip{position:fixed;z-index:9;pointer-events:none;background:var(--ink);color:var(--panel);border-radius:8px;padding:8px 12px;font-size:14.5px;line-height:1.45;max-width:270px;opacity:0;transition:opacity .12s}
#tip b{display:block;font-size:16px}
.wide{display:block}
.note{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;background:var(--bg);border-radius:10px;padding:14px 20px;font-size:16px;color:var(--ink2)}
.note i{width:12px;height:12px;border-radius:50%;background:var(--gray2);margin-top:9px}.note.hot{background:color-mix(in srgb,var(--hot) 9%,var(--panel));color:var(--ink)}.note.hot i{background:var(--hot)}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.tile{display:grid;gap:4px;align-content:start;background:var(--bg);border-radius:12px;padding:18px 20px 16px;text-decoration:none;min-width:0}
.tile:hover{box-shadow:inset 0 0 0 1.5px var(--gray2)}
.tile>span{font-size:15px;font-weight:600;color:var(--ink2);line-height:1.5}.tile>b{font-size:35px;line-height:1.2;font-weight:700}.tile>b small{font-size:17px;font-weight:600;margin-left:3px}
.tile>p{font-size:15px;line-height:1.55;color:var(--ink2);min-height:3.1em}
.mini{position:relative;display:flex;gap:4px;height:50px;margin-top:6px}.mini u{flex:1;position:relative;text-decoration:none}
.mini u::before{content:"";position:absolute;inset:0 -2px}
.mini i{position:absolute;left:0;right:0;border-radius:2px;background:var(--gray)}.mini u:last-child i{background:var(--ink)}
.minix{display:flex;justify-content:space-between;font-size:13px;color:var(--ink3);line-height:1.4}
.ask{display:grid;gap:0}.ask div{display:grid;grid-template-columns:11em 1fr;gap:2px 20px;padding:11px 0;border-bottom:1px solid var(--line);font-size:16px}.ask div:first-child{border-top:1px solid var(--line)}.ask b::before{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--hot);margin-right:9px;vertical-align:1px}.ask span{color:var(--ink2)}
.rank{display:grid;grid-template-columns:minmax(5em,max-content) 1fr;gap:7px 14px;font-size:16px;align-items:center;line-height:1.35}
.rank a{text-decoration:none}.rank a:hover{text-decoration:underline}.rank .me{font-weight:700}
.rank .r{position:relative;height:20px}.rank .r::before{content:"";position:absolute;left:var(--z);top:-4px;bottom:-4px;border-left:1px solid var(--gray)}
.rank .r i{position:absolute;top:2px;height:16px;border-radius:0 4px 4px 0;background:var(--gray)}.rank .r i.neg{border-radius:4px 0 0 4px}.rank .r.me i{background:var(--ink)}
.rank .r b{position:absolute;line-height:20px;font-size:15px;font-weight:600;white-space:nowrap}
.md{display:grid;gap:12px}.md p,.md li{font-size:16px;color:var(--ink2);max-width:46em;text-wrap:pretty}.md h4{margin:8px 0 0;font-size:16.5px}.md ul,.md ol{margin:0;padding-left:1.3em}.md blockquote{margin:0;padding-left:16px;border-left:3px solid var(--line)}
.go{font-size:15px;color:var(--ink2)}
.grp{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 18px;margin:36px 4px 2px;padding-top:16px;border-top:3px solid var(--ink)}.grp h2{font-size:32px}.grp>p{font-size:17px;color:var(--ink2)}
.grp nav{margin-left:auto;display:flex;flex-wrap:wrap;gap:2px 18px;font-size:15px}.grp nav a{color:var(--ink2)}.grp~section h2{font-size:25px}
.dims{display:grid;grid-template-columns:minmax(0,1.25fr) repeat(4,minmax(0,1fr));gap:0 26px}.dim{display:grid;grid-template-rows:subgrid;grid-row:span 4;gap:0;align-content:start;text-decoration:none;border-top:3px solid var(--ink);padding-top:12px}.dim>b{font-size:17px;line-height:1.5}.dim>strong{font-size:25px;line-height:1.4;text-wrap:balance}.dim>small{font-size:14px;color:var(--ink3);line-height:1.5}.dim>p{margin-top:8px;font-size:15px;line-height:1.6;color:var(--ink2)}.dim:hover>b{text-decoration:underline}
@media(max-width:900px){
.tiles{grid-template-columns:1fr 1fr}
.two,.qa{grid-template-columns:1fr}.top{grid-template-columns:1fr}.wide{display:none}
section{padding:30px 22px;gap:30px}main{padding:12px 10px 40px;gap:10px}
h1{font-size:30px}h2{font-size:24px}.grade .l{font-size:140px}
.grp{margin-top:24px}.grp h2{font-size:27px}.grp nav{margin-left:0;width:100%}.grp~section h2{font-size:22px}.dims{grid-template-columns:1fr;gap:16px}.dim{grid-template-rows:none;grid-row:auto;grid-template-columns:1fr auto;gap:0 14px;align-items:baseline;border-top-width:2px;padding-top:10px}.dim>small{grid-column:1/-1}.dim>p{grid-column:1/-1;margin-top:3px}
.unk{grid-template-columns:1fr}.cause{grid-template-columns:auto 1fr}.cause b,.cause p{grid-column:1/-1}.scale .key .long{display:none}
}
@media(max-width:620px){
.tiles{gap:8px}.tile{padding:14px 14px 12px}.tile>b{font-size:27px}.tile>p{font-size:14px;min-height:0}.ask div{grid-template-columns:1fr}
.grade .l{font-size:112px}.grade .n{font-size:46px}.lead{font-size:17.5px}
.scn .row{grid-template-columns:1fr}.scn p{grid-column:1}
.try{padding:20px 18px}.try output{grid-template-columns:1fr 1fr}.mood div{grid-template-columns:1fr}.mood span i{flex:1;text-align:center}
.withref .cols{margin-right:70px}.ref b{width:66px;font-size:13px}.plot .c{width:20px}.plot .c.s{width:13px}.plot .c b{font-size:14px}.col .x{font-size:13px}
.stack thead{display:none}.stack tr{display:block;padding:14px 0;border-bottom:1px solid var(--line)}.stack td{display:block;border:0;padding:2px 0}.stack td:first-child{font-weight:700}.stack td[data-h]::before{content:attr(data-h) "："; color:var(--ink3)}
}
@media print{.nav,.try{display:none}body{background:#fff}section{break-inside:avoid;padding:20px 0}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}#tip{transition:none}}
"""

JS = """
const tip=document.getElementById('tip');
function show(e){const t=e.target.closest('[data-tip]');if(!t){tip.style.opacity=0;return}
const [v,k]=t.dataset.tip.split('|');tip.replaceChildren(Object.assign(document.createElement('b'),{textContent:v}),document.createTextNode(k||''));
const r=t.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;
tip.style.left=Math.max(8,Math.min(innerWidth-w-8,r.left+r.width/2-w/2))+'px';tip.style.top=(r.top-h-8>56?r.top-h-8:r.bottom+8)+'px';tip.style.opacity=1}
['pointerover','focusin'].forEach(n=>document.addEventListener(n,show));document.addEventListener('scroll',()=>tip.style.opacity=0,{passive:true});
const O=()=>{const t=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(t){let k=t;while(k=k.closest('details')){k.open=true;k=k.parentElement}t.scrollIntoView()}};addEventListener('hashchange',O);if(location.hash)O();
const L=document.getElementById('ladder');if(L){const a=JSON.parse(L.textContent),s=document.getElementById('px'),z=s.value,
q=i=>document.getElementById(i),f=()=>{const x=a[s.value];['p','t','g','m'].forEach((k,i)=>q('o'+k).textContent=x[i]);q('note').textContent=x[4];s.setAttribute('aria-valuetext',x[0]+'，'+x[1])};
s.addEventListener('input',f);q('back').addEventListener('click',()=>{s.value=z;f()})}
"""


# ---------- 小工具 ----------
PART = {"1": "總分", "2": "ROIC", "3": "商業本質", "4": "因果", "5": "看不準的地方", "6": "股價和市場", "7": "接下來看什麼"}   # 資料檔的節 → 頁面上連到哪一段


def inl(s):
    s = escape(b.clean(s))
    s = re.sub(r"第 ([1-7]) 節", lambda m: f'<a href="#s{m[1]}">「{PART[m[1]]}」</a>', s)  # 頁面的順序跟資料檔不同，寫編號會找不到
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|(?:\.\./)+[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r" ?((?:\[\d+\])+)", lambda m: "<sup>" + "".join(f'<a href="#ref{n}" aria-label="來源 {n}">{n}</a>' for n in re.findall(r"\d+", m[1])) + "</sup>", s)


def tip(v, k):
    return f'tabindex="0" data-tip="{escape(v + "|" + k, quote=True)}"'


def tag(s):
    return f'<span class="tag">{escape(s)}</span>' if s else ""


def head(d, sec, label=None):
    find = d.doc.finding.get(sec)
    return f'<div><p class="name">{escape(label or sec)}</p><h2>{inl(find)}</h2></div>' if find else f"<h2>{escape(label or sec)}</h2>"


def paras(block):
    """小節裡的文字：- 開頭的變成清單，其他是段落。"""
    out, li = [], []
    for t in block["text"] + [None]:
        if t and t.startswith("- "):
            li.append(f"<li>{inl(t[2:])}</li>")
            continue
        if li:
            out.append(f'<ul class="read">{"".join(li)}</ul>')
            li = []
        if t:
            out.append(f'<p class="read">{inl(t)}</p>')
    return "".join(out)


def grid(rows, cls="", first=False):
    """一般表格；窄螢幕時每一列變成一張卡片。"""
    if not rows:
        return ""
    hs = list(rows[0])
    body = "".join("<tr>" + "".join(f'<td{"" if i == 0 else f" data-h={chr(34)}{escape(h)}{chr(34)}"}>{inl(r[h])}</td>' for i, h in enumerate(hs)) + "</tr>" for r in rows)
    return f'<div class="tbl"><table class="{cls}"><thead><tr>{"".join(f"<th>{escape(h)}</th>" for h in hs)}</tr></thead><tbody>{body}</tbody></table></div>'


def fold(title, body, name=""):
    return f"<details{f' id={name}' if name else ''}><summary>{escape(title)}</summary><div>{body}</div></details>"


def columns(groups, h=190, ref=None):
    """直條圖。groups：[(標籤, [(值, 顯示的字或空, 顏色, 提示標題, 提示說明)])]，同一個刻度，從 0 開始。"""
    vals = [v[0] for _, g in groups for v in g if v[0] is not None]
    top, low = max([0, *vals, ref[0] if ref else 0]), min([0, *vals])
    k, up, dn = h / ((top - low) or 1), 26, 26 if low < 0 else 0
    out = []
    for lab, g in groups:
        bars = []
        for v, txt, color, tv, tk in g:
            if v is None:
                bars.append(f'<span class="c{" s" if len(g) > 1 else ""}"></span>')
                continue
            y0, hh = up + (top - max(v, 0)) * k, max(abs(v) * k, 1.5)
            t = f'<b style="top:{y0 - 23 if v >= 0 else y0 + hh + 3:.0f}px">{escape(txt)}</b>' if txt else ""
            bars.append(f'<span class="c{" s" if len(g) > 1 else ""}">{t}<i class="{"neg" if v < 0 else ""}" style="top:{y0:.1f}px;height:{hh:.1f}px;--fill:{color}"></i></span>')
        t = "；".join(f"{x[3]} {x[4]}" for x in g if x[0] is not None)
        first = next((x for x in g if x[0] is not None), None)
        tt = tip(first[3], first[4]) if first and len(g) == 1 else tip(lab, t)
        out.append(f'<div class="col" {tt}><span class="plot" style="height:{h + up + dn}px">{"".join(bars)}</span><span class="x">{escape(lab)}</span></div>')
    r = f'<div class="ref" style="top:{up + (top - ref[0]) * k:.1f}px"><b>{escape(ref[1])}</b></div>' if ref else ""
    return f'<div class="chart{" withref" if ref else ""}">{r}<div class="cols">{"".join(out)}</div></div>'


def legend(items):
    return '<div class="legend">' + "".join(f'<span><i style="background:{c}"></i>{escape(n)}</span>' for n, c in items) + "</div>"


def md(lines):
    """照原來的順序排：段落、清單、表格、小標、引文。用在格式不固定的小節。"""
    out, buf, kind = [], [], None

    def flush():
        nonlocal buf, kind
        if kind in ("ul", "ol"):
            out.append(f"<{kind}>" + "".join(f"<li>{inl(x)}</li>" for x in buf) + f"</{kind}>")
        elif kind == "table" and buf:
            hs, rows = b.cells(buf[0]), [b.cells(x) for x in buf[1:]]
            right = {i for i in range(1, len(hs)) if rows and all(i >= len(r) or re.match(r"^(約 ?)?[\d,.+−–%-]+", b.clean(r[i]).strip("*")) or not r[i] for r in rows)}
            cls = lambda i: ' style="text-align:right"' if i in right else ""
            hd = "".join(f"<th{cls(i)}>{inl(h)}</th>" for i, h in enumerate(hs))
            bd = "".join("<tr>" + "".join(f'<td data-h="{escape(b.clean(hs[i]) if i < len(hs) else "", quote=True)}"{cls(i)}>{inl(c)}</td>' if i else f"<td>{inl(c)}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
            out.append(f'<div class="tbl"><table class="stack"><thead><tr>{hd}</tr></thead><tbody>{bd}</tbody></table></div>')
        elif kind == "quote":
            out.append("<blockquote>" + "".join(f"<p>{inl(x)}</p>" for x in buf) + "</blockquote>")
        buf, kind = [], None

    for line in lines:
        t = line.strip()
        k, v = (("table", t) if t.startswith("|") else ("ul", t[2:]) if re.match(r"[-*] ", t) else ("ol", re.sub(r"^\d+[.、] *", "", t)) if re.match(r"\d+[.、] ", t)
                else ("quote", t[1:].strip()) if t.startswith(">") else ("h", t.lstrip("# ")) if t.startswith("####") else ("p", t))
        if k != kind:
            flush()
        if not b.clean(t):
            continue
        if k == "table" and all(re.fullmatch(r":?-{2,}:?", c) for c in b.cells(t)):
            continue
        if k in ("h", "p"):
            out.append(f"<h4>{inl(v)}</h4>" if k == "h" else f"<p>{inl(v)}</p>")
        else:
            kind = k
            buf.append(v)
    flush()
    return f'<div class="md">{"".join(out)}</div>' if out else ""


def extras(d, sec, *known):
    """範本以外多寫的小節，照順序排在後面。"""
    return "".join(f"<div><h3>{escape(n)}</h3>{t}</div>" for n, x in d.doc.sec.get(sec, {}).items() if n and n not in known for t in [md(x["raw"])] if t)


def ask(d, q):
    """連到查數字頁，直接帶著問題。"""
    return d.up + "search.html#" + quote(q)


# ---------- 沒評分的公司：開頭先放看得懂的六個數字 ----------
STAGE = {  # 檔頭的進度 → 要不要用橘色提醒，怎麼說
    "整頁寫好，抽查過數字": (False, "內容寫完了，數字抽查過。"),
    "整頁寫好，出處還沒補核": (True, "內容寫完了，但有些數字還沒打開原文核對，先不要引用。"),
    "只有筆記": (True, "先查了一輪，還沒寫成頁。筆記還沒核對出處，先不要引用。"),
    "只有數字": (True, "只有財報數字，內容還沒寫。"),
    "只有名字": (True, "還沒開始寫，也還沒找到可以直接用的財報資料。"),
    "11 月的舊整理": (True, "這是 2026 年 11 月整理的重點，還沒照現在的 15 項重寫。文字裡的數字來自第三方網站，跟下面的表不同時，以表為準。"),
}


def say_tile(n, x, d):
    """把數字說成一句話。"""
    y = f"{abs(x) * 100:,.0f}"
    if y == "0" and n in ("ROIC", "稅後利益率"):
        return "投入的錢，一年下來大約打平" if n == "ROIC" else "本業大約打平"
    if y == "0" and n == "營收成長":
        return "跟再前四季差不多"
    if n == "ROIC":
        return f"投入 100 元，一年{'賺回' if x >= 0 else '虧掉'} {y} 元"
    if n == "稅後利益率":
        return f"收 100 元，本業稅後{'留下' if x >= 0 else '虧'} {y} 元"
    if n == "資本週轉":
        return f"每 1 元投入資本，一年做 {x:.1f} 元生意"
    if n == "營收成長":
        return f"比再前四季{'多' if x >= 0 else '少'} {y}%"
    if n == "現金轉換":
        return f"帳面賺 100 元，實際收到 {y} 元現金" if x >= 0 else f"帳面賺 100 元，營業活動反而流出 {y} 元"
    return f"手上現金比借款{'多' if x >= 0 else '少'}這麼多，不含租賃"


TILE = {"ROIC": "ROIC：投入的錢賺回多少", "稅後利益率": "稅後利益率", "資本週轉": "資本週轉", "營收成長": "營收成長", "現金轉換": "獲利有沒有變成現金", "淨現金": "淨現金"}


def tiles(d, v):
    out, who = [], d.doc.front.get("中文名") or d.doc.front.get("公司", "")
    for n, label in TILE.items():
        t = v.get(n, {})
        ys = sorted(k for k in t if k.isdigit())[-5:]
        cols = ys + ([TTM] if TTM in t and TTM in d.show else [])
        if not cols and not (n == "ROIC" and d.show):
            continue
        now = cols[-1] if TTM in t else None  # 近四季算不出來，就不拿舊的頂替
        big = lambda x: f"{x:.1f}<small>倍</small>" if n == "資本週轉" else d.u.num(x * 1e8 / d.u.k) if n == "淨現金" else b.pct(x)
        if now:
            val, txt = big(t[now]), say_tile(n, t[now], d)
        else:
            why = "投入資本是負的，沒有分母可以除。通常是客戶先付錢，或帳上大多是現金" if n in ("ROIC", "資本週轉") and d.ic_keep.get(TTM, 1) <= 0 else "近四季是虧損，這個比率沒有意義" if n == "現金轉換" else "近四季的數字不夠"
            val, txt = "算不出來", why
        vs = [t[c] for c in cols] if len(cols) > 1 else []
        top, low = max([0, *vs]), min([0, *vs])
        k = 100 / ((top - low) or 1)
        bars = "".join(f'<u {tip(re.sub("<.*?>", "", big(x)), c)}><i style="top:{(top - max(x, 0)) * k:.1f}%;height:{max(abs(x) * k, 2.5):.1f}%"></i></u>' for c, x in zip(cols, vs))
        mid = f'五年中位數 {re.sub("<.*?>", "", big(t[m.MED]))}' if m.MED in t else ""
        trend = f'<div class="mini">{bars}</div><div class="minix"><span>{cols[0]}</span><span>{mid}</span><span>{cols[-1]}</span></div>' if vs else ""
        out.append(f'<a class="tile" href="{ask(d, who + " " + n)}"><span>{label}</span><b>{val}</b><p>{txt}</p>{trend}</a>')
    return f'<div><div class="tiles">{"".join(out)}</div><p class="sub" style="margin-top:10px">近四季的數字，點進去看每年多少、怎麼算的。</p></div>' if out else ""


def warn_list(d, v):
    al = m.alerts(d, v)
    if not al:
        return ""
    return f'<div><h3>程式從數字看到，值得問一句為什麼</h3><div class="ask">{"".join(f"<div><b>{escape(n)}</b><span>{escape(t)}</span></div>" for n, t in al)}</div></div>'


def filled(d):
    fill = b.needs(d)
    miss = [n for n, ok in fill if not ok]
    chips = "".join(f'<span class="no">{escape(n)}</span>' for n in miss)
    return f'<div><h3>15 個該回答的問題，寫了 {len(fill) - len(miss)} 個</h3>' + (f'<p class="sub" style="margin-bottom:10px">還缺這些。只看有沒有寫，不看寫得好不好。</p><div class="done">{chips}</div>' if miss else '<p class="sub">只看有沒有寫，不看寫得好不好。</p>') + "</div>"


def about(d):
    f = d.doc.front
    where = "・".join(escape(x) for x in dict.fromkeys((f.get("中文名"), f.get("公司"), f.get("代號"))) if x)
    when = escape(f["填寫日"]) + " 由 Agent 填，" + ("作者讀過" if f.get("status") == "read" else "作者還沒讀過") if f.get("填寫日") else ""
    return "｜".join(x for x in (where, escape(f.get("產業", "")), when, "財報：" + escape(f["最近一季"]) if f.get("最近一季") else "") if x) or "還沒填公司資料"


def worry(d):
    """還有疑慮的，在最上面說清楚。"""
    return f'<div class="note hot"><i></i><p>還有疑慮，先放在 companies/_local/，不公開：{escape("、".join(d.worry))}。</p></div>' if d.worry else ""


def sec_top(d, s, v):
    """還沒評分的公司。"""
    f, doc = d.doc.front, d.doc
    hot, t = STAGE.get(f.get("進度", ""), (True, "還沒評分。"))
    if not hot and not d.worry:  # 沒有疑慮的，檔頭寫「沒有，2026-12-30 檢查」
        t = f"內容寫完了，數字和出處都對過原始文件（{f.get('疑慮', '').split('，')[-1]}）。"
    lead = "".join(f'<p class="lead read">{inl(x)}</p>' for x in doc.get("總分", "一段總結")["text"])
    red = "".join(f'<div class="flag"><i></i><p><b>紅旗：{escape(x["name"])}。</b>{inl(x["why"])}</p></div>' for x in d.flags if x["on"])
    return f'''<section id="s1"><div><p class="name">{about(d)}</p><h1>{inl(doc.finding.get("總分") or f.get("公司", ""))}</h1></div>
{worry(d)}<div class="note{" hot" if hot else ""}"><i></i><p>{t}</p></div>{f"<div>{lead}</div>" if lead else ""}{red}{tiles(d, v) or md(doc.get("ROIC", "原始數字")["raw"])}{warn_list(d, v)}{filled(d)}{extras(d, "總分", "一段總結", "紅旗", "要人判斷的兩項")}</section>'''


def wide(text):
    """一段字大約幾個字寬：中文算 1，英文和數字算 0.58。長條旁邊要留多少位置給數字，照這個算。"""
    return sum(1 if ord(ch) > 0x2E80 else .58 for ch in text)


def rank(d, peers):
    """跟同產業比 ROIC：這家用深色，其他灰色。peers：[(產業, [(名字, 連結或空, ROIC)])]"""
    out = []
    for grp, xs in peers:
        vs = [x[2] for x in xs]
        cap = 1.2 if sorted(vs)[-1] > 1.2 and len(vs) > 1 and sorted(vs)[-2] < sorted(vs)[-1] / 2 else 9e9  # 一家特別高時截短，別家才看得出差別
        top, low = max(0, *(min(x, cap) for x in vs)), min(0, *(max(x, -cap) for x in vs))
        k = 100 / ((top - low) or 1)
        z, body = -low * k, ""
        tag = {x[2]: b.pct(x[2]) + ("…" if abs(x[2]) > cap else "") for x in xs}
        gap = "margin:0 " + " 0 ".join(f"{max([wide(t) for x, t in tag.items() if (x < 0) == neg], default=0) + .7:.1f}em" for neg in (False, True))
        for name, to, x in sorted(xs, key=lambda x: -x[2]):
            w, me = min(abs(x), cap) * k, to is None
            left = z if x >= 0 else z - w
            who = escape(name) if me else f'<a href="{to}">{escape(name)}</a>'
            body += f'<span class="{"me" if me else ""}">{who}</span><span class="r{" me" if me else ""}" style="--z:{z:.1f}%;{gap}"><i class="{"neg" if x < 0 else ""}" style="left:{left:.1f}%;width:{max(w, .4):.1f}%"></i><b style="{f"left:calc({left + w:.1f}% + 7px)" if x >= 0 else f"right:calc({100 - left:.1f}% + 7px)"}">{tag[x]}</b></span>'
        out.append(f'<div><h3>跟同產業比：{escape(grp)}的 ROIC（近四季）</h3><div class="rank">{body}</div><p class="go" style="margin-top:12px"><a href="{ask(d, grp + " ROIC")}">看每一年，或換別的數字比</a>。這裡的 ROIC 一律留兩個月營收的現金當營運用，各家才比得起來。{"有…的長條太長，截短了，看數字。" if any(abs(x) > cap for x in vs) else ""}</p></div>')
    return "".join(out)


# ---------- 1 總分 ----------
def sec_total(d, s, warn):
    f, doc = d.doc.front, d.doc
    lo, hi = b.summary_lines(d, s)
    meta = about(d)
    grade = f'''<div class="grade"><span class="l">{s["grade"]}</span><div><p class="n">{s["total"]}<small>／100</small></p><p class="t">{escape(s["label"])}</p></div></div>'''
    lead = "".join(f'<p class="lead read">{inl(t)}</p>' for t in doc.get("總分", "一段總結")["text"])
    flags = "".join(f'<div class="flag"><i></i><p><b>紅旗：{escape(x["name"])}。</b>{"沒解除前，最高只到 C。" if s["grade"] != "–" else ""}{inl(x["why"])}</p></div>' for x in d.flags if x["on"])
    z = [(35, "E"), (15, "D"), (15, "C"), (15, "B"), (20, "A")]
    mean = {g[1]: g[2] for g in b.GRADES}
    rng = {"E": "0–34", "D": "35–49", "C": "50–64", "B": "65–79", "A": "80–100"}
    zones = "".join(f'<span style="flex:{w}" class="{"on" if g == s["grade"] else ""}"></span>' for w, g in z)
    keys = "".join(f'<span style="flex:{w}"><b>{g}</b><span class="rg">{rng[g]}</span><br><span class="long">{escape(mean[g])}</span></span>' for w, g in z)
    aria = f'總分 {s["total"]}，等級 {s["grade"]}，換幾個假設是 {lo} 到 {hi} 分'
    scale = f'''<div class="scale" role="img" aria-label="{aria}"><div class="bar">{zones}<div class="band" style="left:{lo}%;width:{hi - lo}%"></div>
<div class="pin" style="left:{s["total"]}%"><b>{s["total"]} 分</b></div></div><div class="key">{keys}</div></div>'''
    down = [n for n, t in d.shake() if t["grade"] not in (s["grade"], "–")]
    move = f'一次換一個假設，總分在 {lo} 到 {hi} 分之間。' + (f'會換等級的是：{"、".join(down)}。' if down else "等級都不會變。")
    steps = d.ladder()
    cheap = [r for r in steps if r["k"][0] > s["total"] and r["hi"] < (s["price"] or 0)]
    if cheap:
        best = cheap[-1]
        move += f'只看股價的話，跌到 {best["hi"]:,.0f} 以下才會多拿分。'
    sides = []
    for side in ("公司", "價格"):
        rows = []
        for a in (x for x in s["items"] if x["side"] == side):
            j = d.judge.get(a["name"])
            who = "，".join(x for x in ("Agent 判斷", j.get("證據")) if x) if j and j.get("判定") else ""
            fill = "".join(f'<u class="{"f" if a["pt"] > n else ""}"></u>' for n in (0, 5))
            rows.append(f'<div class="it"><b>{escape(a["name"])}</b><span class="lv">{"<em></em>" if a["lev"] in (b.W, b.U) else ""}{a["lev"]} {a["pt"]}<i>{fill}</i></span><p>{inl(a["why"])} {tag(who)}</p></div>')
        sides.append(f'<div><div class="side"><h3>{"公司好不好" if side == "公司" else "價格好不好"}</h3><b>{s["co"] if side == "公司" else s["pr"]}／50</b></div>{"".join(rows)}</div>')
    unk = f'<p class="read">有 {s["unknown"]} 項看不出來，先算 0 分，補齊後最多再加 {s["unknown"] * 10} 分。</p>' if s["unknown"] else ""
    return f'''<section id="s1"><div><p class="name">{meta}</p><h1>{inl(doc.finding.get("總分") or f.get("公司", ""))}</h1></div>
{worry(d)}<div class="top">{grade}<div>{lead}</div></div>{flags}{scale}<p class="sub read">{escape(move)}</p>{unk}<div class="two">{"".join(sides)}</div>
<p class="sub read">每項強 10 分、普通 5 分、弱 0 分。等級說的是照現在的價格，值不值得花時間研究，不是買賣建議，也沒有回測過。</p></section>'''


# ---------- 2 ROIC ----------
def sec_roic(d):
    u, g = d.u, d.g
    cols = d.show
    if not cols:
        why = paras(d.doc.get("ROIC", "看這些數字要知道")) + extras(d, "ROIC", "原始數字", "看這些數字要知道")
        return "" if not why and not d.doc.finding.get("ROIC") else f'<section id="s2">{head(d, "ROIC", "ROIC：投入的錢賺回多少")}{why}</section>'
    last = cols[-1]
    keep = lambda c: d.nop[c] / g("營收", c) * 100
    turn = lambda c: g("營收", c) / d.avg[c] if d.avg.get(c, 0) > 0 else None
    c1 = columns([(c, [(d.roic.get(c), b.pct(d.roic.get(c)), "var(--ink)", b.pct(d.roic.get(c)), f"{c} 的 ROIC")]) for c in cols], ref=(d.req, f"你要求的 {b.pct(d.req)}"))
    big = max(abs(x) for c in cols for x in (d.nop[c], d.avg.get(c) or 0)) * u.k / 1e8
    yi = lambda x: "–" if x is None else f"{x * u.k / 1e8:,.{0 if big >= 100 else 1 if big >= 5 else 2}f}".replace("-", "−")
    c2 = columns([(c, [(d.nop[c], yi(d.nop[c]) if c == last else "", "var(--cool)", "分子", u(d.nop[c])),
                       (d.avg.get(c), yi(d.avg.get(c)) if c == last else "", "var(--gray)", "分母", u(d.avg.get(c)))]) for c in cols])
    inc = []
    for t, i in ((f"增量：五年來（{d.fy[0]} 到 {d.fy[-1]}）" if d.fy else "", d.inc), ("增量：最近一年", d.inc1)):
        if not i:
            continue
        big = f'<p class="big">{b.yuan(i["r"] * 100)}<small>元</small></p><p>每多投入 100 元，一年多賺的錢。多投入 {u(i["dc"])}，{"多" if i["dn"] >= 0 else "少"}賺 {u(abs(i["dn"]))}。</p>' if i["big"] and i["r"] is not None else \
              f'<p class="big">{b.signed(i["up"])}</p><p>稅後營業利益的變化。投入資本只變動 {u(i["dc"])}，不到兩成，不算比例。</p>'
        inc.append(f'<div class="fact"><h3>{escape(t)}</h3>{big}</div>')
    line = [("分子：稅後營業利益", [u.num(d.nop[c]) for c in cols]), ("分母：平均投入資本", [u.num(d.avg.get(c)) for c in cols]),
            ("ROIC", [b.pct(d.roic.get(c)) for c in cols]), ("每收 100 元留下", [f"{keep(c):.0f} 元" for c in cols]),
            ("每 1 元資本做", [f"{turn(c):.1f} 元" if turn(c) else "–" for c in cols]),
            ("ROIC，現金全部扣掉" if d.keep else "ROIC，留兩個月營收的現金", [b.pct((d.roic_full if d.keep else d.roic_keep).get(c)) for c in cols])]
    calc = '<div class="tbl"><table class="nums"><thead><tr><th></th>' + "".join(f"<th>{escape(c)}</th>" for c in cols) + "</tr></thead><tbody>" + \
        "".join(f'<tr class="{"hl" if n == "ROIC" else ""}"><td>{n}</td>{"".join(f"<td>{v}</td>" for v in vs)}</tr>' for n, vs in line) + "</tbody></table></div>"
    t = d.doc.get("ROIC", "原始數字")
    raw = '<div class="tbl"><table class="nums"><thead><tr>' + "".join(f"<th>{escape(h)}</th>" for h in t["head"]) + "</tr></thead><tbody>" + \
        "".join("<tr>" + "".join(f"<td>{escape(v)}</td>" for v in r.values()) + "</tr>" for r in t["rows"]) + "</tbody></table></div>"
    note = paras(d.doc.get("ROIC", "看這些數字要知道"))
    file = d.doc.front.get("財報原檔", "")
    raw += f'<p class="go"><a href="{escape(file, quote=True)}">打開官方的財報原檔核對</a></p>' if file.startswith("https://") else ""
    if not any(c in d.roic for c in cols):
        c1 = '<p class="read">每一年的平均投入資本都是負的，沒有分母可以除，ROIC 算不出來。通常是客戶先付錢，或帳上大多是現金。</p>'
    return f'''<section id="s2">{head(d, "ROIC", "ROIC：投入的錢賺回多少")}
<div class="two"><div><h3>ROIC 每年的變化</h3>{c1}</div><div><h3>分子和分母（億{u.cur}）</h3>{legend([("分子：稅後營業利益", "var(--cool)"), ("分母：平均投入資本", "var(--gray)")])}{c2}</div></div>
{f'<div class="two">{"".join(inc)}</div>' if inc else ""}{extras(d, "ROIC", "原始數字", "看這些數字要知道")}
<div>{fold("看這些數字要知道", note) if note else ""}{fold("分子和分母每年的數字", calc)}{fold(f"原始數字（{d.doc.front.get('單位', '')}）", raw, "raw")}</div></section>'''


def trio(facts):
    """並排的大數字。facts：[(數字, 說明)]"""
    return '<div class="two" style="grid-template-columns:repeat(auto-fit,minmax(210px,1fr))">' + "".join(f'<div class="fact"><p class="big" style="font-size:36px">{v}</p><p>{inl(t)}</p></div>' for v, t in facts) + "</div>"


# ---------- 商業本質：問答照它在回答哪一塊，分開放 ----------
ASK = {"now": ("誰付錢，為什麼付", "營收為什麼變", "一次性的錢"), "own": ("說到做到沒", "賺到的錢歸誰")}   # 其他的都算「能賺多久」


def answers(d, part):
    """這一塊要答的幾題。還沒查的只列題目。"""
    three = [(list(r.values()) + ["", "", ""])[:3] for r in d.doc.get("商業本質", "問答")["rows"]]
    taken = {q for qs in ASK.values() for q in qs}
    three = [x for x in three if (x[0] in ASK[part] if part in ASK else x[0] not in taken)]
    done = "".join(f'<div><h3>{escape(q)} {tag(e)}</h3><p>{inl(a)}</p></div>' for q, a, e in three if a not in ("", b.TODO))
    lack = [q for q, a, _ in three if a in ("", b.TODO)]
    lack = f'<p class="sub">還沒查：{escape("、".join(lack))}。</p>' if lack and done else ""
    return (f'<div class="qa">{done}</div>' if done else "") + lack


def first(d, q):
    """問答裡這一題的第一句。"""
    a = next((list(r.values())[1] for r in d.doc.get("商業本質", "問答")["rows"] if list(r.values())[0] == q), "")
    return "" if a in ("", b.TODO) else re.split(r"(?<=。)", re.sub(r" ?((?:\[\d+\])+)", "", a))[0].rstrip("。")


def sec_biz(d):
    """錢從哪裡來。"""
    u, rows = d.u, []
    for r in d.doc.get("商業本質", "錢從哪個事業來")["rows"]:
        v = list(r.values())
        rows.append((v[0], b.num(v[1]), b.num(v[2])))
    tot = sum(r[1] or 0 for r in rows)
    biz, say = "", first(d, "誰付錢，為什麼付")
    if tot:
        body = "".join(f"<tr><td>{escape(n)}</td><td>{u.num(a)}</td><td>{b.pct(a / tot) if a else '–'}</td><td>{u.num(c)}</td><td>{b.pct(c / a) if a and c is not None else '–'}</td></tr>" for n, a, c in rows)
        biz = f'<div><h3>錢從哪個事業來</h3><div class="tbl"><table class="nums"><thead><tr><th>事業</th><th>營收</th><th>占比</th><th>營業利益</th><th>利益率</th></tr></thead><tbody>{body}</tbody></table></div><div class="sub" style="margin-top:10px">{paras(d.doc.get("商業本質", "錢從哪個事業來"))}</div></div>'
        big = max(rows, key=lambda r: r[1] or 0)
        rich = max(rows, key=lambda r: r[2] if r[2] is not None else -9e99)
        say = f"營收最大的一塊是{escape(big[0])}，占 {b.pct(big[1] / tot)}" + (f"；賺最多的是{escape(rich[0])}" if rich[2] is not None and rich[2] > 0 and rich[0] != big[0] else "，賺最多的也是它" if rich[2] is not None and rich[2] > 0 and len(rows) > 1 else "")
    body = answers(d, "now") + biz
    return f'<section id="biz"><div><p class="name">錢從哪裡來</p><h2>{say or "誰付錢，為什麼付"}</h2></div>{body}</section>' if body else ""


def held(d, model):
    """守住了沒：最差的一年、毛利率前後、照現在的步調走下去。"""
    out = []
    low = min((c for c in d.fy if c in d.roic), key=lambda c: d.roic[c], default=None)
    if low:
        out.append((b.pct(d.roic[low]), f"五年裡最低的 ROIC，在 {low}"))
    for k, name in (("毛利", "毛利率"), ("營業利益", "營業利益率")):
        got = [(c, d.g(k, c) / d.g("營收", c)) for c in d.show if d.g(k, c) is not None and d.g("營收", c)]
        if len(got) > 1:
            (a, x), (z, y) = got[0], got[-1]
            out.append((f"{b.pct(x)} → {b.pct(y)}", f"{name}，{a} 到{'' if z == TTM else ' '}{z}。同業搶得兇，多半先掉這個"))
            break
    if model:
        o = model.base[model.by]
        out.append((model.val(o[-1]), f"什麼都不變，{model.what().strip()}。{'比現在低，靠新的東西才撐得住' if o[-1] < o[0] - model.tiny else '跟現在差不多' if abs(o[-1] - o[0]) <= model.tiny else '比現在高，前提是現在的步調撐得住'}"))
    return trio(out) if out else ""


def sec_last(d, model=None, peers=()):
    """能賺多久。"""
    doc, u = d.doc, d.u
    pr = doc.get("商業本質", "跟誰比")
    peers_ = ""
    if pr["rows"]:
        out = []
        for r in pr["rows"]:
            r = dict(r)
            v = b.num(r.get("營收"))
            if v is not None:
                r["營收"] = u.num(v)
            out.append(r)
        peers_ = f'<div><h3>跟誰比</h3>{grid(out, "stack")}<div class="sub" style="margin-top:10px">{paras(pr)}</div></div>'
    kind = f'<p class="sub" style="margin-top:6px">{escape(doc.front["類型"])}</p>' if doc.front.get("類型") else ""
    body = f'{held(d, model)}{answers(d, "last")}{rank(d, peers)}{peers_}{extras(d, "商業本質", "問答", "錢從哪個事業來", "跟誰比")}'
    say = doc.finding.get("商業本質") or first(d, "為什麼搶不走")
    return f'<section id="s3"><div><p class="name">別人為什麼搶不走</p><h2>{inl(say) if say else "還沒查"}</h2>{kind}</div>{body}</section>' if body else ""


def sec_own(d):
    """最後歸誰。"""
    import money
    import money_page
    f, say = money.flows(d), first(d, "賺到的錢歸誰") or "還沒查"
    if f and f["ocf"] > 0:
        one = lambda v: money.coin(v / f["ocf"] * 100)
        say = f"本業每收到 100 元現金，{one(f['put'])} 元再放進生意，{one(f['back'])} 元還給股東"
    elif f:
        say = "本業還在燒現金，靠借錢或股東補"
    n = d.dilute
    many = "" if n is None else f'<p class="read">稀釋股數（把員工認股也算進去）從 {next(c for c in d.fy if d.g("稀釋股數", c))} 到現在{"差不多" if abs(n) < .005 else f"多了 {b.pct(n, 1)}，每一股分到的變少" if n > 0 else f"少了 {b.pct(-n, 1)}，每一股分到的變多"}。</p>'
    body = money_page.cash(d) + many + answers(d, "own")
    return f'<section id="own"><div><p class="name">管理層怎麼用錢</p><h2>{escape(say)}</h2></div>{body}</section>' if body else ""


# ---------- 4 因果 ----------
def order(causes, links):
    """排一下上下順序，讓線盡量不要交叉。links：(原因, 推動) 的組合。"""
    between = [(a, z) if a in causes else (z, a) for a, z in links if (a in causes) != (z in causes)]
    inner = [(a, z) for a, z in links if a in causes and z in causes]

    def cost(cs, ds):
        i, j = {c: k for k, c in enumerate(cs)}, {x: k for k, x in enumerate(ds)}
        e = [(i[a], j[z]) for a, z in between]
        return sum((p[0] - q[0]) * (p[1] - q[1]) < 0 for n, p in enumerate(e) for q in e[n + 1:]) + .3 * sum(abs(i[a] - i[z]) for a, z in inner)

    pool = list(permutations(causes)) if len(causes) <= 6 else [tuple(causes)]
    return min(((cs, ds) for ds in permutations(b.DRIVERS) for cs in pool), key=lambda x: cost(*x))


def graph(rows):
    links = [(r.get("原因"), r.get("推動"), r.get("方向", ""), r.get("證據", "")) for r in rows]
    causes = [c for c in dict.fromkeys(a for a, *_ in links) if c not in b.DRIVERS]
    if not causes or any(z not in causes and z not in b.DRIVERS for _, z, *_ in links):
        return ""
    cs, ds = order(causes, [(a, z) for a, z, *_ in links])
    n, W, bh = len(cs), 1024, 58
    H = max(n * 86, 300)
    pos = {c: (70, H * (i + .5) / n, 262) for i, c in enumerate(cs)}
    pos.update({x: (548, H * (i + .5) / 3, 158) for i, x in enumerate(ds)})
    pos["ROIC"] = (884, H / 2, 130)
    links = links + [("營收", "ROIC", "＋", "算式"), ("營業利益率", "ROIC", "＋", "算式"), ("投入資本", "ROIC", "−", "算式")]
    # 每條線接在方塊的哪一邊；同一邊有好幾條就錯開
    ends, sides = {}, {}
    for k, (a, z, *_) in enumerate(links):
        xa, xz = pos[a][0], pos[z][0]
        sa, sz = ("R", "L") if xa < xz else ("L", "R") if xa > xz else (("L", "L") if a in causes else ("R", "R"))
        for box, sd, o in ((a, sa, z), (z, sz, a)):
            sides.setdefault((box, sd), []).append((pos[o][1], k, box == a))
    for (box, sd), xs in sides.items():
        xs.sort()
        for i, (_, k, start) in enumerate(xs):
            x, y, w = pos[box]
            ends[(k, start)] = (x + (w if sd == "R" else 0), y + (i - (len(xs) - 1) / 2) * 16, sd)
    dash = {"代理變數": "9 6", "假設": "2 6"}
    line, badge = [], []
    for k, (a, z, sign, ev) in enumerate(links):
        (x1, y1, s1), (x2, y2, s2) = ends[(k, True)], ends[(k, False)]
        if s1 == s2:
            c = -58 if s1 == "L" else 58
            p = (x1, y1), (x1 + c, y1), (x2 + c, y2), (x2, y2)
        else:
            m = (x2 - x1) * .45
            p = (x1, y1), (x1 + m, y1), (x2 - m, y2), (x2, y2)
        q = lambda t: tuple((1 - t) ** 3 * p[0][i] + 3 * (1 - t) ** 2 * t * p[1][i] + 3 * (1 - t) * t * t * p[2][i] + t ** 3 * p[3][i] for i in (0, 1))
        line.append(f'<path d="M{p[0][0]:.0f} {p[0][1]:.0f}C{p[1][0]:.0f} {p[1][1]:.0f} {p[2][0]:.0f} {p[2][1]:.0f} {p[3][0]:.0f} {p[3][1]:.0f}" fill="none" stroke="var(--gray2)" stroke-width="2"{f" stroke-dasharray={chr(34)}{dash[ev]}{chr(34)}" if ev in dash else ""} marker-end="url(#arr)"/>')
        x, y = q(.5 if s1 == s2 else .3)
        badge.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="12" fill="var(--panel)" stroke="var(--gray2)" stroke-width="1.5"/><text x="{x:.0f}" y="{y + 6:.0f}" font-size="18" font-weight="700" text-anchor="middle">{"−" if sign in ("−", "-", "－") else "+"}</text>')
    box = []
    for name, (x, y, w) in pos.items():
        dark = name in b.DRIVERS or name == "ROIC"
        parts = [name] if len(name) <= 14 else [name[:len(name) // 2], name[len(name) // 2:]]
        t = "".join(f'<text x="{x + w / 2:.0f}" y="{y + 6 + (i - (len(parts) - 1) / 2) * 21:.0f}" font-size="17" font-weight="700" text-anchor="middle" style="fill:var(--{"panel" if dark else "ink"})">{escape(v)}</text>' for i, v in enumerate(parts))
        box.append(f'<rect x="{x}" y="{y - bh / 2:.0f}" width="{w}" height="{bh}" rx="9" fill="var(--{"ink" if dark else "bg"})"/>{t}')
    key = "".join(f'<g transform="translate({x} {H + 34})"><path d="M0 0H44" stroke="var(--gray2)" stroke-width="2"{f" stroke-dasharray={chr(34)}{v}{chr(34)}" if v else ""}/><text x="54" y="5" font-size="15">{t}</text></g>' for x, v, t in ((70, "", "直接證據"), (210, "9 6", "代理變數"), (350, "2 6", "假設")))
    sign = f'<text x="500" y="{H + 39}" font-size="15">＋ 變多，後面跟著變多；− 變多，後面反而變少</text>'
    return f'<div class="wide"><svg viewBox="0 0 {W} {H + 52}" role="img" aria-label="因果圖，內容和下面的清單相同"><defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="var(--gray2)"/></marker></defs>{"".join(line + box + badge)}{key}{sign}</svg></div>'


def loop(rows):
    """找出第一個會自己繞回來的圈。"""
    nxt = {}
    for r in rows:
        nxt.setdefault(r.get("原因"), []).append(r.get("推動"))

    def walk(path):
        for z in nxt.get(path[-1], []):
            if z == path[0]:
                return path
            if z not in path:
                got = walk(path + [z])
                if got:
                    return got
        return None

    return next((p for p in (walk([a]) for a in nxt) if p), None)


def proofs(rows):
    out = []
    for r in rows:
        neg = r.get("方向") in ("−", "-", "－")
        out.append(f'<div class="cause"><b>{escape(r.get("原因", ""))} ↑ → {escape(r.get("推動", ""))} {"↓" if neg else "↑"}</b><p>{inl(r.get("為什麼", ""))}</p><span class="when">{escape(r.get("多久反映", ""))}{"後反映" if re.match(r"[0-9幾]", r.get("多久反映", "")) else ""}</span><span>{tag(r.get("證據"))}</span></div>')
    return "".join(out)


def sec_cause(d):
    """沒有模型的公司：照因果表畫。"""
    from causal import OTHER, PARTS
    rows, more = d.doc.get("因果")["rows"], extras(d, "因果", "最重要的一圈", *(x for x in PARTS if x != OTHER))  # 別種解釋照表列出來
    if not rows and not more:
        return ""
    lp, text = loop(rows), d.doc.get("因果", "最重要的一圈")
    ring = ""
    if lp:
        ring = "<div><h3>會自己加速的一圈</h3><div class=\"loop\">" + "<i>→</i>".join(f"<span>{escape(x)}</span>" for x in lp) + f"<i>→ 回到{escape(lp[0])}</i></div>" + f'<div style="margin-top:14px">{paras(text)}</div></div>'
    elif text["text"]:
        ring = f'<div><h3>最重要的一圈</h3>{paras(text)}</div>'
    lst = f'<div>{proofs(rows)}</div>' if rows else ""
    return f'<section id="s4">{head(d, "因果")}{graph(rows)}{lst}{ring}{more}</section>'


# ---------- 5 看不準的地方 ----------
def unknown(d):
    """影響最大的幾件事，和現在還不知道的。"""
    fs, u, more = d.factors(), d.u, extras(d, "看不準的地方")
    if not fs and not more:
        return ""
    drawn = any(f["lo"] is not None or f["hi"] is not None for f in fs)
    lo = max([abs(f["lo"] or 0) for f in fs] + [.01])
    hi = max([abs(f["hi"] or 0) for f in fs] + [.01])
    k, z = 100 / (lo + hi), lo / (lo + hi) * 100
    out, few = [], 3
    for f in fs:
        bar = ""
        if f["lo"] is not None or f["hi"] is not None:
            for v, c in ((f["lo"], "lo"), (f["hi"], "hi")):
                if v:
                    w = abs(v) * k
                    bar += f'<i class="{c}" style="{"right" if c == "lo" else "left"}:{100 - z if c == "lo" else z:.2f}%;width:{w:.2f}%"></i><b style="{"right" if c == "lo" else "left"}:calc({(100 - z if c == "lo" else z) + w:.2f}% + 8px)">{b.signed(v)}</b>'
            span = b.signed(f["lo"]) + " 到 " + b.signed(f["hi"])
            bar = f'<div class="div hit" style="--z:{z:.2f}%" {tip(span, "五年後的價值，跟「中」情境比")}>{bar}</div>'
        def amt(s, on=f["on"]):
            v = b.num(s)
            if v is None:
                return "還沒寫"
            if v == 0:
                return "不變"
            return u(v) if on == "一次性損失" else ("+" if v > 0 else "−") + (f"{abs(v):g} 點" if on == "營業利益率" else b.pct(abs(v)))
        eff = "還沒寫" if not f["on"] else f'{f["on"]}：往壞 {amt(f["bad"])}，往好 {amt(f["good"])}' if f["bad"] or f["good"] else f'{f["on"]}，影響多大還沒估'
        out.append(f'''<div class="unk"><div><h3>{escape(f["name"])}</h3>{tag(f["kind"])}{bar}</div>
<dl><dt>為什麼看不準</dt><dd>{inl(f["why"])}</dd><dt>怎麼影響</dt><dd>{escape(eff)}</dd><dt>何時會知道</dt><dd>{inl(f["when"])}</dd></dl></div>''')
    r = d.risk
    score = "還算不出來" if r is None else f"不確定性 {r} 分（1 最好猜，4 最難猜）。五年內營業利益率從 {b.pct(d.m_lo)} 到 {b.pct(d.m_hi)}，差 {d.spread:.0f} 點。"
    txt = paras(d.doc.get("看不準的地方"))
    bar = "下面的長條是：這件事變壞或變好，五年後的公司價值會比「中」情境差多少。" if drawn else ""
    intro = f'<div class="read"><h3>現在還不知道的事</h3><p>{score}{bar}</p><div class="sub" style="margin-top:8px">{txt}</div></div>' if d.cols else ""
    key = legend([("往壞", "var(--hot)"), ("往好", "var(--cool)")]) if drawn else ""
    rest = fold(f"另外 {len(out) - few} 件：{'、'.join(f['name'] for f in fs[few:])}", "".join(out[few:])) if len(out) > few + 1 else "".join(out[few:])
    lst = f'<div>{key}{"".join(out[:few])}{rest}</div>' if out else ""
    return f'{intro}{lst}{more}'


def sec_doubt(d, model):
    """哪裡可能看錯：先查哪一件、別種解釋、還不知道的事、審核。"""
    if not model:
        body = unknown(d)
    else:
        import causal_page as c
        from causal import PARTS
        body = c.trusted(model, d) + c.funnel(model) + c.lookup(model) + c.rivals(model) + unknown(d) + c.tested(model) + c.folds(model, proofs(d.doc.get("因果")["rows"]))
    return f'<section id="s5">{head(d, "看不準的地方", "哪裡可能看錯")}{body}</section>' if body else ""


# ---------- 6 股價和市場 ----------
def sec_price(d, s):
    doc, u = d.doc, d.u
    if not s["cap"]:
        return f'<section id="s6">{head(d, "股價和市場") if doc.finding.get("股價和市場") else "<h2>還不知道</h2>"}<p class="read">股價和股數還沒查，所以算不出市場相信什麼。公司好不好，跟現在的價格划不划算，是兩件事；這一塊補上之前，不要拿前面的結論當成值得買。</p></section>'
    facts = [(f"{s['price']:,.2f}", f"股價，{doc.lookup('股價和市場', '市場資料', '股價') and next((list(r.values()) + ['', ''])[2] for r in doc.get('股價和市場', '市場資料')['rows'] if list(r.values())[0] == '股價')}"),
             (u.num(s["cap"]), f"市值（{u.cur}）"), (u.num(s.get("ev")), "本業值多少：市值扣掉淨現金和持股")]
    top = trio(facts)
    # 同規模公司的歷史
    base = ""
    if s["odds"] is not None and s["implied"] is not None:
        real = (s["implied"] - d.cpi) * 100
        e = [-60] + b.EDGES + [60]
        cut = [-60, -10, -5, 0, 5, 10, 15, 20, 60]
        name = ["−10 以下", "−10 到 −5", "−5 到 0", "0 到 5", "5 到 10", "10 到 15", "15 到 20", "20 以上"]
        tot, cols = sum(d.peer[2]), []
        for lab, lo, hi in zip(name, cut, cut[1:]):
            w = sum(x for x, a in zip(d.peer[2], e) if lo <= a < hi) / tot
            p = min(100, max(0, (real - lo) / (hi - lo) * 100))
            fill = "var(--cool)" if p <= 0 else "var(--gray)" if p >= 100 or s["odds"] <= 0 else f"linear-gradient(90deg,var(--gray) {p:.0f}%,var(--cool) {p:.0f}%)"
            cols.append((lab, [(w, b.pct(w) if w >= .005 else "0%", fill, b.pct(w, 1), f"十年平均每年成長 {lab}% 的公司")]))
        real_txt = "" if s["implied"] >= .8 else f"，扣掉通膨後是每年 {b.signed(s['implied'] - d.cpi, 1)}"
        same = "" if s["implied"] == s["implied_now"] else f"；如果守得住近四季的 {b.pct(d.mar[TTM])}，{b.must(s['implied_now'])}"
        base = f'''<div><h3>要賺到 {b.pct(d.req)}，公司得做到多少</h3><p class="read">本業利益十年平均<b>{b.must(s["implied"])}</b>{real_txt}。歷史上，{d.peer[1]}的公司<b>{b.few(s["odds"]).strip()}</b>做到過。</p>
<div style="margin-top:18px">{legend([("做到過", "var(--cool)"), ("沒做到", "var(--gray)")])}{columns(cols, 150)}<p class="sub" style="margin-top:8px">橫軸：十年平均每年營收成長幾 %，扣掉通膨。營業利益率用 {b.pct(s["base_margin"])} 起算{same}。</p></div></div>'''
    elif TTM in d.mar and d.mar[TTM] <= 0:
        base = '<p class="read">本業還在虧，算不出股價要求公司長多快。</p>'
    # 三種情境
    scn = ""
    if s["scen"]:
        need = 100 * (1 + d.req) ** 5
        top_v = max([x["hundred"] for x in s["scen"]] + [need]) * 1.16
        rows = "".join(f'''<div class="row"><b>{escape(x["name"])}<small>{b.pct(x["p"])} 機率</small></b><div class="r hit" {tip(f"{x['hundred']:.0f} 元", f"每年 {b.signed(x['ret'], 1)}")}><i style="width:{x["hundred"] / top_v * 100:.1f}%;background:{"var(--hot)" if x["hundred"] < 100 else "var(--gray)" if x["hundred"] < need else "var(--cool)"}"></i><u style="left:{100 / top_v * 100:.1f}%"></u><u style="left:{need / top_v * 100:.1f}%"></u><b style="left:{x["hundred"] / top_v * 100:.1f}%">{x["hundred"]:.0f} 元</b></div>
<p>{inl(x["why"])}。營收 {u(x["rev"])}，營業利益率 {b.pct(x["mar"])}，本業稅後利益的 {x["mult"]:g} 倍{f"，一次性損失 {u(x['loss'])}" if x["loss"] else ""}。</p></div>''' for x in s["scen"])
        avg = f"照機率加權，每年約賺 {b.pct(s['ret'], 1)}。" if s["ret"] is not None else ""
        scn = f'<div><h3>現在放 100 元，五年後變成多少</h3><p class="read" style="margin-bottom:18px">{avg}第一條虛線是本金 100 元，第二條是每年賺 {b.pct(d.req)} 該有的 {need:.0f} 元。</p><div class="scn">{rows}</div></div>'
    # 跟自己比
    h = d.h_rev if s["mult_use"] == "營收" else d.h_op
    mult = ""
    if s["mult"] and h:
        m, top_v = median(h), max(h + [s["mult"]]) * 1.08
        x = lambda v: v / top_v * 100
        dots = "".join(f'<i class="hit" style="left:{x(v):.1f}%" {tip(f"{v:.1f} 倍", "過去的年底")}></i>' for v in h)
        mult = f'''<div><h3>比自己平常貴嗎</h3><p class="read">整家公司現在值{s["mult_use"]}的幾倍，跟過去五個年底比。</p><div class="dots"><span class="ax"></span>{dots}<u style="left:{x(m):.1f}%"></u><i class="now hit" style="left:{x(s["mult"]):.1f}%" {tip(f"{s['mult']:.1f} 倍", "現在")}></i>
<b style="left:{min(86, max(14, x(s["mult"]))):.1f}%;top:2px">現在 {s["mult"]:.1f} 倍</b><b style="left:{min(82, max(18, x(m))):.1f}%;top:70px">五年中位數 {m:.1f} 倍</b></div></div>'''
    mood = ""
    if s["sig"]:
        def one(name, v, state, rule):
            i = "".join(f'<i class="{"on" if k == state else ""}">{k}</i>' for k in ("冷", "普通", "熱"))
            return f'<div><b>{name} {v}</b><span>{i}</span><small class="sub" style="grid-column:1/-1">{rule}</small></div>'
        r = []
        if d.hi52:
            v = s["price"] / max(d.hi52, s["price"]) - 1
            r.append(one("離一年高點", b.pct(v), "熱" if v >= -.10 else "冷" if v <= -.30 else "普通", "跌 30% 以上算冷，10% 以內算熱"))
        if d.chg is not None:
            r.append(one("過去一年", b.signed(d.chg), "熱" if d.chg >= .5 else "冷" if d.chg <= -.2 else "普通", "跌 20% 以上算冷，漲 50% 以上算熱"))
        mood = f'<div><h3>市場情緒：越冷分數越高</h3><div class="mood">{"".join(r)}</div></div>'
    # 換股價試算：評過分的才有
    js, lad = "", ""
    if s["rated"]:
        opt = []
        for i, t in d.steps():
            p = d.price * i / 100
            opt.append([f"{p:,.0f}", f"{t['total']} 分，{t['grade']}", b.rate(t["implied"]), b.pct(t["ret"], 1), "有紅旗，最高只到 C。" if t["red"] else ""])
        data = json.dumps(opt, ensure_ascii=False).replace("</", "<\\/")
        now = opt[70]
        js = f'''<div class="try"><div><h3 style="margin:0">如果股價變成別的數字</h3><p class="sub">只換股價，其他假設不動。<span id="note">{now[4]}</span></p></div><input id="px" type="range" min="0" max="{len(opt) - 1}" value="70" aria-label="股價">
<output for="px"><span><b id="op">{now[0]}</b>股價</span><span><b id="ot">{now[1]}</b>總分和等級</span><span><b id="og">{now[2]}</b>本業利益每年要成長</span><span><b id="om">{now[3]}</b>三種情境加權，每年賺</span></output><button id="back" type="button">回到現在的股價</button></div><script type="application/json" id="ladder">{data}</script>'''
        lad = '<div class="tbl"><table class="nums"><thead><tr><th>股價</th><th>總分</th><th>等級</th></tr></thead><tbody>' + "".join(f'<tr class="{"hl" if r["lo"] <= d.price <= r["hi"] else ""}"><td>{r["lo"]:,.0f} 到 {r["hi"]:,.0f}</td><td>{r["k"][0]}</td><td>{r["k"][1]}</td></tr>' for r in d.ladder()) + "</tbody></table></div>"
    think = doc.get("股價和市場", "市場現在在想什麼")
    think = f'<div><h3>市場現在在想什麼</h3>{paras(think)}</div>' if think["text"] else ""
    side = f'<div class="two">{mult}{mood}</div>' if mult or mood else ""
    more = fold("市場資料", grid(doc.get("股價和市場", "市場資料")["rows"], "stack")) + fold("假設", grid(doc.get("股價和市場", "假設")["rows"], "stack")) + (fold("各個股價的總分", lad) if lad else "")
    return f'<section id="s6">{head(d, "股價和市場")}{top}{base}{scn}{side}{think}{js}<div>{more}</div></section>'


# ---------- 7 到 9 ----------
def sec_next(d, model=None):
    import causal_page
    from causal import WATCHING
    doc = d.doc
    rows = doc.get("接下來看什麼")["rows"]
    keep = [k for k in (rows[0] if rows else ()) if any(r[k] not in ("", "還沒寫", b.TODO) for r in rows)]  # 整欄都還沒寫的，頁面上不佔位置
    nxt = grid([{k: r[k] for k in keep} for r in rows], "stack") + paras(doc.get("接下來看什麼")) + extras(d, "接下來看什麼", *([WATCHING] if model else []))
    if nxt and d.scen:
        nxt = '<p class="read">「就算錯」指的是三種情境裡的「中」錯了。</p>' + nxt
    if model:
        nxt = causal_page.watch(model) + (f"<div><h3>會到期的判斷</h3>{nxt}</div>" if nxt else "")
    return f'<section id="s7">{head(d, "接下來看什麼")}{nxt}</section>' if nxt else ""


def sec_more(d):
    """範本以外的整節：一小節一個可以打開的段落。"""
    out = ""
    for sec, subs in d.doc.sec.items():
        if sec in KNOWN:
            continue
        body = "".join(fold(n, t) if n else t for n, x in subs.items() for t in [md(x["raw"])] if t)
        out += f'<section class="more" id="{escape(sec, quote=True)}">{head(d, sec)}<div>{body}</div></section>' if body else ""
    return out


def sec_rest(d, s, err, warn, name, sig):
    doc = d.doc
    mine = "".join(f'<div><h3>{escape(q)}</h3><p>{inl(a) or "還沒寫"}</p></div>' for q, a in ((list(r.values()) + [""])[:2] for r in doc.get("你的看法")["rows"]))
    mine = f'<section id="s8">{head(d, "你的看法", "你的看法")}<div class="qa">{mine}</div><p class="sub">寫在 {escape(name)} 的「你的看法」，再跑一次 build.py，這裡就會更新。</p></section>'
    src = "".join(f'<li id="ref{m[1]}" value="{m[1]}">{inl(m[2])}</li>' for m in (re.match(r"(\d+)\. *(.*)", t) for t in doc.get("來源")["text"]) if m)
    fill = b.needs(d)
    ok = sum(x[1] for x in fill)
    chips = "".join(f'<span class="{"" if v else "no"}">{escape(n)}{"" if v else "：還缺"}</span>' for n, v in fill)
    notes = "".join(f"<li>{escape(k)}：{escape(x)}</li>" for k, xs in (("要改", err), ("注意", warn)) for x in xs)
    rule = grid([{"項目": a["name"], "怎麼算": r} for a, r in zip(s["items"], RULES)], "stack")
    rule = f'<div>{fold("十項怎麼算", rule)}</div>' if s["rated"] else ""
    src = f'<ol class="src">{src}</ol>' if src else '<p class="read">還沒有來源。</p>'
    return mine + f'''<section id="s9">{head(d, "來源")}{src}
<div><h3>該寫的有沒有寫：{ok}／{len(fill)}</h3><p class="sub" style="margin-bottom:12px">只看有沒有寫，不看寫得好不好。</p><div class="done">{chips}</div>{f"<ul>{notes}</ul>" if notes else ""}</div>
{rule}<p class="foot">這一頁由 {escape(name)} 產生，內容指紋 {sig}。要改請改 {escape(name)}，不要改這一頁。</p></section>'''


KNOWN = {"總分", "ROIC", "商業本質", "因果", "看不準的地方", "股價和市場", "接下來看什麼", "你的看法", "來源"}
RULES = [
    f"五年 ROIC 的中位數。{b.ROIC_HI:.0%} 以上強，{b.ROIC_MID:.0%} 以上普通。",
    "五年多賺的稅後營業利益 ÷ 多投入的資本，門檻同上。資本沒增加兩成，就看利益有沒有成長兩成。",
    "人判斷，要附數字。別人想搶也搶不走是強，正在被搶是弱。",
    "人判斷，要附數字。有內控、重編或重大調查的紅旗，直接算弱；五年股數變多，最高只到普通。",
    f"五年營業利益率最高和最低差幾點。{b.SPREAD[0][0]} 點內強，{b.SPREAD[-1][0]} 點內普通，再多是弱。",
    f"要賺到你要求的報酬，本業利益十年每年得成長多少，再查同規模公司多少比例做到過。新投入的錢能賺多少，照不含商譽的 ROIC 算。{b.ODDS_HI:.0%} 以上強，{b.ODDS_MID:.0%} 以上普通。",
    f"三種情境照機率加權，五年後的投入資本不含商譽。每年比你要求的多 {b.RETURN_EXTRA * 100:.0f} 點是強，達到要求是普通。",
    f"壞情境五年後。沒虧是強，虧 {-b.LOSS_MID:.0%} 以內普通，再多是弱。",
    f"現在的倍數 ÷ 自己五年中位數。{b.MULT_LO:g} 以下強，{b.MULT_HI:g} 以下普通。最難預測的公司用營收倍數，其他用營業利益倍數。",
    "離高點多遠、一年漲跌。兩個都偏冷是強，兩個都太熱是弱。",
]


PARTS = (("cause", "因果和推論", "什麼會讓它變好或變壞，推下去會怎樣"), ("now", "現在賺不賺", "投入的錢一年賺回多少，錢從誰那裡來"), ("last", "能賺多久", "別人為什麼搶不走，靠誰活，往哪裡長"),
         ("own", "最後歸誰", "管理層怎麼用錢，賺到的有沒有回到股東手上"), ("price", "市場相信什麼", "照現在的股價，公司要做到多少才值得"))


def part(key, cards):
    """一塊：一個大標題，底下幾張卡片。cards：[(位置, 名稱, 內容)]"""
    cards = [c for c in cards if c[2]]
    if not cards:
        return ""
    name, say = next((n, t) for k, n, t in PARTS if k == key)
    links = "<nav aria-label=\"這一塊有什麼\">" + "".join(f'<a href="#{i}">{t}</a>' for i, t, _ in cards) + "</nav>" if len(cards) > 1 else ""
    return f'<header class="grp" id="g-{key}"><h2>{name}</h2><p>{say}</p>{links}</header>' + "".join(h for *_, h in cards)


def strip(d, s, model):
    """總結下面的一排：五塊各一個數字、一句結論，點了跳過去。"""
    import money
    find, f, n = d.doc.finding, money.flows(d), s.get("implied")
    say = lambda t: escape(b.clean(re.sub(r"[，、；]?第 [1-9] 節|（第 [1-9] 節）| ?(?:\[\d+\])+", "", t or "還沒查")))
    if model:
        a, z = model.base[model.by][0], model.base[model.by][-1]
        path = f"{b.pct(a)} → {b.pct(z)}" if model.by == "ROIC" else re.sub(r" ?[^\d.,−]+$", "", model.val(a)) + " → " + model.val(z)
    good = f and f["ocf"] > 0
    cells = {
        "cause": (path if model else "", f"什麼都不變，{model.what().strip()}" if model else "還沒有算得動的模型", find.get("因果")),
        "now": (b.pct(d.roic.get(d.show[-1])) if d.show else "", f"ROIC，{d.show[-1]}" if d.show else "ROIC 還算不出來", find.get("ROIC")),
        "last": (b.pct(d.worst) if d.worst is not None else "", "五年裡最低的 ROIC" if d.worst is not None else "ROIC 還算不出來", find.get("商業本質") or first(d, "為什麼搶不走")),
        "own": (money.coin(f["back"] / f["ocf"] * 100) + " 元" if good else "燒現金" if f else "", "本業每收 100 元現金，還給股東的" if good else "這幾年本業的現金" if f else "還沒有現金流的數字", first(d, "賺到的錢歸誰")),
        "price": (("變少也行" if n < 0 else b.rate(n)) if n is not None else "", "股價要求本業利益十年平均每年成長" if n is not None else "本業還在虧，算不出來" if s["cap"] else "還沒有股價", find.get("股價和市場")),
    }
    none = not any(c[0] for c in cells.values())  # 一個數字都沒有的，就不要放一排空格
    return '<section><div class="dims">' + "".join(f'<a class="dim" href="#g-{k}"><b>{name}</b>{"" if none else f"<strong>{escape(cells[k][0]) or "–"}</strong>"}<small>{escape(cells[k][1])}</small><p>{say(cells[k][2])}</p></a>' for k, name, _ in PARTS) + "</div></section>"


def render(d, s, err, warn, name, sig, v, peers=(), model=None):
    """v 是 metrics.values() 算好的數字，peers 是同產業的 ROIC。"""
    import causal
    import causal_page
    import money_page
    f, rated, model = d.doc.front, s["rated"], model if model and model.ok else None
    title = " ".join(x for x in dict.fromkeys((f.get("中文名"), f.get("公司"))) if x) or name
    top = sec_total(d, s, warn) + (f"<section>{al}</section>" if (al := warn_list(d, v)) else "") if rated else sec_top(d, s, v)
    piles, js = money_page.piles(d)
    how, play = causal_page.how(model, d, head(d, "因果")) if model else (sec_cause(d), "")
    after = causal_page.after(model, d, paras(d.doc.get("因果", "最重要的一圈")), extras(d, "因果", "最重要的一圈", *causal.PARTS)) if model else ""
    blocks = {"cause": [("money", "兩堆錢", piles), ("s4", "錢是怎麼來的", how), ("after", "推下去會怎樣", after), ("s5", "哪裡可能看錯", sec_doubt(d, model)), ("s7", "接下來看什麼", sec_next(d, model))],
              "now": [("s2", "ROIC", sec_roic(d)), ("biz", "錢從哪裡來", sec_biz(d))], "last": [("s3", "別人為什麼搶不走", sec_last(d, model, peers))],
              "own": [("own", "管理層怎麼用錢", sec_own(d))], "price": [("s6", "股價和市場", sec_price(d, s))]}
    body = top + strip(d, s, model) + "".join(part(k, blocks[k]) for k, *_ in PARTS) + sec_more(d) + sec_rest(d, s, err, warn, name, sig)
    nav = [(f"g-{k}", t) for k, t, _ in PARTS] + [(x, x.split("（")[0][:10]) for x in d.doc.sec if x not in KNOWN] + [("s8", "你的看法"), ("s9", "來源")]
    nav = "".join(f'<a href="#{i}">{escape(t)}</a>' for i, t in nav if f'id="{escape(i, quote=True)}"' in body)
    more = money_page.CSS + (causal_page.CSS if model else "")
    who = escape(f.get("公司") or name) if rated else escape(f.get("中文名") or f.get("公司") or name)
    mark = f'　{s["grade"]}　{s["total"]} 分' if rated else ""
    return f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>{escape(title)} {"評分表" if rated else "公司頁"}</title><style>{CSS}{more}</style></head><body>
<nav class="nav" aria-label="章節"><div><a href="{d.up}index.html">← 全部公司</a><a href="#s1" style="opacity:1"><b>{who}{mark}</b></a>{nav}<a href="{ask(d, f.get("中文名") or f.get("公司") or name)}">查數字</a></div></nav>
<main>{body}</main><div id="tip" role="status"></div><script>{JS}{js}{play}</script></body></html>
'''
