// ===== CENA: Cardio depois da musculação — Tia Nastácia (formato 3D explica corpo, fundo azul) =====
(function(){
const ff=new FontFace('Rubik',Uint8Array.from(atob(window.FONT64),c=>c.charCodeAt(0)).buffer,{weight:'300 900'});
document.fonts.add(ff);ff.load();
const SC=.72,AY=1740,PI=Math.PI;
const clamp=(v,a,b)=>v<a?a:v>b?b:v,mix=(a,b,t)=>a+(b-a)*t,ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x)};
const backOut=x=>{x=clamp(x,0,1);const c1=1.9,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2)};
const popIn=(t,t0,t1,d=.28)=>{if(t<t0)return 0;const a=backOut((t-t0)/d);if(t1==null||t<t1-.16)return a;return a*ease((t1-t)/.16)};
const A=()=>window.A[0];
const B=(rx,ry)=>[A().x+(rx-625)*SC,AY+(ry-1792)*SC];
// ---------- linha do tempo ----------
const SCN=[
 {t:0,    n:'hook',   z:[2.7,1.0],  fy:960, tread:1, side:1},
 {t:4.05, n:'porque', z:[1.5,1.6],  fy:700},
 {t:5.3,  n:'lift',   z:[1,1.06],   fy:930},
 {t:8.82, n:'pods',   z:[2.0,2.2],  fy:1330},
 {t:14.9, n:'card1',  z:[1,1.03],   fy:960},
 {t:18.55,n:'tread2', z:[1,1.05],   fy:960, tread:1, side:1},
 {t:21.15,n:'metade', z:[1.0,1.08], fy:930, side:1},
 {t:24.66,n:'card2',  z:[1,1.03],   fy:960},
 {t:29.8, n:'curl',   z:[1.15,1.25],fy:980, side:1},
 {t:33.55,n:'card3',  z:[1,1.03],   fy:960},
 {t:37.0, n:'tread3', z:[1,1.06],   fy:960, tread:1, side:1},
 {t:43.1, n:'card4',  z:[1,1.03],   fy:960},
 {t:50.2, n:'aquece', z:[1.08,1.14],fy:900},
 {t:53.0, n:'mexe',   z:[1,1.04],   fy:930},
 {t:57.85,n:'card5',  z:[1,1.03],   fy:960},
 {t:65.2, n:'final1', z:[1.15,1.22],fy:980, side:1},
 {t:68.55,n:'tread4', z:[1,1.05],   fy:960, tread:1, side:1},
 {t:70.2, n:'outro',  z:[1.35,1.45],fy:820},
 {t:73.58,n:'cta',    z:[1,1.05],   fy:930},
 {t:999}];
const WALK=[[53.05,54.35]];
function scene(t){for(let i=0;i<SCN.length-1;i++)if(t>=SCN[i].t&&t<SCN[i+1].t)return Object.assign({i,t1:SCN[i+1].t},SCN[i]);return SCN[SCN.length-2]}
let wasWalk=false,CAM={z:1,fy:960,fx:540};
// ---------- pílulas (topo) ----------
const COL={laranja:['#FFA24C','#F27D16'],azul:['#2C5FD6','#0F3A9C'],verde:['#3DD07A','#17A653'],vermelho:['#FF5D6C','#E5283C'],amarelo:['#FFD84A','#F2B705']};
const PILLS=[
 ['CARDIO DEPOIS DA MUSCULAÇÃO','laranja',0.05,2.6],
 ['USA MAIS GORDURA','laranja',2.98,4.05],
 ['LEVANTA PESO','azul',6.06,8.82],
 ['GLICOGÊNIO','azul',8.82,9.82],
 ['O AÇÚCAR DO MÚSCULO','verde',9.82,13.16],
 ['CAI MAIS DE 1/3','vermelho',13.16,14.9],
 ['MESMO ESTOQUE','azul',16.02,17.2],
 ['GANHA QUEM CHEGA PRIMEIRO','laranja',17.2,18.55],
 ['MEIA HORA DE ESTEIRA','laranja',19.52,21.15],
 ['ESTOQUE PELA METADE','vermelho',22.46,23.68],
 ['LEVANTA MENOS','vermelho',23.68,24.66],
 ['GASTA A BATERIA','verde',25.3,27.72],
 ['SEM BATERIA','vermelho',27.72,28.58],
 ['LIGAÇÃO IMPORTANTE','laranja',28.58,29.8],
 ['MUSCULAÇÃO','azul',31.14,32.9],
 ['ADRENALINA','vermelho',32.9,33.55],
 ['TIRA A GORDURA','laranja',34.04,36.04],
 ['JOGA NO SANGUE','vermelho',36.04,37.0],
 ['SOBE NA ESTEIRA','laranja',38.4,43.1],
 ['ESTUDO','azul',43.58,47.1],
 ['QUEIMOU MAIS GORDURA','verde',47.1,50.2],
 ['AQUECE 5 MINUTOS','verde',50.52,53.0],
 ['CAMINHADA LEVE','verde',53.44,54.82],
 ['POLICHINELOS','laranja',54.82,55.92],
 ['CORPO PRONTO','verde',55.92,57.85],
 ['PERDER GORDURA','laranja',58.34,61.06],
 ['DÉFICIT CALÓRICO','vermelho',61.06,62.98],
 ['GASTAR MAIS DO QUE COME','verde',62.98,65.2],
 ['① MUSCULAÇÃO','azul',66.0,70.2],
 ['ME SIGA','amarelo',74.0,78.9]];
const PILLS2=[['② CARDIO LEVE','laranja',68.92,70.2],['1 EXERCÍCIO POR DIA','verde',74.8,78.9]];
function rr(x,a,b,w,h,r){x.beginPath();x.moveTo(a+r,b);x.arcTo(a+w,b,a+w,b+h,r);x.arcTo(a+w,b+h,a,b+h,r);x.arcTo(a,b+h,a,b,r);x.arcTo(a,b,a+w,b,r);x.closePath()}
function pill(x,t,txt,col,t0,t1,cy,big=1){const s=popIn(t,t0,t1);if(s<=0)return;const C=COL[col];let num=null;if(/^[①②]/.test(txt)){num=txt[0]==='①'?'1':'2';txt=txt.slice(2)}
 x.save();x.translate(540,cy);x.scale(s*big,s*big);x.font='800 46px Rubik';const tw=x.measureText(txt).width,nw=num?58:0,w=tw+68+nw,h=75;
 x.shadowColor='rgba(5,20,70,.35)';x.shadowBlur=18;x.shadowOffsetY=6;const g=x.createLinearGradient(0,-h/2,0,h/2);g.addColorStop(0,C[0]);g.addColorStop(1,C[1]);
 rr(x,-w/2,-h/2,w,h,h/2);x.fillStyle=g;x.fill();x.shadowColor='transparent';x.lineWidth=4;x.strokeStyle='rgba(255,255,255,.9)';x.stroke();
 x.fillStyle='rgba(255,255,255,.22)';rr(x,-w/2+10,-h/2+6,w-20,h*.36,h*.18);x.fill();
 if(num){x.fillStyle='#fff';x.beginPath();x.arc(-w/2+34+12,0,22,0,7);x.fill();x.fillStyle=C[1];x.font='800 32px Rubik';x.textAlign='center';x.fillText(num,-w/2+46,11);x.font='800 46px Rubik'}
 x.textAlign='center';x.fillStyle=col==='amarelo'?'#3A2A00':'#fff';x.shadowColor='rgba(0,0,0,.18)';x.shadowOffsetY=2;x.fillText(txt,nw/2,16);x.restore()}
