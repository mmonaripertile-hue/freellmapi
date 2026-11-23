// TIA NASTÁCIA — VISTA DE LADO (perfil virada para a direita). Mesmo traço inflado, mesmas cores e mesma escala do rig de frente.
// Coordenadas = mesmas unidades do rig de frente (chão em y=1792, centro x=625).
(function(G){
const OUT='#17100f',BASE='#D46520',LIGHT='#EAA661',SH='#AC5319',RED='#F22B0F',REDS='#C43D24',REDD='#8F1F0C',TK='#F0BB26',TKL='#FBD568',TKS='#E1B83F',TKD='#C9981A',
 WHT='#FBF7E9',LEG='#1F1F2B',LEGL='#4A4A5E',LEGD='#14141C',GOLD='#F3CD25',GOLDL='#FEF6C7',HAIR='#2D1D14',HAIRL='#584429',BLUSH='#E64A27',FLOOR=1792,
 FAR_SKIN='#B9561C',FAR_LEG='#17171F';
const RAD=Math.PI/180,sin=Math.sin,cos=Math.cos,PI=Math.PI;
const clamp=(v,a,b)=>v<a?a:v>b?b:v,mix=(a,b,t)=>a+(b-a)*t,sstep=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)};
let c,grads={};
function curve(t,p,closed){const n=p.length,g=i=>closed?p[(i+n)%n]:p[clamp(i,0,n-1)];
 for(let i=0;i<(closed?n:n-1);i++){const a=g(i-1),b=g(i),d=g(i+1),e=g(i+2);t.bezierCurveTo(b[0]+(d[0]-a[0])/6,b[1]+(d[1]-a[1])/6,d[0]-(e[0]-b[0])/6,d[1]-(e[1]-b[1])/6,d[0],d[1])}}
function blob(p){const t=new Path2D();t.moveTo(p[0][0],p[0][1]);curve(t,p,true);t.closePath();return t}
function sample(p){const o=[],n=p.length,g=i=>p[clamp(i,0,n-1)];for(let i=0;i<n-1;i++){const a=g(i-1),b=g(i),d=g(i+1),e=g(i+2),
 c1=[b[0]+(d[0]-a[0])/6,b[1]+(d[1]-a[1])/6],c2=[d[0]-(e[0]-b[0])/6,d[1]-(e[1]-b[1])/6];
 for(let k=0;k<8;k++){const u=k/8,v=1-u;o.push([v*v*v*b[0]+3*v*v*u*c1[0]+3*v*u*u*c2[0]+u*u*u*d[0],v*v*v*b[1]+3*v*v*u*c1[1]+3*v*u*u*c2[1]+u*u*u*d[1]])}}o.push(p[n-1]);return o}
function ink(p,w=7,col=OUT,a=1){if(a<=.02)return;const s=sample(p),n=s.length,L=[],R=[];
 for(let i=0;i<n;i++){const A=s[Math.max(i-1,0)],B=s[Math.min(i+1,n-1)];let dx=B[0]-A[0],dy=B[1]-A[1],m=Math.hypot(dx,dy)||1;dx/=m;dy/=m;
  const h=w*.5*Math.pow(sin(PI*(.04+.92*i/(n-1))),.55);L.push([s[i][0]-dy*h,s[i][1]+dx*h]);R.push([s[i][0]+dy*h,s[i][1]-dx*h])}
 c.globalAlpha=a;c.fillStyle=col;c.beginPath();c.moveTo(L[0][0],L[0][1]);for(const q of L)c.lineTo(q[0],q[1]);for(let i=n-1;i>=0;i--)c.lineTo(R[i][0],R[i][1]);c.closePath();c.fill();c.globalAlpha=1}
function soft(x,y,rx,ry,rot,col,a=1){if(!grads[col]){const g=c.createRadialGradient(0,0,0,0,0,1);const m=col.match(/\w\w/g).map(h=>parseInt(h,16)).join(',');
  g.addColorStop(0,`rgba(${m},1)`);g.addColorStop(.55,`rgba(${m},.72)`);g.addColorStop(1,`rgba(${m},0)`);grads[col]=g}
 c.save();c.translate(x,y);c.rotate(rot);c.scale(rx,ry);c.globalAlpha=a;c.fillStyle=grads[col];c.beginPath();c.arc(0,0,1,0,7);c.fill();c.restore()}
