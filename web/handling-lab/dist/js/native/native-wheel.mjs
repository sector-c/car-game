export const add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]), mul=(a,s)=>a.map(v=>v*s), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], mag=a=>Math.hypot(...a), clamp=(v,a,b)=>Math.min(b,Math.max(a,v)), normalize=a=>mag(a)>1e-12?mul(a,1/mag(a)):[0,0,0];
const zero=()=>[0,0,0];
export function contactHistory({H,oldPoint,newPoint,N,V,F,circ,oldMaterial,newMaterial,oldKey,newKey,oldPart,newPart,special,newFlag,vRef=[0,0,0]}){
 let q=H.slice();const same=oldKey===newKey&&oldPart===newPart;
 if(oldMaterial!==-2&&newMaterial!==-2){q=q.map((x,k)=>x+(special?.04*V[k]:newPoint[k]-oldPoint[k]-(same&&newFlag?.04*vRef[k]:0))-.04*circ*F[k]);let d=dot(q,N);q=q.map((x,k)=>x-d*N[k]);const m=mag(q);if(m>.03)q=mul(q,.03/m);}
 return {H:q,sameContact:!!(same&&newFlag),vRef};
}
export function nativeSuspension({D,N,U,F,R,V,axleFlag=1,special=0,contact0=1},h){
 let al=dot(U,N);if(al<0||(!special&&(D<=0||contact0<=0)))return {B:zero(),V};
 let lim=h[0x2d5c],t=h[0x2d60],k=h[0x2d54]*(axleFlag?1:h[0x3534])*(1+clamp(D/lim,0,1)*h[0x353c]),
 spring=D>lim?k*(lim+5*(D-lim)):D<=t?(special?k*(D-t):0):D<t+.1?k*(D-t)*(t+.1)*10:k*D,
 q=-.04*dot(V,N),d=h[0x2d58]*(axleFlag?1:h[0x3538])*(q>0?1:h[0x3540]),p=spring+q*d;
 if(!special)p=Math.max(0,p);let B=mul(U,p),X=sub(B,mul(N,dot(B,N)));X=sub(X,mul(F,dot(F,X)));X=sub(X,mul(R,dot(R,X)));
 const b=dot(X,U);
 if(!special&&b>1e-5){const pv=sub(mul(U,b),X),p2=sub(pv,mul(N,dot(pv,N)));if(mag(p2)>1e-5){const Y=add(B,mul(pv,mag(X)/mag(p2)));B=mul(Y,mag(B)/mag(Y));}}
 return {B:mul(B,clamp(3*al,0,1)),V:add(V,mul(U,q*25))};
}
export function wheelVelocity(bodyV,angular,point,center,sameContact=false,vRef=[0,0,0]){
 return sub(add(bodyV,cross(angular,sub(point,center))),sameContact?vRef:zero());
}
export function rollingResistance({V,F,coefficient,wheelCount,materialMultiplier,governor}){
 const speed=dot(V,F);return mul(F,speed*Math.min(1,Math.abs(speed))*(-.25*coefficient/wheelCount)*materialMultiplier*Math.max(0,governor));
}
export function accumulateWheel({B,C,D,E,point,center,U,depth,minimum,verticalLever,linked=false}) {
 const other=add(add(B,E),C),total=add(other,D);
 if(dot(other,other)+dot(D,D)<=1e-5||linked)return {linear:zero(),angular:zero(),wheelSum:total};
 let lever=add(sub(point,center),mul(U,Math.max(minimum-depth,0)));
 if(depth<minimum)lever=sub(lever,mul(U,dot(lever,U)));
 return {linear:total,angular:add(cross(add(lever,mul(U,verticalLever)),other),cross(lever,D)),wheelSum:total};
}
// PPU 0x593240, called on each active wheel after a completed job.
// Stored unitless discrepancy state influences the subsequent tire-force job.
export function wheelSlipBuildUp(old,{long,circ,V,S,material,grip,depth=.1,denom=.3}){
 const target=clamp(2*grip-1,0,1);
 const score=Math.abs(long-circ)+.5*Math.max(0,Math.abs(dot(V,S))-Math.tan(.25)*circ);
 if(target>old&&material!==-2&&depth> -denom&&score>5)return old+.04*(target-old)*Math.max(target,.25)*Math.min(1,(score-5)*10);
 return old-.01*old*(1+1.5*(1-target));
}