// ---------- legenda (uma palavra por vez) ----------
function caption(x,t){const c=window.CAPS.find(c=>t>=c[0]&&t<c[1]);if(!c)return;x.save();x.font='700 70px Rubik';const tw=x.measureText(c[2]).width,w=tw+52,h=92,cx=540,cy=1400;
 rr(x,cx-w/2,cy-h/2,w,h,18);x.fillStyle='rgba(255,255,255,.9)';x.fill();x.fillStyle=c[3]?'#DC7F12':'#1F2329';x.textAlign='center';x.fillText(c[2],cx,cy+25);x.restore()}
// ---------- fundo azul ----------
function fundo(x,t,w,h){
 const S=scene(t),a=A();
 // caminhada controlada (esteira): a câmera acompanha a Tia
 const walking=WALK.some(([p,q])=>t>=p&&t<q);
 if(walking){a.tx=a.x+600;a.spd=230;wasWalk=true}else if(wasWalk){a.tx=a.x+a.vx*.1;wasWalk=false}
 const u=ease((t-S.t)/Math.max(.5,S.t1-S.t));CAM.z=mix(S.z[0],S.z[1],u);CAM.fy=S.fy;CAM.fx=a.x;
 if(S.n==='hook'){const k=t<1.9?(t/1.9)*.12:.12+.88*ease((t-1.9)/.75);CAM.z=mix(2.7,1.0,k);CAM.fy=mix(1090,960,k);CAM.fx=a.x+mix(70,0,k)}
 // troca de vista: de lado esconde a Tia de frente
 if(S.side){a.popS=0;a.popT=0;a.popV=0}else if(a.popT===0){a.popS=1;a.popT=1;a.popV=0}
 x.setTransform(1,0,0,1,0,0);x.translate(540,960);x.scale(CAM.z,CAM.z);x.translate(-CAM.fx,-CAM.fy);
 const L=CAM.fx-700/CAM.z-400,R=CAM.fx+700/CAM.z+400,T=CAM.fy-1100/CAM.z,Bt=CAM.fy+1100/CAM.z,HZ=1490;
 let g=x.createLinearGradient(0,0,0,HZ);g.addColorStop(0,'#2C6BE1');g.addColorStop(1,'#1E52B4');x.fillStyle='#2C6BE1';x.fillRect(L,T,R-L,Math.max(0,0-T)+2);x.fillStyle=g;x.fillRect(L,Math.max(T,0),R-L,HZ-Math.max(T,0));
 const fl=x.createRadialGradient(CAM.fx,1700,60,CAM.fx,1700,820);fl.addColorStop(0,'#1F55B9');fl.addColorStop(1,'#1C4EAF');x.fillStyle=fl;x.fillRect(L,HZ,R-L,Bt-HZ);
 x.fillStyle='rgba(120,170,255,.35)';x.fillRect(L,HZ-3,R-L,7);x.fillStyle='rgba(10,30,90,.25)';x.fillRect(L,HZ+4,R-L,10);
 // sombra macia sob a Tia
 const sh=x.createRadialGradient(0,0,0,0,0,1);sh.addColorStop(0,'rgba(8,24,80,.55)');sh.addColorStop(.6,'rgba(8,24,80,.28)');sh.addColorStop(1,'rgba(8,24,80,0)');
 x.save();x.translate(a.x,AY+12);x.scale(470,105);x.fillStyle=sh;x.beginPath();x.arc(0,0,1,0,7);x.fill();x.restore();
 if(S.side){if(!SL)SL=new NastaciaLado({x:a.x-60,y:AY,scale:SC});SL.x=a.x-60;if(S.tread)treadSide(x,t);SL.draw(x,sideState(t,S),1/30)}
}
// ---------- esteira (vista de frente) ----------
function treadBack(x,t){const c=A().x;x.save();x.lineJoin='round';x.lineCap='round';
 // colunas e corrimãos atrás da Tia
 for(const s of [-1,1]){x.strokeStyle='#152A63';x.lineWidth=30;x.beginPath();x.moveTo(c+s*265,1700);x.lineTo(c+s*250,1130);x.lineTo(c+s*160,1080);x.stroke();
  x.strokeStyle='#B8CDF2';x.lineWidth=18;x.stroke()}
 // painel
 rr(x,c-175,1010,350,95,22);x.fillStyle='#152A63';x.fill();rr(x,c-160,1022,320,70,16);x.fillStyle='#2B4A97';x.fill();rr(x,c-120,1032,240,48,10);x.fillStyle='#5FD0FF';x.fill();
 x.fillStyle='#0D2A6B';x.font='800 30px Rubik';x.textAlign='center';x.fillText('8.0 km/h',c,1067);
 // base / lona
 rr(x,c-330,1688,660,96,28);x.fillStyle='#152A63';x.fill();rr(x,c-300,1696,600,66,18);x.fillStyle='#22305A';x.fill();
 x.save();rr(x,c-300,1696,600,66,18);x.clip();x.strokeStyle='rgba(160,190,255,.35)';x.lineWidth=4;const ph=(t*1.4)%1;for(let k=0;k<5;k++){const y=1696+((k+ph)/5)*66;x.beginPath();x.moveTo(c-300,y);x.lineTo(c+300,y);x.stroke()}x.restore();
 rr(x,c-340,1772,680,36,18);x.fillStyle='#0F1F4D';x.fill();x.restore()}
