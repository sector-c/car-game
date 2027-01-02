// Independent DB18E8/DB0AE0 reference. State keys are native offsets, ABI keys
// are register numbers. Validated 1500 randomized Python/source cases plus 200 JS.
export function nativeGearboxStep(orig,i) {
const s={...orig}, G=k=>s[k]??0,S=(k,v)=>{s[k]=v}, CL=(v,l=0,h=1)=>Math.min(h,Math.max(l,v)), W=.10471974313259125;
const rpmAt=g=>i[4]/(G(0x44)*G(0x48)*G(0x10+4*g)*W);
const curve=e=>{const x=Math.max(0,e-G(4))/(G(8)-G(4));return Math.max(0,x<G(0x7c)?G(0x78)+x/G(0x7c)*(1-G(0x78)):1-(x-G(0x7c))/(1-G(0x7c))*(1-G(0x80)))};
function shift(cmp,direction,ctl,accel){
 let gear=G(0x98),initial=gear,n=G(0xc);
 if(cmp<.099999994){
  let z=CL(ctl-accel*G(0x40)),dl=G(0x30)+(G(0x38)-G(0x30))*z,ul=G(0x34)+(G(0x3c)-G(0x34))*z;
  if(gear>0&&gear<n){
   const a=(G(0x94)+1)/(Math.abs(rpmAt(gear))+1);
   while(gear<n){const nxt=rpmAt(gear+1),cur=rpmAt(gear);if(dl*1.1*G(8)>a*nxt*(1+G(0x68))*G(0x10+4*(gear+1))/G(0x10+4*gear))break;
    if(a*cur>ul*G(8)||(curve(a*nxt)/G(0x10+4*(gear+1))>1.05*curve(a*cur)/G(0x10+4*gear)&&ul>dl))gear++;else break;}
  }
  if(gear===initial){let pr=G(0x94);while(gear>1){let cand=rpmAt(gear-1);if(cand<dl*G(8)&&curve(cand)/G(0x10+4*(gear-1))>1.05*curve(pr)/G(0x10+4*gear)&&ul>dl){gear--;pr=cand;}else break;}}
  if(gear!==initial){S(0x98,gear);S(0xc4,1);S(0x8d,1);S(0xb4,G(0x74));return;}
 }
 if(G(0x2c)&&direction){if(ctl<0&&gear!==0){S(0x98,0);S(0x8d,1)}else if(ctl>=0&&gear===0){S(0x98,1);S(0x8d,1)}}
}
const speed=i[4],raw=i[5],arg7=i[7],e=G(0x94),d=G(0x9c),previousSpeed=G(0xb8);S(0xb8,speed);
S(0xa4,Number(raw<0));let u=CL(raw,-1,1);if(raw<0)u=G(0x2c)?-raw:0;
if(G(0xc4)){let g=G(0x98),target=rpmAt(g);while(g<G(0xc)&&target>G(8)*G(0x34)){g++;target=rpmAt(g)}while(g>1&&target<G(4)){g--;target=rpmAt(g)}S(0x98,g);S(0x8d,1);u=e>target?0:1}
S(0xa0,u);
const threshold=2.5*Math.abs(G(4)*G(0x14)*G(0x44)*G(0x48)*W),metric=()=>(e-Math.max(G(4),rpmAt(G(0x98))))/(G(8)-G(4)),driveSpeed=()=>d*G(0x44)*G(0x48)*W;
function normalShift(direction,c4local){if(i[11]!==0)return;let m=metric();if(!c4local&&!direction&&!(G(0x68)>m))return;shift(m,direction,G(0xa4)?-u:u,(speed-previousSpeed)*25);if(G(0xc4)){u=0;S(0xa0,0)}}
if(!arg7&&e>=G(4)){
 if(Math.abs(speed)<threshold){
  if(u<.099999994){S(0x8d,1);S(0xc4,0)}
  else{if(!G(0x8d)||!(e>G(8)*.9))S(0x8d,0);else{S(0x90,1);S(0x8d,0)}S(0xc4,0)}
  normalShift(true,true);
 }else{
  let go=false;
  if(!G(0xc4)&&!G(0x8d))go=true;
  else if(G(0xb4)>0){S(0xb4,G(0xb4)-1);if(!G(0xc4))go=true;}
  else if(!G(0xc4)||G(0x68)>Math.abs(metric())){S(0x8d,0);S(0xc4,0);go=true}
  if(go){let direction=speed*raw<0;if(speed*driveSpeed()<0)normalShift(true,true);else normalShift(direction,Boolean(G(0xc4)))}
 }
}
const gi=G(0x98),special=gi<=1&&Math.abs(speed)<threshold&&u<=.6&&!arg7&&!G(0xc4);
if(special){
 let targetRPM=(1-G(0x54))*G(4)+.6*(G(8)-(1-G(0x54))*G(4));
 let targetSpeed=CL(2*(u-.1))*targetRPM*G(0x10+4*gi)*G(0x44)*G(0x48)*W;
 if((Math.abs(targetSpeed)>Math.abs(driveSpeed()))===(e>d/G(0x10+4*gi))){S(0x8d,0);S(0x90,CL(G(0x90)+.01))}
 else{S(0x8d,1);S(0x90,0)}
 if(e<G(4)){S(0x8d,1);S(0x90,0)}
}else{
 if(G(0xa4)!==Number(gi===0)&&.01<u&&u<.6){S(0x8d,1);S(0x90,0)}
 else{if(arg7||e<G(4)){S(0x8d,1);S(0xc4,0)}S(0x90,CL(G(0x90)-(G(0x8d)?G(0x6c):G(0x70))))}
}
S(0xc5,0);
if(i[8]){
 if(e>G(8)){S(0xb0,4);u*=.5;S(0xa0,u)}
 if(G(0xb0)>0){S(0xb0,G(0xb0)-1);S(0xc5,1)}
 let m=(1-G(0x54))*G(4),ref=m+u*(G(8)-m);
 let ac=CL(1+(ref-e)/Math.max(G(0x54)*ref,100))*curve(e);S(0xac,ac);
 if(!(G(0xc8)&2))S(0xa8,G(0xa8)+.8*(Math.abs(ac)-G(0xa8)));
}else{S(0xac,0);if(!(G(0xc8)&2))S(0xa8,0)}
const g=G(0x10+4*G(0x98)),hE=.04/G(0x4c),hD=.04/G(0x50),slip=e-d/g,cap=.25*G(0)*G(0x90)*G(0x88);
const K=Math.abs(slip)>.099999994?Math.sign(g)*CL(slip*G(0x84),-cap,cap)/slip:0;
const w=d-g*rpmAt(G(0x98)),T=i[10]*G(0x48),L=Math.abs(w)>.0001?Math.abs(T/w):0,Ts=Math.abs(w)>.0001?Math.sign(T/w)*T:T;
const E=G(0x58)+e*G(0x5c)+Math.abs(e)*e*G(0x60),D=i[9]*d*G(0x64),I=.25*G(0)*G(0xac);
const B=1+hD*(L+K/g),A=1+hD*L,R=e+hE*i[9]*(I-E),Q=d+hD*(-Ts-D+d*L);
let ep=(B*R+hE*K*Q)/(B+hE*K*g*A);if(Math.abs(ep)>20000)ep=e;
const en=G(0xc8)&1?e:ep;let dn=(d+hD*(ep*K+d*L-Ts-D))/B;if(Math.abs(dn)>20000)dn=d;
let ad=(dn-d)/hD;if(G(0x90)===0&&!i[6]){dn=g*rpmAt(G(0x98));ad=0}
S(0x94,en);S(0x9c,dn);S(0xbc,(en-e)/hE);S(0xc0,ad);return s;
}

