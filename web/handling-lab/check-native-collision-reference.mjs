import assert from 'node:assert/strict';
import {contactPointVelocity,applyWorldImpulse,nativePostImpact} from './dist/js/native-collision-reference.js';
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,`${a} vs ${b}`);
assert.deepEqual(contactPointVelocity([0,0,2],[0,1,0],[1,0,0]),[0,0,1]);
assert.deepEqual(applyWorldImpulse([0,0,0],[0,0,0],.001,[1000,0,0],[0,0,1]),{linearVelocity:[1,0,0],angularMomentum:[0,1000,0]});
let ramp=0,localAngularMomentumY=1000,out;
for(let i=0;i<7;i++){out=nativePostImpact({age:i*.04,previousRamp:ramp,localAngularMomentumY});ramp=out.ramp;localAngularMomentumY=out.localAngularMomentumY;}
near(ramp,1);near(out.yawFactor,.95);near(out.tractionControl,1.33);
out=nativePostImpact({age:1.5,previousRamp:1,localAngularMomentumY:1000});near(out.yawFactor,.975);near(out.tractionControl,1.165);
out=nativePostImpact({age:2,previousRamp:1,localAngularMomentumY:1000});near(out.localAngularMomentumY,1000);near(out.ramp,0);
near(nativePostImpact({age:.5,previousRamp:1,localAngularMomentumY:1000,strength:0}).yawFactor,1);
assert.equal(nativePostImpact({age:.5,previousRamp:1,localAngularMomentumY:1000,eligible:false}).ramp,0);
console.log('Native point velocity, relative-arm impulse, yaw damping and traction-control envelope passed.');
