import assert from 'node:assert/strict';
import {sourceLens,sourceCatchUp,sourceMount,verticalFromHorizontal} from './dist/js/native-camera.js';
import {DynamicCamera,cameraSize} from './dist/js/camera.js';
const near=(a,b,e=1e-5)=>assert.ok(Math.abs(a-b)<e,`${a} != ${b}`);
for(const [speed,f] of [[0,60],[10,70.6666667],[20,78.6666667],[30,84],[45,87],[60,91.5],[75,105]])near(sourceLens(speed/75),f);
near(sourceLens(2),105);
near(sourceCatchUp(0,1,1/120),.1);
near(sourceCatchUp(0,1,1/60),.19);
near(verticalFromHorizontal(60,16/9),35.9833978);
const keys=['bubbi','coyote','dachs','falcata','hakuba','hibari','kestrel','pronghorn','suzaku','tabi','vantir'];
const base={position:{x:0,y:0,z:0},heading:0,slide:0,speed:0,reverse:false,bodyRoll:0,boostActive:false,boostPressure:0,mode:'sourceV9',aspect:16/9};
const sample=(r,i,n=120,dt=1/60,w={})=>{let p;for(let k=0;k<n;k++)p=r.step(i,dt,w);return p};
for(const key of keys){
 const size=cameraSize(key,2.5),m=sourceMount(key),r=new DynamicCamera(),input={...base,size};
 const rest=r.step(input,1/60);near(rest.eye.z,m.distance);near(rest.eye.y,.3+m.eyeRise+m.focusRise);near(rest.horizontalFov,60);
 assert.ok(rest.eye.z>size.rear+1&&rest.eye.y>size.height);
 const fast=sample(r,{...input,speed:45});near(fast.horizontalFov,87,1e-4);near(fast.eye.z,m.distance+.6*m.pullback,1e-4);
 const boosted=sample(r,{...input,speed:45,boostActive:true});near(boosted.horizontalFov,107,1e-4);near(boosted.pullback,2,.001);
 const release=sample(r,{...input,speed:45});near(release.horizontalFov,87,.001);
 const back=sample(r,{...input,speed:45,lookBack:true});assert.ok(back.eye.z<-m.distance);
 const wall=r.step({...input,snap:true},1/60,{clip:()=>.4});near(wall.arm,.4);
 const portrait=r.step({...input,snap:true,aspect:9/16},1/60);assert.ok(portrait.fov>rest.fov);
}
const input={...base,size:cameraSize('kestrel',2.5),speed:30};
let A=new DynamicCamera(),B=new DynamicCamera();A.step({...input,speed:0},1/60);B.step({...input,speed:0},1/120);
near(sample(A,input,60,1/60).horizontalFov,sample(B,input,120,1/120).horizontalFov,1e-4);
console.log('PS3 lens samples, native recurrence, donor mounts, boost gate/release, reverse look, wall, aspect and frame-rate checks passed for all 11 cars.');
