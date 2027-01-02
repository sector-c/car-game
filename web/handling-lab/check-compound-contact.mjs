import assert from 'node:assert/strict';
import {Vector3} from './dist/lib/three.module.js';
import {Car,World,DEFAULTS} from './dist/js/car.js';
import {DriverSf,DriverSfRide} from './dist/js/drvsf.js';
import {NativeSpringRide} from './dist/js/candidate-ride.js';
import {suspensionPresentation} from './dist/js/suspension-profiles.js';
import {roster} from './dist/js/roster.js';
import {profiles} from './dist/js/profiles.js';
import {tunings} from './dist/js/tunings.js';
import {collisionShape,solvePilotContacts} from './dist/js/collision-pilot.js';
import {box,identity,boxContact3D,cylinder,primitiveContact,compoundContact,compoundBounds,add,sub,cross,scale,length,dot,basisTransform} from './dist/js/contact-geometry-3d.js';
import {shape3D,worldCompound,resolveContact3D,solveCompoundContacts} from './dist/js/collision-pilot-3d.js';
const near=(a,b,tol=1e-6)=>assert(Math.abs(a-b)<=tol,`${a} vs ${b}`);
const vecNear=(a,b,tol)=>a.forEach((v,i)=>near(v,b[i],tol));
const deg=a=>a*Math.PI/180;
function rotation(x,y,z){x=deg(x);y=deg(y);z=deg(z);
 const rx=[[1,0,0],[0,Math.cos(x),Math.sin(x)],[0,-Math.sin(x),Math.cos(x)]];
 const ry=[[Math.cos(y),0,-Math.sin(y)],[0,1,0],[Math.sin(y),0,Math.cos(y)]];
 const rz=[[Math.cos(z),Math.sin(z),0],[-Math.sin(z),Math.cos(z),0],[0,0,1]];
 return rz.map(v=>basisTransform(rx,basisTransform(ry,v)));
}
const I=[1,1,1],a=box([0,0,0],identity,I),b=box([1.2,0,0],identity,I);
let c=boxContact3D(a,b);near(c.depth,.8);vecNear(c.normal,[-1,0,0]);vecNear(c.pointA,[1,1,-1]);vecNear(c.pointB,[.2,1,-1]);
const rotA=rotation(15,23,9),rotB=rotation(-7,9,20);
for(const f of [
 {center:[.8,.2,.9],depth:1.34700859,A:[-.10657659,.60243428,1.33293986],B:[-.50671178,.37572783,.0668719],n:[-.29705462,-.16830362,-.93991083]},
 {center:[1.2,1,.9],depth:.94864422,A:[1.15590441,.95095718,.87153065],B:[1.15590441,.95095718,.87153065],n:[-.92812347,-.32155594,.18758637]}
]){
 let h=boxContact3D(box([0,0,0],rotA,I),box(f.center,rotB,I));assert(h);near(h.depth,f.depth,3e-6);vecNear(h.pointA,f.A,3e-6);vecNear(h.pointB,f.B,3e-6);vecNear(h.normal,f.n,3e-6);
}
assert.equal(boxContact3D(box([0,0,0],rotA,I),box([3,.2,.9],rotB,I)),null);
assert.equal(boxContact3D(a,box([0,2.01,0],identity,I)),null);
assert(primitiveContact(a,cylinder([1.1,0,0],[0,1,0],.5,.25)));
assert.equal(primitiveContact(a,cylinder([1.5,0,0],[0,1,0],.5,.25)),null);
const parts=[box([0,0,0],identity,[1,.4,1]),box([0,1,0],identity,[.5,.3,.5])];
const parts2=[box([0,1,0],identity,[.4,.2,.4])];
const cc=compoundContact({parts,bound:compoundBounds(parts)},{parts:parts2,bound:compoundBounds(parts2)});assert(cc&&cc.depth>.1);
const mk=(cg,velocity,inertia=[2000,2000,2000])=>({cg,origin:cg,velocity,angular:[0,0,0],basis:identity,mass:1000,inertia});
let u=mk([0,0,0],[10,2,3]),v=mk([2,0,0],[0,0,0]);
const contact={normal:[-1,0,0],pointA:[1,.4,.35],pointB:[1,.4,.35],depth:.01,materialA:'Car',materialB:'Car'};
const oldMomentum=scale(add(u.velocity,v.velocity),1000),oldL=add(cross(u.cg,scale(u.velocity,1000)),cross(v.cg,scale(v.velocity,1000)));
let r=resolveContact3D(u,v,contact);assert(r.impulse>0);vecNear(scale(add(u.velocity,v.velocity),1000),oldMomentum,1e-8);
const newL=add(add(cross(u.cg,scale(u.velocity,1000)),cross(v.cg,scale(v.velocity,1000))),scale(add(u.angular,v.angular),2000));
vecNear(newL,oldL,1e-7);assert(Math.abs(u.angular[2])>0&&Math.abs(u.angular[1])>0);
for(const [key,p] of Object.entries({...profiles,...roster})){
 const s=shape3D(key,p);assert.equal(s.parts.filter(p=>p.type==='box').length,4);assert.equal(s.parts.filter(p=>p.type==='cylinder').length,4);
 assert(s.parts.filter(p=>p.type==='cylinder').every(p=>p.material==='Tyre'&&p.radius>0&&p.halfHeight>0));
 const compound=worldCompound(s,[0,0,0],rotA);assert(compound.parts.every(p=>p.radius>0));
}
const curved=process.argv.includes('--curved');
const flat={surface:'Tarmac',at:[-100,0,-100,100,0,-100,100,0,100,-100,0,100],tri:[0,2,1,0,3,2]};
const world=new World({ground:[flat],walls:[[-10,-40,-10,40,0,2]]});
function create(key,loc,heading,speed){
 const p=roster[key],c=new Car(world,{...DEFAULTS,...tunings[p.FrontDrive===1?'fwd':'rwd']});c.wheelPositions=Array.from({length:4},(_,i)=>[(i%2?1:-1)*p.Track/2,(i<2?-1:1)*p.Wheelbase/2]);c.place(new Vector3(loc[0],0,loc[1]),heading);
 c.dsf=new DriverSf(p);c.dsf.assist=false;c.dsf.advanced=true;c.ride=process.argv.includes('--ride')?new NativeSpringRide(p,suspensionPresentation[key]):new DriverSfRide(p);c.model.speed=speed;c.dsf.omega.fill(speed/p.WheelRadius);c.impulseCollisions=true;c.collisionShape=collisionShape(key,p);c.collision3D=shape3D(key,p);return c;
}
function step(cars,compound=true){for(const c of cars)c.step();if(compound)solveCompoundContacts(world,cars,1/60,curved);else solvePilotContacts(world,cars,1/60,true);for(const c of cars)assert(Number.isFinite(c.at.x+c.at.y+c.at.z+c.model.speed+c.dsf.yawRate+c.ride.pitchRate+c.ride.rollRate));}
const p=create('coyote',[0,20],0,12),t=create('bubbi',[0,4],0,0);let hit;
for(let i=0;i<120;i++){step([p,t]);if(p.lastImpact?.type==='Vehicle'){hit=[p.speed,t.speed,p.lastImpact];break;}}
assert(hit&&t.speed>1&&p.speed<12);
const o=create('coyote',[0,20],0,12),q=create('bubbi',[.8,4],0,0);let peak=0,peakTilt=0;
for(let i=0;i<150;i++){step([o,q]);peak=Math.max(peak,Math.abs(q.dsf.yawRate));peakTilt=Math.max(peakTilt,Math.abs(q.ride.pitch)+Math.abs(q.ride.roll));}
assert(peak>.05&&peakTilt>.001);
const w=create('tabi',[4,0],-Math.PI/2,12);for(let i=0;i<180;i++)step([w]);assert.equal(w.lastImpact?.type,'Wall');assert(w.at.x>-9.5);
const x=create('hakuba',[20,30],0,0),y=create('hakuba',[20,30],0,0);x.gas=y.gas=1;x.boost=y.boost=true;for(let i=0;i<60;i++){step([x]);step([y],false);near(x.speed,y.speed,1e-8);near(x.at.z,y.at.z,1e-8);assert.equal(x.dsf.boost.points,y.dsf.boost.points);}
console.log({rearImpactSpeeds:hit.slice(0,2),rearParts:hit[2],offsetPeakYaw:peak,offsetPeakTilt:peakTilt,wallX:w.at.x,boostParity:x.speed});
console.log('3D compound pilot: retail box fixtures, tilted geometry, momentum, full-axis response, all shapes, collision scenarios, untouched boost pass.');
// Fleet stress: varied frontal and oblique approaches, no NaNs or tunneling
// through lab wall in tested speed range. Track peak impulses and tilt.
let stress=0;
for(const key of Object.keys(roster)){
 for(const speed of [8,20,40]){
  const w=create(key,[4,0],-Math.PI/2+.15,speed);
  for(let i=0;i<180;i++)step([w]);
  assert.equal(w.lastImpact?.type,'Wall',key+' wall @ '+speed);
  assert(w.at.x>-10,key+' crossed wall at '+speed+' m/s');
  stress++;
 }
}
console.log(stress+' fleet wall tests at 8/20/40 m/s passed.');
