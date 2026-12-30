"""總覽 index.html，照四個目的排：看懂生意差在哪、挑想深入的公司、等好公司變便宜、看什麼會弄壞它。只排版，不算分。

index.html 裡面放沒有疑慮的公司；companies/_local/overview.js 有的話，就換成那裡面的全部公司。
股價到哪裡才算便宜等於目標價，不能公開，另外放 companies/_local/price.js，只有這台電腦看得到。
"""
import json
import math
import re
from collections import Counter
from html import escape
from statistics import median
from urllib.parse import quote

import build as b
import causal
import insight as i
import market
import metrics as m
from page import CSS, inl

TTM = b.TTM

MORE = """
.nav a:last-child{margin-left:auto}
.head{gap:24px}
.find{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center}
.find input{font:inherit;font-size:20px;color:var(--ink);background:var(--panel);border:2px solid var(--ink);border-radius:12px;padding:13px 20px;flex:1 1 300px;min-width:0}
.find select{font:inherit;font-size:16px;color:var(--ink);appearance:none;background:linear-gradient(45deg,transparent 50%,var(--ink2) 50%) right 21px center/7px 7px no-repeat,linear-gradient(-45deg,transparent 50%,var(--ink2) 50%) right 14px center/7px 7px no-repeat,var(--panel);border:1.5px solid var(--gray2);border-radius:10px;padding:10px 42px 10px 16px}
.ex{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;font-size:15.5px;color:var(--ink2)}.ex a{background:var(--track);border-radius:8px;padding:4px 12px;text-decoration:none;color:var(--ink)}.ex a:hover{background:var(--ink);color:var(--panel)}
.pick{display:flex;flex-wrap:wrap;gap:8px}
.pick button{font:inherit;font-size:16px;color:var(--ink);background:var(--track);border:0;border-radius:8px;padding:7px 14px;cursor:pointer;font-weight:600;display:inline-flex;align-items:center;gap:8px}
.pick button small{font-weight:500;color:var(--ink2);font-size:15px}
.pick button[aria-pressed=true]{background:var(--ink);color:var(--panel)}.pick button[aria-pressed=true] small{color:inherit}
.sg{flex:none;width:11px;height:11px;border-radius:50%;display:inline-block;background:var(--ink)}
.sg.k1{background:none;box-shadow:inset 0 0 0 2.5px var(--hot)}.sg.k2{background:none;box-shadow:inset 0 0 0 1.5px var(--gray2)}
button[aria-pressed=true] .sg.k0{background:var(--panel)}
.dir{display:grid;gap:0}.dir>div{display:grid;grid-template-columns:10.5em 1fr;gap:6px 20px;padding:13px 0;border-bottom:1px solid var(--line);align-items:baseline}.dir>div:first-child{border-top:1.5px solid var(--ink)}
.dir h3{margin:0;font-size:16.5px}.dir h3 a{text-decoration:none}.dir h3 a:hover{text-decoration:underline}.dir h3 small{font-weight:500;color:var(--ink3);font-size:14px;margin-left:6px}
.dir p{display:flex;flex-wrap:wrap;gap:7px}
.co{display:inline-flex;align-items:center;gap:8px;background:var(--panel);border-radius:8px;padding:4px 12px 4px 10px;text-decoration:none;font-weight:650;font-size:16px;line-height:1.55;box-shadow:inset 0 0 0 1px var(--line),0 1px 2px rgb(0 0 0/.08)}
.co:hover{background:var(--ink);color:var(--panel)}.co small{font-weight:500;color:var(--ink3);font-size:14.5px;font-variant-numeric:tabular-nums}.co:hover small{color:inherit}.co:hover .sg.k0{background:var(--panel)}
.co i{font-style:normal;font-weight:700;min-width:1em;text-align:center}.co em{flex:none;width:9px;height:9px;border-radius:50%;background:var(--hot);display:inline-block}
.map{display:grid;grid-template-columns:5.6em repeat(3,1fr);gap:4px}
.map .ax{font-size:15px;font-weight:700;line-height:1.45;padding:12px 8px 0 0}.map .ax small{display:block;font-weight:500;color:var(--ink3);font-size:14px}
.map .cx{font-size:15px;font-weight:700;padding:8px 14px 2px}.map .cx small{font-weight:500;color:var(--ink3);font-size:14px;margin-left:6px}
.cell{background:var(--bg);border-radius:8px;padding:12px 14px 16px;min-height:110px;display:flex;flex-direction:column;gap:10px}
.cell.best{background:color-mix(in srgb,var(--cool) 13%,var(--panel))}
.cell>span{font-size:14px;color:var(--ink3);line-height:1.4}.cell div{display:flex;flex-wrap:wrap;gap:8px}
.cmp{border-collapse:separate;border-spacing:3px;min-width:900px}
.cmp th{border:0;padding:4px 4px 8px;white-space:normal;text-wrap:balance;text-align:center;font-size:14px;line-height:1.4;vertical-align:bottom;color:var(--ink2)}
.cmp td{border:0;border-radius:6px;padding:9px 4px;text-align:center;font-size:15px;width:7.4%}
.cmp th:first-child,.cmp td:first-child{text-align:left;position:sticky;left:0;background:var(--panel);width:auto;white-space:nowrap;padding-right:14px;font-weight:700;font-size:16px}
.cmp .s{background:color-mix(in srgb,var(--cool) 30%,var(--panel));font-weight:700}.cmp .m{background:var(--track)}.cmp .w{background:color-mix(in srgb,var(--hot) 32%,var(--panel));font-weight:700}.cmp .u{color:var(--ink3)}
.cmp .gap{padding-left:14px;background-clip:content-box}
.all td{padding:11px 14px 11px 0}.all th:nth-child(n+3):nth-child(-n+5),.all td:nth-child(n+3):nth-child(-n+5){text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.all td:first-child{font-weight:700;min-width:8.5em}.all td:first-child a{text-decoration:none}.all td:first-child a:hover{text-decoration:underline}.all td small{display:block;font-weight:500;color:var(--ink3);font-size:13.5px;line-height:1.45}
.all td:nth-child(2){color:var(--ink2)}.all td:last-child{white-space:nowrap;font-size:14.5px;color:var(--ink2)}.all td:last-child .sg{margin-right:7px}
.pt{display:grid;grid-template-columns:1fr 15em;gap:6px 32px;padding:16px 0;border-bottom:1px solid var(--line);align-items:center}.pt:first-child{border-top:1px solid var(--line)}
.pt b{font-size:17px}.pt details{grid-column:1/-1;border:0}.pt summary{padding:2px 0;font-size:15px;font-weight:500;color:var(--ink2)}.pt details>div{padding:8px 0 6px;font-size:15.5px;color:var(--ink2)}
.bar3{display:flex;gap:2px;height:22px}.bar3 span{font-size:13.5px;line-height:22px;text-align:center;font-weight:700;border-radius:3px;min-width:1.5em}.bar3 .y{background:var(--cool);color:var(--on)}.bar3 .n{background:var(--hot);color:var(--on)}.bar3 .x{background:var(--track)}
.both{display:grid;grid-template-columns:215px 1fr 1fr;gap:4px 24px;padding:14px 0;border-bottom:1px solid var(--line);font-size:16.5px}
.both.h{font-size:14.5px;font-weight:600;color:var(--ink2);padding:0 0 8px}.both i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}
.ev{display:grid;grid-template-columns:10em 8em 1fr;gap:2px 20px;padding:13px 0;border-bottom:1px solid var(--line);font-size:16px}.ev:first-child{border-top:1px solid var(--line)}.ev span{color:var(--ink2)}.ev a{font-weight:700}
.miss{display:grid;grid-template-columns:10em 1fr;gap:9px 16px;font-size:16px;align-items:center;line-height:1.35}.miss a{text-decoration:none}.miss a:hover{text-decoration:underline}
.miss .r{position:relative;height:18px;background:var(--track);border-radius:3px}.miss .r i{position:absolute;left:0;top:0;height:18px;border-radius:3px;background:var(--ink)}.miss .r b{position:absolute;right:0;top:-1px;transform:translateX(calc(100% + 10px));font-size:14.5px;line-height:20px;white-space:nowrap;font-weight:600}
.miss .r{margin-right:6em}
.aims{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
.aims a{display:grid;gap:10px;align-content:start;background:var(--bg);border-radius:12px;padding:20px 22px 18px;text-decoration:none}.aims a:hover{box-shadow:inset 0 0 0 2px var(--ink)}
.aims span{font-size:16px;font-weight:600;color:var(--ink2)}.aims b{font-size:21px;line-height:1.5;text-wrap:pretty}.aims small{font-size:15px;line-height:1.6;color:var(--ink3)}
.xy{position:relative;height:var(--h);margin:0 6px 30px 50px;border-bottom:1px solid var(--gray)}
.xy>.p{position:absolute;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;z-index:2;text-decoration:none;color:var(--ink2)}
.xy>.p::before{content:"";position:absolute;inset:7px;border-radius:50%;background:var(--c);box-shadow:0 0 0 2px var(--panel)}
.xy>.p.on{color:var(--ink);z-index:3}.xy>.p.on::before{inset:6px}.xy>.p:hover,.xy>.p:focus-visible{z-index:4;color:var(--ink)}.xy>.p:hover::before,.xy>.p:focus-visible::before{inset:4px}
.xy>.p b{position:absolute;left:50%;top:50%;font-size:14px;line-height:20px;font-weight:500;white-space:nowrap;text-shadow:0 0 2px var(--panel),0 0 2px var(--panel),0 0 3px var(--panel)}.xy>.p.on b{font-weight:700}
.xy u{position:absolute;left:0;right:0;border-top:1px solid var(--line);text-decoration:none}.xy u.v{left:auto;right:auto;top:0;bottom:0;border-top:0;border-left:1px solid var(--line)}
.xy u.cut{border-color:var(--ink2);border-style:dashed;border-width:1.5px 0 0}
.xy .ty{position:absolute;right:calc(100% + 9px);transform:translateY(-50%);font-size:14px;line-height:1;color:var(--ink3);white-space:nowrap}.xy .tx{position:absolute;top:calc(100% + 8px);transform:translateX(-50%);font-size:14px;line-height:1;color:var(--ink3);white-space:nowrap}
.xy .ty.cut,.xy .tx.cut{color:var(--ink);font-weight:700}.xy em{font-style:normal}
.xy .go2 svg,.xy .ray{position:absolute;inset:0;height:100%}.xy .go2 line{stroke:var(--gray);stroke-width:1.5}.xy .go2 i{position:absolute;width:8px;height:8px;margin:-4px 0 0 -4px;border-radius:50%;background:var(--panel);box-shadow:inset 0 0 0 1.5px var(--gray2);z-index:1}
.xy .ray line{stroke:var(--gray2);stroke-width:1.2;stroke-dasharray:5 4}.xy .rl{position:absolute;font-size:14px;line-height:1;font-weight:600;color:var(--ink2);white-space:nowrap;background:var(--panel);padding:2px 4px;transform:translate(-50%,-50%);z-index:1}
.ends{display:flex;justify-content:space-between;gap:16px;font-size:15px;font-weight:700;margin:0 6px 0 50px}
.legend .d{border-radius:50%}.legend .l{height:0;width:20px;border-radius:0;border-top:1.5px solid var(--gray2);vertical-align:4px}.legend .o{background:none;box-shadow:inset 0 0 0 2px color-mix(in srgb,var(--cool) 55%,var(--panel))}
.vs{display:grid;grid-template-columns:minmax(0,4.7fr) minmax(0,7.3fr);gap:10px 36px;padding:24px 0;border-bottom:1px solid var(--line);align-items:start}.vs:first-of-type{border-top:1.5px solid var(--ink)}
.vs h4{margin:0 0 4px;font-size:19px;line-height:1.4}.vs p{font-size:16.5px;line-height:1.7}.vs .why{margin-top:8px;font-size:15px;line-height:1.65;color:var(--ink2)}.vs .why a{font-weight:700;color:var(--ink)}
.ln{display:grid;grid-template-columns:8.2em 3.2em minmax(0,1fr) minmax(0,1.7fr);gap:0 14px;align-items:center;min-height:38px;font-size:16px;line-height:1.35}
.ln>a{font-weight:600;text-decoration:none}.ln>a:hover{text-decoration:underline}.ln.on>a{font-weight:700}.ln>em{font-style:normal;font-weight:700;text-align:right;font-variant-numeric:tabular-nums}
.ln.h{min-height:0;padding-bottom:4px;font-size:14px;color:var(--ink3);font-weight:600;align-items:end}.ln.h span:nth-child(2){text-align:right}
.bv{display:flex;align-items:center;gap:8px;min-width:0;font-variant-numeric:tabular-nums}.bv i{flex:none;height:14px;min-width:2px;border-radius:0 4px 4px 0;background:var(--cool)}.bv.g i{background:var(--gray2)}.bv i.neg{background:var(--hot)}
.bv i.over{background:linear-gradient(90deg,var(--gray2) 72%,color-mix(in srgb,var(--gray2) 15%,transparent))}.bv b{font-weight:700;white-space:nowrap}.bv small{font-size:14px;color:var(--ink3);white-space:nowrap}
.sel td{vertical-align:baseline}.sel tbody th{border:0;padding:22px 0 6px;white-space:normal;font-size:17px;font-weight:700;color:var(--ink)}.sel tbody th small{font-weight:500;font-size:15px;color:var(--ink3);margin-left:10px}
.sel td:first-child{font-weight:700;white-space:nowrap}.sel td a{text-decoration:none}.sel td a:hover{text-decoration:underline}.sel .n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.sel thead .n{line-height:1.5}
.sel .say{color:var(--ink2);min-width:14em}.sel .n+:not(.n){padding-left:18px}.sel td small{font-weight:500;font-size:14px;color:var(--ink3);margin-left:8px}.sel .say b{color:var(--ink)}.sel .d8{white-space:nowrap}
.big2>div{grid-template-columns:15em 1fr}.big2 h3 .sub{display:block;font-weight:500}
.fit{border-collapse:separate;border-spacing:3px;table-layout:fixed;min-width:860px}.fit th{border:0;padding:0;vertical-align:bottom}.fit th:first-child{width:21%}
.fit button{font:inherit;width:100%;color:var(--ink);background:var(--track);border:0;border-radius:8px;padding:9px 2px 8px;cursor:pointer;font-size:15px;font-weight:700;line-height:1.4;text-align:center}.fit button small{display:block;font-weight:500;font-size:14px;color:var(--ink2)}
.fit button:hover{box-shadow:inset 0 0 0 1.5px var(--ink)}.fit button[aria-pressed=true]{background:var(--ink);color:var(--panel)}.fit button[aria-pressed=true] small{color:inherit}
.fit td{border:0;border-radius:6px;padding:7px 4px;text-align:center;font-size:15px;font-variant-numeric:tabular-nums;vertical-align:middle}.fit td:first-child{text-align:left;font-weight:700;font-size:16px;line-height:1.4}.fit td a{text-decoration:none}.fit td a:hover{text-decoration:underline}.fit td:first-child small{display:block;font-weight:500;font-size:14px;color:var(--ink3)}
.fit .y{background:color-mix(in srgb,var(--cool) 28%,var(--panel));font-weight:700}.fit .o{box-shadow:inset 0 0 0 1.5px color-mix(in srgb,var(--cool) 50%,var(--panel))}.fit .e{background:color-mix(in srgb,var(--track) 38%,var(--panel))}
.dr{display:grid;grid-template-columns:8.2em 9em minmax(0,1fr) minmax(0,17em);gap:0 20px;align-items:center;min-height:38px;font-size:16px;line-height:1.35}
.dr>a{font-weight:600;text-decoration:none}.dr>a:hover{text-decoration:underline}.dr>b{font-variant-numeric:tabular-nums;white-space:nowrap}.dr>small{font-size:15px;color:var(--ink2)}
.tk{position:relative;height:20px;border-left:1px solid var(--line)}.tk::before{content:"";position:absolute;left:0;right:0;top:9.5px;border-top:1px solid var(--line)}
.tk i{position:absolute;top:8px;height:4px;background:var(--c)}.tk u{position:absolute;top:4px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:var(--panel);box-shadow:inset 0 0 0 2.5px var(--gray2)}.tk u.z{background:var(--c);box-shadow:0 0 0 2px var(--panel)}
.big3>div{grid-template-columns:13.5em 1fr}.big3 h3 .sub{display:block;font-weight:500}.big3 .co small b{color:var(--ink)}
.mine{background:var(--bg);border-radius:12px;padding:22px 26px}.mine h3{margin-bottom:4px}
summary small{font-weight:500;color:var(--ink3);font-size:15px;margin-left:12px}
.heat{border-collapse:separate;border-spacing:3px}.heat th{border:0;padding:4px 10px}.heat thead th:not(:first-child){text-align:center}.heat tbody th{padding:20px 0 6px;white-space:normal;font-size:17px;font-weight:700;color:var(--ink)}.heat tbody th small{font-weight:500;font-size:15px;color:var(--ink3);margin-left:10px}
.heat td{border:0;padding:9px 10px;border-radius:6px;font-size:16px;width:21%;text-align:center;font-variant-numeric:tabular-nums}.heat td:first-child{width:auto;text-align:left;padding-left:0;white-space:nowrap}
[hidden]{display:none!important}
.none{color:var(--ink3);font-size:16px}
@@SIDE@@
@media(max-width:1119px){.vs{grid-template-columns:1fr;gap:12px}.dr{grid-template-columns:8.2em 9em minmax(0,1fr)}.dr>small{grid-column:1/-1;margin:-6px 0 8px}}
@media(max-width:900px){.ev{grid-template-columns:1fr}.pt{grid-template-columns:1fr}.aims{grid-template-columns:1fr}.xy{height:360px;margin-left:42px}.xy .ty,.xy .tx{font-size:13px}.xy em{display:none}.ends{margin-left:42px}}
@media(max-width:620px){
.dir>div{grid-template-columns:1fr}.miss{grid-template-columns:8em 1fr}
.map{grid-template-columns:repeat(3,1fr);gap:4px}.map .ax{grid-column:1/-1;padding:14px 0 2px}.map .ax small{display:inline;margin-left:6px}.map .cx.no{display:none}.map .cx{padding:4px 2px;font-size:14px}.map .cx small{display:block;margin:0}
.cell{padding:8px;min-height:84px}.cell>span{display:none}.co{font-size:15px;padding:4px 9px;gap:6px}
.both{grid-template-columns:1fr 1fr}.both>:first-child{grid-column:1/-1}
.dr{grid-template-columns:1fr auto;gap:2px 14px;padding:9px 0;border-bottom:1px solid var(--line)}.dr .tk{grid-column:1/-1}.dr>small{margin:0}
.ln{grid-template-columns:1fr auto;gap:2px 14px;padding:9px 0}.ln.h{display:none}.bv{grid-column:1/-1}.bv.k::before{content:"留下";font-size:14px;color:var(--ink3)}.bv.g::before{content:"壓著";font-size:14px;color:var(--ink3)}
.sel thead{display:none}.sel tbody th small{display:block;margin:0}.sel tr:has(td){display:block;padding:12px 0;border-bottom:1px solid var(--line)}.sel td,.sel .n+:not(.n){display:block;border:0;padding:1px 0}.sel .n{display:inline-block;margin-right:16px}.sel .na{display:none}.sel td[data-h]::before{content:attr(data-h) " ";color:var(--ink3)}
.fit,.fit tbody{display:block;min-width:0}.fit thead tr{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin-bottom:8px}.fit th:first-child{display:none}.fit tbody tr:not([hidden]){display:flex;flex-wrap:wrap;gap:4px 8px;align-items:center;padding:10px 0;border-bottom:1px solid var(--line)}.fit td{padding:3px 9px}.fit td:first-child{flex:0 0 100%;padding:0}.fit td:first-child small{display:inline;margin-left:8px}.fit .e{display:none}.fit td[data-h]::before{content:attr(data-h) " ";font-weight:500}
.mine{padding:18px}
.heat th{padding:4px 2px}.heat tbody th small{display:block;margin:0}.heat td{padding:9px 2px;font-size:15px;width:19%}
.all thead{display:none}.all tr{display:block;padding:12px 0;border-bottom:1px solid var(--line)}.all td{display:block;border:0;padding:1px 0;text-align:left!important}.all td[data-h]::before{content:attr(data-h) " ";color:var(--ink3)}
}
"""
# 圖上的名字放在點的哪一邊。三種寬度各算一次，前面加 n、m 的是窄一點的畫面
SIDE = {"r": "translate(12px,-50%)", "l": "translate(calc(-100% - 12px),-50%)", "t": "translate(-50%,-30px)", "b": "translate(-50%,10px)",
        "c": "translate(5px,7px)", "d": "translate(calc(-100% - 5px),7px)", "e": "translate(5px,-27px)", "f": "translate(calc(-100% - 5px),-27px)"}
