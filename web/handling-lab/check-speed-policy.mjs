import assert from 'node:assert/strict';
import {DriverSf} from './dist/js/drvsf.js';
import {Handling,DEFAULTS} from './dist/js/car.js';
import {profiles} from './dist/js/profiles.js';
import {roster} from './dist/js/roster.js';
import {tunings} from './dist/js/tunings.js';
const contact=[true,true,true,true],dry=[0,0,0,0];
const input={gas:1,brake:0,steer:0,wallPush:0,handbrake:false};
function create(p,governed){
 const sim=new DriverSf(p);sim.advanced=true;sim.useArcadeGovernor=governed;
 return {sim,m:new Handling({...DEFAULTS,...tunings.rwd})};
}
function tick(c,i=input){c.sim.step(c.m,i,contact,dry);assert(Number.isFinite(c.m.speed+c.m.rpm+c.sim.yawRate));}
for(const [key,p] of Object.entries({...profiles,...roster})){
 const road=create(p,false),arcade=create(p,true),plain=new DriverSf(p);
 assert.equal(plain.useArcadeGovernor,false);
 for(let i=0;i<240;i++){
  const inp={...input,boost:i<60};tick(road,inp);tick(arcade,inp);
  assert.equal(road.m.speed,arcade.m.speed,'low-speed boost parity '+key);
  assert.equal(road.sim.boost.points,arcade.sim.boost.points);
 }
 const r=create(p,false),a=create(p,true);
 for(let i=0;i<3600;i++){tick(r);tick(a);}
 assert(r.m.speed>=a.m.speed-.05, key+' road vs governor');
 assert(r.m.speed<140, key+' bounded powertrain');
 console.log(key,(a.m.speed*3.6).toFixed(1),'→',(r.m.speed*3.6).toFixed(1),'km/h');
 if(key==='tabi'||key==='hibari')assert(r.m.speed>p.SpeedLimit&&a.m.speed<p.SpeedLimit);
}
// Two otherwise identical low-cap profiles must differ solely because of the governor.
// A synthetic low cap makes the regression exercise its binding region without relying on a donor.
const p={...profiles.rwd,SpeedLimit:20};
const r=create(p,false),a=create(p,true);
for(let i=0;i<1800;i++){tick(r);tick(a);}
assert(r.m.speed>p.SpeedLimit+8);
assert(a.m.speed<p.SpeedLimit);
console.log('Unrestricted default, original reference comparison, unchanged low-speed boost and independent terminal speeds pass.');
