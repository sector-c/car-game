import {nativeCurvedPair} from './native-curved-contact.js';
// Independent geometry primitives for the source-informed collision pilot.
// OBB SAT and witnesses follow recovered retail structure. Wheel-cylinder
// polyhedral SAT below is explicitly an interim 24-sided approximation.
export const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),scale=(a,k)=>a.map(x=>x*k);
export const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export const length=a=>Math.hypot(...a),normalize=a=>length(a)>1e-12?scale(a,1/length(a)):[1,0,0];
export const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
export const basisTransform=(basis,v)=>add(add(scale(basis[0],v[0]),scale(basis[1],v[1])),scale(basis[2],v[2]));
export const identity=[[1,0,0],[0,1,0],[0,0,1]];
const sign=x=>x<0?-1:1; // canonical zero tie in the independent adapter
const halfAxis=(a,i)=>scale(a.axes[i],a.half[i]);
export const box=(center,axes,half,material='Car',name='Box')=>({type:'box',center,axes,half,material,name,radius:length(half)});
export const cylinder=(center,axis,halfHeight,radius,material='Tyre',name='Wheel',localX=null)=>({type:'cylinder',center,axis:normalize(axis),localX,halfHeight,radialRadius:radius,material,name,radius:Math.hypot(halfHeight,radius)});
export const sphere=(center,radius,material='Car',name='Sphere')=>({type:'sphere',center,radialRadius:radius,radius,material,name});
function boxExtent(b,n){return b.axes.reduce((s,a,i)=>s+Math.abs(dot(a,n))*b.half[i],0);}
function boxSupport(b,n,factor=1){let p=b.center;for(let i=0;i<3;i++)p=add(p,scale(halfAxis(b,i),factor*sign(dot(n,b.axes[i]))));return p;}
function supportEdge(b,n,i,factor=1){let p=b.center;for(let j=0;j<3;j++)if(j!==i)p=add(p,scale(halfAxis(b,j),factor*sign(dot(n,b.axes[j]))));const e=halfAxis(b,i);return [add(p,e),sub(p,e)];}
// Closest points on finite segments, clamped in both dimensions.
export function closestSegments(p,q,r,s){
 const d=sub(q,p),e=sub(s,r),w=sub(p,r),a=dot(d,d),b=dot(d,e),c=dot(e,e),u=dot(d,w),v=dot(e,w),det=a*c-b*b;
 let t=0,h=0;
 if(a<1e-14&&c<1e-14)return [p,r];
 if(a<1e-14)h=clamp(v/c,0,1);
 else if(c<1e-14)t=clamp(-u/a,0,1);
 else{
  t=det>1e-14?clamp((b*v-c*u)/det,0,1):0;h=(b*t+v)/c;
  if(h<0){h=0;t=clamp(-u/a,0,1);}else if(h>1){h=1;t=clamp((b-u)/a,0,1);}
 }
 return [add(p,scale(d,t)),add(r,scale(e,h))];
}
// 3 face axes A, 3 face axes B, then 9 cross axes. Minimum overlap
// within each pair, later ties replace earlier axis, B→A normal.
export function boxContact3D(a,b){
 const delta=sub(b.center,a.center);let best=null;
 const test=(axis,kind,i,j)=>{
  const projection=dot(delta,axis),u=scale(axis,sign(projection)),overlap=boxExtent(a,u)+boxExtent(b,u)-Math.abs(projection);
  if(overlap<0)return false;
  if(!best||overlap<=best.depth)best={depth:overlap,u,kind,i,j};
  return true;
 };
 for(let i=0;i<3;i++)if(!test(a.axes[i],'faceA',i,-1))return null;
 for(let j=0;j<3;j++)if(!test(b.axes[j],'faceB',-1,j))return null;
 for(let i=0;i<3;i++)for(let j=0;j<3;j++){
  const axis=cross(a.axes[i],b.axes[j]),l2=dot(axis,axis);
  if(l2<1e-6)continue;
  if(!test(scale(axis,1/Math.sqrt(l2)),'edge',i,j))return null;
 }
 if(!best||best.depth<=1e-5)return null;
 const {u,kind,i,j}=best;let pa,pb;
 if(kind==='faceA')pa=pb=boxSupport(b,u,-1);
 else if(kind==='faceB')pa=pb=boxSupport(a,scale(u,-1),-1);
 else [pa,pb]=closestSegments(...supportEdge(a,u,i),...supportEdge(b,u,j,-1));
 return {normal:scale(u,-1),depth:best.depth,pointA:pa,pointB:pb,feature:kind};
}
const CYL_SIDES=24;
function poly(s){
 if(s.type==='box'){
  const vertices=[];
  for(let i of [-1,1])for(let j of [-1,1])for(let k of [-1,1])vertices.push(add(s.center,basisTransform(s.axes,[i*s.half[0],j*s.half[1],k*s.half[2]])));
  return {vertices,normals:s.axes,edges:s.axes};
 }
 const u=normalize(cross(s.axis,Math.abs(s.axis[1])>.9?[1,0,0]:[0,1,0])),v=cross(s.axis,u),vertices=[],normals=[s.axis],edges=[s.axis];
 for(let i=0;i<CYL_SIDES;i++){
  const angle=2*Math.PI*i/CYL_SIDES,mid=angle+Math.PI/CYL_SIDES,radial=add(scale(u,Math.cos(angle)),scale(v,Math.sin(angle)));
  for(let sign of [-1,1])vertices.push(add(add(s.center,scale(s.axis,sign*s.halfHeight)),scale(radial,s.radialRadius)));
  if(i<CYL_SIDES/2){normals.push(add(scale(u,Math.cos(mid)),scale(v,Math.sin(mid))));edges.push(add(scale(u,-Math.sin(mid)),scale(v,Math.cos(mid))));}
 }
 return {vertices,normals,edges};
}
function extrema(vertices,n){let lo=Infinity,hi=-Infinity,a,b;for(const v of vertices){const d=dot(v,n);if(d<lo){lo=d;a=v;}if(d>hi){hi=d;b=v;}}return {lo,hi,a,b};}
// SAT on convex cylinder proxy. This is NOT retail's exact curved-surface
// solver; its inradius error is <0.86% for 24 sides.
function cylinderProxyContact(a,b){
 const A=poly(a),B=poly(b),axes=[...A.normals,...B.normals];
 for(const ae of A.edges)for(const be of B.edges){const n=cross(ae,be);if(dot(n,n)>1e-6)axes.push(normalize(n));}
 let best=null;
 for(const axis of axes){
  const aa=extrema(A.vertices,axis),bb=extrema(B.vertices,axis);
  const d1=aa.hi-bb.lo,d2=bb.hi-aa.lo;if(d1<0||d2<0)return null;
  const depth=Math.min(d1,d2);
  if(!best||depth<best.depth)best=d1<=d2?{depth,normal:scale(axis,-1),pointA:aa.b,pointB:bb.a,feature:'cylinder proxy'}:{depth,normal:axis,pointA:aa.a,pointB:bb.b,feature:'cylinder proxy'};
 }
 return best?.depth>1e-5?best:null;
}
export function primitiveContact(a,b,curved=false){
 if(length(sub(a.center,b.center))>a.radius+b.radius)return null;
 const r=a.type==='box'&&b.type==='box'?boxContact3D(a,b):curved||a.type==='sphere'||b.type==='sphere'?nativeCurvedPair(a,b):cylinderProxyContact(a,b);
 return r?{...r,materialA:a.material,materialB:b.material,partA:a.name,partB:b.name}:null;
}
// Broad bounds are used to reject, never as the response geometry.
// Greatest valid detail overlap wins, strict > as in recovered body pair query.
export function compoundContact(a,b,curved=false){
 if(length(sub(a.bound.center,b.bound.center))>a.bound.radius+b.bound.radius)return null;
 if(!boxContact3D(a.bound,b.bound))return null;
 let best=null;
 for(const x of a.parts)for(const y of b.parts){const r=primitiveContact(x,y,curved);if(r&&(!best||r.depth>best.depth))best=r;}
 return best;
}
export function compoundBounds(parts){
 // Conservative world AABB around rotated, independent parts.
 const low=[Infinity,Infinity,Infinity],high=[-Infinity,-Infinity,-Infinity];
 for(const p of parts)for(let k=0;k<3;k++){
  const axis=identity[k],extent=p.type==='box'?boxExtent(p,axis):p.type==='sphere'?p.radialRadius:p.halfHeight*Math.abs(p.axis[k])+p.radialRadius*Math.sqrt(Math.max(0,1-p.axis[k]**2));
  low[k]=Math.min(low[k],p.center[k]-extent);high[k]=Math.max(high[k],p.center[k]+extent);
 }
 return box(scale(add(low,high),.5),identity,scale(sub(high,low),.5),'Default','Broad bound');
}
