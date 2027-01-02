// Independent articulated-body impulse solver. World-coordinate 6D motion
// convention [angular xyz, linear xyz]; wrench [moment xyz, force xyz].
// Source trace uses a swapped block ordering; the elimination structure,
// scalar limit rules and thresholds mirror the recovered native routines.
// This is a mathematical implementation, not copied game instructions.
const Z=()=>Array(6).fill(0),zeros=(r,c)=>Array.from({length:r},()=>Array(c).fill(0));
const eye=n=>Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>+(i===j)));
const add=(a,b)=>a.map((v,i)=>v+b[i]),sub=(a,b)=>a.map((v,i)=>v-b[i]),scale=(v,s)=>v.map(x=>x*s),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mv=(m,v)=>m.map(r=>dot(r,v)),transpose=m=>m[0].map((_,j)=>m.map(row=>row[j]));
const mm=(a,b)=>{const t=transpose(b);return a.map(row=>t.map(col=>dot(row,col)));};
const plus=(a,b)=>a.map((r,i)=>add(r,b[i])),outer=(a,b)=>a.map(x=>scale(b,x));
const mscale=(a,s)=>a.map(r=>scale(r,s));
const skew=v=>[[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]];
const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));
function finite(v){return v.every(Number.isFinite)}
// Source root 6×6 solve uses partial pivot and threshold 1e-5.
// Throw instead of returning unstable output if a supplied model is singular.
export function solveDense(matrix,rhs,threshold=1e-5){
 const n=rhs.length,a=matrix.map((r,i)=>[...r,rhs[i]]);
 for(let i=0;i<n;i++){
  let p=i;for(let j=i+1;j<n;j++)if(Math.abs(a[j][i])>Math.abs(a[p][i]))p=j;
  if(!Number.isFinite(a[p][i])||Math.abs(a[p][i])<threshold)throw Error('Singular articulated matrix');
  [a[p],a[i]]=[a[i],a[p]];
  for(let j=i+1;j<n;j++){const k=a[j][i]/a[i][i];for(let c=i;c<=n;c++)a[j][c]-=k*a[i][c];}
 }
 const x=Array(n).fill(0);
 for(let i=n-1;i>=0;i--){let v=a[i][n];for(let j=i+1;j<n;j++)v-=a[i][j]*x[j];x[i]=v/a[i][i];}
 return x;
}
// Link origin can be at the joint, away from its center of mass.
// Inertia is expressed about COM in the same world axes. Positive mass.
export function spatialInertia(mass,inertia,comOffset=[0,0,0]){
 if(!(mass>0)||!finite(comOffset)||!inertia.every(finite))throw Error('Invalid link mass/inertia');
 const C=skew(comOffset),I=zeros(6,6),parallel=mm(transpose(C),C);
 for(let i=0;i<3;i++)for(let j=0;j<3;j++){
  I[i][j]=inertia[i][j]+mass*parallel[i][j];
  I[i][j+3]=mass*C[i][j];I[i+3][j]=-mass*C[i][j];I[i+3][j+3]=i===j?mass:0;
 }
 return I;
}
export function shiftMotion(r){
 const X=eye(6),C=skew(r);
 for(let i=0;i<3;i++)for(let j=0;j<3;j++)X[i+3][j]=-C[i][j];
 return X;
}
function motionSubspace(link){
 if(link.type==='fixed'||link.type===0)return null;
 const n=link.axis,mag=Math.hypot(...n);if(!(mag>1e-8))throw Error('Zero joint axis');
 const u=scale(n,1/mag);
 if(link.type==='revolute'||link.type===1)return [...u,0,0,0];
 if(link.type==='prismatic'||link.type===2)return [0,0,0,...u];
 throw Error('Unknown joint kind');
}
function validate(links){
 if(!links.length||links[0].parent!==-1)throw Error('Tree must start with root');
 for(let i=1;i<links.length;i++)if(!Number.isInteger(links[i].parent)||links[i].parent<0||links[i].parent>=i)throw Error('Parent must precede child');
}
// Input: parent-first tree snapshot, world joint origins/axes, COM offset,
// COM inertia matrices. Root free unless fixedRoot. Each external impulse is
// moment and force at its link origin; joint impulses act internally.
export function articulatedImpulse(links,{external=[],jointImpulse=[],fixedRoot=false}={}){
 validate(links);
 const n=links.length,IA=links.map(l=>spatialInertia(l.mass,l.inertia,l.comOffset)),P=links.map((_,i)=>external[i]?.slice()??Z()),X=links.map((l,i)=>i?shiftMotion(sub(l.origin,links[l.parent].origin)):null),S=links.map((l,i)=>i?motionSubspace(l):null);
 const U=Array(n),D=Array(n),Q=Array(n);
 // Inward elimination: source uses U, D, rank-one inertia reduction, and
 // projected wrench. Transform each child's result to parent origin.
 for(let i=n-1;i>=1;i--){
  const l=links[i],p=l.parent;let inertia=IA[i],force=P[i];
  if(S[i]){
   const u=U[i]=mv(inertia,S[i]),d=D[i]=dot(S[i],u);
   if(!(d>1e-10))throw Error('Singular joint axis inertia');
   Q[i]=(jointImpulse[i]??0)+dot(S[i],force);
   inertia=plus(inertia,mscale(outer(u,u),-1/d));
   force=sub(force,scale(u,Q[i]/d));
  }
  const xt=transpose(X[i]);
  IA[p]=plus(IA[p],mm(mm(xt,inertia),X[i]));
  P[p]=add(P[p],mv(xt,force));
 }
 const motion=Array(n),rates=Array(n).fill(0);
 motion[0]=fixedRoot?Z():solveDense(IA[0],P[0]);
 // Outward restoration: recover each scalar joint response from parent's
 // twist and its eliminated impulse, then add the relative twist.
 for(let i=1;i<n;i++){
  const parent=mv(X[i],motion[links[i].parent]);
  if(S[i]){rates[i]=(Q[i]-dot(U[i],parent))/D[i];motion[i]=add(parent,scale(S[i],rates[i]));}
  else motion[i]=parent;
 }
 return {motion,rates,rootEffectiveInertia:IA[0],jointEffectiveInertia:D};
}
export function pointWrench(links,index,point,force){
 const external=links.map(()=>Z());external[index]=[...cross(sub(point,links[index].origin),force),...force];return external;
}
export function pointMotion(links,index,point,spatial){
 return add(spatial.slice(3),cross(spatial.slice(0,3),sub(point,links[index].origin)));
}
// 3 unit impulses probe the full effective point-response matrix, as
// described in native 0x62F670. Use same contact frame basis as ordinary solver.
export function articulatedPointResponse(links,index,point,axes,options={}){
 const columns=axes.map(axis=>{
  const res=articulatedImpulse(links,{...options,external:pointWrench(links,index,point,axis)});
  return pointMotion(links,index,point,res.motion[index]);
 });
 return axes.flatMap(axis=>columns.map(col=>dot(axis,col)));
}
// Independent generalized mass-matrix construction for verification; not
// used in the recursive implementation.
export function denseArticulatedReference(links,{external=[],jointImpulse=[],fixedRoot=false}={}){
 validate(links);const S=links.map((l,i)=>i?motionSubspace(l):null);
 let n=fixedRoot?0:6;const jointCols=S.map(s=>s?n++:-1);
 if(n===0)return {motion:links.map(()=>Z()),rates:links.map(()=>0)};
 const jac=links.map(()=>zeros(6,n));
 if(!fixedRoot)for(let k=0;k<6;k++)jac[0][k][k]=1;
 for(let i=1;i<links.length;i++){
  jac[i]=mm(shiftMotion(sub(links[i].origin,links[links[i].parent].origin)),jac[links[i].parent]);
  if(S[i])for(let k=0;k<6;k++)jac[i][k][jointCols[i]]=S[i][k];
 }
 let M=zeros(n,n),p=Array(n).fill(0);
 for(let i=0;i<links.length;i++){
  const l=links[i],J=jac[i],JT=transpose(J),I=spatialInertia(l.mass,l.inertia,l.comOffset);
  M=plus(M,mm(mm(JT,I),J));p=add(p,mv(JT,external[i]??Z()));
  if(jointCols[i]>=0)p[jointCols[i]]+=jointImpulse[i]??0;
 }
 const q=solveDense(M,p);return {motion:jac.map(J=>mv(J,q)),rates:jointCols.map(c=>c<0?0:q[c])};
}
// Native scalar bounds and sentinel behavior, source 0x635638. Input state
// remains in our positive-axis coordinates. For large-speed limit impulses,
// caller supplies full tree and this function uses its scalar joint response.
export function applyJointLimits(links,state,{fixedRoot=false}={}){
 const result=state.map(s=>({...s})),rootDelta=Z(),motion=links.map(()=>Z());
 for(let i=1;i<links.length;i++){
  if(!motionSubspace(links[i]))continue;
  const s=result[i],l=links[i],offset=l.offset??0,e=l.restitution??0;
  const lo=l.min??-Infinity,hi=l.max??Infinity;
  for(const [bound,sign] of [[lo,-1],[hi,1]]){
   if(!Number.isFinite(bound)||Math.abs(bound)>=3.402823466e38)continue;
   const d=sign*(s.q-offset-bound);
   if(d<=0)continue;
   s.q-=sign*Math.min(d,.01);
   const v=s.v;
   if(sign*v<=0)continue;
   if(sign*v<.05)s.v=clamp(-e*v,-100,100);
   else{
    const unit=links.map(()=>0);unit[i]=1;
    const response=articulatedImpulse(links,{jointImpulse:unit,fixedRoot});
    const impulse=-(1+e)*v/response.rates[i];
    if(Math.abs(impulse)<1e6&&Number.isFinite(impulse)){
     for(let j=0;j<links.length;j++){result[j].v+=response.rates[j]*impulse;motion[j]=add(motion[j],scale(response.motion[j],impulse));}
     for(let j=0;j<6;j++)rootDelta[j]+=response.motion[0][j]*impulse;
    }
   }
  }
  if((l.type==='revolute'||l.type===1)&&!Number.isFinite(lo)&&!Number.isFinite(hi))s.q%=2*Math.PI;
 }
 return {state:result,rootDelta,motion};
}
export function integrateScalarJoint(q,v,a,dt){return {q:q+v*dt+.5*a*dt*dt,v:clamp(v+a*dt,-100,100)};}