// ---------- ícones ----------
function txt(x,s,X,Y,size,col,al='center',wt=800){x.font=`${wt} ${size}px Rubik`;x.textAlign=al;x.fillStyle=col;x.fillText(s,X,Y)}
function cube(x,X,Y,s,a=1){x.save();x.globalAlpha*=a;rr(x,X-s/2,Y-s/2,s,s,s*.18);x.fillStyle='#FFFFFF';x.fill();x.lineWidth=3;x.strokeStyle='#9DB7D9';x.stroke();x.fillStyle='rgba(157,183,217,.45)';rr(x,X-s/2+3,Y+s*.12,s-6,s*.3,s*.1);x.fill();x.restore()}
function dumbbellIcon(x,X,Y,s){x.save();x.translate(X,Y);x.scale(s,s);x.fillStyle='#2B3140';rr(x,-60,-6,120,12,6);x.fill();for(const k of[-1,1]){rr(x,k*52-9,-30,18,60,7);x.fill();rr(x,k*36-7,-22,14,44,6);x.fill()}x.restore()}
function shoeIcon(x,X,Y,s){x.save();x.translate(X,Y);x.scale(s,s);x.lineJoin='round';x.beginPath();x.moveTo(-60,10);x.quadraticCurveTo(-58,-24,-30,-26);x.lineTo(-6,-6);x.quadraticCurveTo(30,0,58,8);x.quadraticCurveTo(66,18,58,24);x.lineTo(-58,24);x.closePath();x.fillStyle='#F27D16';x.fill();x.lineWidth=5;x.strokeStyle='#1E2433';x.stroke();x.fillStyle='#fff';rr(x,-62,16,124,12,6);x.fill();x.stroke();x.strokeStyle='#fff';x.lineWidth=4;for(let k=0;k<3;k++){x.beginPath();x.moveTo(-30+k*10,-18+k*5);x.lineTo(-18+k*10,-22+k*5);x.stroke()}x.restore()}
function bikeIcon(x,X,Y,s,col='#F27D16'){x.save();x.translate(X,Y);x.scale(s,s);x.lineWidth=6;x.strokeStyle='#1E2433';for(const k of[-1,1]){x.beginPath();x.arc(k*28,8,20,0,7);x.stroke()}x.strokeStyle=col;x.beginPath();x.moveTo(-28,8);x.lineTo(-6,-16);x.lineTo(20,-16);x.lineTo(28,8);x.moveTo(-6,-16);x.lineTo(2,8);x.lineTo(20,-16);x.moveTo(-10,-22);x.lineTo(0,-22);x.moveTo(20,-16);x.lineTo(18,-26);x.lineTo(26,-26);x.stroke();x.restore()}
function flameIcon(x,X,Y,s,t){x.save();x.translate(X,Y);x.scale(s*(1+.06*Math.sin(t*18)),s*(1+.08*Math.sin(t*14+1)));const f=(c,k)=>{x.beginPath();x.moveTo(0,-46*k);x.bezierCurveTo(26*k,-20*k,30*k,6*k,22*k,22*k);x.quadraticCurveTo(0,40*k,-22*k,22*k);x.bezierCurveTo(-30*k,6*k,-16*k,-12*k,-6*k,-18*k);x.quadraticCurveTo(-4*k,-30*k,0,-46*k);x.fillStyle=c;x.fill()};
 x.lineWidth=5;x.strokeStyle='#7A1E06';f('#FF5A1F',1);x.stroke();f('#FFB020',.7);f('#FFE88A',.38);x.restore()}
function burgerIcon(x,X,Y,s){x.save();x.translate(X,Y);x.scale(s,s);x.lineWidth=4;x.strokeStyle='#1E2433';x.beginPath();x.ellipse(0,-10,34,20,0,PI,0);x.closePath();x.fillStyle='#F2A93B';x.fill();x.stroke();x.fillStyle='#4CB050';rr(x,-36,-10,72,8,4);x.fill();x.fillStyle='#7A3E1D';rr(x,-34,-2,68,12,6);x.fill();x.stroke();x.fillStyle='#F2A93B';rr(x,-32,10,64,12,6);x.fill();x.stroke();x.restore()}
function checkIcon(x,X,Y,r,ok=true){x.save();x.translate(X,Y);x.beginPath();x.arc(0,0,r,0,7);x.fillStyle=ok?'#22B35E':'#E5283C';x.fill();x.lineWidth=5;x.strokeStyle='#fff';x.stroke();x.lineWidth=r*.22;x.lineCap='round';x.lineJoin='round';x.beginPath();if(ok){x.moveTo(-r*.45,0);x.lineTo(-r*.1,r*.35);x.lineTo(r*.5,-r*.35)}else{x.moveTo(-r*.38,-r*.38);x.lineTo(r*.38,r*.38);x.moveTo(r*.38,-r*.38);x.lineTo(-r*.38,r*.38)}x.stroke();x.restore()}
function bolt(x,X,Y,s,rot=0){x.save();x.translate(X,Y);x.rotate(rot);x.scale(s,s);x.beginPath();x.moveTo(6,-40);x.lineTo(-18,6);x.lineTo(0,6);x.lineTo(-8,40);x.lineTo(20,-8);x.lineTo(2,-8);x.closePath();x.fillStyle='#FFD84A';x.fill();x.lineWidth=5;x.strokeStyle='#7A4A00';x.stroke();x.restore()}
function sparkle(x,X,Y,s,a){x.save();x.globalAlpha*=a;x.translate(X,Y);x.scale(s,s);x.beginPath();for(let i=0;i<8;i++){const r=i%2?9:30,an=i*PI/4;x.lineTo(Math.cos(an)*r,Math.sin(an)*r)}x.closePath();x.fillStyle='#FFF6C2';x.fill();x.restore()}
function timer(x,X,Y,s,frac,label,col){x.save();x.translate(X,Y);x.scale(s,s);x.shadowColor='rgba(5,20,70,.3)';x.shadowBlur=12;x.beginPath();x.arc(0,0,78,0,7);x.fillStyle='#fff';x.fill();x.shadowColor='transparent';
 x.lineWidth=11;x.strokeStyle='#DCE5F5';x.beginPath();x.arc(0,0,66,0,7);x.stroke();x.strokeStyle=col;x.lineCap='round';x.beginPath();x.arc(0,0,66,-PI/2,-PI/2+2*PI*clamp(frac,0.001,1));x.stroke();txt(x,label,0,11,32,'#1E2433');x.restore()}
function bar(x,t,t0,t1,cy,label,frac,col){const s=popIn(t,t0,t1);if(s<=0)return;x.save();x.translate(540,cy);x.scale(s,s);const w=500,h=54;x.shadowColor='rgba(5,20,70,.3)';x.shadowBlur=10;rr(x,-w/2,-h/2,w,h,h/2);x.fillStyle='#fff';x.fill();x.shadowColor='transparent';x.lineWidth=5;x.strokeStyle='#1E2433';x.stroke();
 x.save();rr(x,-w/2+6,-h/2+6,w-12,h-12,(h-12)/2);x.clip();x.fillStyle=col;x.fillRect(-w/2+6,-h/2+6,(w-12)*clamp(frac,0,1),h-12);x.fillStyle='rgba(255,255,255,.3)';x.fillRect(-w/2+6,-h/2+6,(w-12)*clamp(frac,0,1),(h-12)*.4);x.restore();
 txt(x,label,0,11,30,'#1E2433');x.restore()}
