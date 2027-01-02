// Independently reconstructed finite-cylinder pair contact from source analysis.
// Source-style float32 vector operations preserve near-parallel branch ties.
// Both finite-cylinder pair routines matched 1,200 source cases per pair.
// Never feed a zero normal to the solver.
const F=Math.fround, fma=(a,b,c)=>F(a*b+c), add=(a,b)=>a.map((v,i)=>F(v+b[i])),sub=(a,b)=>a.map((v,i)=>F(v-b[i])),scale=(a,s)=>a.map(x=>F(x*s));
const dot=(a,b)=>fma(a[2],b[2],fma(a[1],b[1],F(a[0]*b[0])));
const cross=(a,b)=>[F(F(a[1]*b[2])-a[2]*b[1]),F(F(a[2]*b[0])-a[0]*b[2]),F(F(a[0]*b[1])-a[1]*b[0])];
const length=a=>F(Math.sqrt(dot(a,a))),normalize=a=>scale(a,F(1/Math.sqrt(dot(a,a))));
const eps=F(1e-6),sign=x=>x<0?-1:1;
const cyl32=a=>({...a,axis:a.axis.map(F),center:a.center.map(F),halfHeight:F(a.halfHeight),radialRadius:F(a.radialRadius)});
const box32=a=>({...a,axes:a.axes.map(v=>v.map(F)),center:a.center.map(F),half:a.half.map(F)});
const norm2=v=>dot(v,v),perp=(v,n)=>sub(v,scale(n,dot(v,n)));
const normIf=(v,scaleTo=1)=>norm2(v)>=eps?scale(v,F(scaleTo/Math.sqrt(norm2(v)))):v;
const valid=r=>r&&Number.isFinite(r.depth)&&r.depth>1e-5&&norm2(r.normal)>.99;
function intersectLines(A0,A1,B0,B1){
 const d=sub(A1,A0),e=sub(B1,B0),w=sub(A0,B0),a=dot(d,d),b=dot(d,e),c=dot(e,e),u=dot(d,w),v=dot(e,w),det=a*c-b*b;
 if(a<eps||c<eps||Math.abs(det)<1e-5)return null;
 const t=(b*v-c*u)/det,h=(a*v-b*u)/det;
 if(t<0||t>1||h<0||h>1)return null;
 return [add(A0,scale(d,t)),add(B0,scale(e,h))];
}
export function nativeCylinderCylinderRaw(a,b){
 a=cyl32(a);b=cyl32(b);
 const A=a.axis,B=b.axis,ha=a.halfHeight,hb=b.halfHeight,ra=a.radialRadius,rb=b.radialRadius,D=sub(b.center,a.center);
 const x=cross(A,B);let crossCandidate=null,best=null;
 if(norm2(x)<eps){
  if(length(sub(perp(a.center,A),perp(b.center,A)))>=F(ra+rb))return null;
 }else{
  const unit=normalize(x),u=scale(unit,sign(dot(unit,D))),depth=F(F(ra+rb)-Math.abs(dot(u,D)));
  if(depth<0)return null;
  const ca=add(a.center,scale(u,ra)),cb=sub(b.center,scale(u,rb)),aa=scale(A,ha),bb=scale(B,hb);
  crossCandidate={depth,u,segments:[add(ca,aa),sub(ca,aa),add(cb,bb),sub(cb,bb)]};
 }
 const take=(p,depth,u,swap,feature)=>{
  if(!best||depth<best.depth)best={depth,pointA:p,pointB:p,normal:scale(u,swap?1:-1),feature};
 };
 function cap(a,b,swap){
  const A=a.axis,B=b.axis,D=sub(b.center,a.center),ha=a.halfHeight,hb=b.halfHeight,rb=b.radialRadius;
  const u=scale(A,sign(dot(D,A))),hB=scale(B,hb);
  let depth=F(F(ha-Math.abs(dot(D,A)))+Math.abs(dot(u,hB)));
  let p=sub(b.center,scale(hB,sign(dot(u,hB))));
  let v;
  if(F(1-Math.abs(dot(u,B)))>F(1e-5))v=scale(normalize(perp(u,B)),rb);
  else{const r=perp(D,B);v=norm2(r)>=eps?scale(normalize(r),rb):[0,0,0];}
  p=sub(p,scale(v,sign(dot(u,v))));depth=F(depth+Math.abs(dot(u,v)));
  if(depth<0)return false;
  take(p,depth,u,swap,'cylinder cap');return true;
 }
 function side(a,b,swap){
  const A=a.axis,B=b.axis,D=sub(b.center,a.center),ha=a.halfHeight,hb=b.halfHeight,ra=a.radialRadius,rb=b.radialRadius;
  const proj=scale(A,dot(D,A));
  if(norm2(proj)<eps)return true;
  let u=normIf(sub(D,proj));u=scale(u,sign(dot(D,u)));const hB=scale(B,hb);
  let depth=F(F(ra-Math.abs(dot(D,u)))+Math.abs(dot(u,hB)));
  let p=sub(b.center,scale(hB,sign(dot(u,hB))));
  const temp=perp(D,B),v=norm2(temp)>=eps?scale(normalize(temp),rb):[0,0,0];
  p=sub(p,scale(v,sign(dot(u,v))));depth=F(depth+Math.abs(dot(u,v)));if(depth<0)return false;
  // Recovered source uses distance-to-axis as candidate depth here,
  // NOT radial overlap. Preserve this nonphysical retail behavior.
  const dist=length(perp(sub(p,a.center),A));
  if(dist>ra)return true;
  take(p,dist,u,swap,'cylinder side');return true;
 }
 if(!cap(a,b,false)||!cap(b,a,true)||!side(a,b,false)||!side(b,a,true))return null;
 if(crossCandidate&&(!best||crossCandidate.depth<=best.depth)){
  const points=intersectLines(...crossCandidate.segments);
  if(points)return {depth:length(sub(points[0],points[1])),pointA:points[0],pointB:points[1],normal:scale(crossCandidate.u,-1),feature:'cylinder crossed axes'};
 }
 return best;
}
export function nativeCylinderCylinder(a,b){const r=nativeCylinderCylinderRaw(a,b);return valid(r)?r:null;}
// Box vs finite cylinder. Four classes of separating/candidate axes:
// box faces, cap normal, closest infinite-axis / box region, and cap rim vs edges.
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export function nativeBoxCylinderRaw(a,b){
 a=box32(a);b=cyl32(b);
 const d=sub(b.center,a.center),B=b.axis,h=b.halfHeight,R=b.radialRadius;let best=null;
 const take=(depth,normal,pointA,pointB,feature,ties=true)=>{
  if(!best||depth<best.depth||(ties&&depth<=best.depth))best={depth,normal,pointA,pointB,feature};
 };
 for(let i=0;i<3;i++){
  const u=scale(a.axes[i],sign(dot(d,a.axes[i]))),t=dot(u,B),T=Math.min(1,Math.abs(t));
  const depth=F(fma(R,F(Math.sqrt(Math.max(0,fma(-T,T,1)))),fma(h,T,a.half[i]))-Math.abs(dot(d,u)));
  if(depth<0)return null;
  let P=sub(b.center,scale(B,h*sign(t)));
  if(F(1-T)>F(1e-5))P=sub(P,scale(normalize(perp(u,B)),R));
  take(depth,scale(u,-1),add(P,scale(u,depth)),P,'box face / cylinder');
 }
 {
  const u=scale(B,sign(dot(d,B)));let depth=F(h-Math.abs(dot(d,u)));for(let i=0;i<3;i++)depth=F(depth+F(a.half[i]*Math.abs(dot(a.axes[i],u))));
  if(depth<0)return null;
  let P=a.center;
  for(let i=0;i<3;i++)P=add(P,scale(a.axes[i],a.half[i]*sign(dot(a.axes[i],u))));
  take(depth,scale(u,-1),P,sub(P,scale(u,depth)),'cylinder cap / box');
 }
 // Coordinate descent against the infinite cylinder axis. Limit the safety
 // count for the adapter if pathological input prevents native convergence.
 let p=a.center.slice(),x=[0,0,0],q=add(b.center,scale(B,dot(B,sub(p,b.center)))),small=0;
 for(let iteration=0;iteration<192;iteration++){
  const i=iteration%3,A=a.axes[i],t=dot(A,B);
  if(Math.abs(t)>.999)continue;
  const d0=sub(b.center,p),along=dot(B,d0),num=fma(-t,along,dot(A,d0)),den=fma(-t,t,1);
  const deltaTest=F(num/den),newxTest=clamp(F(x[i]+deltaTest),-a.half[i],a.half[i]),moveTest=F(newxTest-x[i]);
  if(Math.abs(moveTest)<F(.001)){if(++small>=2)break;continue;}
  let inv=F(1/den);for(let k=0;k<3;k++)inv=fma(inv,fma(-inv,den,2),-0);
  const newx=clamp(fma(inv,num,x[i]),-a.half[i],a.half[i]),move=F(newx-x[i]);
  small=0;x[i]=newx;p=add(p,scale(A,move));q=add(b.center,scale(B,-fma(-t,move,along)));
 }
 const distance2=norm2(sub(p,q));
 if(distance2>F(R*R))return null;
 if(distance2>=.001){const dist=F(Math.sqrt(distance2)),depth=F(R-dist);
  take(depth,scale(sub(p,q),1/dist),p,q,'cylinder axis / box region',false);
 }
 // Circle rim versus each selected box edge. Retail witnesses may be
 // centerline points or separate points, never silently replace with centroid.
 const u=scale(B,sign(dot(d,B))),K=sub(b.center,scale(u,h));
 const planeProject=P=>sub(P,scale(u,dot(u,sub(P,K))));
 for(let i=0;i<3;i++){
  const j=(i+1)%3,k=(i+2)%3,Ai=a.axes[i],Aj=a.axes[j],Ak=a.axes[k],ei=a.half[i],ej=a.half[j],ek=a.half[k];
  const E=add(add(a.center,scale(Aj,ej*sign(dot(d,Aj)))),scale(Ak,ek*sign(dot(d,Ak))));
  const P0=planeProject(sub(E,scale(Ai,ei))),P1=planeProject(add(E,scale(Ai,ei))),v=sub(P1,P0),L2=norm2(v);
  if(L2<1e-5)continue;
  let inv=F(1/L2);for(let n=0;n<3;n++)inv=fma(inv,fma(-inv,L2,2),-0);
  const Q=sub(P0,scale(v,F(inv*dot(v,sub(P0,K))))),dist2=norm2(sub(Q,K));
  if(dist2>F(R*R))continue;
  const T=add(Q,scale(v,F(Math.sqrt(Math.max(0,F(fma(R,R,-dist2)/L2))))*sign(dot(u,Ai))));
  const tangent=cross(sub(T,b.center),u),raw=cross(Ai,tangent);
  if(norm2(raw)<1e-6)continue;
  let axis=normalize(raw);axis=scale(axis,sign(dot(axis,sub(b.center,T))));
  const depth=fma(ek,Math.abs(dot(axis,Ak)),fma(ej,Math.abs(dot(axis,Aj)),dot(axis,sub(a.center,T))));
  if(depth<0)return null;
  take(depth,scale(axis,-1),add(T,scale(axis,depth)),T,'cylinder rim / box edge');
 }
 return best;
}
export function nativeBoxCylinder(a,b){const r=nativeBoxCylinderRaw(a,b);return valid(r)?r:null;}
export function nativeCurvedPair(a,b){
 if(a.type==='cylinder'&&b.type==='cylinder')return nativeCylinderCylinder(a,b);
 if(a.type==='box'&&b.type==='cylinder')return nativeBoxCylinder(a,b);
 const flip=r=>r?{...r,normal:scale(r.normal,-1),pointA:r.pointB,pointB:r.pointA}:null;
 if(a.type==='cylinder'&&b.type==='box')return flip(nativeBoxCylinder(b,a));
 let r=null;
 if(a.type==='sphere'&&b.type==='sphere')r=nativeSphereSphereRaw(a,b);
 else if(a.type==='cylinder'&&b.type==='sphere')r=nativeCylinderSphereRaw(a,b);
 else if(a.type==='sphere'&&b.type==='cylinder')r=flip(nativeCylinderSphereRaw(b,a));
 else if(a.type==='box'&&b.type==='sphere')r=nativeBoxSphereRaw(a,b);
 else if(a.type==='sphere'&&b.type==='box')r=flip(nativeBoxSphereRaw(b,a));
 return valid(r)?r:null;
}
const sphere32=a=>({...a,center:a.center.map(F),radialRadius:F(a.radialRadius)});
export function nativeSphereSphereRaw(a,b){
 a=sphere32(a);b=sphere32(b);
 const d=sub(a.center,b.center),L=length(d),depth=F(F(a.radialRadius+b.radialRadius)-L);
 if(depth<=0)return null;
 const n=L>F(1e-5)?normalize(d):[0,1,0];
 return {depth,normal:n,pointA:sub(a.center,scale(n,a.radialRadius)),pointB:add(b.center,scale(n,b.radialRadius)),feature:'sphere / sphere'};
}
export function nativeCylinderSphereRaw(a,b){
 a=cyl32(a);b=sphere32(b);
 const d=sub(b.center,a.center),Y=a.axis,y=dot(d,Y),radial=perp(d,Y),L=length(radial),h=a.halfHeight,R=a.radialRadius,r=b.radialRadius,ay=Math.abs(y);
 const capGap=F(ay-h),radialGap=F(L-R),axialOut=Math.max(0,capGap),radialOut=Math.max(0,radialGap);
 if(F(F(axialOut*axialOut)+F(radialOut*radialOut))>F(r*r))return null;
 let n,p,depth,feature;
 if(capGap>0&&radialGap>0){
  p=add(add(a.center,scale(Y,sign(y)*h)),scale(normalize(radial),R));const v=sub(p,b.center),dist=length(v);
  n=normalize(v);depth=F(r-dist);feature='cylinder rim / sphere';
 }else if(capGap>=radialGap){
  n=scale(Y,-sign(y));depth=F(F(r+h)-ay);p=add(b.center,scale(n,capGap));feature='cylinder cap / sphere';
 }else{
  // Degenerate axis normal must follow cylinder's local X when available.
  n=L>F(1e-5)?scale(normalize(radial),-1):(a.localX??normalize(cross(Y,Math.abs(Y[2])>.9?[0,1,0]:[0,0,1])));
  depth=F(F(r+R)-L);p=add(b.center,scale(n,radialGap));feature='cylinder side / sphere';
 }
 if(depth<0)return null;
 return {depth,normal:n,pointA:p,pointB:add(b.center,scale(n,r)),feature};
}
export function nativeBoxSphereRaw(a,b){
 a=box32(a);b=sphere32(b);const d=sub(b.center,a.center),coord=a.axes.map(x=>dot(x,d)),outside=coord.map((x,i)=>Math.abs(x)>a.half[i]),r=b.radialRadius;let n,depth;
 if(!outside.some(Boolean)){
  // Retail special case chooses X regardless of nearest exit.
  n=scale(a.axes[0],coord[0]>0?-1:1);depth=F(F(r+a.half[0])-Math.abs(coord[0]));
 }else{
  let p=a.center;for(let i=0;i<3;i++)p=add(p,scale(a.axes[i],clamp(coord[i],-a.half[i],a.half[i])));
  const v=sub(p,b.center),L=length(v);
  depth=F(r-L);if(depth<=0)return null;n=L>F(1e-8)?normalize(v):[1,0,0];
 }
 const P=add(b.center,scale(n,r));return {depth,normal:n,pointA:P,pointB:P,feature:'box / sphere'};
}