side_css = lambda k: "".join(f".xy>.p b.{k}{s}{{display:block;transform:{v}}}" for s, v in SIDE.items()) + f".xy>.p b.{k}h{{display:none}}"
MORE = MORE.replace("@@SIDE@@", side_css("") + "@media(max-width:1119px){" + side_css("n") + "}@media(max-width:900px){" + side_css("m") + "}")

JS = r"""
const $=s=>[...document.querySelectorAll(s)],q=document.getElementById('q'),tip=document.getElementById('tip'),on={},want=[];
function run(){const w=q.value.trim().toLowerCase().split(/\s+/).filter(Boolean),dir=document.getElementById('dir');
if(w.length)dir.open=true;
$('[data-k]').forEach(e=>e.hidden=!(w.every(x=>e.dataset.k.includes(x))&&Object.entries(on).every(([k,v])=>!v||e.dataset[k]===v)&&(e.dataset.has===undefined||want.every(t=>e.dataset.has.split(' ').includes(t)))));
$('.dir>div,.sel tbody').forEach(e=>{if(e.querySelector('[data-k]'))e.hidden=!e.querySelector('[data-k]:not([hidden])')});
const n=$('#dir .co').filter(e=>!e.hidden).length,no=document.getElementById('none');no.hidden=n>0;no.firstElementChild.href='search.html#'+encodeURIComponent(q.value.trim());
const got=document.getElementById('got');if(got){const k=$('.fit tbody tr').filter(e=>!e.hidden).length;got.textContent=want.length?(k?'符合 '+k+' 家，照最後點的那個排':'沒有同時符合的，少點一個看看'):''}}
if(q){q.addEventListener('input',run);
q.addEventListener('keydown',e=>{if(e.key==='Enter'){const a=$('#dir .co').find(r=>!r.hidden);location.href=a&&q.value.trim()?a.href:'search.html#'+encodeURIComponent(q.value.trim())}if(e.key==='Escape'){q.value='';run()}});
document.addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement!==q){e.preventDefault();q.focus()}});
$('.pick').forEach(b=>{const k=b.dataset.by,all=[...b.children];all.forEach(x=>x.addEventListener('click',()=>{on[k]=on[k]===x.dataset.v?'':x.dataset.v;all.forEach(y=>y.setAttribute('aria-pressed',y.dataset.v===on[k]));run()}))});
const fit=document.querySelector('.fit tbody');
$('.fit button').forEach(x=>x.addEventListener('click',()=>{const t=x.dataset.t,at=want.indexOf(t);at<0?want.push(t):want.splice(at,1);x.setAttribute('aria-pressed',at<0);
const last=want[want.length-1],v=r=>last?-(r.querySelector('[data-t='+last+']')?.dataset.v??-1e9):+r.dataset.i;[...fit.rows].sort((a,z)=>v(a)-v(z)).forEach(r=>fit.append(r));run()}));
const list=document.getElementById('list');
document.getElementById('by').addEventListener('change',e=>{const k=e.target.value;$('#list tr').sort((a,z)=>k==='i'?a.dataset.i-z.dataset.i:z.dataset[k]-a.dataset[k]).forEach(r=>list.append(r))})}
function show(e){const t=e.target.closest('[data-tip]');if(!t){tip.style.opacity=0;return}
const[v,k]=t.dataset.tip.split('|');tip.replaceChildren(Object.assign(document.createElement('b'),{textContent:v}),document.createTextNode(k||''));
const r=t.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;
tip.style.left=Math.max(8,Math.min(innerWidth-w-8,r.left+r.width/2-w/2))+'px';tip.style.top=(r.top-h-6>56?r.top-h-6:r.bottom+6)+'px';tip.style.opacity=1}
['pointerover','focusin'].forEach(n=>document.addEventListener(n,show));document.addEventListener('scroll',()=>tip.style.opacity=0,{passive:true});
"""