// ---------- cartão segurado em frente ao corpo ----------
const CW=700,CH=470;
function card(x,t,t0,t1,draw){const s=popIn(t,t0,t1,.32);if(s<=0)return;const c=A();const X=c.x,Y=1040;x.save();x.translate(X,Y);x.scale(s*1.1,s*1.1);x.rotate((1-Math.min(1,(t-t0)/.3))*-.06);
 x.shadowColor='rgba(5,20,70,.4)';x.shadowBlur=26;x.shadowOffsetY=10;rr(x,-CW/2,-CH/2,CW,CH,26);x.fillStyle='#FFFFFF';x.fill();x.shadowColor='transparent';x.lineWidth=7;x.strokeStyle='#1E2433';x.stroke();
 x.translate(-CW/2,-CH/2);x.save();rr(x,4,4,CW-8,CH-8,22);x.clip();draw(x,t);x.restore();x.restore();
}
function card1(x,t){ // glicogênio dividido entre musculação e cardio
 txt(x,'GLICOGÊNIO',350,58,34,'#1E2433');const bx=255,by=78;rr(x,bx,by,190,140,22);x.fillStyle='#D6ECFF';x.fill();x.lineWidth=6;x.strokeStyle='#1E2433';x.stroke();
 const empt=t>17.3?clamp((t-17.3)/1.0,0,1):0;let k=0;for(let r=0;r<3;r++)for(let c=0;c<5;c++){const vis=k/15>=empt;if(vis)cube(x,bx+30+c*33,by+36+r*36,28);k++}
 x.lineCap='round';x.lineJoin='round';const P=new Path2D();P.moveTo(350,218);P.lineTo(350,268);P.moveTo(110,330);P.lineTo(110,268);P.lineTo(590,268);P.lineTo(590,330);
 x.strokeStyle='#1E2433';x.lineWidth=36;x.stroke(P);x.strokeStyle='#C3CFE2';x.lineWidth=24;x.stroke(P);
 // cubinhos correndo pelo cano
 const fl=t-15.3;if(fl>0){for(let i=0;i<6;i++){const u=((fl*.9+i/6)%1);const right=t>17.2?true:i%2===0;let px,py;if(u<.2){px=350;py=225+u/.2*43}else{const v=(u-.2)/.8;px=350+(right?240:-240)*Math.min(1,v*1.3);py=268;if(v>.77){px=right?590:110;py=268+(v-.77)/.23*55}}cube(x,px,py,18)}}
 dumbbellIcon(x,110,375,.8);shoeIcon(x,590,372,.85);txt(x,'MUSCULAÇÃO',120,445,30,'#1E2433');txt(x,'CARDIO',590,445,30,'#1E2433');
 if(t>17.84){const s=backOut((t-17.84)/.3);x.save();x.translate(640,320);x.scale(s,s);x.beginPath();x.arc(0,0,30,0,7);x.fillStyle='#FFD84A';x.fill();x.lineWidth=5;x.strokeStyle='#7A4A00';x.stroke();txt(x,'1º',0,10,26,'#7A4A00');x.restore()}}
function card2(x,t){ // bateria do celular no ônibus
 x.save();rr(x,24,24,CW-48,190,16);x.fillStyle='#BFE3FF';x.fill();x.clip();const sc=(t*120)%220;for(let i=-1;i<5;i++){const bx=i*220-sc+40;x.fillStyle='#8FA6C9';rr(x,bx,80,70,140,6);x.fill();x.fillStyle='#A9BCD9';rr(x,bx+90,110,60,110,6);x.fill();x.fillStyle='#fff';for(let r=0;r<3;r++){x.fillRect(bx+12,95+r*32,14,16);x.fillRect(bx+42,95+r*32,14,16)}x.fillStyle='#4CB050';x.beginPath();x.arc(bx+170,205,16,0,7);x.fill()}x.restore();
 x.lineWidth=6;x.strokeStyle='#1E2433';rr(x,24,24,CW-48,190,16);x.stroke();x.beginPath();x.moveTo(CW/2,24);x.lineTo(CW/2,214);x.stroke();
 // celular
 let pct;if(t<25.3)pct=100;else if(t<26.6)pct=mix(100,35,(t-25.3)/1.3);else if(t<27.72)pct=mix(35,0,(t-26.6)/1.12);else pct=0;
 const ring=t>28.58&&t<29.3,shk=ring?Math.sin(t*90)*5:0;x.save();x.translate(CW/2+shk,345);rr(x,-55,-105,110,210,20);x.fillStyle='#1E2433';x.fill();
 const dead=t>=27.72;rr(x,-46,-92,92,184,12);x.fillStyle=dead?'#05070C':'#2F80ED';x.fill();
 if(!dead){x.fillStyle='#fff';x.beginPath();x.moveTo(-14,-40);x.lineTo(18,-22);x.lineTo(-14,-4);x.closePath();x.fill();txt(x,Math.round(pct)+'%',0,50,30,'#fff');
  const bc=pct>50?'#3DD07A':pct>20?'#FFB020':'#E5283C';rr(x,-24,-78,44,18,4);x.lineWidth=3;x.strokeStyle='#fff';x.stroke();x.fillStyle=bc;x.fillRect(-21,-75,38*pct/100,12)}
 else{rr(x,-26,-12,46,24,5);x.lineWidth=4;x.strokeStyle='#E5283C';x.stroke();x.fillStyle='#E5283C';x.fillRect(22,-5,5,10)}x.restore();
 if(t>28.58){const s=backOut((t-28.58)/.3);x.save();x.translate(CW/2+120,330);x.scale(s,s);x.beginPath();x.arc(0,0,34,0,7);x.fillStyle=t>29.1?'#E5283C':'#22B35E';x.fill();x.lineWidth=5;x.strokeStyle='#fff';x.stroke();
  x.fillStyle='#fff';x.save();x.rotate(-.6);rr(x,-18,-7,36,14,6);x.fill();x.fillRect(-20,-12,10,16);x.fillRect(10,-12,10,16);x.restore();
  if(t<29.1){x.strokeStyle='#22B35E';x.lineWidth=5;for(let k=1;k<3;k++){x.beginPath();x.arc(0,0,34+k*14+((t*30)%14),-.7,.7);x.stroke()}}else{x.strokeStyle='#fff';x.lineWidth=7;x.beginPath();x.moveTo(-38,-38);x.lineTo(38,38);x.stroke()}x.restore()}}
