import assert from 'node:assert/strict';
import {contactGate,filteredDirection,blendDirection,sourceSignedDrift,driftStep,orbitInput,lookBasis,contactFrame,composeChase} from './dist/js/native-orientation.js';
const near=(x,y,eps=1e-10)=>assert.ok(Math.abs(x-y)<eps,`${x} vs ${y}`);
const nearVec=(a,b)=>a.forEach((x,i)=>near(x,b[i]));
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const unit=v=>v.map(x=>x/Math.hypot(...v));
let g=contactGate(1,0,1,0);near(g.value,.75);
for(let i=0;i<20;i++)g=contactGate(g.value,0,1,0);
near(g.effective,0);
const restored=contactGate(g.value,4,1,0);near(restored.value,g.value+(1-g.value)*.01);
assert.equal(contactGate(1,4,-1,0).target,0);
assert.equal(contactGate(1,4,1,3.5).target,0);
near(contactGate(1,4,1,2.5).target,.5);
const x=filteredDirection([0,0,-1],[1,0,0]);nearVec(blendDirection(x,[1,0,0],1),x);
nearVec(blendDirection(x,[1,0,0],0),[1,0,0]);
const forward=[0,0,-1],right=[1,0,0];
near(sourceSignedDrift([0,0,30],right,forward).target,0);
near(sourceSignedDrift([30,0,0],right,forward).target,.3*Math.PI/2);
near(sourceSignedDrift([10,0,0],right,forward).target,0);
near(driftStep(0,.3),.075);
near(orbitInput(0,0).yaw,0);near(orbitInput(0,0,true).yaw,Math.PI);
near(orbitInput(1,0).yaw,-Math.PI/2);
const basis=lookBasis([0,1,5],[0,1,0]);nearVec(basis.back,[0,0,1]);nearVec(basis.up,[0,1,0]);
const ground=contactFrame([0,1,0],forward);nearVec(ground.forward,forward);nearVec(ground.normal,[0,1,0]);
const view=composeChase({pivot:[7,0,10],chaseDirection:forward,localEye:[0,2,5],localTarget:[0,1,-2],yaw:Math.PI/2});
nearVec(view.eye,[12,2,10]);nearVec(view.target,[5,1,10]);
nearVec(view.back,unit([7,1,0]));near(dot(view.right,view.up),0);
// Generic mathematical regression over many orientations. Actual instruction
// interpretation was checked separately on the private source executable.
let seed=338;const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32-.5)*20;
for(let i=0;i<10001;i++){
 const eye=[rand(),rand(),rand()],target=[rand(),rand(),rand()];
 const b=lookBasis(eye,target);
 near(Math.hypot(...b.right),1);near(Math.hypot(...b.up),1);near(Math.hypot(...b.back),1);
 near(dot(b.right,b.back),0);near(dot(b.up,b.back),0);near(dot(b.right,b.up),0);
 nearVec(b.back,unit(eye.map((x,j)=>x-target[j])));
}
console.log('Native look basis, contact gate, reverse drift, orbit and pivot composition passed.');