LEVEL = {b.S: "s", b.M: "m", b.W: "w", b.U: "u"}
# 做到哪裡：代號, 按鈕上的字, 哪幾種進度, 一句說明, 記號
STAGES = [
    ("done", "可以直接看", ("已評分", "整頁寫好，抽查過數字"), "整頁寫好，數字抽查過", 0),
    ("check", "出處還沒補核", ("整頁寫好，出處還沒補核",), "整頁寫好，但有些數字還沒打開原文核對，先不要引用", 1),
    ("note", "還沒寫成頁", ("只有筆記", "只有數字", "只有名字", "還沒評分"), "只有筆記、財報數字或名字", 2),
    ("old", "11 月的舊整理", ("11 月的舊整理",), "只有重點，還沒照現在的 15 項重寫", 2),
]
ASK = ["群聯 存貨天數", "光通訊 毛利率", "ROIC>15 現金轉換<60", "缺貨", "判斷 2027"]


def plain(t):
    return m.plain(t)  # 總覽沒有來源清單，拿掉引用編號


def ask(q, text=None):
    return f'<a href="search.html#{quote(q)}">{escape(text or q)}</a>'


def when(t):
    """把「2027 年 2 月下旬」換成可以排序的數字；看不出日期就是 None。"""
    x = re.search(r"(20\d\d)\s*[年/-]\s*(\d{1,2})?", t)
    if not x:
        return None
    day = 25 if "下旬" in t or "底" in t else 15 if "中旬" in t else 5
    n = re.search(r"月\s*(\d{1,2})\s*日", t) or re.search(r"20\d\d[/-]\d{1,2}[/-](\d{1,2})", t)
    return int(x[1]) * 10000 + int(x[2] or 12) * 100 + (int(n[1]) if n else day)


def effect(rows, cause, seen=()):
    """這件事變多時，對這家公司是好（1）、壞（-1）還是兩面都有（0）。照因果表的方向往下推。"""
    up = lambda r: 1 if re.search(r"[＋+]", r.get("方向", "")) else -1
    mine = [r for r in rows if r.get("原因") == cause]
    v = {up(r) for r in mine if r.get("推動") in ("營收", "營業利益率")}
    if not v:  # 沒有直接推動營收或利益率：看它推動的那件事，再加上投入的錢有沒有變多（變多算壞事）
        v = {up(r) * effect(rows, r["推動"], (*seen, cause)) for r in mine if r.get("推動") not in (*b.DRIVERS, *seen, cause)}
        v |= {-up(r) for r in mine if r.get("推動") == "投入資本"}
    return v.pop() if len(v) == 1 else 0


class Row:
    """總覽要用到的，一家一份。"""

    def __init__(self, c):
        f, d = c.d.doc.front, c.d
        self.c, self.name, self.full, self.to, self.d, self.s = c, c.name, c.full, escape(c.href(), quote=True), d, c.s
        self.stage = next(x for x in STAGES if c.stage in x[2])
        self.grp, self.spot = c.groups[0]
        self.say = plain(d.doc.finding.get("總分", ""))
        at = lambda n: c.v.get(n, {}).get(TTM)
        self.roic, self.grow, self.cash = at("ROIC"), at("營收成長"), at("現金轉換")
        self.fill = sum(ok for _, ok in b.needs(d))
        self.worry = "・" + "、".join(c.worry) if c.worry else ""
        rows = d.doc.get("因果")["rows"]
        self.causes = {x: effect(rows, x) for x in dict.fromkeys(r.get("原因") for r in rows) if x and x not in b.DRIVERS}
        key = " ".join([c.slug, c.name, c.full, f.get("產業", ""), *(x for g in c.groups for x in g)]).lower()
        self.key = key
        self.data = f'data-k="{escape(key, quote=True)}" data-g="{self.stage[0]}" data-p="{"w" if c.worry else "c"}"'

    def mark(self):
        return f'<span class="sg k{self.stage[4]}"></span>'


# ---------- 圖和數字怎麼寫 ----------
def logs(v, lo, hi):
    """取對數之後在圖上的位置，0 到 100；超出去的貼在邊上。"""
    return min(max(math.log(v / lo) / math.log(hi / lo), 0), 1) * 100 if v > 0 else 0


def place(pts, w, h, few=False, segs=()):
    """名字放在點的哪一邊，才不會壓到別的點和別的名字。放不下就不寫，滑過去看得到。segs 是名字要避開的線（起點, 終點, 線尾的字）。"""
    pos = lambda p: (p["x"] * w / 100, p["y"] * h / 100)
    busy = [(x - 9, y - 9, x + 9, y + 9) for x, y in map(pos, pts)]
    busy += [(x * w / 100 - 20, y * h / 100 - 10, x * w / 100 + 20, y * h / 100 + 10) for *_, x, y, tag in segs if tag]
    tail = []
    for x1, y1, x2, y2 in [*(z[:4] for z in segs), *((p["x"], p["y"], *p["to"][:2]) for p in pts if p.get("to"))]:
        a, c, e, f = x1 * w / 100, y1 * h / 100, x2 * w / 100, y2 * h / 100
        n = max(14, int(math.hypot(e - a, f - c) / 12))
        tail += [(a + (e - a) * k / n - 2, c + (f - c) * k / n - 2, a + (e - a) * k / n + 2, c + (f - c) * k / n + 2) for k in range(2, n + 1)]
    hit = lambda q, xs: any(q[0] < z[2] and z[0] < q[2] and q[1] < z[3] and z[1] < q[3] for z in xs)
    out = {}
    for p in sorted(pts, key=lambda p: p["rank"]):
        out[id(p)] = "h"
        if few and not p["must"]:
            continue
        (x, y), n = pos(p), sum(14 if ord(c) > 0x2E80 else 8.4 for c in p["name"])
        box = {"r": (x + 12, y - 10, x + 12 + n, y + 10), "l": (x - 12 - n, y - 10, x - 12, y + 10), "t": (x - n / 2, y - 30, x + n / 2, y - 10), "b": (x - n / 2, y + 10, x + n / 2, y + 30),
               "c": (x + 5, y + 7, x + 5 + n, y + 27), "d": (x - 5 - n, y + 7, x - 5, y + 27), "e": (x + 5, y - 27, x + 5 + n, y - 7), "f": (x - 5 - n, y - 27, x - 5, y - 7)}
        busy_ = [z for z in busy if not (z[0] < x < z[2] and z[1] < y < z[3])]  # 自己的點不算
        for avoid in (busy_ + tail, busy_):  # 先連線也閃，閃不掉就只閃點和字
            s = next((s for s, q in box.items() if q[0] >= -2 and q[2] <= w + 6 and q[1] >= -6 and q[3] <= h and not hit(q, avoid)), None)
            if s:
                out[id(p)] = s
                busy.append(box[s])
                break
    return out


def xy(pts, h, grid, rays=()):
    """散布圖。pts 一點一個：name、x y 位置、c 顏色、on 要不要強調、must 手機上也要寫名字、rank 誰先挑位置、tip 說明；
    可以沒有的：href 點了去哪、data 篩選用、to 線拉到哪裡。rays 是斜線：（起點, 終點, 字）。"""
    wide, mid, slim = place(pts, 924, h, segs=rays), place(pts, 700, h, segs=rays), place(pts, 250, 360, True, rays)
    body = "".join(f'<svg class="ray" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><line x1="{a:.2f}" y1="{c:.2f}" x2="{e:.2f}" y2="{f:.2f}" vector-effect="non-scaling-stroke"/></svg><span class="rl" style="left:{e:.2f}%;top:{f:.2f}%">{t}</span>' for a, c, e, f, t in rays)
    for p in pts:
        if p.get("to"):
            x, y, inside = p["to"]
            body += f'<span class="go2" {p.get("data", "")}><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><line x1="{p["x"]:.2f}" y1="{p["y"]:.2f}" x2="{x:.2f}" y2="{y:.2f}" vector-effect="non-scaling-stroke"/></svg>{f"""<i style="left:{x:.2f}%;top:{y:.2f}%"></i>""" if inside else ""}</span>'
    for p in sorted(pts, key=lambda p: -p["rank"]):
        k, tag = id(p), "a" if p.get("href") else "span"
        go = f'href="{p["href"]}"' if p.get("href") else 'tabindex="0" role="img"'
        body += f'<{tag} class="p{" on" if p["on"] else ""}" {go} {p.get("data", "")} style="left:{p["x"]:.2f}%;top:{p["y"]:.2f}%;--c:{p["c"]}" aria-label="{escape(p["name"] + "：" + p["tip"], quote=True)}" data-tip="{escape(p["name"] + "|" + p["tip"], quote=True)}"><b class="{wide[k]} n{mid[k]} m{slim[k]}">{escape(p["name"])}</b></{tag}>'
    return f'<div class="xy" style="--h:{h}px">{grid}{body}</div>'


def ticks(ys, xs):
    """格線和刻度：（位置, 字, 是不是分界）。"""
    k = lambda c: " cut" if c else ""
    return "".join(f'<u class="{k(c).strip()}" style="top:{v:.2f}%"></u><span class="ty{k(c)}" style="top:{v:.2f}%">{t}</span>' for v, t, c in ys) + "".join(f'<u class="v{k(c)}" style="left:{v:.2f}%"></u><span class="tx{k(c)}" style="left:{v:.2f}%">{t}</span>' for v, t, c in xs)