const CELLS=[[90,90],[190,70],[300,92],[410,72],[520,90],[620,74],[140,170],[250,160],[360,172],[470,160],[580,170]];
function card3(x,t){ // tecido adiposo -> sangue
 x.fillStyle='#FFF4D6';x.fillRect(0,0,CW,300);txt(x,'TECIDO ADIPOSO',20,36,26,'#8A6A1C','left');
 const rel=t>34.04?clamp((t-34.04)/1.6,0,1):0;
 for(const[i,[cx,cy]]of CELLS.entries()){const r=46*(1-.18*rel)+2*Math.sin(t*3+i);x.beginPath();x.arc(cx,cy+20,r,0,7);x.fillStyle='#FFD34D';x.fill();x.lineWidth=5;x.strokeStyle='#C99A12';x.stroke();x.fillStyle='rgba(255,255,255,.55)';x.beginPath();x.ellipse(cx-14,cy+4,12,8,-.5,0,7);x.fill()}
 x.fillStyle='#F7E3E3';x.fillRect(0,300,CW,CH-300);const vy=360;x.fillStyle='#E8475A';x.fillRect(0,vy-40,CW,80);x.fillStyle='#C42F42';x.fillRect(0,vy-40,CW,8);x.fillRect(0,vy+32,CW,8);
 for(let i=0;i<9;i++){const px=((i*90+t*90)%(CW+80))-40;x.fillStyle='#A8192D';x.beginPath();x.ellipse(px,vy+((i%3)-1)*14,18,10,0,0,7);x.fill()}
 txt(x,'SANGUE',20,CH-18,26,'#A8192D','left');
 if(t>34.04){for(const[i,[cx,cy]]of CELLS.entries()){const st=34.04+i*.12;if(t<st)continue;let e=(t-st)/1.4;const drop=(X,Y)=>{x.beginPath();x.moveTo(X,Y-14);x.quadraticCurveTo(X+11,Y+2,X,Y+10);x.quadraticCurveTo(X-11,Y+2,X,Y-14);x.fillStyle='#FFB020';x.fill();x.lineWidth=3;x.strokeStyle='#A86A00';x.stroke()};
  if(t<36.04){const y=cy+70+Math.min(e,1)*(255-cy);drop(cx,Math.min(y,300))}else{const e2=(t-36.04-i*.05)/1.0;if(e2<0)drop(cx,300);else drop(cx+e2*160,mix(300,vy,Math.min(e2*2,1)))}}}}
function card4(x,t){ // estudo: gordura queimada
 txt(x,'GORDURA QUEIMADA',CW/2,52,32,'#1E2433');const tubes=[[220,clamp((t-47.1)/.9,0,1)*.86,'MUSCULAÇÃO + BIKE','mais','#17A653'],[480,clamp((t-49.06)/.8,0,1)*.42,'SÓ BIKE','menos','#E5283C']];
 for(const[cx,f,lab,w,wc]of tubes){const top=78,h=230,bw=92;x.save();x.beginPath();x.moveTo(cx-bw/2,top);x.lineTo(cx-bw/2,top+h-bw/2);x.arc(cx,top+h-bw/2,bw/2,PI,0,true);x.lineTo(cx+bw/2,top);x.closePath();x.fillStyle='#E4F3FF';x.fill();x.save();x.clip();
  const fy=top+h-f*h;const g=x.createLinearGradient(0,fy,0,top+h);g.addColorStop(0,'#FFE066');g.addColorStop(1,'#F2B705');x.fillStyle=g;x.fillRect(cx-bw,fy+Math.sin(t*6+cx)*3,bw*2,h);
  if(f>0)for(let b=0;b<4;b++){const by=top+h-((t*80+b*40)%Math.max(10,f*h));x.fillStyle='rgba(255,255,255,.7)';x.beginPath();x.arc(cx-20+b*13,by,4,0,7);x.fill()}x.restore();
  x.lineWidth=6;x.strokeStyle='#1E2433';x.stroke();rr(x,cx-bw/2-8,top-10,bw+16,16,6);x.fillStyle='#1E2433';x.fill();x.restore();
  if(f>.05)txt(x,w,cx,top+h-f*h-14,26,wc);bikeIcon(x,cx,355,1);txt(x,lab,cx,414,26,'#1E2433')}
 txt(x,'Goto e cols., 2007',CW/2,CH-18,18,'#6A7385','center',600)}
function card5(x,t){ // balança: come x gasta
 const ang=t>62.98?ease((t-62.98)/.7)*.21+Math.sin((t-62.98)*9)*.02*Math.exp(-(t-62.98)*3):Math.sin(t*2.2)*.025;
 x.save();x.translate(CW/2,120);x.fillStyle='#1E2433';rr(x,-12,0,24,280,8);x.fill();rr(x,-110,272,220,26,13);x.fill();x.rotate(ang);rr(x,-260,-10,520,20,10);x.fillStyle='#8592A8';x.fill();x.lineWidth=5;x.strokeStyle='#1E2433';x.stroke();
 x.beginPath();x.arc(0,0,18,0,7);x.fillStyle='#FFD84A';x.fill();x.stroke();
 for(const[k,lab,col]of[[-1,'COME','#1E2433'],[1,'GASTA','#F27D16']]){x.save();x.translate(k*240,0);x.rotate(-ang);x.strokeStyle='#1E2433';x.lineWidth=4;x.beginPath();x.moveTo(0,0);x.lineTo(-70,95);x.moveTo(0,0);x.lineTo(70,95);x.stroke();
  x.beginPath();x.moveTo(-85,95);x.quadraticCurveTo(0,150,85,95);x.closePath();x.fillStyle='#DCE5F5';x.fill();x.lineWidth=5;x.stroke();if(k<0)burgerIcon(x,0,70,1);else flameIcon(x,0,62,.9,t);txt(x,lab,0,170,28,col);x.restore()}
 x.restore()}
