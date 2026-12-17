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
.hud{width:100%;max-width:520px;display:flex;justify-content:space-between;
background:#0f172a;border:1px solid #1e293b;border-radius:12px 12px 0 0;
padding:10px 16px;font-size:14px;font-weight:600}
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
.btn{background:#22c55e;color:#052e16;border:none;border-radius:10px;
padding:12px 24px;font-size:15px;font-weight:700;cursor:pointer}
</style>
</head>
<body>
<div class="hud">
<div class="badge">Placar: <span id="sc">0</span></div>
<div class="badge">Fruta: <span id="fr">Maçã</span></div>
<div class="badge">Velocidade: <span id="sp">1.0x</span></div>
</div>
<div class="stage">
<canvas id="cv" width="520" height="520" tabindex="0"></canvas>
<div class="over" id="ov">
<h2>Fim de jogo</h2>
<p>A cobrinha colidiu com o próprio corpo.</p>
<div class="final">Placar final: <span id="fsc">0</span></div>
<button class="btn" id="rst" type="button">Reiniciar</button>
</div>
</div>
<script>
(()=>{
const cv=document.getElementById("cv"),ctx=cv.getContext("2d");
const scEl=document.getElementById("sc"),frEl=document.getElementById("fr");
const spEl=document.getElementById("sp"),ovEl=document.getElementById("ov");
const fscEl=document.getElementById("fsc"),rstBtn=document.getElementById("rst");
const GRID=20,CELL=cv.width/GRID,SWIPE=22;
const INIT_MS=210,MIN_MS=68,DEC=6;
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
let snake=[],prev=[],dir={x:1,y:0},q=[];
let fruit=null,fIdx=-1,score=0,ms=INIT_MS,last=0,dead=false,pt=null;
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
rstBtn.addEventListener("click",reset);
function step(){
prev=snake.map(s=>({x:s.x,y:s.y}));
if(q.length)dir=q.shift();
const nx=(snake[0].x+dir.x+GRID)%GRID;
const ny=(snake[0].y+dir.y+GRID)%GRID;
const h={x:nx,y:ny};
const eat=fruit&&h.x===fruit.x&&h.y===fruit.y;
const body=eat?snake:snake.slice(0,-1);
if(body.some(s=>s.x===h.x&&s.y===h.y)){
dead=true;fscEl.textContent=""+score;ovEl.classList.add("show");return;
}
snake.unshift(h);
if(eat){score+=1;ms=Math.max(MIN_MS,ms-DEC);spawn();hud();}
else{snake.pop();}
while(prev.length<snake.length){
const tail=prev[prev.length-1];
prev.push({x:tail.x,y:tail.y});
}
prev.length=snake.length;
}
function interp(a){
return snake.map((c,i)=>{
const p=prev[i]||c;let dx=c.x-p.x,dy=c.y-p.y;
if(Math.abs(dx)>1)dx=0;if(Math.abs(dy)>1)dy=0;
return{x:(p.x+dx*a+.5)*CELL,y:(p.y+dy*a+.5)*CELL};
});
}
function runs(pts){
const out=[];let cur=[];
for(let i=0;i<pts.length;i++){
if(i>0&&Math.hypot(pts[i].x-pts[i-1].x,pts[i].y-pts[i-1].y)>CELL*1.8){
if(cur.length)out.push(cur.splice(0));
}
cur.push(pts[i]);
}
if(cur.length)out.push(cur);
return out;
}
function drawGrid(){
ctx.strokeStyle="rgba(148,163,184,.06)";ctx.lineWidth=1;
for(let i=1;i<GRID;i++){
const p=i*CELL;
ctx.beginPath();ctx.moveTo(p,0);ctx.lineTo(p,cv.height);ctx.stroke();
ctx.beginPath();ctx.moveTo(0,p);ctx.lineTo(cv.width,p);ctx.stroke();
}
}
function drawFruit(){
if(!fruit)return;
const cx=(fruit.x+.5)*CELL,cy=(fruit.y+.5)*CELL;
ctx.save();
ctx.fillStyle=fruit.type.color+"99";
ctx.beginPath();ctx.arc(cx,cy,CELL*.46,0,Math.PI*2);ctx.fill();
ctx.strokeStyle=fruit.type.color;
ctx.lineWidth=2;
ctx.stroke();
ctx.shadowColor=fruit.type.color;
ctx.shadowBlur=10;
ctx.font=Math.floor(CELL*.76)+"px sans-serif";
ctx.textAlign="center";ctx.textBaseline="middle";
ctx.fillText(fruit.type.emoji,cx,cy+1);
ctx.restore();
}
function drawSnake(a){
if(!snake.length)return;
const pts=interp(a),rs=runs(pts),r0=CELL*.42;
ctx.save();ctx.lineCap="round";ctx.lineJoin="round";
for(const r of rs){
if(r.length===1){
ctx.fillStyle="#22c55e";ctx.beginPath();
ctx.arc(r[0].x,r[0].y,r0*.85,0,Math.PI*2);ctx.fill();continue;
}
for(let i=0;i<r.length-1;i++){
const t=i/Math.max(1,snake.length-1);
ctx.strokeStyle=i===0?"#4ade80":"#22c55e";
ctx.lineWidth=r0*(1-t*.45)*2;
ctx.beginPath();ctx.moveTo(r[i].x,r[i].y);ctx.lineTo(r[i+1].x,r[i+1].y);ctx.stroke();
}
}
const h=pts[0],hr=r0*1.06;
ctx.fillStyle="#4ade80";ctx.beginPath();
ctx.arc(h.x,h.y,hr,0,Math.PI*2);ctx.fill();
const ang=Math.atan2(dir.y,dir.x),f=hr*.36,s=hr*.46;
const ex1=h.x+Math.cos(ang)*f-Math.sin(ang)*s,ey1=h.y+Math.sin(ang)*f+Math.cos(ang)*s;
const ex2=h.x+Math.cos(ang)*f+Math.sin(ang)*s,ey2=h.y+Math.sin(ang)*f-Math.cos(ang)*s;
ctx.fillStyle="#ffffff";ctx.beginPath();
ctx.arc(ex1,ey1,3.2,0,Math.PI*2);ctx.arc(ex2,ey2,3.2,0,Math.PI*2);ctx.fill();
ctx.fillStyle="#052e16";ctx.beginPath();
ctx.arc(ex1+Math.cos(ang)*.9,ey1+Math.sin(ang)*.9,1.7,0,Math.PI*2);
ctx.arc(ex2+Math.cos(ang)*.9,ey2+Math.sin(ang)*.9,1.7,0,Math.PI*2);
ctx.fill();ctx.restore();
}
function render(a){
ctx.clearRect(0,0,cv.width,cv.height);
drawGrid();drawSnake(a);drawFruit();
}
function loop(now){
if(!dead&&now-last>=ms){last=now;step();}
const a=dead?1:Math.min(1,Math.max(0,(now-last)/ms));
render(a);requestAnimationFrame(loop);
}
reset();requestAnimationFrame(loop);
})();
</script>
</body>
</html>"""

B64 = base64.b64encode(GAME_HTML.encode("utf-8")).decode("ascii")
components.html(base64.b64decode(B64).decode("utf-8"), height=620, scrolling=False)