function union(ps,fill=BASE,lw=11,out=OUT){c.lineJoin='round';c.lineCap='round';c.strokeStyle=out;c.lineWidth=lw*2;for(const p of ps)c.stroke(p);c.fillStyle=fill;for(const p of ps)c.fill(p)}
function clipTo(ps,fn){const u=new Path2D();for(const p of ps)u.addPath(p);c.save();c.clip(u);fn();c.restore()}
function rim(ps,col=SH){c.save();const u=new Path2D();for(const p of ps)u.addPath(p);c.clip(u);c.lineJoin='round';c.strokeStyle=col;for(const[w,a]of[[46,.18],[26,.24],[12,.32]]){c.globalAlpha=a;c.lineWidth=w;for(const p of ps)c.stroke(p)}c.restore();c.globalAlpha=1}
const ell=(x,y,rx,ry,r=0,n=14)=>{const o=[];for(let i=0;i<n;i++){const a=i/n*2*PI,X=cos(a)*rx,Y=sin(a)*ry;o.push([x+X*cos(r)-Y*sin(r),y+X*sin(r)+Y*cos(r)])}return o};
function ik(h,f,L1,L2,dir){let dx=f[0]-h[0],dy=f[1]-h[1],d=Math.hypot(dx,dy);const m=L1+L2-1;if(d>m){f=[h[0]+dx/d*m,h[1]+dy/d*m];dx=f[0]-h[0];dy=f[1]-h[1];d=m}
 const a=(L1*L1-L2*L2+d*d)/(2*d),hh=Math.sqrt(Math.max(L1*L1-a*a,0)),px=h[0]+dx/d*a,py=h[1]+dy/d*a;return{k:[px-dy/d*hh*dir,py+dx/d*hh*dir],f}}
// segmento assimétrico: wb = lado de trás (esquerda de quem anda pra direita), wf = lado da frente
function seg(a,b,wb,wf,e=1){const dx=b[0]-a[0],dy=b[1]-a[1],m=Math.hypot(dx,dy)||1,ux=dx/m,uy=dy/m,nx=-uy,ny=ux;
 const P=(u,w)=>[a[0]+ux*m*u+nx*w,a[1]+uy*m*u+ny*w];const n=wb.length,pts=[P(-.07,0)];
 for(let i=0;i<n;i++)pts.push(P(i/(n-1)*e,wb[i]));pts.push(P(e+.05,0));for(let i=n-1;i>=0;i--)pts.push(P(i/(n-1)*e,-wf[i]));
 const flip=ny<0||(Math.abs(ny)<1e-6&&nx>0);return{P,pts,path:blob(pts),sgn:1}}
function daisy(x,y,r){for(let i=0;i<6;i++){const a=i/6*2*PI+.3;c.fillStyle=WHT;c.beginPath();c.ellipse(x+cos(a)*r*.68,y+sin(a)*r*.68,r*.42,r*.3,a,0,7);c.fill()}c.fillStyle=GOLD;c.beginPath();c.arc(x,y,r*.36,0,7);c.fill()}
const curl=(x,y,r,ph=0)=>{const o=[];for(let i=0;i<10;i++){const a=i/10*2*PI+ph,R=r*(1+.11*(i%2?1:-1));o.push([x+cos(a)*R,y+sin(a)*R])}return blob(o)};
function curlDetail(x,y,r,col,a=.75){ink([[x-r*.5,y+r*.1],[x-r*.2,y-r*.45],[x+r*.35,y-r*.3],[x+r*.32,y+r*.22],[x-r*.05,y+r*.3]],4,col,a)}