// ---------- cápsulas de glicogênio nas coxas ----------
function pods(x,t){const s=popIn(t,8.9,14.9,.3);if(s<=0)return;const a=A();
 for(const k of[-1,1]){const cx=a.x+k*62,cy=1335;x.save();x.translate(cx,cy);x.scale(s,s);const w=118,h=236;rr(x,-w/2,-h/2,w,h,w/2);x.fillStyle='rgba(214,236,255,.72)';x.fill();x.lineWidth=5;x.strokeStyle='rgba(255,255,255,.95)';x.stroke();
  let n=0;for(let r=0;r<5;r++)for(let c=0;c<2;c++){const gone=12.9+n*.14+(k>0?.07:0);let a1=1,sz=34;if(t>13.16&&n<4){const e=(t-(13.16+n*.28+(k>0?.12:0)));if(e>0){a1=1-clamp(e/.18,0,1);sz=34*(1+e*1.5)}}
   if(a1>0)cube(x,(c-.5)*42,-82+r*41,sz,a1);n++}x.restore()}
 if(t>13.16){const s2=popIn(t,13.3,14.9);x.save();x.translate(a.x,1190);x.scale(s2*.8,s2*.8);x.font='700 26px Rubik';const w=x.measureText('ROBERGS E COLS., 1991').width+30;rr(x,-w/2,-20,w,40,20);x.fillStyle='rgba(255,255,255,.92)';x.fill();txt(x,'ROBERGS E COLS., 1991',0,9,26,'#1E2433','center',700);x.restore()}}
// ---------- detalhes no corpo ----------
function glow(x,X,Y,rx,ry,col,a){const g=x.createRadialGradient(0,0,0,0,0,1);g.addColorStop(0,col.replace('A',a));g.addColorStop(1,col.replace('A',0));x.save();x.translate(X,Y);x.scale(rx,ry);x.fillStyle=g;x.beginPath();x.arc(0,0,1,0,7);x.fill();x.restore()}
function bellyFire(x,t,t0,str=1){if(t<t0)return;const e=clamp((t-t0)/.4,0,1)*str;const sb=sideBelly();const[bx,by]=sb||B(625,820);
 glow(x,bx,by,170,110,'rgba(255,140,30,A)',.55*e*(.85+.15*Math.sin(t*9)));
 for(let i=0;i<10;i++){const ph=(t*.9+i*.137)%1;const px=bx+Math.sin(i*2.3)*110+Math.sin(t*3+i)*8,py=by+40-ph*190;x.save();x.globalAlpha=e*(1-ph);flameIcon(x,px,py,.32+.2*(i%3)/2,t+i);x.restore()}
 for(let i=0;i<6;i++){const ph=(t*1.3+i*.21)%1;sparkle(x,bx+Math.cos(i*1.7)*160,by-ph*230,.6,e*(1-ph))}}
function armGlow(x,t,t0,t1,col='rgba(255,70,90,A)'){if(t<t0||t>t1)return;const e=Math.min(clamp((t-t0)/.3,0,1),clamp((t1-t)/.3,0,1));const m=A().mao;if(!m.L||!m.R)return;
 const inv=p=>[(p.x-540)/CAM.z+CAM.fx,(p.y-960)/CAM.z+CAM.fy];for(const[k,sx]of[['L',458],['R',792]]){const S=B(sx,560),W=inv(m[k]);glow(x,mix(S[0],W[0],.45),mix(S[1],W[1],.45),70,58,col,.6*e*(.8+.2*Math.sin(t*10)))}}
function bicepsGlow(x,t,t0){if(t<t0)return;const e=clamp((t-t0)/.4,0,1);for(const p of[B(330,540),B(920,540)])glow(x,p[0],p[1],78,52,'rgba(255,80,110,A)',.6*e*(.8+.2*Math.sin(t*8)))}
function readyAura(x,t,t0,t1){if(t<t0||t>t1)return;const e=Math.min(clamp((t-t0)/.3,0,1),clamp((t1-t)/.3,0,1));const a=A();glow(x,a.x,1100,420,700,'rgba(110,255,170,A)',.22*e);
 for(let i=0;i<12;i++){const ph=(t*.8+i*.083)%1;sparkle(x,a.x+Math.cos(i*2.1)*300,1600-ph*1100,.7,e*Math.sin(ph*PI))}}
function adrenaline(x,t,t0,t1){if(t<t0||t>t1)return;const e=Math.min(clamp((t-t0)/.3,0,1),clamp((t1-t)/.25,0,1));const a=A();
 for(let k=0;k<3;k++){const ph=((t-t0)*1.2+k/3)%1;x.save();x.globalAlpha=e*(1-ph)*.7;x.lineWidth=10;x.strokeStyle='#FFD84A';x.beginPath();x.ellipse(a.x,980,180+ph*260,260+ph*300,0,0,7);x.stroke();x.restore()}
 const P=[[-260,760,-.3],[250,720,.3],[-230,1120,-.2],[270,1080,.25]];P.forEach(([dx,y,r],i)=>{const s=popIn(t,t0+.1+i*.12,t1);bolt(x,a.x+dx,y+Math.sin(t*8+i)*8,s*1.1,r)})}
function sweatAt(x,t,t0,t1,hx,hy){if(t<t0||t>t1)return;for(let i=0;i<3;i++){const ph=((t-t0)*1.6+i/3)%1;x.save();x.globalAlpha=1-ph;x.translate(hx+i*24,hy+ph*90);x.beginPath();x.moveTo(0,-14);x.quadraticCurveTo(11,4,0,10);x.quadraticCurveTo(-11,4,0,-14);x.fillStyle='#BFE8FF';x.fill();x.lineWidth=3;x.strokeStyle='#2A6BB8';x.stroke();x.restore()}}
// ---------- objetos nas mãos ----------
function barbell(x,t){const m=A().mao;if(!m.L||!m.R)return;const z=CAM.z,L=m.L,R=m.R,dx=R.x-L.x,dy=R.y-L.y,an=Math.atan2(dy,dx),len=Math.hypot(dx,dy);x.save();x.setTransform(1,0,0,1,0,0);x.translate((L.x+R.x)/2,(L.y+R.y)/2);x.rotate(an);x.scale(z,z);const hl=len/2/z;
 x.fillStyle='#C9D3E3';x.strokeStyle='#1E2433';x.lineWidth=5;rr(x,-hl-150,-9,2*hl+300,18,9);x.fill();x.stroke();
 for(const k of[-1,1]){x.fillStyle='#2B3140';rr(x,k*(hl+70)-18,-78,36,156,12);x.fill();rr(x,k*(hl+112)-14,-58,28,116,10);x.fill();x.fillStyle='rgba(255,255,255,.18)';rr(x,k*(hl+70)-12,-70,8,140,4);x.fill();x.fillStyle='#8592A8';rr(x,k*(hl+40)-8,-22,16,44,5);x.fill()}x.restore()}
function dumbbell(x,t,side='R'){const m=A().mao;if(!m[side])return;const z=CAM.z,P=m[side];x.save();x.setTransform(1,0,0,1,0,0);x.translate(P.x,P.y);x.scale(z,z);x.fillStyle='#8592A8';x.strokeStyle='#1E2433';x.lineWidth=4;rr(x,-62,-8,124,16,8);x.fill();x.stroke();
 for(const k of[-1,1]){x.fillStyle='#2B3140';rr(x,k*48-14,-40,28,80,10);x.fill();rr(x,k*70-10,-28,20,56,8);x.fill()}x.restore()}