def pad(t):
    """英文名字接在中文後面，中間空一格。"""
    return " " + t if t[:1].isascii() else t


def gap(t):
    """英文名字後面接中文，中間空一格。"""
    return t + " " if t[-1:].isascii() else t


def times(v):
    return "–" if v is None else f"{v:,.1f} 倍" if v < 10 else f"{v:,.0f} 倍"


def yen(v):
    """每收 100 元裡的幾元。不到 10 元的留一位小數。"""
    t = f"{abs(v) * 100:.0f}" if abs(v) >= .0995 else f"{abs(v) * 100:.1f}"
    return "−" + t if v < 0 and t.strip("0.") else t


def key(items):
    return '<div class="legend">' + "".join(f'<span><i class="{c}" style="{s}"></i>{t}</span>' for t, c, s in items) + "</div>"


def quote_day(rows):
    """股價是哪一天的。"""
    got = set()
    for r in rows:
        for x in r.d.doc.get("股價和市場", "市場資料")["rows"]:
            v = list(x.values())
            if v[0] == "股價" and r.s["cap"] and (z := re.search(r"20\d\d-\d\d-\d\d", v[-1])):
                got.add(z[0])
    return " 到 ".join(sorted({min(got), max(got)})) if got else ""


def chip(r, note="", tip="", at=""):
    return f'<a class="co" href="{r.to}{at}" {r.data} data-tip="{escape(r.name + "|" + (tip or r.say or r.stage[3]), quote=True)}">{escape(r.name)}{f"<small>{note}</small>" if note else ""}</a>'


# ---------- 開頭：三個目的，各自現在的答案 ----------
def top(rows, aims):
    card = "".join(f'<a href="#{k}"><span>{escape(name)}</span><b>{escape(say)}</b><small>{escape(note)}</small></a>' for k, name, say, note in aims)
    # 目錄：一個產業一列，一家一顆，照 ROIC 由高到低
    size = Counter(r.grp for r in rows)
    big = sorted((g for g in size if size[g] > 1 and g != "還沒分類"), key=lambda g: (-size[g], g))
    lone = [r for r in rows if r.grp not in big]
    line = ""
    for g in [*big, *(["其他"] if lone else [])]:
        who = sorted((r for r in rows if r.grp == g) if g != "其他" else lone, key=lambda r: (r.roic is None, -(r.roic or 0), r.name))
        line += f'<div><h3>{ask(g + " ROIC", g) if g != "其他" else g}<small>{len(who)}</small></h3><p>{"".join(chip(r, "" if r.roic is None else b.pct(r.roic)) for r in who)}</p></div>'
    return f'''<section class="head" id="top"><div><p class="name">商業模式拆解</p><h1>{len(rows)} 家公司，先看你想做什麼</h1></div>
{f'<div class="aims">{card}</div>' if card else ""}
<div style="display:grid;gap:14px"><div class="find"><input id="q" type="search" autocomplete="off" placeholder="直接找公司、代號或產業，按 Enter 打開" aria-label="找公司"></div>
<div class="ex"><span>要問數字：</span>{"".join(ask(x) for x in ASK)}</div></div>
<details id="dir"{"" if card else " open"}><summary>全部 {len(rows)} 家，照產業排</summary><div><div class="dir">{line}</div><p id="none" class="none" hidden>這裡沒有符合的公司。<a href="search.html">到查數字頁找</a></p><p class="sub" style="margin-top:12px">後面的百分比是近四季 ROIC：投入 100 元，一年賺回幾元。沒寫的是還沒有官方財報數字，或算不出來。點產業名稱，看同產業每一年的 ROIC。</p></div></details></section>'''


# ---------- 一、看懂生意差在哪 ----------
WIDE_KEEP, WIDE_PRESS = .40, 2.0  # 條子畫到底是幾元：留下 40 元，壓著 200 元


def ln(r, on=False):
    """一家一列：ROIC＝留下÷壓著，壓最多的是什麼。"""
    x = i.hundred(r.c)
    top_ = max(x["part"], key=x["part"].get)
    note = "不用自己出錢" if x["press"] <= 0 else f"{top_} {yen(x['part'][top_])}" if x["part"][top_] >= x["press"] / 3 else ""
    bar = lambda v, full, cls, part, note="": f'<span class="bv {cls}"><i class="{"neg" if v < 0 and cls == "k" else ""}{"over" if v > full else ""}" style="width:{min(max(v if cls == "g" else abs(v), 0) / full, 1) * part:.1f}%"></i><b>{yen(v)}</b>{f"<small>{note}</small>" if note else ""}</span>'
    return f'<div class="ln{" on" if on else ""}"><a href="{r.to}">{escape(r.name)}</a><em>{"虧錢" if x["keep"] < 0 else b.pct(r.roic)}</em>{bar(x["keep"], WIDE_KEEP, "k", 55)}{bar(x["press"], WIDE_PRESS, "g", 33, note)}</div>'


HEAD = '<div class="ln h"><span></span><span>ROIC</span><span>留下幾元</span><span>壓著幾元，最大一塊是什麼</span></div>'


def band(title, say, body, who, why=""):
    k = escape(" ".join([title, *(r.key for r in who)]).lower(), quote=True)
    return f'<div class="vs" data-k="{k}"><div><h4>{escape(title)}</h4><p>{say}</p>{why}</div><div>{HEAD}{body}</div></div>'


def gist(a, z, x):
    """一組公司差在哪，寫成白話。"""
    what = {"keep": "留下的錢", "press": "壓著的錢"}
    yuan = lambda v: f"虧 {yen(-v)} 元" if v < 0 else f"{yen(v)} 元"
    t = f"差在<b>{what[x['main']]}</b>：{escape(gap(a.name)) if x['a'] < 0 else escape(a.name) + ' '}{yuan(x['a'])}，{escape(gap(z.name)) if x['z'] < 0 else escape(z.name) + ' '}{yuan(x['z'])}。"
    if x["item"]:
        t += f"最大一項是{x['item'][0]}，{yen(x['item'][1])} 對 {yen(x['item'][2])}。"
    if x["side"]:
        side, m_, n_, same = x["side"]
        t += f"{'' if same else '不過'}{what[side]}{'也' if same or side == 'press' else ''}比較{'少' if m_ < n_ else '多'}，{yen(m_)} 對 {yen(n_)}。"
    return t


def differ(rows):
    """產業之間、同產業之間，差在哪。"""
    by = {r.c: r for r in rows}
    group = i.fields([r.c for r in rows])
    D, pct = market.DATA, b.pct
    # 圖：全台股，一點一個產業
    (wide, tall), low = (2.3, .152), -.008
    px, py = lambda v: v / wide * 100, lambda v: (tall - v) / (tall - low) * 100
    a, z = market.surprise()
    loud = {a[0], z[0], *(x[0] for x in D["fields"][:3]), D["fields"][-1][0], max(D["fields"], key=lambda x: x[3])[0]}
    pts = [dict(name=n, x=px(press), y=py(keep), on=n in loud, must=n in loud, rank=(n not in loud) * 10 - back, c="var(--cool)" if back >= .10 else "var(--hot)" if back < .03 else "var(--gray2)",
                tip=f"{num} 家。毛利 {pct(gm)}，留下 {yen(keep)} 元，壓著 {yen(press)} 元，報酬率 {pct(back, 1)}；中間一半的公司在 {pct(q1)} 到 {pct(q3)}") for n, num, gm, keep, press, back, q1, q3 in D["fields"]]
    rays = []
    for v in (.05, .10, i.GOOD):
        x = min(wide * .97, tall * .95 / v)
        rays.append((px(0), py(0), px(x), py(x * v), pct(v)))
    grid = ticks([(py(v), f"{v * 100:.0f}<em> 元</em>", False) for v in (0, .05, .10, .15)], [(px(v), f"{v * 100:.0f}<em> 元</em>", False) for v in (0, .5, 1, 1.5, 2)])
    pic = f'''<div><h3>產業之間：留得多的，通常也壓得多</h3>
<p class="read" style="margin:-4px 0 14px">{a[0]}毛利只有 {pct(a[2])}，報酬率卻是毛利 {pct(z[2])} 的{z[0]}的 {a[5] / z[5]:.0f} 倍。每收 100 元，它只壓著 {yen(a[4])} 元，{z[0]}要壓 {yen(z[4])} 元。</p>
{key([("報酬率 10% 以上", "d", "background:var(--cool)"), ("3% 到 10%", "d", "background:var(--gray2)"), ("不到 3%", "d", "background:var(--hot)")])}
{xy(pts, 440, grid, rays)}<div class="ends"><span>← 壓得少</span><span>壓得多 →</span></div>
<p class="sub" style="margin-top:12px">一點是一個產業的中位數。直的：每收 100 元，扣掉成本、費用和稅留下幾元。橫的：為了做這 100 元生意，要壓著幾元。斜線是報酬率（留下÷壓著），越靠左上越好。台股上市櫃 {D["n"]:,} 家，{D["term"]}，不含金融業和年營收不到 5 億元的，<a href="{market.SOURCE}">金管會公開資料</a>自算。這是粗算，閒錢也算在壓著的錢裡，所以會比下面各家的 ROIC 低。</p></div>'''
    # 各家：先看做法不同但 ROIC 差不多的，再看同產業
    pair = ""
    for q in i.twins([r.c for r in rows]):
        a, z = (by[c] for c in q)
        x, y = i.hundred(a.c), i.hundred(z.c)
        big = max(y["part"], key=y["part"].get)
        say = f"{escape(gap(a.name))}每收 100 元只留 {yen(x['keep'])} 元，但只壓著 {yen(x['press'])} 元，靠<b>轉得快</b>。{escape(gap(z.name))}留 {yen(y['keep'])} 元，卻壓著 {yen(y['press'])} 元，最大一塊是{big}。"
        pair += band(f"ROIC 都在 {pct((a.roic + z.roic) / 2)} 上下", say, ln(a) + ln(z), (a, z))
    body = []
    for g, who in group:
        a, z = (by[c] for c in i.ends(who))
        x = i.apart(a.c, z.c)
        why = "".join(f'<p class="why"><a href="{r.to}">{escape(r.name)}</a>：{escape(t)}</p>' for r in (a, z) for t in [plain(i.reason(r.c, x["main"]))] if t)
        body.append(band(g, gist(a, z, x), "".join(ln(by[c], by[c] in (a, z)) for c in who), [by[c] for c in who], why))
    if not body:
        return None
    rest = f'<details><summary>另外 {len(body) - 5} 個產業</summary><div>{"".join(body[5:])}</div></details>' if len(body) > 6 else "".join(body[5:])
    say = f"產業只決定{'不到一成' if D['share']['back'] < .05 else '一成' if D['share']['back'] < .15 else '兩成'}，差別多半在同產業裡"
    html = f'''<p class="read" style="margin-top:12px">{D["n"]:,} 家台股、{len(D["fields"])} 個產業：知道是哪個產業，只猜得到報酬率差別的 {pct(D["share"]["back"])}。隨便挑兩家，同產業的報酬率差 {D["same"] * 100:.1f} 個百分點，不同產業也只差 {D["cross"] * 100:.1f}。而且 {len(D["fields"])} 個產業裡，有 {D["good_in"]} 個找得到報酬率 {pct(market.GOOD)} 以上的公司。</p></div>
{pic}
<div><h3>同產業，差在哪一項</h3>{"".join(body[:5])}{rest}</div>
{f"<div><h3>ROIC 差不多，做法可以完全不同</h3>{pair}</div>" if pair else ""}
<p class="sub">ROIC＝留下÷壓著。都是近四季、每收 100 元。壓著的錢：廠房、店面（含租來的）、存貨、客戶欠款、併購多付的商譽，加上兩個月營收的現金，扣掉供應商和客戶先墊的。條子超過 {yen(WIDE_KEEP)} 元或 {yen(WIDE_PRESS)} 元就畫到底，看數字。每組拿 ROIC 最高的，跟有賺錢的裡面最低的比。</p>'''
    return say, f"全台股 {len(D['fields'])} 個產業，加上 {len(group)} 組同產業對照", html


