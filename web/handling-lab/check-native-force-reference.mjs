import assert from 'node:assert/strict';
import {speedGovernor,powertrainControlGain,lateralSlipCap,WORLD_MPS_PER_CONFIG_MPH} from './dist/js/native-force-reference.js';
const near=(a,b,e=1e-5)=>assert.ok(Math.abs(a-b)<e,`${a} vs ${b}`);
const speed=120*WORLD_MPS_PER_CONFIG_MPH;
const g=(ratio,throttle=1)=>speedGovernor({velocity:[0,0,-speed*ratio],forward:[0,0,-1],topSpeedMph:120,throttle,mass:1200});
near(g(.89).gain,1);near(g(.9).gain,1);near(g(.95).gain,.9375);
near(g(.98).gain,.5904);near(g(1).gain,0);near(g(1,.5).gain,.5);
near(g(1.1).gain,0);near(g(1.1).overspeedImpulse[2],.02*1200*.1*1.1*speed);
const side=speedGovernor({velocity:[speed*2,0,0],forward:[0,0,-1],topSpeedMph:120,throttle:1});
near(side.ratio,0);near(side.gain,1);
near(powertrainControlGain({governor:.9375,thrustGain:2.5}),2.34375);
near(powertrainControlGain({governor:.9375,thrustGain:2.5,engineTweak:.9,driveControl:1}),1.6875);
const l=(tractionGain=1,rear=false)=>lateralSlipCap({slip:-1,p367:9000,p368:1080,p517:1.5,rear,tractionGain});
near(l().cap,.012);near(l(1.3).cap,.0156);near(l(1.3).limited,-.0156);near(l(1.2,true).cap,.0096);
for(let i=0;i<=1000;i++){const ratio=i/1000;const a=g(ratio,.7).gain;assert.ok(a>=.3-1e-5&&a<=1.00001);}
console.log('Native governor, longitudinal projection, overspeed impulse, engine control and traction cap checks passed.');
