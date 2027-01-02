import assert from 'node:assert/strict';
import {Vector3} from './dist/lib/three.module.js';
import {Car,World,DEFAULTS} from './dist/js/car.js';
import {DriverSf} from './dist/js/drvsf.js';
import {roster} from './dist/js/roster.js';
import {tunings} from './dist/js/tunings.js';
import {resolveNativePoint,collisionShape,solvePilotContacts} from './dist/js/collision-pilot.js';
const body=(origin,velocity,mass=1000,inertia=2000)=>({origin,velocity,mass,inertia,yawRate:0});
let a=body([0,0],[10,0]),b=body([2,0],[0,0]);
let r=resolveNativePoint(a,b,{point:[1,0],normal:[-1,0],depth:0});
assert(Math.abs(a.velocity[0]+b.velocity[0]-10)<1e-9);
assert(Math.abs(a.velocity[0]-4.9995)<1e-9);
assert(Math.abs(b.velocity[0]-5.0005)<1e-9);
a=body([0,0],[10,3]);r=resolveNativePoint(a,null,{point:[1,.6],normal:[-1,0],depth:.01});
assert(r.impulse>0&&a.velocity[0]<10&&a.yawRate>0);
a=body([0,0],[-2,0]);assert.equal(resolveNativePoint(a,null,{point:[1,0],normal:[-1,0],depth:0}).impulse,0);
const flat={surface:'Tarmac',at:[-100,0,-100,100,0,-100,100,0,100,-100,0,100],tri:[0,2,1,0,3,2]};
const world=new World({ground:[flat],walls:[[-10,-40,-10,40,0,2]]});
function create(key,loc,heading,speed){
 const p=roster[key],c=new Car(world,{...DEFAULTS,...tunings[p.FrontDrive===1?'fwd':'rwd']});
 c.wheelPositions=Array.from({length:4},(_,i)=>[(i%2?1:-1)*p.Track/2,(i<2?-1:1)*p.Wheelbase/2]);
 c.place(new Vector3(loc[0],0,loc[1]),heading);c.dsf=new DriverSf(p);c.dsf.assist=false;c.model.speed=speed;c.dsf.omega.fill(speed/p.WheelRadius);c.impulseCollisions=true;c.collisionShape=collisionShape(key,p);return c;
}
function step(cars,native=true){for(const c of cars)c.step();solvePilotContacts(world,cars,1/60,native);for(const c of cars)assert(Number.isFinite(c.at.x+c.at.z+c.model.speed+c.dsf.yawRate));}
const p=create('coyote',[0,20],0,12),t=create('bubbi',[0,4],0,0);let hit;
for(let i=0;i<120;i++){step([p,t]);if(p.lastImpact?.type==='Vehicle'){hit=[p.speed,t.speed];break;}}
assert(hit&&t.speed>2&&p.speed<12);
const o=create('coyote',[0,20],0,12),q=create('bubbi',[.8,4],0,0);let peak=0;
for(let i=0;i<150;i++){step([o,q]);peak=Math.max(peak,Math.abs(q.dsf.yawRate));}assert(peak>.05);
const w=create('tabi',[4,0],-Math.PI/2,12);for(let i=0;i<180;i++)step([w]);assert.equal(w.lastImpact?.type,'Wall');assert(w.at.x>-8);
const x=create('hakuba',[20,30],0,0),y=create('hakuba',[20,30],0,0);x.gas=y.gas=1;x.boost=y.boost=true;for(let i=0;i<60;i++){step([x],true);step([y],false);assert.equal(x.speed,y.speed);assert.equal(x.dsf.boost.points,y.dsf.boost.points);}
console.log({rearImpactSpeeds:hit,offsetPeakYaw:peak,wallX:w.at.x,boostParity:x.speed});
console.log('Native material planar adapter, collision scenarios and untouched boost pass.');