# ---------- 二、挑想深入的公司 ----------
def show(t, v):
    """特色的數字怎麼寫。"""
    return "–" if v is None else f"{v:.1f} 倍" if t.unit == "倍" else f"{yen(v)} 元" if t.unit == "元" else b.pct(v)


def choose(rows):
    """照特色挑：誰特別、平常是不是也這樣、哪幾家放在一起拆收穫最多。"""
    by = {r.c: r for r in rows}
    have = [r for r in rows if i.known(r.c)]
    if len(have) < 5:
        return None
    got = {t.key: {r: x for r in have if (x := i.trait(r.c, t))} for t in i.TRAITS}
    line = lambda t: ("≤" if t.sign < 0 else "≥") + (f"{t.line:g} 倍" if t.unit == "倍" else f"{t.line * 100:g} 元" if t.unit == "元" else b.pct(t.line))
    # 一種特色先拆一家
    first = "".join(f'<tr {by[c].data}><td>{t.name}</td><td><a href="{by[c].to}"><b>{escape(by[c].name)}</b></a><small>{escape(by[c].grp)}</small></td><td class="n" data-h="現在">{show(t, got[t.key][by[c]][0])}</td><td class="n" data-h="平常">{show(t, got[t.key][by[c]][1])}</td><td class="say">{t.ask}</td></tr>' for t, c in i.shortlist([r.c for r in have]))
    odd = "".join(f'<div><h3>{name}<span class="sub">{q}</span></h3><p>{"".join(chip(r, "虧錢" if r.d.nop[TTM] < 0 else "ROIC " + b.pct(r.roic)) for r in who)}</p></div>' for name, f, q in i.ODD for who in [[r for r in have if f(r.c)]] if who)
    # 全部的特色排在一起
    size = Counter(r.grp for r in have)
    head = "".join(f'<th><button type="button" data-t="{t.key}" aria-pressed="false">{t.name}<small>{line(t)}</small></button></th>' for t in i.TRAITS)
    body, plain_ = "", []
    for n, r in enumerate(sorted(have, key=lambda r: (-size[r.grp], r.grp, -(r.roic if r.roic is not None else -9)))):
        mine = [t.key for t in i.TRAITS if r in got[t.key]]
        if not mine:
            plain_.append(r)
            continue
        tds = ""
        for t in i.TRAITS:
            x = got[t.key].get(r)
            tds += '<td class="e"></td>' if not x else f'<td class="{"y" if x[2] else "o"}" data-h="{t.name}" data-t="{t.key}" data-v="{t.sign * x[0]:.4f}" data-tip="{escape(f"""{r.name}：{t.name}|現在 {show(t, x[0])}，平常 {show(t, x[1])}""", quote=True)}">{show(t, x[0])}</td>'
        body += f'<tr {r.data} data-has="{" ".join(mine)}" data-i="{n}"><td><a href="{r.to}">{escape(r.name)}</a><small>{escape(r.grp)}</small></td>{tds}</tr>'
    n, k = (lambda x: (len(got[x]), sum(v[2] for v in got[x].values()))), market.DATA["over"]
    (g1, g2), (k1, k2) = n("gm"), n("keep")
    part = lambda a, z: "一直都是" if a == z else f"平常也是的有 {z} 家"
    say = f"毛利高的 {g1} 家{part(g1, g2)}；現在特別賺錢的 {k1} 家，平常也是的只有 {k2} 家" if g1 and k2 < k1 else f"毛利高的 {g1} 家{part(g1, g2)}；特別賺錢的 {k1} 家{part(k1, k2)}"
    html = f'''<p class="read" style="margin-top:12px">毛利像個性，利潤像天氣。要學一門生意怎麼賺錢，先挑平常就這樣的，不要挑剛好碰上好年份的。</p></div>
<div><h3>一種特色先拆一家，產業不重複</h3><div class="tbl"><table class="sel"><thead><tr><th>特色</th><th>先拆</th><th class="n">現在</th><th class="n">平常</th><th>拆的時候先問</th></tr></thead><tbody>{first}</tbody></table></div></div>
{f'<div><h3>跟直覺相反的，最值得問為什麼</h3><div class="dir big2">{odd}</div></div>' if odd else ""}
<div><h3>自己篩：點特色，可以點好幾個</h3>{key([("平常也是這樣", "", "background:color-mix(in srgb,var(--cool) 28%,var(--panel))"), ("只有現在", "o", "")])}
<div class="tbl"><table class="fit"><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div><p id="got" class="sub" role="status" style="margin-top:8px"></p>
{f"""<p class="sub" style="margin-top:4px">沒有特別突出的：{"、".join(f'<a href="{r.to}">{escape(r.name)}</a>' for r in plain_)}。</p>""" if plain_ else ""}</div>
<p class="sub">元是每收 100 元裡的幾元：特別賺錢看稅後留下幾元，資產看廠房、店面和設備（含租來的）壓著幾元，併購看商譽和無形資產。週轉是每投入 1 元，一年做幾元生意。平常是五年中位數。門檻是 Agent 定的；全台股毛利過 {b.pct(i.TRAITS[1].line)} 的只有 {b.pct(k["gm60"])}，留下 {yen(i.TRAITS[0].line)} 元以上的只有 {b.pct(k["keep20"])}。沒有放營收成長，因為隔一年排名就重新洗牌，挑到的多半只是今年運氣好。</p>'''
    return say, f"{len(i.TRAITS)} 種特色，{len(have)} 家可以自己篩", html


# ---------- 三、等好公司變便宜 ----------
def soon(r):
    """這家下一個會知道答案的日子：（顯示的字, 看什麼）。"""
    ev = sorted((w, t, x) for t, x, *_ in m.calls(r.d) for w in [when(t)] if w)
    return ev[0][1:] if ev else None


def wait(rows):
    """好公司 × 現在的股價要求多少。"""
    have = [r for r in rows if i.known(r.c)]
    if len(have) < 5:
        return None
    line, pct = b.pct(i.GOOD), b.pct
    gap = lambda r: r.s["implied"] - i.half(r.d) if r.s["implied"] is not None else 9
    heap = {k: sorted((r for r in have if i.pile(r.c) == k), key=lambda r: (gap(r), -(r.roic or 0))) for k in range(len(i.PILES))}
    good, cheap = heap[0] + heap[1] + heap[2], heap[0]
    at = lambda r, n: i.at(r.c, n)
    say = f"{len(good)} 家的 ROIC 年年過 {line}" if good else f"還沒有 ROIC 年年過 {line} 的公司"
    if cheap:
        say += "，股價要求不高的" + (f"只有{pad(cheap[0].name)}" if len(cheap) == 1 else f"有 {len(cheap)} 家")
    if heap[1]:
        say += f"；{heap[1][0].name}差最少" if cheap else f"，股價要求都還高；{heap[1][0].name}差最少"
    # 圖：右上角是賺得多、價錢低
    (lo, hi), (slow, fast) = (3, 350), (.008, 1.5)
    px, py = lambda v: 100 - logs(v, lo, hi), lambda v: 100 - logs(v, slow, fast)
    pts = []
    for r in have:
        x, y = at(r, "本業獲利倍數"), r.roic
        if x is None or y is None or y <= 0:
            continue
        x2, y2 = at(r, "平常的獲利倍數"), i.usual(r.d)
        tip = f"ROIC {pct(y)}，{times(x)}" + (f"。平常 ROIC {pct(y2)}，{times(x2)}" if x2 and y2 is not None else "")
        pts.append(dict(name=r.name, href=r.to, data=r.data, x=px(x), y=py(y), on=r in good, must=r in good or r in heap[3], c="var(--ink)" if r in good else "var(--gray2)", rank=(r not in good) * 100 + abs(y - i.GOOD), tip=tip,
                        to=(px(x2), py(y2), lo <= x2 <= hi and slow <= y2 <= fast) if x2 and y2 is not None else None))
    pic = ""
    if len(pts) >= 5:
        grid = ticks([(py(v), pct(v), v == i.GOOD) for v in sorted({.01, .03, .10, i.GOOD, .30, 1.0})], [(px(v), f"{v}<em> 倍</em>", False) for v in (200, 100, 50, 20, 10, 5)])
        poor = [r for r in have if r.s["cap"] and (at(r, "本業獲利倍數") is None or (r.roic or 0) <= 0)]
        none = [r for r in have if not r.s["cap"]]
        out = "，".join(x for x in (f"本業還在虧的{pad('、'.join(r.name for r in poor))}" if poor else "", f"還沒有股價的 {len(none)} 家" if none else "") if x)
        pic = f'''<div><h3>越靠右上角，公司越好、價錢越低</h3>{key([(f"ROIC 年年過 {line}", "d", "background:var(--ink)"), ("不是年年過", "d", "background:var(--gray2)"), ("線拉到平常的位置（五年中位數）", "l", "")])}
{xy(pts, 440, grid)}<div class="ends"><span>← 價錢高</span><span>價錢低 →</span></div>
<p class="sub" style="margin-top:12px">直的是近四季 ROIC。橫的是本業獲利倍數：照現在的價錢，要幾年的本業獲利才買得回整家公司。線越長，代表現在越不像平常，倍數低可能只是剛好碰到最好的一年。{f"沒放進圖的：{escape(out)}。" if out else ""}股價是 {quote_day(have)} 收盤，出處在各家的「來源」。</p></div>'''
    # 好公司一家一列
    body = ""
    tough = {r.c: i.end(r.c, "壞") for r in good if i.modeled([r.c])}
    bad_end = lambda r: "–" if tough.get(r.c) is None else "虧錢" if tough[r.c] < 0 else pct(tough[r.c], int(abs(tough[r.c] - i.GOOD) < .01))
    hold = [r.name for r in good if (tough.get(r.c) or -1) >= i.GOOD]
    cell = lambda h, v: f'<td class="n{" na" if v == "–" else ""}" data-h="{h}">{v}</td>'
    for k in (0, 1, 2):
        if heap[k]:
            row = ""
            for r in heap[k]:
                low = min(r.d.roic_keep[c] for c in [*r.d.fy, TTM] if c in r.d.roic_keep)
                bad, ev = i.doubts(r.c), soon(r)
                row += f'<tr {r.data}><td><a href="{r.to}">{escape(r.name)}</a></td>{cell("ROIC", pct(r.roic))}{cell("這幾年最低", pct(low))}{cell("壞情境剩", bad_end(r))}{cell("股價要求成長", b.rate(r.s["implied"]))}{cell("一半的公司做得到", b.rate(i.half(r.d)) if r.s["cap"] else "–")}<td class="say">{escape(r.say)}{f"<b>（{escape("；".join(bad))}）</b>" if bad else ""}</td><td class="d8" data-h="下次看">{f"""<a href="{r.to}#s7" data-tip="{escape(ev[0] + "|" + ev[1], quote=True)}">{escape(ev[0])}</a>""" if ev else "還沒查"}</td></tr>'
            body += f'<tbody><tr><th colspan="8">{i.PILES[k][0]}<small>{i.PILES[k][1]}</small></th></tr>{row}</tbody>'
    pick = f'''<div><h3>好公司名單：等的時候，先弄清楚這些</h3>{f'<p class="read" style="margin:-4px 0 14px">把每家最可能弄壞它的事放進模型走五年，ROIC 還過 {line} 的有 {len(hold)} 家：{escape("、".join(hold))}。</p>' if hold else ""}<div class="tbl"><table class="sel"><thead><tr><th>公司</th><th class="n">近四季<br>ROIC</th><th class="n">這幾年<br>最低</th><th class="n">壞情境<br>五年後</th><th class="n">股價要求<br>每年成長</th><th class="n">一半公司<br>做得到</th><th>重點</th><th>下次看</th></tr></thead>{body}</table></div>
<p class="sub" style="margin-top:12px">股價要求每年成長：要讓買的人每年賺 {pct(have[0].d.req)}，本業利益十年平均得長多快；負的代表變少也夠。一半公司做得到：同規模的公司裡，十年平均成長的中位數。要求比它低，才算不高。壞情境五年後的 ROIC 來自各家的第 4 節。</p></div>''' if good else ""
    near = "".join(f'<div><h3>{i.PILES[k][0]}<span class="sub">{i.PILES[k][1]}</span></h3><p>{"".join(chip(r, "ROIC " + pct(r.roic, int(abs(r.roic - i.GOOD) < .01))) for r in sorted(heap[k], key=lambda r: -r.roic))}</p></div>' for k in (3, 4) if heap[k])
    # 門檻動一動、運氣有多大
    names = lambda who: "、".join(r.name for r in who)
    easy, hard = ([r for r in have if i.steady(r.d, v)] for v in (i.GOOD - .03, i.GOOD + .05))
    more, less = [r for r in easy if r not in good], [r for r in good if r not in hard]
    move = f"降到 {pct(i.GOOD - .03)} " + (f"會多{pad(names(more))}" if more else "一家都不會多") + f"，提高到 {pct(i.GOOD + .05)} " + (f"會少{pad(names(less))}" if less else "一家都不會少") + "。"
    real, by_luck, p = i.luck([r.c for r in have])
    test = "把每年的 ROIC 打散重排 2,000 次，碰巧年年過線的平均"
    chance = f"不像是運氣：{test}只有 {by_luck:.1f} 家。" if real and p < .05 else f"可能只是運氣：{test}也有 {by_luck:.1f} 家。" if real else ""
    far = len(have) - sum(map(len, heap.values()))
    html = f'''{f'<p class="read" style="margin-top:12px">{chance}</p>' if chance else ""}</div>
{pick}<div id="lines" class="mine" hidden></div>{pic}
{f'<div><h3>候補名單</h3><div class="dir big2">{near}</div></div>' if near else ""}
<p class="sub">年年過：至少三個年度加上近四季，每一次都過 {line}。這條線是 Agent 定的，{escape(move)}{f"其他 {far} 家離這條線還遠，不列。" if far else ""}這是研究的順序，不是買賣建議。</p>'''
    return say, f"{len(good)} 家好公司、{len(heap[3]) + len(heap[4])} 家候補", html


