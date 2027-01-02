import assert from 'node:assert/strict';
import {articulatedImpulse,denseArticulatedReference,articulatedPointResponse,pointWrench,pointMotion,spatialInertia,applyJointLimits,integrateScalarJoint} from './dist/js/articulated-impulse.js';
const near=(a,b,tol=1e-8)=>assert(Math.abs(a-b)<=tol,Math.abs(a-b)+' error: '+a+' vs '+b);
const vecNear=(a,b,tol)=>a.forEach((v,i)=>near(v,b[i],tol));
const I=(a,b,c)=>[[a,0,0],[0,b,0],[0,0,c]];
const root={parent:-1,type:'fixed',origin:[0,0,0],mass:1000,inertia:I(2000,3000,1000)};
const hinge={parent:0,type:'revolute',axis:[0,1,0],origin:[0,0,1],mass:50,inertia:I(20,30,20),comOffset:[.5,0,0]};
const slider={parent:1,type:'prismatic',axis:[0,0,1],origin:[1,0,1],mass:20,inertia:I(2,3,2),comOffset:[0,0,.1]};
const links=[root,hinge,slider];
let f=pointWrench(links,2,[1.3,.4,1.4],[150,300,100]);let a=articulatedImpulse(links,{external:f}),b=denseArticulatedReference(links,{external:f});
a.motion.forEach((v,i)=>vecNear(v,b.motion[i],1e-8));vecNear(a.rates,b.rates,1e-8);
const K=articulatedPointResponse(links,2,[1.3,.4,1.4],I(1,1,1));
for(let i=0;i<3;i++){assert(K[i*3+i]>0);for(let j=0;j<3;j++)near(K[i*3+j],K[j*3+i],1e-9);}
const limitLinks=[root,{...hinge,min:-.2,max:.6,restitution:.3}];
let state=applyJointLimits(limitLinks,[{q:0,v:0},{q:.7,v:2}]);near(state.state[1].q,.69);near(state.state[1].v,-.6,1e-8);
state=applyJointLimits(limitLinks,[{q:0,v:0},{q:.7,v:.02}]);near(state.state[1].v,-.006);
state=applyJointLimits(limitLinks,[{q:0,v:0},{q:-.3,v:-1}]);near(state.state[1].q,-.29);near(state.state[1].v,.3);
state=applyJointLimits([root,hinge],[{q:0,v:0},{q:7,v:0}]);near(state.state[1].q,7%(2*Math.PI));
assert.deepEqual(integrateScalarJoint(1,2,3,0.1),{q:1.2149999999999999,v:2.3});
let seed=0x12345678;const rand=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296),rng=(lo,hi)=>lo+(hi-lo)*rand(),v=(lo,hi)=>Array.from({length:3},()=>rng(lo,hi));
let max=0,free=0,fixed=0;
for(let trial=0;trial<1000;trial++){
 const n=2+Math.floor(rand()*6),ls=[];
 for(let i=0;i<n;i++){
  const parent=i?Math.floor(rand()*i):-1,kind=i?['revolute','prismatic','fixed'][Math.floor(rand()*3)]:'fixed';
  ls.push({parent,type:kind,axis:v(-1,1),origin:v(-2,2),mass:rng(5,1000),inertia:I(rng(2,200),rng(2,200),rng(2,200)),comOffset:v(-.5,.5)});
 }
 const external=ls.map(()=>Array.from({length:6},()=>rng(-30,30))),jointImpulse=ls.map(()=>rng(-4,4)),fixedRoot=trial%2===0;
 const opts={external,jointImpulse,fixedRoot};
 const a=articulatedImpulse(ls,opts),b=denseArticulatedReference(ls,opts);
 for(let i=0;i<n;i++){max=Math.max(max,Math.abs(a.rates[i]-b.rates[i]),...a.motion[i].map((v,j)=>Math.abs(v-b.motion[i][j])));vecNear(a.motion[i],b.motion[i],1e-7);near(a.rates[i],b.rates[i],1e-7);}
 if(fixedRoot)fixed++;else free++;
}
console.log({chains:1000,fixed,free,maxAbsError:max,pointK:K});
console.log('Independent articulated impulse solver/dense generalized mass comparison, joint limits and full-point response passed.');
import {readFile} from 'node:fs/promises';
const fixtures=JSON.parse(await readFile('articulated-native-fixtures.json','utf8'));
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),add=(a,b)=>a.map((v,i)=>v+b[i]),mv=(m,v)=>m.map(r=>dot(r,v)),tr=m=>m[0].map((_,j)=>m.map(r=>r[j])),mm=(a,b)=>a.map(r=>tr(b).map(c=>dot(r,c)));
for(const f of fixtures){
 let Q=I(1,1,1),origin=[0,0,0],ls=[];
 for(let i=0;i<f.mass.length;i++){
  let j=f.joints[i-1];
  if(j){origin=add(origin,mv(Q,j.t));Q=mm(Q,j.R);}
  ls.push({parent:i-1,type:j?.kind??'fixed',origin:origin.slice(),axis:j?mv(Q,j.S.slice(j.kind==='revolute'?0:3,j.kind==='revolute'?3:6)):null,mass:f.mass[i],inertia:mm(mm(Q,I(...f.inertia[i])),tr(Q))});
 }
 const target=ls.length-1,point=add(origin,mv(Q,f.point)),force=mv(Q,f.force);
 const r=articulatedImpulse(ls,{external:pointWrench(ls,target,point,force)});
 vecNear(r.motion[0],f.expectedNative.rootTwist,3e-6);vecNear(r.rates.slice(1),f.expectedNative.jointRates,3e-6);
 const local=[...mv(tr(Q),r.motion[target].slice(0,3)),...mv(tr(Q),r.motion[target].slice(3))];
 vecNear(local,f.expectedNative.targetTwist,3e-6);vecNear(mv(tr(Q),pointMotion(ls,target,point,r.motion[target])),f.expectedNative.targetPointVelocity,3e-6);
 console.log(f.name,'source fixture passed');
}
import {solveArticulatedContact} from './dist/js/articulated-contact.js';
const aTree={links,index:2,motion:links.map(()=>[0,0,0,0,0,-2]),rates:[0,0,0],fixedRoot:false};
const contact=solveArticulatedContact(aTree,null,{pointA:[1.3,.4,1.4],pointB:[1.3,.4,1.4],normal:[0,0,1],depth:.003,materialA:'Car',materialB:'Concrete'});
assert(contact.impulse[2]>0);assert(contact.bodyA.rates.some(v=>Math.abs(v)>.001));assert(contact.bodyA.motion.every(m=>m.every(Number.isFinite)));
console.log('Coupled source-informed articulated contact impulse adapter passed.');
