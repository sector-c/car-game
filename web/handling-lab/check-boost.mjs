import assert from 'node:assert/strict';
import {BoostMeter,BOOST_DRAIN,BOOST_CAPACITY,BOOST_RECHARGE} from './dist/js/boost.js';
import {DriverSf} from './dist/js/drvsf.js';
import {Handling,DEFAULTS} from './dist/js/car.js';
import {profiles} from './dist/js/profiles.js';
import {tunings} from './dist/js/tunings.js';
const dt=1/60;
for(let size=0;size<4;size++){
 const b=new BoostMeter(size,0);let duration=0;
 do{b.step(true,true,dt);if(b.active)duration+=dt;}while(b.active);
 assert(Math.abs(duration-b.capacity/BOOST_DRAIN[size])<.05);
 for(let t=0;t<1800;t++)b.step(true,true,dt);
 assert(!b.active);assert.equal(b.points,b.capacity);
 b.step(false,true,dt);b.step(true,true,dt);assert(b.active);
 console.log('size',size,'duration',duration.toFixed(3),'capacity',b.capacity);
}
for(let recharge=0;recharge<4;recharge++)for(const [points,rate] of [[0,7],[14,7],[15,9],[99,9],[100,11]]){
 const b=new BoostMeter(3,recharge);b.points=points;assert(Math.abs(b.chargeRate-rate*BOOST_RECHARGE[recharge])<1e-10);
 b.step(false,true,dt);assert(Math.abs(b.points-points-rate*BOOST_RECHARGE[recharge]*dt)<1e-10);
}
const b=new BoostMeter();b.points=9;b.step(true,true,dt);assert(!b.active);
b.points=10;b.step(true,true,dt);assert(b.active);
b.step(false,true,dt);assert(!b.active);const prior=b.points;
b.step(true,true,dt);assert(!b.active&&b.points>prior);
for(let i=0;i<30;i++)b.step(true,true,dt);assert(b.active);
let y=new BoostMeter();y.step(true,false,dt);assert(!y.active&&y.points===100);
for(const advanced of [false,true]){
 const t={...DEFAULTS,...tunings.rwd},a=new Handling(t),z=new Handling(t),s=new DriverSf(profiles.rwd),n=new DriverSf(profiles.rwd);
 s.advanced=n.advanced=advanced;
 const run=(sim,m,gas,boost,ticks)=>{for(let i=0;i<ticks;i++)sim.step(m,{gas,boost,brake:0,steer:0,handbrake:false,wallPush:0},[true,true,true,true],[0,0,0,0]);};
 run(s,a,1,false,180);run(n,z,1,false,180);run(s,a,1,true,60);run(n,z,1,false,60);
 assert(a.speed>z.speed);assert.equal(n.boost.points,100);assert(s.boost.points<BOOST_CAPACITY[0]);
 console.log(advanced?'V2':'V1','boosted', (a.speed*3.6).toFixed(2),'unboosted',(z.speed*3.6).toFixed(2));
}
console.log('PS3 story meter, thresholds, rearm and driving checks passed.');