# ---------- 四、看什麼會弄壞它 ----------
WIDE_DRIFT = 1.0      # 線畫到 ROIC 100% 為止
BAD = .25             # 壞情境多半給 25% 的機率：過去比它還慘的次數超過這個比例，就是寫得太窄


def upset(rows):
    """各家的模型放在一起：壞情境從哪件事開始、什麼都不變會怎樣、最該盯什麼。"""
    by, pct = {r.c: r for r in rows}, b.pct
    have = i.modeled([r.c for r in rows])
    if len(have) < 5:
        return None
    # 同一件事會一起弄壞誰
    group = i.together([r.c for r in rows])
    fall = lambda c: f"{'虧錢' if c.roic is None or c.roic < 0 else pct(c.roic)} → <b>{'虧錢' if i.end(c, '壞') is None or i.end(c, '壞') < 0 else pct(i.end(c, '壞'))}</b>"
    line, alone = "", [c for k, who in group if k not in causal.SHARED for c in who]
    why = lambda c: (c.model.start + "：" if c in alone else "") + plain(c.d.doc.lookup("因果", causal.SET, "壞情境的起因", 2))
    show_ = lambda who: "".join(chip(by[c], fall(c), why(c), "#s4") for c in who)
    for k, who in group:
        if k not in causal.SHARED:
            continue
        x = [(c.roic, i.end(c, "壞")) for c in who if c.roic is not None and i.end(c, "壞") is not None]
        mid = f"{len(who)} 家，排中間的從 {pct(median(a for a, _ in x))} 掉到 {pct(median(z for _, z in x))}" if len(x) > 2 else f"{len(who)} 家"
        line += f'<div><h3>{escape(k)}<span class="sub">{mid}</span></h3><p>{show_(who)}</p></div>'
    if alone:
        line += f'<div><h3>各有各的原因<span class="sub">{len(alone)} 家，不會因為同一件事一起壞</span></h3><p>{show_(alone)}</p></div>'
    two = dict((k, len(v)) for k, v in group[:2])
    stop, rob = (two.get(k) for k in causal.STARTS[:2])
    say = f"{len(have)} 家裡，{stop + rob} 家的壞情境從 AI 開始：{stop} 家怕 AI 的錢停下來，{rob} 家怕 AI 搶走生意" if stop and rob else f"{len(group[0][1])} 家的壞情境都從「{group[0][0]}」開始"
    note = f"同一組的會一起壞，同時看好其中幾家，等於同一件事押了好幾次。{'AI 那兩組怕的事剛好相反，比較不會同時發生（推論）。' if stop and rob else ''}"
    # 什麼都不變，ROIC 自己會動
    move = sorted(((c, x) for c in have for x in [i.drift(c)] if x), key=lambda t: t[1][1] - t[1][0])
    down, up = [t for t in move if t[1][1] - t[1][0] <= -i.DRIFT], [t for t in move[::-1] if t[1][1] - t[1][0] >= i.DRIFT]
    px = lambda v: min(max(v, 0) / WIDE_DRIFT, 1) * 100

    def dr(c, x):
        a, z, p, w = x
        lo, hi = sorted((px(a), px(z)))
        say_ = f"獲利 {b.signed(p)}，投入的錢 {b.signed(w)}" if p is not None and w is not None else "本業從虧錢變賺錢" if a < 0 < z else ""
        return f'<div class="dr" style="--c:var(--{"hot" if z < a else "cool"})"><a href="{by[c].to}#s4">{escape(by[c].name)}</a><b>{pct(a)} → {pct(z)}</b><span class="tk" aria-hidden="true"><i style="left:{lo:.1f}%;width:{hi - lo:.1f}%"></i><u style="left:{px(a):.1f}%"></u><u class="z" style="left:{px(z):.1f}%"></u></span><small>{say_}</small></div>'

    thin = [t for t in up if t[1][3] is not None and t[1][3] < 0]
    more_ = [t for t in down if t[1][2] is not None and t[1][2] > 0]
    still = len(move) - len(down) - len(up)
    flow = f'''<div><h3>什麼都不變，{len(down)} 家的 ROIC 會自己往下，{len(up)} 家會自己往上</h3>
<p class="read" style="margin:-4px 0 14px">{f"往下的裡面，{escape(gap('、'.join(by[c].name for c, _ in more_)))}獲利還是變多，只是投入的錢長得更快。" if more_ else ""}{f"往上也不一定是變好：{escape(gap('、'.join(by[c].name for c, _ in thin)))}有一部分是投入的錢自己變少，因為分家，或買來的公司一年一年攤掉。" if thin else ""}</p>
{key([("現在", "d", "background:none;box-shadow:inset 0 0 0 2.5px var(--gray2)"), ("五年後，往下", "d", "background:var(--hot)"), ("五年後，往上", "d", "background:var(--cool)")])}
{"".join(dr(*t) for t in down)}<div style="height:14px"></div>{"".join(dr(*t) for t in up)}
<p class="sub" style="margin-top:12px">「什麼都不變」是每個變數都停在現在，讓已經答應的事走完：蓋到一半的廠、還沒攤完的商譽、已經簽的訂單。線畫到 {pct(WIDE_DRIFT)} 為止。另外 {still} 家差不到 {i.DRIFT * 100:.0f} 點；{len(have) - len(move)} 家投入的錢太少或 ROIC 超過 {pct(causal.HUGE)}，改看金額，不列。</p></div>''' if down or up else ""
    # 最該盯的一件事
    top_ = [(c, *i.lever(c)) for c in have]
    kinds = [(name, look, [t for t in top_ if t[1] == n]) for n, (name, _, look) in enumerate(i.LEVERS)]
    other = sum(len(w) for _, _, w in kinds[:-1])
    weak = [by[c].name for c, _, r in top_ if r["v"].proof != "直接證據"]
    own = sum(r["v"].who == "公司決定" for *_, r in top_)
    side = lambda c, r, k: "–" if r[k] is None else f"{causal.show(getattr(r['v'], k), r['v'].unit)}<small>{c.model.gap(r[k])}</small>"
    body = ""
    for name, look, who in kinds:
        if who:
            row = "".join(f'<tr {by[c].data}><td><a href="{by[c].to}#s4">{escape(by[c].name)}</a></td><td class="say">{escape(r["v"].name)}{"<small>還不是直接證據</small>" if r["v"].proof != "直接證據" else ""}</td><td class="n" data-h="現在">{causal.show(r["v"].now, r["v"].unit)}</td><td class="n" data-h="往壞">{side(c, r, "bad")}</td><td class="n" data-h="往好">{side(c, r, "good")}</td><td class="d8" data-h="誰決定">{escape(r["v"].who)}</td></tr>' for c, _, r in who)
            body += f'<tbody><tr><th colspan="6">{name}<small>{len(who)} 家，看{look}</small></th></tr>{row}</tbody>'
    watch = f'''<div><h3>最該盯的一件事：{len(have)} 家裡，{other} 家不是營收</h3>
<div class="dir big3">{"".join(f"<div><h3>{name}<span class='sub'>看{look}</span></h3><p>{''.join(chip(by[c], '', r['v'].name, '#s4') for c, _, r in who)}</p></div>" for name, look, who in kinds if who)}</div>
<p class="sub" style="margin-top:12px">一次只動一個變數，影響五年後最大的那一個。{own} 家是公司自己能決定的，其他是外面決定的。{f"還不是直接證據、最可能看錯的：{escape('、'.join(weak))}。" if weak else ""}</p>
<details style="margin-top:16px"><summary>每一家的數字：現在多少，往壞、往好各差多少</summary><div><div class="tbl"><table class="sel"><thead><tr><th>公司</th><th>最重要的變數</th><th class="n">現在</th><th class="n">往壞</th><th class="n">往好</th><th>誰決定</th></tr></thead>{body}</table></div><p class="sub" style="margin-top:12px">小字是五年後的 ROIC 差幾點；投入的錢太少、看 ROIC 沒意義的，改寫稅後營業利益差多少。往壞、往好的範圍怎麼來，看各家的第 4 節。</p></div></details></div>'''
    odd = [by[c].name for c in have if c.roic is not None and (i.end(c, "壞") or -9) > max(c.roic, 0)]
    # 拿過去檢查：範圍夠不夠寬
    one, five, roic, worse = i.wide(have)
    low, high, gone = sum(x < a for x, a, _ in five), sum(x > z for x, _, z in five), sum(not a <= x <= z for x, a, z in one)
    fair, near = low <= len(five) * BAD, gone > len(one) * BAD * 2
    spent = [(by[c].name, paid) for c, cost, paid in worse if cost]
    paid = sum(p for _, p in spent)
    check = f'''<div><h3>這些範圍夠寬嗎？{"看五年，壞的那邊夠寬" if fair else "看五年，壞的那邊還太窄"}；{"看一年太窄" if near else "看一年也夠"}</h3>
<p class="read" style="margin-top:-4px">拿過去真的發生過的變動來比。營業利益率五年下來，{len(five)} 家裡有 {low} 家比壞情境還慘，{high} 家比好情境還好。只看一年，{len(one)} 次裡有 {gone} 次跑出壞到好的範圍。{"所以五年後的壞情境可以參考，第一年的數字不要當預測。" if fair and near else ""}</p>
{f'<p class="read" style="margin-top:12px">ROIC 有 {len(worse)} 家比壞情境還慘，其中 {len(spent)} 家（{escape("、".join(n for n, _ in spent))}）主要是投入的錢突然變多{f"，{paid} 家是買公司" if paid else ""}。模型算不到這種事，公司一宣布大併購就要重做。</p>' if spent else ""}</div>''' if len(five) >= i.FEW else ""
    html = f'''<p class="read" style="margin-top:12px">{note}</p></div>
<div><h3>同一件事會一起弄壞誰</h3><div class="dir big3">{line}</div><p class="sub" style="margin-top:12px">現在的 ROIC → 壞情境走五年之後。每家的壞情境有好幾件事一起發生，這裡照最先發生的那一件分，是 Agent 分的。碰一下公司名字，看這件事占它生意多少。{f"{escape('、'.join(odd))}的壞情境比現在還高，是因為現在就在低點，原因看它的第 4 節。" if odd else ""}</p></div>
{flow}
{watch}
{check}'''
    return say, f"{len(have)} 家都寫了算得動的模型", html


