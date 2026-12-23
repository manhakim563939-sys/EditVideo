// helpers shared by the skit motion graphics; every time below is a source-footage second unless noted
const P=window.PLAN,E=P.seg.end,tl=gsap.timeline({paused:true}),root=document.getElementById("root");
const $=q=>document.querySelector(q);
const O=t=>{for(const [a,b,s,o] of P.map)if(t<b)return o+(t-a)/s;return E+t-P.map[P.map.length-1][1]};
// time in the source voice -> output time (clips whose voice is played early)
const V=t=>{for(const [a,b,l,o] of P.voice||[])if(t>=a&&t<b)return o+t-l;return O(t)};
const win=T=>P.win[Math.min(P.win.length-1,Math.max(0,Math.round(T*30)))];
const at=(x,y,T)=>{const w=win(T);return [(x-w[1])*w[0],(y-w[2])*w[0]]};
const small={scale:.2,opacity:0},big={scale:2.4,opacity:0},up={y:260,scale:.6,opacity:0};
// a,b are output times here
const show=(q,a,b,from,d=.2,ease="back.out(2.4)")=>{tl.set(q,{visibility:"visible"},a);
  if(from)tl.fromTo(q,from,{x:0,y:0,scale:1,opacity:1,rotation:from.rot||0,duration:d,ease},a);
  if(b!=null)tl.set(q,{visibility:"hidden"},b)};
let nw=0;
function word(txt,a,b,o={}){const e=document.createElement("div");e.id="wd"+nw++;e.className="w h";e.style.top=(o.y||1400)+"px";e.style.left=(o.x||0)+"px";
  const s=document.createElement("span");s.id=e.id+"s";s.textContent=txt;s.style.fontSize=(o.size||180)+"px";s.style.color=o.color||"#ffe14d";
  e.appendChild(s);root.appendChild(e);tl.set("#"+e.id,{visibility:"visible"},a).set("#"+e.id,{visibility:"hidden"},b);
  const f=o.from||small;tl.fromTo("#"+s.id,f,{x:0,y:0,scale:1,opacity:1,rotation:o.rot||0,duration:o.d||.17,ease:f===big?"power3.out":"back.out(2.4)"},a);
  if(o.shake)tl.fromTo("#"+e.id,{x:-7},{x:7,duration:.05,repeat:Math.floor((b-a)/.05)-1,yoyo:true,ease:"none"},a);
  if(o.grow)tl.to("#"+s.id,{scale:1.18,duration:b-a-.2,ease:"none"},a+.18);return s.id}
const count=(q,a,d,v0,v1,fmt,ease="power2.in")=>{const c={set v(x){this._=x;$(q).textContent=fmt(x)},get v(){return this._||0}};
  tl.fromTo(c,{v:v0},{v:v1,duration:d,ease},a)};
const cx=document.getElementById("fx").getContext("2d");
const rnd=i=>{const s=Math.sin(i*127.1+3.7)*43758.5453;return s-Math.floor(s)};
function star(x,y,r,a=1){cx.save();cx.translate(x,y);cx.globalAlpha=a;cx.fillStyle="#fffbe0";cx.shadowColor="#ffd84a";cx.shadowBlur=24;cx.beginPath();
  for(let i=0;i<8;i++){const q=i*Math.PI/4,k=i%2?r*.2:r;cx.lineTo(k*Math.sin(q),-k*Math.cos(q))}cx.fill();cx.restore()}
function sparkles(T,a,b,px,py,R,n){if(T<a||T>=b)return;for(let i=0;i<n;i++){const u=((T-a)*1.3+rnd(i))%1,q=rnd(i+5)*6.283,k=R*(.35+.65*rnd(i+11));
  star(px+k*Math.cos(q),py+k*Math.sin(q),(24+40*rnd(i+2))*Math.sin(u*Math.PI))}}
function rain(T,a,b){if(T<a||T>=b)return;cx.save();cx.lineWidth=4;cx.lineCap="round";const g=Math.min(1,(T-a)/.3);
  for(let i=0;i<120;i++){const v=1700+900*rnd(i),y=(rnd(i+7)*2200+T*v)%2200-140,x=rnd(i+3)*1200-60-y*.06;
    cx.strokeStyle=`rgba(190,215,255,${g*(.22+.3*rnd(i+9))})`;cx.beginPath();cx.moveTo(x,y);cx.lineTo(x-5,y+75+50*rnd(i+1));cx.stroke()}cx.restore()}
function start(draw){const clock={_:0,set t(v){this._=v;cx.clearRect(0,0,1080,1920);draw(v)},get t(){return this._}};
  tl.fromTo(clock,{t:0},{t:P.total,duration:P.total,ease:"none"},0);
  window.__timelines=window.__timelines||{};window.__timelines["main"]=tl;tl.seek(0)}
