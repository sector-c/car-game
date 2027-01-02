import assert from 'node:assert/strict';
import {Vector3} from './dist/lib/three.module.js';
import {Car,World,DEFAULTS,findContacts} from './dist/js/car.js';
import {DriverSf} from './dist/js/drvsf.js';
import {roster} from './dist/js/roster.js';
import {tunings} from './dist/js/tunings.js';
import {boxContact,wallContact,makeOBB,resolvePoint,collisionShape,solvePilotContacts} from './dist/js/collision-pilot.js';
const near=(a,b,e=1e-8)=>assert.ok(Math.abs(a-b)<e,`${a} vs ${b}`);
const body=(origin,velocity,mass=1000,inertia=2000)=>({origin,velocity,mass,inertia,yawRate:0});
let a=body([0,0],[10,0]),b=body([2,0],[0,0]);
let r=resolvePoint(a,b,{point:[1,0],normal:[-1,0],depth:0});
near(a.velocity[0],4.5);near(b.velocity[0],5.5);near(a.velocity[0]+b.velocity[0],10);assert.ok(r.impulse>0);
a=body([0,0],[10,3]);r=resolvePoint(a,null,{point:[1,.6],normal:[-1,0],depth:.1});
assert.ok(a.velocity[0]<10);assert.ok(a.yawRate>0);assert.ok(a.origin[0]<0);
a=body([0,0],[-2,0]);assert.equal(resolvePoint(a,null,{point:[1,0],normal:[-1,0],depth:.1}).impulse,0);
const shape=collisionShape('tabi',roster.tabi);
const w={x:-10,z:-30,tx:0,tz:1,length:60,halfThickness:.75};
const o=makeOBB([-9,0],-Math.PI/2,shape);assert.ok(wallContact(o,[-8,0],w));
assert.ok(boxContact(makeOBB([0,0],0,shape),makeOBB([0,-3.5],0,shape)));
assert.equal(boxContact(makeOBB([0,0],0,shape),makeOBB([10,0],0,shape)),null);
const flat={surface:'Tarmac',at:[-100,0,-100,100,0,-100,100,0,100,-100,0,100],tri:[0,2,1,0,3,2]};
const world=new World({ground:[flat],walls:[[-10,-40,-10,40,0,2]]});
function create(key,loc,heading,speed,pilot=true){
 const p=roster[key],car=new Car(world,{...DEFAULTS,...tunings[p.FrontDrive===1?'fwd':'rwd']});
 car.wheelPositions=Array.from({length:4},(_,i)=>[(i%2?1:-1)*p.Track/2,(i<2?-1:1)*p.Wheelbase/2]);car.place(new Vector3(loc[0],0,loc[1]),heading);
 car.dsf=new DriverSf(p);car.dsf.assist=false;car.model.speed=speed;car.dsf.omega.fill(speed/p.WheelRadius);car.impulseCollisions=pilot;car.collisionShape=collisionShape(key,p);return car;
}
function steps(cars,n){for(let i=0;i<n;i++){for(const c of cars)c.step();solvePilotContacts(world,cars);for(const c of cars)assert.ok(Number.isFinite(c.at.x+c.at.z+c.model.speed+c.dsf.yawRate));}}
const player=create('coyote',[0,20],0,12),parked=create('bubbi',[0,4],0,0);
let impact=false;for(let i=0;i<120;i++){steps([player,parked],1);if(player.lastImpact?.type==='Vehicle'){impact=true;break;}}
assert.ok(impact,'rear impact occurred');assert.ok(parked.speed>2);assert.ok(player.speed<12);const afterHit=[player.speed,parked.speed];steps([player,parked],60);assert.ok(parked.at.z<2);
const offset=create('coyote',[0,20],0,12),target=create('bubbi',[.8,4],0,0);let peak=0;
for(let i=0;i<150;i++){steps([offset,target],1);peak=Math.max(peak,Math.abs(target.dsf.yawRate));}assert.ok(peak>.05,'off-center hit spins target');
const barrier=create('tabi',[4,0],-Math.PI/2,12);
steps([barrier],180);assert.equal(barrier.lastImpact?.type,'Wall');assert.ok(barrier.at.x>-8,'did not tunnel through barrier');
const pilot=create('hakuba',[20,30],0,0,true),legacy=create('hakuba',[20,30],0,0,false);pilot.gas=legacy.gas=1;pilot.boost=legacy.boost=true;
for(let i=0;i<60;i++){pilot.step();solvePilotContacts(world,[pilot]);findContacts([legacy]);legacy.step();near(pilot.speed,legacy.speed);near(pilot.dsf.boost.points,legacy.dsf.boost.points);}
console.log({rearImpactSpeedsAfter:afterHit,offsetPeakYaw:peak,wallX:barrier.at.x,boostParity:pilot.speed});
console.log('Geometry, impulse, separating contact, actual rear/offset/wall scenes and no-contact boost parity pass.');
