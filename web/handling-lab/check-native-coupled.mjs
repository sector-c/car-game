import assert from 'node:assert/strict';
import {Car,World,DEFAULTS,radians} from './dist/js/car.js';
import {Vector3} from './dist/lib/three.module.js';
import {NativeCoupledDrive,wheelRay} from './dist/js/native-coupled-drive.js';
import {roster} from './dist/js/roster.js';
import {profiles} from './dist/js/profiles.js';
import {suspensionPresentation} from './dist/js/suspension-profiles.js';
import {shape3D,solveCompoundContacts} from './dist/js/collision-pilot-3d.js';
import {collisionShape} from './dist/js/collision-pilot.js';
const flat={surface:'Tarmac',at:[-500,0,-5000,500,0,-5000,500,0,1000,-500,0,1000],tri:[0,2,1,0,3,2]};
const world=new World({ground:[flat],walls:[]}),fleet={...roster,...profiles};
function create(key,{y=0,speed=0,worldOverride=world,x=0,z=0,heading=0}={}){
 const p=fleet[key],c=new Car(worldOverride,DEFAULTS);c.wheelPositions=Array.from({length:4},(_,i)=>[(i%2?1:-1)*p.Track/2,(i<2?-1:1)*p.Wheelbase/2]);c.place(new Vector3(x,y,z),heading);c.dsf=new NativeCoupledDrive(p,key,suspensionPresentation[key]);c.ride=c.dsf.ride;c.model.speed=speed;c.impulseCollisions=true;c.collision3D=shape3D(key,p);c.collisionShape=collisionShape(key,p);return c;
}
function tick(c,n){for(let i=0;i<n;i++){c.step();assert(Number.isFinite(c.at.x+c.at.y+c.at.z+c.speed+c.dsf.rpm+c.pitch+c.roll));assert(Math.abs(c.at.y)<20);}}
const report={};
const idle=create('coyote');tick(idle,120);assert(idle.speed===0&&Math.abs(radians(idle.model.visibleSlide))<1e-7);
for(const key of Object.keys(fleet)){
 const c=create(key);c.gas=1;tick(c,600);let ten=c.speed*3.6,gear=c.dsf.gear;
 assert(c.dsf.jobCount===250&&c.dsf.worldCount===1200);assert(ten>75&&ten<280,`${key} acceleration ${ten}`);assert(gear>=2);
 tick(c,1200);const vmax=c.speed*3.6;assert(vmax>ten-5&&vmax<350);
 c.gas=0;c.brake=1;tick(c,300);assert(c.speed<.3,`${key} braking ${c.speed}`);
 const reverse=create(key);reverse.dsf.reverse=true;reverse.gas=.7;tick(reverse,120);assert(reverse.at.z>1&&reverse.dsf.gear===-1,`${key} reverse ${reverse.at.z} ${reverse.dsf.gear}`);
 const steer=create(key);steer.gas=.5;steer.steer=.25;tick(steer,180);assert(steer.at.x>1,`${key} right steer ${steer.at.x}`);
 const drop=create(key,{y:.7});tick(drop,600);assert(Math.abs(drop.at.y)<.15&&Math.abs(drop.ride.verticalSpeed)<.15,`${key} drop ${drop.at.y} ${drop.ride.verticalSpeed}`);
 const boost=create(key),normal=create(key);boost.gas=normal.gas=1;boost.boost=true;tick(boost,90);tick(normal,90);assert(boost.speed>normal.speed+.1,`${key} boost ${boost.speed} ${normal.speed}`);
 report[key]={tenKmh:+ten.toFixed(1),thirtyKmh:+vmax.toFixed(1),gear,reverseDistance:+reverse.at.z.toFixed(2),rightSteerX:+steer.at.x.toFixed(2),drop:+drop.at.y.toFixed(4),boostKmh:+((boost.speed-normal.speed)*3.6).toFixed(2)};
}
const slope={surface:'Tarmac',at:[-10,0,5,10,0,5,10,2,-5,-10,2,-5],tri:[0,2,1,0,3,2]},sloping=new World({ground:[flat,slope],walls:[]});const hit=wheelRay(sloping,[0,3,0],[0,-1,0],5);assert(Math.abs(hit.P[1]-1)<1e-8&&hit.N[1]>.9&&hit.N[2]>.1);
console.log(JSON.stringify(report,null,2));
const bounded=new World({ground:[flat],walls:[[-10,-40,-10,40,0,2]]});
let collisions=0;
for(const key of Object.keys(roster))for(const speed of [8,20,40]){
 const c=create(key,{worldOverride:bounded,x:-4,z:0,heading:-Math.PI/2+.15,speed});let wallHit=false;
 for(let i=0;i<180;i++){c.step();solveCompoundContacts(bounded,[c],1/60,true);wallHit ||= c.lastImpact?.type==="Wall";assert(Number.isFinite(c.at.x+c.at.y+c.at.z+c.dsf.yawRate));}
 assert(wallHit,key+' missing wall @ '+speed);assert(c.at.x>-10,key+' tunneled @ '+speed);collisions++;
}
const a=create('coyote',{worldOverride:bounded,z:12,speed:12}),b2=create('bubbi',{worldOverride:bounded,z:4,x:.6});let impact=false,peakYaw=0;
for(let i=0;i<180;i++){a.step();b2.step();solveCompoundContacts(bounded,[a,b2],1/60,true);impact ||= a.lastImpact?.type==='Vehicle';peakYaw=Math.max(peakYaw,Math.abs(b2.dsf.yawRate));}
assert(impact&&peakYaw>.02);
console.log('Fleet collision passes',collisions,'offset crash yaw',peakYaw);
const ramp={surface:'Tarmac',at:[-8,0,6,8,0,6,8,1.8,-6,-8,1.8,-6],tri:[0,2,1,0,3,2]};
const jumps=new World({ground:[flat,ramp],walls:[]});
let airborne=0;
for(const key of Object.keys(roster)){
 const c=create(key,{worldOverride:jumps,z:15,speed:24});c.gas=.35;let flew=false;
 for(let i=0;i<300;i++){c.step();assert(Number.isFinite(c.at.y+c.speed+c.pitch+c.roll));flew ||= c.airborne;}
 assert(flew,key+' never became airborne');assert(Math.abs(c.at.y)<.2,key+' did not land');airborne++;
}
for(const surface of ['Gravel','Dirt','Water','Snow']){
 const w=new World({ground:[{...flat,surface}],walls:[]}),c=create('coyote',{worldOverride:w});c.gas=1;c.steer=.15;
 tick(c,360);assert(Number.isFinite(c.speed+c.dsf.rpm+c.at.y));
}
const c0=create('coyote'),c1=create('coyote');c0.gas=c1.gas=1;c0.steer=c1.steer=.1;tick(c0,180);tick(c1,180);
assert.deepEqual(c0.at.toArray(),c1.at.toArray());assert.deepEqual(c0.dsf.state,c1.dsf.state);
console.log('Jump/landing',airborne,'surface variants 4; deterministic replay matched.');
// User's explicit speed policy: same native drivetrain and boost below a
// nonbinding synthetic road limit, voluntary governor divergence above it.
const road=create('coyote'),capped=create('coyote');
for(const c of [road,capped]){c.dsf.params[160]=20/.4470193386077881;c.dsf.h[0x2fd0]=c.dsf.params[160];c.gas=1;c.boost=true;}
capped.dsf.useArcadeGovernor=true;
let tested=0;for(let i=0;i<30;i++){road.step();capped.step();assert(road.speed<18);assert.equal(road.speed,capped.speed);assert.equal(road.dsf.boost.points,capped.dsf.boost.points);assert.deepEqual(road.dsf.pressureState,capped.dsf.pressureState);tested++;}
road.boost=capped.boost=false;
let travelled=0;const prevZ=road.at.z;
for(let i=0;i<660;i++){const before=road.speed;road.step();capped.step();travelled+=(before+road.speed)/120;}
assert(road.speed>capped.speed+5,'Optional governor must not constrain default powertrain-limited mode');
assert(capped.speed<23,'Synthetic 20m/s native governor did not bind');
const path=Math.abs(road.at.z-prevZ);assert(Math.abs(path-travelled)/path<.025,'HUD speed and physical distance disagree');
assert.equal(Math.round(road.speed*3.6),Math.round(road.model.speed*3.6));
console.log('Speed policy: '+tested+' nonbinding steps / equal boost; true-speed distance check; road '+(road.speed*3.6).toFixed(1)+' km/h vs capped '+(capped.speed*3.6).toFixed(1)+' km/h.');