export function nativeGearboxInitial(p){
 const s={0x0:p[18],0x4:p[40],0x8:p[42],0xc:p[282],0x2c:1,0x30:p[184],0x34:p[183],0x38:p[185],0x3c:p[186],0x40:p[518],0x44:p[360],0x48:p[361],0x4c:p[355]>0?p[355]:.001,0x50:p[356]>0?p[356]:.001,0x54:p[364],0x58:p[357],0x5c:p[358],0x60:p[359],0x64:.0020000000949949026,0x68:p[362],0x6c:1,0x70:-.1,0x74:Math.trunc(p[516]*25),0x78:p[522],0x7c:p[524],0x80:p[523],0x84:p[569],0x88:p[570],0x8c:1,0x8d:1,0x90:0,0x94:p[40],0x98:1,0x9c:0,0xa0:0,0xa4:0,0xa8:0,0xac:0,0xb0:0,0xb4:0,0xb8:0,0xbc:0,0xc0:0,0xc4:0,0xc5:0,0xc8:0};
 for(let k=0;k<=6;k++)s[0x10+4*k]=k===0&&p[275]>0?-.25*p[275]:p[275+k];
 return s;
}
export function drivenLinearSpeed(s){return s[0x9c]*s[0x44]*s[0x48]*.10471974313259125;}
