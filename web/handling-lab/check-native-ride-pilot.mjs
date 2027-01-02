import assert from 'node:assert/strict';
import {DriverSfRide} from './dist/js/drvsf.js';
import {NativeSpringRide} from './dist/js/candidate-ride.js';
import {NativeVehicleClock} from './dist/js/native-suspension-reference.js';
import {suspensionPresentation} from './dist/js/suspension-profiles.js';
import {roster} from './dist/js/roster.js';
const clock=new NativeVehicleClock(),jobs=[];
for(let i=1;i<=1200;i++)if(clock.step())jobs.push(i);
assert.equal(jobs.length,250);assert.deepEqual(jobs.slice(0,6),[5,10,15,20,24,29]);
assert(jobs.slice(1).every((t,i)=>t-jobs[i]===4||t-jobs[i]===5));
const drop=(key,native)=>{
 const p=roster[key],r=native?new NativeSpringRide(p,suspensionPresentation[key],.7):new DriverSfRide(p,.7);
 let min=0,rebound=0,settle=0,landed=false;
 for(let i=0;i<600;i++){
  r.step([0,0,0,0],0,0);
  if(r.height<min){min=r.height;landed=true;}if(landed)rebound=Math.max(rebound,r.height);
  if(Math.abs(r.height)>.01||Math.abs(r.verticalSpeed)>.08)settle=i/60;
  assert(Number.isFinite(r.height+r.pitch+r.roll+r.verticalSpeed));
 }
 assert(Math.abs(r.height)<1e-5&&Math.abs(r.verticalSpeed)<1e-5);
 return {min,rebound,settle};
};
for(const [key,p] of Object.entries(roster)){
 const before=drop(key,false),after=drop(key,true);
 assert(after.min>=before.min,'worse drop compression '+key);
 const r=new NativeSpringRide(p,suspensionPresentation[key]);
 for(let i=0;i<600;i++){
  const bump=i>=60&&i<75?.12:0,brake=i>180&&i<240?-.6:0,corner=i>300&&i<360?.7:0;
  r.step([bump,0,0,0],brake,corner);
  assert(Number.isFinite(r.height+r.pitch+r.roll+r.verticalSpeed));
  assert(r.deflection.every(v=>v>=suspensionPresentation[key].droop-1e-8&&v<=suspensionPresentation[key].bump+1e-8));
 }
 assert(Math.abs(r.height)<.01&&Math.abs(r.roll)<.01&&Math.abs(r.pitch)<.01);
 console.log(key,'drop height overshoot:',before.min.toFixed(3),after.min.toFixed(3),'rebound:',before.rebound.toFixed(3),after.rebound.toFixed(3),'settling:',before.settle.toFixed(2),after.settle.toFixed(2));
}
console.log('All 11 cars pass drop, asymmetric bump, pitch/roll and return to rest checks. Native job cadence separately verified.');