function question(x,t,t0,t1){const s=popIn(t,t0,t1);if(s<=0)return;const[hx,hy]=B(860,120);x.save();x.translate(hx+40,hy-20+Math.sin(t*5)*6);x.scale(s,s);x.shadowColor='rgba(5,20,70,.35)';x.shadowBlur=14;x.beginPath();x.arc(0,0,48,0,7);x.fillStyle='#fff';x.fill();x.shadowColor='transparent';x.lineWidth=6;x.strokeStyle='#1E2433';x.stroke();txt(x,'?',0,22,62,'#2C6BE1');x.restore()}
function followIcon(x,t,t0){const s=popIn(t,t0);if(s<=0)return;x.save();x.translate(855,300);x.scale(s,s);x.beginPath();x.arc(0,0,36,0,7);x.fillStyle='#fff';x.fill();x.lineWidth=4;x.strokeStyle='#F2B705';x.stroke();x.fillStyle='#2C6BE1';x.beginPath();x.arc(-6,-8,10,0,7);x.fill();x.beginPath();x.ellipse(-6,14,17,11,0,PI,0);x.fill();x.fillRect(12,-2,16,5);x.fillRect(17.5,-7.5,5,16);x.restore()}

// ---------- Tia de lado (perfil) ----------
let SL=null;
const SB=(rx,ry)=>[SL.x+(rx-625)*SC,AY+(ry-1792)*SC];
const envAt=t=>(window.ENV[Math.floor(t*30)]||0)*.85;
const rep=(t,t0,per)=>.5-.5*Math.cos(2*PI*Math.max(0,t-t0)/per);
function sideState(t,S){const o={open:envAt(t),face:'feliz',walk:0,curl:0,hold:null,strain:0,speed:1.05};
 switch(S.n){
  case 'hook':o.walk=1;o.face=t<1.9?'confiante':'feliz';break;
  case 'tread2':o.walk=1;o.face=t>20.0?'esforco':'confiante';break;
  case 'metade':o.face=t<22.4?'confiante':'triste';if(t>22.86){o.hold='halter';o.face='esforco'}
   if(t>23.68){const e=t-23.68;o.curl=.42*Math.sin(Math.min(e/.5,1)*PI/2)-(e>.5?.12*Math.sin((e-.5)*7):0);o.strain=1;o.curl=Math.max(0,o.curl)}break;
  case 'curl':o.hold='halter';o.curl=rep(t,30.0,1.25);o.face=t>32.0?'surpreso':'confiante';o.flex=o.curl;break;
  case 'tread3':o.walk=1;o.face=t>42.38?'sorriso':'feliz';break;
  case 'final1':o.hold='halter';o.curl=rep(t,65.4,1.2);o.face=t>67.4?'sorriso':'confiante';o.flex=o.curl;break;
  case 'tread4':o.walk=.8;o.speed=.9;o.face='feliz';break;}
 if(o.open>.1&&o.face==='sorriso')o.face='feliz';
 return o}
function treadSide(x,t){const c=SL.x,F=AY;x.save();x.lineJoin='round';x.lineCap='round';
 // corrimão (atrás do corpo)
 x.strokeStyle='#152A63';x.lineWidth=26;x.beginPath();x.moveTo(c+110,F-575);x.lineTo(c+352,F-590);x.stroke();x.strokeStyle='#B8CDF2';x.lineWidth=14;x.stroke();
 // coluna
 x.strokeStyle='#152A63';x.lineWidth=34;x.beginPath();x.moveTo(c+300,F-6);x.lineTo(c+352,F-600);x.stroke();x.strokeStyle='#B8CDF2';x.lineWidth=20;x.stroke();
 // painel inclinado com tela azul
 x.save();x.translate(c+360,F-640);x.rotate(-.55);rr(x,-85,-30,170,60,16);x.fillStyle='#152A63';x.fill();rr(x,-70,-18,140,36,9);x.fillStyle='#5FD0FF';x.fill();x.fillStyle='rgba(255,255,255,.45)';rr(x,-64,-14,60,10,5);x.fill();x.restore();
 // base / lona correndo
 rr(x,c-336,F-14,692,66,28);x.fillStyle='#0F1F4D';x.fill();x.lineWidth=5;x.strokeStyle='#0A1638';x.stroke();rr(x,c-322,F-8,664,24,12);x.fillStyle='#2A3B6E';x.fill();
 x.save();rr(x,c-322,F-8,664,24,12);x.clip();x.strokeStyle='rgba(160,190,255,.4)';x.lineWidth=4;const ph=(t*230)%60;for(let k=-1;k<13;k++){const X=c+338-k*60-ph;x.beginPath();x.moveTo(X,F-8);x.lineTo(X-8,F+16);x.stroke()}x.restore();
 for(const k of[-1,1]){x.beginPath();x.arc(c+(k<0?-306:326),F+22,20,0,7);x.fillStyle='#0F1F4D';x.fill();x.lineWidth=4;x.strokeStyle='#5574B8';x.stroke()}
 x.restore()}
function sideGlow(x,t,t0,t1){if(t<t0||t>t1||!SL||!SL.joints)return;const e=Math.min(clamp((t-t0)/.3,0,1),clamp((t1-t)/.3,0,1));const J=SL.joints,inv=p=>[(p.x-540)/CAM.z+CAM.fx,(p.y-960)/CAM.z+CAM.fy];
 const S=inv(J.S),E=inv(J.E);glow(x,mix(S[0],E[0],.55)+12,mix(S[1],E[1],.55),62,80,'rgba(255,60,80,A)',.62*e*(.8+.2*Math.sin(t*10)))}