/* ---------- TÊNIS DE PERFIL ---------- */
function shoe(A,pitch,dark){c.save();c.translate(A[0],A[1]-22);c.rotate(pitch);
 const up=blob([[-56,-30],[-30,-52],[12,-48],[40,-24],[82,-4],[126,14],[148,40],[140,60],[-62,60],[-72,18]]);
 const sole=blob([[-74,50],[142,50],[152,68],[138,86],[-62,86],[-78,70]]);
 const tg=blob([[-20,-62],[16,-60],[30,-30],[-6,-30]]);
 union([tg],dark?'#CFC8B2':'#E8E1CC',6);union([up],dark?'#D9D3C3':WHT,9);clipTo([up],()=>{soft(30,10,70,26,0,'#FFFFFF',1);c.fillStyle=TK;c.beginPath();c.moveTo(-40,46);c.quadraticCurveTo(30,8,104,40);c.quadraticCurveTo(40,30,-30,56);c.closePath();c.fill();soft(-40,40,30,20,0,'#D4CEB9',.7)});
 ink([[12,-36],[40,-24]],5);ink([[30,-22],[60,-10]],5);ink([[48,-10],[78,2]],5);ink([[-52,-28],[-28,-44],[8,-42]],4,OUT,.5);
 union([sole],dark?'#D9D3C3':WHT,9);clipTo([sole],()=>{c.fillStyle=TK;c.fillRect(-80,62,230,7);soft(30,78,90,6,0,'#CFC8B2',.9)});c.restore()}

/* ---------- PERNA ---------- */
function leg(H,F,pitch,far){const L=343,g=ik(H,F,L,L,-1),K=g.k,A=g.f;// joelho para a frente (direita)
 const th=seg(H,K,[96,100,86,58],[100,108,96,56]),sh=seg(K,A,[54,88,74,44,30],[46,44,38,32,28],.96);
 const skin=far?FAR_SKIN:BASE,ps=[th.path,sh.path];union(ps,skin,8);if(!far){rim(ps);clipTo(ps,()=>{let q=sh.P(.32,40);soft(q[0],q[1],24,70,0,LIGHT,.75);q=th.P(.82,-30);soft(q[0],q[1],34,40,0,LIGHT,.55);q=sh.P(.5,-18);soft(q[0],q[1],10,60,0,LIGHT,.5)})}
 else clipTo(ps,()=>{let q=sh.P(.32,40);soft(q[0],q[1],24,70,0,'#D46520',.5)});
 ink([sh.P(.1,56),sh.P(.32,70),sh.P(.55,50)],3.5,OUT,.35);ink([th.P(.95,-40),th.P(1.02,-10)],3.5,OUT,.3);
 // short colado até o meio da coxa
 const st=seg(H,th.P(.6,0),[104,106,104],[108,110,108]);shoe([A[0]-8,A[1]+6],pitch,far);if(!far)return{K,A,st};union([st.path],FAR_LEG,10,'#07070B');
 clipTo([st.path],()=>{const q=st.P(.5,0);soft(q[0],q[1],40,80,0,LEGL,far?.12:.28);c.lineCap='butt';c.lineWidth=16;c.strokeStyle=far?'#A8200B':RED;const a=st.P(-.2,6),b=st.P(1.1,6);c.beginPath();c.moveTo(a[0],a[1]);c.lineTo(b[0],b[1]);c.stroke();c.lineCap='round'});
 ink([st.P(.96,-104),st.P(.98,0),st.P(.96,108)],4.5,LEGD,.9);
 return{K,A,st}}

/* ---------- BRAÇO ---------- */
function arm(S,a,bend,far,hold,flex,out){const Lu=232,Lf=228,a1=a*RAD,a2=(a+bend)*RAD;
 const E=[S[0]+sin(a1)*Lu,S[1]+cos(a1)*Lu],W=[E[0]+sin(a2)*Lf,E[1]+cos(a2)*Lf];
 const bi=46+flex*16+sstep(40,140,bend)*12,up=seg(S,E,[52,56,50,38],[48,bi,bi*.88,36]),fo=seg(E,W,[42,46,36,26],[40,44,34,25]);
 const dir=[sin(a2),cos(a2)],F=[W[0]+dir[0]*26,W[1]+dir[1]*26];
 const fist=blob(ell(F[0],F[1],38,35,a2,12)),delt=blob(ell(S[0]+6,S[1]+4,64,58,-a1*.4,14));
 const ps=[up.path,fo.path,fist,delt],skin=far?FAR_SKIN:BASE;
 if(hold==='halter'&&far===false&&out)out.mao=F;
 union(ps,skin,10);
 if(!far){rim(ps);clipTo(ps,()=>{let q=up.P(.45,-bi*.45);soft(q[0],q[1],22,54,-a1,LIGHT,.75);q=fo.P(.3,-14);soft(q[0],q[1],18,52,-a2,LIGHT,.7);soft(S[0]+14,S[1]-10,30,22,0,LIGHT,.65);soft(F[0]-6,F[1]-8,16,14,0,LIGHT,.8)})}
 // dedos fechados
 const d=dir,n=[-d[1],d[0]];for(let k=0;k<3;k++){const o=-14+k*14;ink([[F[0]+d[0]*8+n[0]*o-n[0]*4,F[1]+d[1]*8+n[1]*o-n[1]*4],[F[0]+d[0]*26+n[0]*o,F[1]+d[1]*26+n[1]*o]],3.5,OUT,far?.4:.6)}
 if(!far){ink([up.P(.35,-24),up.P(.55,-30),up.P(.72,-22)],3.5,OUT,.3);ink([fo.P(.1,10),fo.P(.32,16),fo.P(.5,10)],3.5,OUT,.3)}
 return{E,W,F}}