def private(pool):
    """股價到哪裡，要求才算不高。這等於目標價，不能公開，所以只寫進 companies/_local/price.js。"""
    rows = [r for r in map(Row, pool) if r.s["cap"] and i.pile(r.c) is not None]
    body = ""
    for r in sorted(rows, key=lambda r: (i.pile(r.c), -((i.price_at(r.c, i.half(r.d)) or 0) / r.d.price))):
        fair, flat = (i.price_at(r.c, g) for g in (i.half(r.d), 0))
        money = lambda v: "算不出來" if v is None else f"{v:,.0f}" if v >= 100 else f"{v:,.1f}"
        away = "算不出來" if fair is None else "已經低於" if r.d.price <= fair else f"再跌 {b.pct(1 - fair / r.d.price)}"
        body += f'<tr><td><a href="{r.to}">{escape(r.name)}</a><small>{i.PILES[i.pile(r.c)][0] if i.pile(r.c) > 2 else "好公司"}</small></td><td class="n" data-h="現在">{r.d.price:,g}</td><td class="n" data-h="要求不高">{money(fair)}</td><td class="n" data-h="還差">{away}</td><td class="n" data-h="不成長也夠">{money(flat)}</td></tr>'
    html = f'''<h3>等到什麼價位（只有這台電腦看得到）</h3><p class="sub">規則不准把目標價放進公開的 repo，所以這一塊不會推上 GitHub。</p>
<div class="tbl"><table class="sel"><thead><tr><th>公司</th><th class="n">{quote_day(rows)}<br>收盤</th><th class="n">跌到這裡，<br>要求才不高</th><th class="n">還差多少</th><th class="n">跌到這裡，<br>不成長也夠</th></tr></thead><tbody>{body}</tbody></table></div>
<p class="sub" style="margin-top:12px">假設每年要賺 {b.pct(rows[0].d.req)}，利潤率用平常和現在裡比較低的那個。財報一更新，價位就會變。股價不會自己更新，要抄新的收盤價再跑一次 scripts/build.py。</p>''' if rows else ""
    return f"{{const e=document.getElementById('lines');if(e){{e.innerHTML={js(html)};e.hidden={'false' if rows else 'true'}}}}}\n"


# ---------- 其他整理 ----------
TIER = [("幾乎不變", "拿來認出是哪一種生意；一旦變了，就是大事"), ("慢慢會變", "看五年，不看一年"), ("說變就變", "不要拿今年推明年")]


def trust(rows):
    """看哪些數字：各家的排名隔幾年還留著多少。"""
    got = i.lasting([r.c for r in rows])
    if len(got) < 5:
        return None
    num = lambda v: f"{v:.2f}".replace("-", "−")
    body = ""
    for k, (name, use) in enumerate(TIER):
        mine = [x for x in got if x["tier"] == k]
        if mine:
            line = "".join(f'<tr><td>{ask(x["name"])}</td>' + "".join(f'''<td style="background:color-mix(in srgb,var(--cool) {max(v, 0) * 42:.0f}%,var(--track))">{num(v)}</td>''' for v in x["held"]) + "</tr>" for x in mine)
            body += f'<tbody><tr><th colspan="4">{name}<small>{use}</small></th></tr>{line}</tbody>'
    top_, low = [x for x in got if x["tier"] == 0], [x for x in got if x["tier"] == 2]
    lead = next((x for x in top_ if x["name"] == "毛利率"), top_[0] if top_ else None)
    title = f"{lead['name']}隔三年排名幾乎沒變，{min(low, key=lambda x: x['held'][0])['name']}隔一年就重新洗牌" if top_ and low else "哪些數字隔幾年還靠得住"
    r = next((x for x in got if x["name"] == "ROIC"), got[0])
    n = [x["n"] for x in got]
    return "trust", "哪些數字靠得住", title, f'''<div class="tbl"><table class="heat"><thead><tr><th></th><th>隔 1 年</th><th>隔 2 年</th><th>隔 3 年</th></tr></thead>{body}</table></div>
<p class="sub">把各家排名次，看隔幾年之後名次還留著多少：1 是完全沒變，0 是重新洗牌。所以挑公司要看平常，不能只看近四季。家數少，數字會晃：隔 3 年只有 {min(n)} 到 {max(n)} 家可以比，{r["name"]} 的 {num(r["held"][-1])}，抽樣重算會落在 {num(r["lo"])} 到 {num(r["hi"])}。</p>'''


def graded(rows):
    """評過分的公司：公司好不好 × 價格好不好，和十項並排。"""
    ok = sorted((r for r in rows if r.c.rated), key=lambda r: (-r.s["total"], r.name))
    if not ok:
        return ""
    zone = lambda v: 2 if v >= 35 else 1 if v >= 20 else 0
    cn, pn, rg = {2: "公司好", 1: "公司普通", 0: "公司弱"}, {2: "價格好", 1: "價格普通", 0: "價格差"}, {2: "35–50 分", 1: "20–30 分", 0: "0–15 分"}
    say = {(2, 2): "好公司，價格也好", (2, 1): "好公司，價格普通", (2, 0): "好公司，但價格不划算", (1, 2): "價格好，但公司普通", (1, 1): "兩邊都普通",
           (1, 0): "公司普通，價格也不划算", (0, 2): "價格好，但公司弱", (0, 1): "公司弱，價格普通", (0, 0): "兩邊都弱"}
    cells = '<span class="ax cx no"></span>' + "".join(f'<span class="cx">{pn[p]}<small>{rg[p]}</small></span>' for p in (0, 1, 2))
    for c in (2, 1, 0):
        cells += f'<span class="ax">{cn[c]}<small>{rg[c]}</small></span>'
        for p in (0, 1, 2):
            who = [r for r in ok if zone(r.s["co"]) == c and zone(r.s["pr"]) == p]
            chips = "".join(f'<a class="co" href="{r.to}" {r.data} data-tip="{escape(r.name + "|" + r.say, quote=True)}"><i>{r.s["grade"]}</i>{escape(r.name)}{"<em></em>" if r.s["red"] else ""}</a>' for r in who)
            cells += f'<div class="cell{" best" if c == p == 2 else ""}"><span>{say[c, p]}</span><div>{chips}</div></div>'
    names = [a["name"] for a in ok[0].s["items"]]
    th = "".join(f'<th class="{"gap" if i == 5 else ""}">{escape(n)}</th>' for i, n in enumerate(names))
    tr = "".join(f'<tr {r.data}><td><a href="{r.to}">{escape(r.name)}</a></td>{"".join(f"""<td class="{LEVEL[a["lev"]]}">{"不明" if a["lev"] == b.U else a["lev"]}</td>""" for a in r.s["items"])}<td><b>{r.s["total"]}</b></td></tr>' for r in ok)
    good = [r for r in ok if r.s["grade"] in "AB"]
    title = f"評過分的 {len(ok)} 家，" + (f"{len(good)} 家值得深挖" if good else "還沒有值得深挖的")
    return f'''<section id="grade"><div><p class="name">評分</p><h2>{title}</h2></div><div class="map">{cells}</div><p class="sub">越靠右上角，越值得先看。字母是等級，橘點代表有紅旗。</p>
<div><h3>同一項放在一起看，誰強誰弱</h3><div class="tbl"><table class="cmp"><thead><tr><th></th>{th}<th>總分</th></tr></thead><tbody>{tr}</tbody></table></div><p class="sub">前五項是公司好不好，後五項是價格好不好。等級說的是要不要花時間研究，不是買賣建議。其他公司還缺股價，或缺要人判斷的項目，所以沒有評分。</p></div></section>'''


