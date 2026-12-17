import base64
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Jogo da Cobrinha",
    page_icon="🐍",
    layout="centered",
)

st.title("🐍 Jogo da Cobrinha")
st.caption("Desktop: ↑ ↓ ← → · Mobile: deslize em qualquer lugar da tela.")

GAME_HTML = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<style>
*{box-sizing:border-box;user-select:none}
body{margin:0;padding:8px;background:transparent;font-family:sans-serif;
display:flex;flex-direction:column;align-items:center;color:#f8fafc}
.hud{width:100%;max-width:520px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px;
background:#0f172a;border:1px solid #1e293b;border-radius:12px 12px 0 0;
padding:10px 14px;font-size:13px;font-weight:600}
.badge{background:#1e293b;padding:4px 10px;border-radius:999px}
.badge span{color:#4ade80;font-weight:700}
.stage{position:relative;width:100%;max-width:520px;aspect-ratio:1/1;
background:#090d16;border:1px solid #1e293b;border-top:none;
border-radius:0 0 12px 12px;overflow:hidden;touch-action:none}
canvas{width:100%;height:100%;display:block;touch-action:none;outline:none}
.over{position:absolute;inset:0;background:rgba(9,13,22,.85);
display:none;flex-direction:column;justify-content:center;align-items:center;
text-align:center;padding:24px;gap:12px}
.over.show{display:flex}
.over h2{margin:0;font-size:28px;color:#f87171}
.final{font-size:20px;font-weight:700;color:#4ade80}
.best-final{font-size:15px;font-weight:600;color:#cbd5e1}
.btn{background:#22c55e;color:#052e16;border:none;border-radius:10px;
padding:12px 24px;font-size:15px;font-weight:700;cursor:pointer}
</style>
</head>
<body>
<div class="hud">
<div class="badge">Placar: <span id="sc">0</span></div>
<div class="badge">Recorde: <span id="hi">0</span></div>
<div class="badge">Fruta: <span id="fr">Maçã</span></div>
<div class="badge">Velocidade: <span id="sp">1.0x</span></div>
</div>
<div class="stage">
<canvas id="cv" width="520" height="520" tabindex="0"></canvas>
<div class="over" id="ov">
<h2>Fim de jogo</h2>
<p>A cobrinha colidiu com o próprio corpo.</p>
<div class="final">Placar final: <span id="fsc">0</span></div>
<div class="best-final">Recorde: <span id="fhi">0</span></div>
<button class="btn" id="rst" type="button">Reiniciar</button>
</div>
</div>
<script>
(()=>{
const cv=document.getElementById("cv"),ctx=cv.getContext("2d");
const scEl=document.getElementById("sc"),hiEl=document.getElementById("hi");
const frEl=document.getElementById("fr"),spEl=document.getElementById("sp");
const ovEl=document.getElementById("ov"),fscEl=document.getElementById("fsc");
const fhiEl=document.getElementById("fhi"),rstBtn=document.getElementById("rst");
const GRID=20,CELL=cv.width/GRID,SWIPE=22;
const INIT_MS=210,MIN_MS=68,DEC=6;
const STORE_KEY="snake_game_best_score_v1";
const FRUITS=[
{name:"Maçã",emoji:"🍎",color:"#ef4444"},
{name:"Banana",emoji:"🍌",color:"#eab308"},
{name:"Uva",emoji:"🍇",color:"#a855f7"},
{name:"Morango",emoji:"🍓",color:"#f43f5e"},
{name:"Laranja",emoji:"🍊",color:"#f97316"},
{name:"Melancia",emoji:"🍉",color:"#10b981"}
];
const KEYS={ArrowUp:{x:0,y:-1},ArrowDown:{x:0,y:1},
ArrowLeft:{x:-1,y:0},ArrowRight:{x:1,y:0}};
function loadBest(){
try{
const v=parseInt(window.localStorage.getItem(STORE_KEY)||"0",10);
return Number.isFinite(v)&&v>0?v:0;
}catch(e){return 0;}
}
function saveBest(v){
try{window.localStorage.setItem(STORE_KEY,String(v));}catch(e){}
}
let snake=[],prev=[],dir={x:1,y:0},q=[];
let fruit=null,fIdx=-1,score=0,best=loadBest(),ms=INIT_MS,last=0,dead=false,pt=null;
function focusGame(){
try{cv.focus({preventScroll:true});}catch(e){try{cv.focus();}catch(_){}}
}
function nextFruit(){
let i=Math.floor(Math.random()*FRUITS.length);
return i===fIdx?(i+1)%FRUITS.length:i;
}
function spawn(){
const occ=new Set(snake.map(s=>s.x+","+s.y)),free=[];
for(let y=0;y<GRID;y++)for(let x=0;x<GRID;x++){
if(!occ.has(x+","+y))free.push({x:x,y:y});
}
if(!free.length)return;
const c=free[Math.floor(Math.random()*free.length)];
fIdx=nextFruit();fruit={x:c.x,y:c.y,type:FRUITS[fIdx]};
frEl.textContent=fruit.type.name;
}
function hud(){
scEl.textContent=""+score;
hiEl.textContent=""+best;
fhiEl.textContent=""+best;
spEl.textContent=(INIT_MS/ms).toFixed(1)+"x";
}
function reset(){
const m=Math.floor(GRID/2);
snake=[{x:m,y:m},{x:m-1,y:m},{x:m-2,y:m}];
prev=snake.map(s=>({x:s.x,y:s.y}));
dir={x:1,y:0};q=[];pt=null;score=0;ms=INIT_MS;last=performance.now();
dead=false;fIdx=-1;ovEl.classList.remove("show");
spawn();hud();focusGame();
}
function pushDir(c){
if(dead||!c)return;
const l=q.length?q[q.length-1]:dir;
if(c.x===l.x&&c.y===l.y)return;
if(c.x===-l.x&&c.y===-l.y)return;
if(q.length<2)q.push(c);
}
function onKeyDown(e){
const k=e.key||e.code;
const c=KEYS[k];
if(!c)return;
if(e.cancelable)e.preventDefault();
pushDir(c);
}
window.addEventListener("keydown",onKeyDown,{passive:false});
document.addEventListener("keydown",onKeyDown,{passive:false});
try{
if(window.parent&&window.parent!==window){
window.parent.addEventListener("keydown",onKeyDown,{passive:false});
}
}catch(e){}
cv.addEventListener("mousedown",focusGame);
window.addEventListener("touchstart",e=>{
if(!e.touches.length||dead)return;
if(e.target&&e.target.closest&&e.target.closest(".btn"))return;
focusGame();
pt={x:e.touches[0].clientX,y:e.touches[0].clientY};
},{passive:true});
window.addEventListener("touchmove",e=>{
if(!pt||dead||!e.touches.length)return;
const x=e.touches[0].clientX,y=e.touches[0].clientY;
const dx=x-pt.x,dy=y-pt.y;
if(Math.hypot(dx,dy)<SWIPE)return;
if(e.cancelable)e.preventDefault();
const c=Math.abs(dx)>Math.abs(dy)?{x:dx>0?1:-1,y:0}:{x:0,y:dy>0?1:-1};
pushDir(c);pt={x:x,y:y};
},{passive:false});
window.addEventListener("touchend",()=>{pt=null;},{passive:true});
window.addEventListener("touchcancel",()=>{pt=null;},{passive:true});
rstBtn.addEventListener