/* ---------- TRONCO / REGATA / SHORT ---------- */
const TORSO=[[674,396],[682,470],[718,530],[768,610],[754,700],[728,790],[732,860],[736,930],[724,1000],[630,1036],[528,1016],[512,940],[538,832],[546,740],[528,630],[548,540],[584,478],[588,396]];
const TANK=[[578,512],[664,514],[714,580],[770,614],[756,700],[730,790],[734,866],[738,938],[524,948],[520,880],[538,830],[546,740],[528,632],[548,550]];
const HIP=[[528,886],[732,888],[744,950],[738,1018],[702,1058],[630,1074],[556,1064],[508,1012],[502,950]];
function body(br){const s=1+br*.012,m=p=>[625+(p[0]-625)*s,p[1]-(p[1]<880?br*4*(880-p[1])/480:0)];
 const tp=blob(TORSO.map(m));union([tp]);rim([tp]);clipTo([tp],()=>{soft(632,450,50,40,0,SH,.6);soft(720,600,46,60,0,LIGHT,.7);soft(552,700,24,90,0,LIGHT,.35)});
 const tk=blob(TANK.map(m));union([tk],TK,9);rim([tk],TKS);clipTo([tk],()=>{soft(700,680,76,90,0,TKL,.6);soft(548,760,30,120,0,TKD,.35);soft(640,880,120,16,0,TKD,.3)});
 ink([[700,700],[716,740],[712,780]].map(m),3.5,TKD,.5);
 for(const r of [[[664,514],[690,550],[714,580]],[[578,512],[562,530],[548,550]]]){const q=r.map(m);c.lineCap='round';c.lineJoin='round';const t=new Path2D();t.moveTo(q[0][0],q[0][1]);curve(t,q,false);c.lineWidth=22;c.strokeStyle=OUT;c.stroke(t);c.lineWidth=12;c.strokeStyle=WHT;c.stroke(t)}
 return m}
function hips(st,bob){const hp=blob(HIP.map(p=>[p[0],p[1]+bob])),ps=[hp,st.path];union(ps,LEG,10,'#07070B');
 for(const p of ps)clipTo([p],()=>{soft(560,990+bob,40,60,0,LEGL,.25);const q=st.P(.5,0);soft(q[0],q[1],40,80,0,LEGL,.28);c.lineCap='round';c.lineJoin='round';c.lineWidth=16;c.strokeStyle=RED;const a=st.P(.0,4),b=st.P(1.2,4);c.beginPath();c.moveTo(626,926+bob);c.quadraticCurveTo(a[0],a[1],b[0],b[1]);c.stroke()});
 ink([st.P(.96,-104),st.P(.98,0),st.P(.96,108)],4.5,LEGD,.9);
 const band=blob([[528,884],[732,886],[736,922],[630,930],[524,920]].map(p=>[p[0],p[1]+bob]));union([band],'#2A2A36',6,'#07070B');clipTo([band],()=>soft(630,896+bob,90,10,0,LEGL,.35))}