def patterns(rows):
    """各家「對到哪些規律」那張表的合計。"""
    say, name = {}, {}
    for r in rows:
        for sec in r.d.doc.sec.values():
            for x in sec.get("對到哪些規律", {}).get("rows", []):
                v = (list(x.values()) + ["", "", ""])[:3]
                k = re.match(r"P\d+", v[0])
                if not k:
                    continue
                t = v[0][k.end():].strip()
                name.setdefault(k[0], Counter())[t] += 1 if t else 0
                side = 0 if v[1].startswith("支持") else 1 if v[1].startswith("反例") else 2
                say.setdefault(k[0], ([], [], []))[side].append((r, plain(v[2])))
    out, flip = "", []
    for k in sorted(say, key=lambda k: int(k[1:])):
        y, n, x = say[k]
        t = max(name[k], key=len)
        if len(n) > len(y):
            flip.append(t)
        bar = "".join(f'<span class="{c}" style="flex:{len(v)}">{len(v)}</span>' for c, v in (("y", y), ("n", n), ("x", x)) if v)
        who = "".join(f'<h3 style="margin:10px 0 4px">{h}</h3><ul>{"".join(f"""<li><a href="{r.to}">{escape(r.name)}</a>：{escape(why)}</li>""" for r, why in v)}</ul>' for h, v in (("反例", n), ("支持", y), ("看不出來", x)) if v)
        out += f'<div class="pt"><b>{escape(t)}</b><div class="bar3" role="img" aria-label="支持 {len(y)}，反例 {len(n)}，看不出來 {len(x)}">{bar}</div><details><summary>看是哪幾家、憑什麼</summary><div>{who}</div></details></div>'
    if not out:
        return None
    title = f"「{flip[0]}」反例比支持多，要改寫" if flip else f"{len(say)} 條規律，目前支持和反例各有多少"
    key = "".join(f'<span><i style="background:{c}"></i>{t}</span>' for t, c in (("支持", "var(--cool)"), ("反例", "var(--hot)"), ("看不出來", "var(--track)")))
    return "pattern", "規律", title, f'<div class="legend">{key}</div>{out}<p class="sub" style="margin-top:14px">Agent 從各家公司頁數出來的，還沒有一條寫進 patterns/。要寫哪一條、怎麼改寫，由你決定。</p>'


def shared(rows):
    """同一個原因出現在好幾家。"""
    share = {}
    for r in rows:
        for x in r.causes:
            share.setdefault(x, []).append(r)
    share = sorted(((k, v) for k, v in share.items() if len(v) > 1), key=lambda x: (-len(x[1]), x[0]))
    if not share:
        return None
    link = lambda who: "、".join(f'<a href="{r.to}#s4">{escape(r.name)}</a>' for r in who) or '<span class="none">–</span>'
    head = '<div class="both h"><span>這件事變多時</span><span><i style="background:var(--cool)"></i>對誰是好事</span><span><i style="background:var(--hot)"></i>對誰是壞事</span></div>'
    body = []
    for k, v in share:
        side = {x: [r for r in v if r.causes[k] == x] for x in (1, -1, 0)}
        body.append(f'<div class="both"><b>{escape(k)}</b><span>{link(side[1])}</span><span>{link(side[-1]) if side[-1] or not side[0] else ""}{("<br>" if side[-1] else "") + "兩面都有：" + link(side[0]) if side[0] else ""}</span></div>')
    rest = f'<details><summary>另外 {len(body) - 10} 件事</summary><div>{"".join(body[10:])}</div></details>' if len(body) > 10 else ""
    k, v = share[0]
    return "cause", "共同的原因", f"「{k}」同時影響 {len(v)} 家", f'{head}{"".join(body[:10])}{rest}<p class="sub" style="margin-top:14px">方向照各家的因果表往下推。一件事會同時影響好幾家時，這幾家就不是各自獨立的判斷。</p>'


def coming(rows):
    ev = sorted(((w, t, x, r) for r in rows for t, x, *_ in m.calls(r.d) for w in [when(t)] if w), key=lambda x: (x[0], x[3].name))
    if not ev:
        return None
    body = [f'<div class="ev" {r.data}><b>{escape(t)}</b><a href="{r.to}#s7">{escape(r.name)}</a><span>{escape(x)}</span></div>' for _, t, x, r in ev]
    rest = f'<details><summary>後面還有 {len(body) - 12} 條</summary><div>{"".join(body[12:])}</div></details>' if len(body) > 12 else ""
    return "next", "接下來看什麼", f"{len(body)} 條會到期的判斷，最近一條是 {ev[0][1]}的{ev[0][3].name}", f'{"".join(body[:12])}{rest}<p class="sub" style="margin-top:14px">看到什麼就算錯，寫在各家的「接下來看什麼」。</p>'


def lacking(rows):
    full = [r for r in rows if r.stage[0] in ("done", "check")]
    if len(full) < 5:
        return None
    n = Counter(k for r in full for k, ok in b.needs(r.d) if ok)
    names = [k for k, _ in b.needs(full[0].d)]
    order = sorted(names, key=lambda k: (n[k], names.index(k)))
    body = "".join(f'<span>{ask("還缺 " + k, k)}</span><span class="r"><i style="width:{n[k] / len(full) * 100:.0f}%"></i><b>{n[k]}／{len(full)}</b></span>' for k in order)
    return "lack", "還缺什麼", f"最常沒寫的是「{order[0]}」，{len(full)} 家只有 {n[order[0]]} 家寫了", f'<div class="miss">{body}</div><p class="sub" style="margin-top:14px">每家該回答的 15 個問題，整頁寫好的 {len(full)} 家裡有幾家寫了。只看有沒有寫，不看寫得好不好。點問題看是哪幾家還缺。</p>'


def table(rows):
    size, n = Counter(r.grp for r in rows), Counter(r.stage[0] for r in rows)
    order = sorted(rows, key=lambda r: (r.grp == "還沒分類", -size[r.grp], r.grp, r.roic is None, -(r.roic or 0)))
    v = lambda x: "–" if x is None else b.pct(x)
    body = "".join(f'<tr {r.data} data-i="{i}" data-roic="{-9 if r.roic is None else round(r.roic, 4)}" data-grow="{-9 if r.grow is None else round(r.grow, 4)}" data-fill="{r.fill}"><td><a href="{r.to}">{escape(r.name)}</a><small>{escape(r.grp if r.grp != "還沒分類" else r.full)}</small></td><td>{escape(r.say)}</td><td data-h="ROIC">{v(r.roic)}</td><td data-h="營收成長">{b.signed(r.grow)}</td><td data-h="現金轉換">{v(r.cash)}</td><td>{r.mark()}{r.stage[1]}<small>{r.fill}／15{escape(r.worry)}</small></td></tr>' for i, r in enumerate(order))
    sort = '<select id="by" aria-label="排序">' + "".join(f'<option value="{k}">{t}</option>' for k, t in (("i", "照產業排"), ("roic", "ROIC 高的在前"), ("grow", "營收成長快的在前"), ("fill", "寫得多的在前"))) + "</select>"
    hide = sum(bool(r.c.worry) for r in rows)
    btn = lambda k, t, num, sg=None, say="": f'<button type="button" data-v="{k}" aria-pressed="false" title="{escape(say, quote=True)}">{"" if sg is None else f"""<span class="sg k{sg}"></span>"""}{t}<small>{num}</small></button>'
    side = f'<div class="pick" data-by="p" role="group" aria-label="有沒有疑慮">{btn("c", "沒有疑慮", len(rows) - hide)}{btn("w", "還有疑慮", hide)}</div>' if 0 < hide < len(rows) else ""
    pick = f'<div class="pick" data-by="g" role="group" aria-label="做到哪裡">{"".join(btn(k, t, n[k], sg, say) for k, t, _, say, sg in STAGES if n[k])}</div>' if len(n) > 1 else ""
    where = f"沒有疑慮的 {len(rows) - hide} 家放在 companies/，可以公開。還有疑慮的 {hide} 家放在 companies/_local/，只在這台電腦，GitHub 和別台電腦都看不到。" if hide else ""
    why = "。".join(f"{t}：{say}" for k, t, _, say, _ in STAGES if n[k]) + "。"
    much = f"，{n['done']} 家可以直接看" if n["done"] < len(rows) else ""
    return f'<section id="all"><div class="find" style="justify-content:space-between"><div><p class="name">清單</p><h2>每家的重點{much}</h2></div>{sort}</div><div style="display:grid;gap:10px">{side}{pick}<p class="sub">{escape(where + why)}</p></div><div class="tbl"><table class="all"><thead><tr><th>公司</th><th>重點</th><th>ROIC</th><th>營收成長</th><th>現金轉換</th><th>做到哪</th></tr></thead><tbody id="list">{body}</tbody></table></div><p class="sub">數字都是近四季。現金轉換是帳面賺 100 元，實際收到幾元現金。</p></section>'


AIMS = (("differ", "1 看懂生意差在哪", "1 差在哪", differ), ("choose", "2 挑想深入的公司", "2 挑公司", choose), ("wait", "3 等好公司變便宜", "3 等價錢", wait), ("upset", "4 看什麼會弄壞它", "4 看因果", upset))


def more(rows):
    got = [x for f in (patterns, shared, trust, coming, lacking) for x in [f(rows)] if x]
    body = "".join(f'<details id="{k}"><summary>{name}<small>{escape(say)}</small></summary><div>{html}</div></details>' for k, name, say, html in got)
    return f'<section id="more"><div><p class="name">其他整理</p><h2>規律、共同的原因，和還缺什麼</h2></div><div>{body}</div></section>' if got else ""


def inner(pool):
    """（選單, 內容）"""
    rows = [Row(c) for c in pool]
    aims = [(k, name, short, *x) for k, name, short, f in AIMS for x in [f(rows)] if x]
    body = "".join(f'<section id="{k}"><div><p class="name">{name}</p><h2>{escape(say)}</h2>{html}</section>' for k, name, _, say, _, html in aims)
    rest = [(k, t, x) for k, t, x in (("grade", "評分", graded(rows)), ("all", "清單", table(rows)), ("more", "其他整理", more(rows))) if x]
    nav = '<a href="#top" style="opacity:1"><b>全部公司</b></a>' + "".join(f'<a href="#{k}">{t}</a>' for k, t in [*((k, short) for k, _, short, *_ in aims), *((k, t) for k, t, _ in rest)]) + '<a href="search.html">查數字</a>'
    n = sum(c.d.doc.front.get("status") != "read" for c in pool)
    foot = f'<p class="foot">由 companies/ 裡每一家的 .md 產生，改完跑 scripts/build.py 就會更新。{f"{n} 家是 Agent 填的草稿，作者還沒讀過。" if n else ""}</p>'
    return nav, top(rows, [(k, name, say, note) for k, name, _, say, note, _ in aims]) + body + "".join(x for *_, x in rest) + foot


def js(x):
    return json.dumps(x, ensure_ascii=False).replace("</", "<\\/")


def extra(pool):
    """放在 companies/_local/：打開 index.html 時，把內容換成全部公司。"""
    nav, body = inner(pool)
    return f"document.querySelector('.nav div').innerHTML={js(nav)};\ndocument.querySelector('main').innerHTML={js(body)};\n"


def render(pool):
    nav, body = inner(pool)
    return f'''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>全部公司</title><style>{CSS}{MORE}</style></head><body><nav class="nav" aria-label="章節"><div>{nav}</div></nav><main>{body}</main><div id="tip" role="status"></div>
<script src="companies/_local/overview.js"></script><script src="companies/_local/price.js"></script><script>{JS}</script></body></html>
'''


def listing(pool):
    """companies/README.md 裡的表，在 GitHub 上直接看得到。"""
    rows = sorted((Row(c) for c in pool), key=lambda r: (r.grp, r.roic is None, -(r.roic or 0)))
    cell = lambda t: plain(t).replace("|", "／")
    body = [[f"[{r.name}]({r.c.slug}/{r.c.slug}.md)", r.grp, cell(r.say), "–" if r.roic is None else b.pct(r.roic), f"{r.s['grade']}，{r.s['total']} 分" if r.c.rated else "還沒評分", f"{r.fill}／15"] for r in rows]
    return "\n".join([b.BEGIN, "", b.table(["公司", "產業", "重點", "近四季 ROIC", "等級", "寫了幾題"], body), "", b.END])