function sideBelly(){if(!SL||!SL.joints)return null;const p=SL.joints.belly;return[(p.x-540)/CAM.z+CAM.fx,(p.y-960)/CAM.z+CAM.fy]}
// ---------- desenho por cima ----------
function frente(x,t,w,h,AA){const S=scene(t),a=A();
 // camada de mundo (acompanha câmera)
 switch(S.n){
  case 'hook':bellyFire(x,t,.3,t<2.4?1:.7);break;
  case 'porque':question(x,t,4.5,5.3);break;
  case 'lift':armGlow(x,t,7.22,8.82);barbell(x,t);break;
  case 'pods':pods(x,t);break;
  case 'card1':card(x,t,15.15,18.5,card1);break;
  case 'tread2':timer(x,a.x+290,640,1.15,clamp((t-19.0)/1.9,0,1)*.5+.07,t<19.9?'4 min':'30 min',t<19.9?'#22B35E':'#E5283C');break;
  case 'metade':sideGlow(x,t,22.86,24.66);if(t>23.68){const[hx,hy]=SB(800,180);sweatAt(x,t,23.9,24.66,hx,hy)}break;
  case 'card2':card(x,t,24.9,29.75,card2);break;
  case 'curl':sideGlow(x,t,31.14,33.55);adrenaline(x,t,32.0,33.55);break;
  case 'card3':card(x,t,33.72,36.95,card3);break;
  case 'tread3':if(t>42.38)bellyFire(x,t,42.38,.9);break;
  case 'card4':card(x,t,43.42,50.15,card4);break;
  case 'aquece':{const s1=popIn(t,50.96),s2=popIn(t,52.38);if(s1>0){x.save();timer(x,a.x-300,600,s1,5/30,'5 min','#22B35E');x.restore();if(t>51.4)checkIcon(x,a.x-300,730,28*popIn(t,51.4),true)}if(s2>0){timer(x,a.x+300,600,s2,1,'30 min','#E5283C');if(t>52.5)checkIcon(x,a.x+300,730,28*popIn(t,52.5),false)}break}
  case 'mexe':readyAura(x,t,55.92,57.85);break;
  case 'card5':card(x,t,58.1,65.15,card5);break;
  case 'final1':sideGlow(x,t,66.5,68.5);if(t>67.5){const s=popIn(t,67.5);x.save();x.translate(a.x+270,800);x.scale(s,s);rr(x,-30,-55,60,110,12);x.fillStyle='#fff';x.fill();x.lineWidth=6;x.strokeStyle='#1E2433';x.stroke();x.fillStyle='#1E2433';x.fillRect(-12,-66,24,12);x.fillStyle='#3DD07A';rr(x,-20,-45,40,90,6);x.fill();bolt(x,0,0,.7);x.restore()}break;
  case 'cta':bicepsGlow(x,t,74.3);break;}
 // camada de tela (UI fixa)
 x.setTransform(1,0,0,1,0,0);
 for(const p of PILLS)if(t>=p[2]-.01&&t<p[3]+.2)pill(x,t,p[0],p[1],p[2],p[3],300);
 for(const p of PILLS2)if(t>=p[2]-.01&&t<p[3]+.2)pill(x,t,p[0],p[1],p[2],p[3],392,.85);
 if(S.n==='tread2'){const f=t<19.6?1:mix(1,.5,clamp((t-19.6)/1.3,0,1));bar(x,t,18.9,21.15,400,'GLICOGÊNIO '+Math.round(f*100)+'%',f,f>.6?'#5FD0FF':'#FF6B6B')}
 if(S.n==='metade')bar(x,t,21.3,24.66,400,'GLICOGÊNIO 50%',.5,'#FF6B6B');
 if(S.n==='tread3'){bar(x,t,39.4,43.1,400,'GLICOGÊNIO',.18,'#FF6B6B');bar(x,t,40.8,43.1,472,'GORDURA PRONTA',t>42.38?mix(.95,.6,clamp((t-42.38)/.8,0,1)):clamp((t-40.84)/.6,0,1)*.95,'#FFD34D')}
 if(S.n==='cta')followIcon(x,t,74.3);
 caption(x,t);
}
// ---------- poses / expressões da Tia (keys do motor) ----------
const K=[{t:0,env:window.ENV}];const k=(t,o)=>K.push(Object.assign({t},o));
k(.05,{pose:'maos_cintura',face:'confiante'});
k(2.6,{pose:'neutro',face:'feliz'});
k(4.05,{pose:'pensar',face:'desconfiado'});
k(5.3,{pose:'flexao',face:'confiante'});k(6.15,{pose:'comemorar'});k(7.0,{pose:'flexao'});k(7.85,{pose:'comemorar',face:'feliz'});
k(8.82,{pose:'neutro',face:'confiante'});k(12.0,{face:'surpreso'});k(13.3,{face:'triste'});
k(14.9,{pose:'neutro',face:'pensando'});k(17.2,{face:'feliz'});
k(18.55,{pose:'neutro',face:'confiante'});k(20.0,{face:'contrariada'});
k(21.15,{pose:'cruzado',face:'contrariada'});k(23.0,{pose:'neutro',ov:{bR:30}});k(23.85,{pose:'neutro',ov:{aR:10,bR:62,curlR:1,thR:1},face:'triste'});
k(24.66,{pose:'neutro',face:'pensando'});k(27.72,{face:'triste'});k(28.58,{face:'surpreso'});
k(29.8,{pose:'neutro',ov:{aR:12,bR:128,curlR:1,thR:1},face:'confiante'});k(30.7,{pose:'neutro',ov:{aR:8,bR:22,curlR:1,thR:1}});k(31.55,{pose:'neutro',ov:{aR:12,bR:128,curlR:1,thR:1}});k(32.4,{pose:'neutro',ov:{aR:8,bR:22,curlR:1,thR:1},face:'surpreso'});
k(33.55,{pose:'neutro',face:'pensando'});k(36.04,{face:'feliz'});
k(37.0,{pose:'neutro',face:'feliz'});k(39.5,{face:'confiante'});k(42.38,{face:'sorrisao'});
k(43.1,{pose:'neutro',face:'pensando'});k(47.1,{face:'surpreso'});k(48.4,{face:'feliz'});
k(50.2,{pose:'explicar',face:'confiante'});k(52.38,{pose:'cruzado',face:'desconfiado'});
k(53.05,{pose:'neutro',face:'feliz'});k(54.5,{pose:'comemorar',jump:{h:120,d:.42}});k(55.3,{pose:'neutro',jump:{h:110,d:.42}});k(56.1,{pose:'flexao',face:'sorrisao'});
k(57.85,{pose:'neutro',face:'pensando'});k(62.98,{face:'feliz'});
k(65.2,{pose:'neutro',ov:{aR:12,bR:128,curlR:1,thR:1},face:'confiante'});k(66.1,{pose:'neutro',ov:{aR:8,bR:22,curlR:1,thR:1}});k(67.0,{pose:'neutro',ov:{aR:12,bR:128,curlR:1,thR:1},face:'feliz'});
k(68.55,{pose:'neutro',face:'feliz'});
k(70.2,{pose:'maos_cintura',face:'feliz'});
k(73.58,{pose:'acenar',face:'sorrisao'});k(74.6,{pose:'flexao',face:'confiante',marca:'azul'});k(76.4,{face:'satisfeita'});
window.CENA={dur:78.9,fps:30,w:1080,h:1920,fundo,frente,
 atores:[{x:540,y:AY,scale:SC,pose:'maos_cintura',face:'confiante',speed:230,keys:K}]};
})();