/* ---------- CABEÇA DE PERFIL (3/4) ---------- */
const CURLS=[[-110,-60,36,.2],[-140,0,40,.7],[-130,60,38,.3],[-100,100,32,.9],[-150,-110,40,.5],[-190,-60,44,.1],[-206,0,46,.8],[-196,60,44,.4],[-168,110,40,1.2],[-120,142,34,.6],[-78,150,26,.3],[118,-114,16,.5],[142,-100,14,1],[92,-124,14,.2]];
const FACE=[[-96,-104],[10,-140],[110,-124],[152,-72],[162,-16],[160,36],[152,78],[140,110],[118,142],[78,160],[24,154],[-34,128],[-80,88],[-104,24],[-108,-40]];
const SCARF=[[-200,-40],[-218,-122],[-162,-208],[-30,-248],[96,-228],[156,-166],[168,-112],[110,-124],[20,-138],[-70,-120],[-146,-84]];
const DAIS=[[-150,-170],[-80,-206],[-10,-222],[60,-212],[118,-178],[150,-132],[-170,-110],[-118,-128],[-50,-150],[20,-162],[90,-148]];
function head(v,H){c.save();c.translate(H[0],H[1]);c.rotate(v.tilt*RAD);c.scale(.9,.9);
 // cachos da nuca (atrás)
 const cps=CURLS.map(([x,y,r,ph])=>curl(x,y,r,ph));union(cps,HAIR,10);rim(cps,'#160D08');clipTo(cps,()=>{for(const[x,y,r]of CURLS)soft(x-r*.2,y-r*.3,r*.7,r*.55,0,HAIRL,.8)});CURLS.forEach(([x,y,r])=>curlDetail(x,y,r,HAIRL));
 // pescoço já vem do tronco; rosto
 const fp=blob(FACE);union([fp]);rim([fp]);
 clipTo([fp],()=>{soft(70,-70,90,50,0,LIGHT,.95);soft(90,60,40,34,0,LIGHT,.8);soft(-60,40,40,90,0,SH,.6);soft(40,150,70,22,0,SH,.6);soft(64,64,46,30,0,BLUSH,.95)});
 // nariz: botãozinho arrebitado
 const nz=blob([[150,8],[172,22],[180,40],[172,54],[152,56],[146,36]]);union([nz],BASE,7);clipTo([nz],()=>soft(166,32,12,10,0,LIGHT,.9));c.fillStyle='#6B2C0B';c.beginPath();c.ellipse(160,50,6,3.5,-.3,0,7);c.fill();
 // olho (um só, grande)
 const ex=96,ey=-6,rx=24,ry=33,o=clamp(1-v.lid,0,1);
 if(o<.16){const cu=v.happy?-1:1;ink([[ex-rx*1.3,ey+4],[ex,ey+cu*ry*.6],[ex+rx*1.3,ey+4]],9)}
 else{const ryy=ry*(1+v.wide*.14);c.fillStyle='#1C0E07';c.beginPath();c.ellipse(ex+v.lookX,ey,rx*(1+v.wide*.08),ryy*(.16+.84*o),0,0,7);c.fill();
  if(o>.45){c.fillStyle='#fff';c.beginPath();c.arc(ex+v.lookX+rx*.25,ey-ryy*.4,rx*.34,0,7);c.fill();c.beginPath();c.arc(ex+v.lookX-rx*.25,ey+ryy*.36,rx*.14,0,7);c.fill()}
  const tY=ey-ryy*(.2+.8*o);ink([[ex-rx*1.15,tY+6],[ex-rx*.3,tY-4],[ex+rx*.6,tY-3],[ex+rx*1.3,tY+8]],6.5)}
 // sobrancelha fina e arqueada
 c.save();c.translate(96,-56+v.browY);c.rotate(v.browA*RAD);ink([[-30,8],[-10,-6],[14,-8],[34,2]],9,HAIR);c.restore();
 // boca: risquinho de sorriso fechado / bolinha falando (sem batom)
 const mx=128,my=104,op=clamp(v.open,0,1);
 if(op>.08){const r=5+op*13;c.fillStyle='#3A0A05';c.beginPath();c.ellipse(mx,my+2,r*.85,r,0,0,7);c.fill();c.lineWidth=4.5;c.strokeStyle=OUT;c.stroke();if(r>11){c.fillStyle='#C43D24';c.beginPath();c.ellipse(mx,my+2+r*.45,r*.5,r*.35,0,0,7);c.fill()}}
 else if(v.mouth==='o'){c.lineWidth=5;c.strokeStyle=OUT;c.beginPath();c.ellipse(mx,my,7,9,0,0,7);c.stroke()}
 else if(v.mouth==='reto')ink([[mx-20,my+2],[mx+14,my]],5.5);
 else ink([[mx-22,my-2],[mx-6,my+8],[mx+14,my+2],[mx+20,my-8]],5.5);
 // argola de ouro no maxilar
 const ex2=-30,ey2=130;c.save();c.translate(ex2,ey2-36);c.rotate(v.ear);c.translate(-ex2,-(ey2-36));for(const[w,col]of[[23,OUT],[12,GOLD]]){c.lineWidth=w;c.strokeStyle=col;c.beginPath();c.arc(ex2,ey2,35,0,7);c.stroke()}c.lineWidth=4.5;c.strokeStyle=GOLDL;c.beginPath();c.arc(ex2,ey2,35,3.4,4.9);c.stroke();c.restore();
 // lenço vermelho com margaridas
 const sc=blob(SCARF);union([sc],RED,9);rim([sc],REDS);clipTo([sc],()=>{soft(20,-180,110,34,0,'#FF5E3C',.7);soft(30,-124,170,14,0,REDS,.6);DAIS.forEach(([x,y])=>daisy(x,y,14))});
 ink([[-180,-140],[-110,-200],[-30,-226]],5,REDD,.7);
 // laço atrás (nuca)
 c.save();c.translate(-46,-6);c.translate(-150,-120);c.rotate(v.bow*RAD);c.translate(150,120);
 const t1=blob([[-150,-120],[-196,-96],[-236,-50],[-212,-34],[-176,-74]]),t2=blob([[-150,-120],[-178,-76],[-190,-14],[-160,-10],[-150,-70]]),
  l1=blob([[-150,-120],[-196,-160],[-200,-206],[-162,-210],[-140,-166]]),l2=blob([[-150,-120],[-210,-128],[-246,-104],[-234,-72],[-186,-94]]);
 for(const p of[t1,t2,l1,l2])union([p],RED,8);clipTo([l1],()=>daisy(-178,-186,11));clipTo([l2],()=>daisy(-222,-102,11));
 const kn=blob(ell(-150,-120,22,20,.2));union([kn],RED,8);clipTo([kn],()=>soft(-156,-127,14,11,0,'#FF5E3C',.9));c.restore();
 c.restore()}

/* ---------- PERSONAGEM ---------- */
class NastaciaLado{
 constructor(o={}){this.x=o.x??540;this.y=o.y??1740;this.s=o.scale??.72;this.t=0;this.ph=0;this.st={};this.nextBlink=1.1;this.bl=-1;this.rnd=11;this.mao=null}
 rand(){this.rnd=(this.rnd*16807)%2147483647;return this.rnd/2147483647}
 // v: walk(0..1), speed(ciclos/s), curl(0..1 braço da frente), curlFar, hold('halter'), flex, face, open, strain, tilt
 draw(ctx,v,dt){c=ctx;grads={};this.t+=dt;const t=this.t,walk=v.walk||0;this.ph=(this.ph+dt*(v.speed||1.05)*(walk>0?1:0))%1;
  if(t>=this.nextBlink){this.bl=t;this.nextBlink=t+1.8+this.rand()*3}
  const bE=t-this.bl,blink=bE>=0&&bE<.16?sin(bE/.16*PI):0;
  const F={feliz:{browY:-6,browA:-4,mouth:'sorriso',happy:0,wide:0},sorriso:{browY:-8,browA:-6,mouth:'sorriso',happy:1,lid:1},surpreso:{browY:-18,browA:-8,mouth:'o',wide:1},
   esforco:{browY:6,browA:14,mouth:'reto',lid:.35},confiante:{browY:0,browA:0,mouth:'sorriso'},triste:{browY:-2,browA:-14,mouth:'reto',lid:.2}}[v.face||'feliz'];
  const br=sin(t*1.75),ph=this.ph,st=v.strain||0,shk=st?sin(t*55)*2.2*st:0;
  ctx.save();ctx.translate(this.x,this.y);ctx.scale(this.s,this.s);ctx.translate(-625,-FLOOR);
  // sombra
  ctx.save();ctx.globalAlpha=.2;ctx.fillStyle='#000';ctx.beginPath();ctx.ellipse(640,FLOOR+24,260,30,0,0,7);ctx.fill();ctx.restore();
  // ciclo de caminhada (pés na esteira: apoio vai pra trás, balanço volta pra frente)
  const S=300*walk,foot=(p)=>{p=(p%1+1)%1;if(p<.6){const u=p/.6;return{x:mix(S/2,-S/2,u),y:0,pitch:(u>.78?-(u-.78)/.22*.45:0)*walk}}const u=(p-.6)/.4,e=u*u*(3-2*u);return{x:mix(-S/2,S/2,e),y:sin(PI*u)*74*walk,pitch:(-.45*(1-u)+.12*sin(PI*u))*walk}};
  const fN=foot(ph),fF=foot(ph+.5),bob=walk*(-cos(4*PI*ph)*9)+br*1.5,lean=walk*3;
  const Hn=[632,1035+bob],Hf=[612,1030+bob];
  ctx.translate(0,0);
  // braço de trás
  const swing=walk*22*sin(2*PI*ph);
  ctx.save();ctx.translate(shk,bob);arm([602,594],-swing+4+lean,mix(14+walk*12,138,v.curlFar||0),true,null,v.flex||0,null);ctx.restore();
  // perna de trás
  leg(Hf,[618+fF.x,1722-fF.y],fF.pitch,true);
  // tronco
  ctx.save();ctx.translate(shk,bob);ctx.translate(625,1000);ctx.rotate(lean*RAD);ctx.translate(-625,-1000);body(br*.8+.2);ctx.restore();
  // perna da frente + short
  const ln=leg(Hn,[636+fN.x,1722-fN.y],fN.pitch,false);
  hips(ln.st,bob);
  // cabeça
  const ny=br*2.4+walk*sin(4*PI*ph)*2,face=Object.assign({browY:0,browA:0,lid:0,wide:0,happy:0,mouth:'sorriso'},F);
  const lid=Math.max(face.lid||0,blink),open=Math.max(0,v.open||0);
  ctx.save();ctx.translate(shk,bob);ctx.translate(625,1000);ctx.rotate(lean*RAD);ctx.translate(-625,-1000);
  head({tilt:(v.tilt||0)+sin(t*.83+1)*1.2+walk*sin(2*PI*ph)*1.2,lid,happy:face.happy,wide:face.wide,browY:face.browY,browA:face.browA,mouth:face.mouth,open,lookX:v.lookX||0,ear:sin(t*3)*.06+walk*sin(4*PI*ph)*.12,bow:sin(t*2.1)*4+walk*sin(4*PI*ph)*6},[644,300+ny]);
  // braço da frente (por cima de tudo)
  const out={};const r=arm([652,600],swing+4+lean+(v.curl||0)*6,mix(14+walk*12,142,v.curl||0),false,v.hold,v.flex||0,out);
  const M=ctx.getTransform();this.joints={S:M.transformPoint(new DOMPoint(652,600)),E:M.transformPoint(new DOMPoint(r.E[0],r.E[1])),F:M.transformPoint(new DOMPoint(r.F[0],r.F[1])),belly:M.transformPoint(new DOMPoint(712,840))};
  if(v.hold==='halter'){const P=r.F;ctx.save();ctx.translate(P[0],P[1]);for(const[rr,col]of[[78,OUT],[70,'#2B3140']]){ctx.fillStyle=col;ctx.beginPath();ctx.arc(0,0,rr,0,7);ctx.fill()}ctx.fillStyle='#3B4356';ctx.beginPath();ctx.arc(0,0,52,0,7);ctx.fill();ctx.fillStyle='rgba(255,255,255,.16)';ctx.beginPath();ctx.arc(-18,-22,30,PI*.9,PI*1.6);ctx.lineWidth=10;ctx.strokeStyle='rgba(255,255,255,.18)';ctx.stroke();ctx.fillStyle='#8592A8';ctx.beginPath();ctx.arc(0,0,16,0,7);ctx.fill();ctx.restore();
   // mão por cima do halter
   const d=[sin((r.E[0]-r.F[0])?Math.atan2(r.F[0]-r.E[0],r.F[1]-r.E[1]):0),0];ctx.save();const fist=blob(ell(P[0]-4,P[1]-2,30,28,0,12));union([fist],BASE,10);clipTo([fist],()=>soft(P[0]-10,P[1]-10,14,12,0,LIGHT,.8));ink([[P[0]-18,P[1]-6],[P[0]+14,P[1]-6]],3.5,OUT,.6);ink([[P[0]-18,P[1]+6],[P[0]+14,P[1]+6]],3.5,OUT,.6);ctx.restore()}
  ctx.restore();ctx.restore()}
}
G.NastaciaLado=NastaciaLado;
})(typeof window!=='undefined'?window:globalThis);
