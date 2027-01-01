import assert from 'node:assert/strict';
import {sourceBoostTargets,sourceBoostUpdate,SourceBoostCamera,sourceDriftTarget,SourceTurnCamera} from './dist/js/native-camera.js';
import {DynamicCamera,cameraSize} from './dist/js/camera.js';
const near=(a,b,e=1e-5)=>assert.ok(Math.abs(a-b)<e,`${a} != ${b}`);
for(const [speed,p,dist,fov] of [[0,1,0,0],[.25,1,.5,5],[.25,1.5,.75,7.5],[.5,1,1,10],[.5,1.5,1.5,15],[1,1,2,20],[1,1.5,3,30],[2,1.5,6,30]]){
 const x=sourceBoostTargets(p,speed);near(x.distance,dist);near(x.fov,fov);
 const y=sourceBoostUpdate(0,0,p,speed);near(y.distance,dist*.01);near(y.fov,fov*.01);
}
near(sourceBoostUpdate(2,20,1,1,true).fov,19.8);
let a=new SourceBoostCamera(),b=new SourceBoostCamera();
for(let i=0;i<60;i++)a.step(true,30,60,1/60);
for(let i=0;i<120;i++)b.step(true,30,60,1/120);
near(a.distance,b.distance);near(a.fov,b.fov);near(a.pressure,1);
assert.ok(a.distance<1&&a.distance>.5&&a.fov<10&&a.fov>5);
for(let i=0;i<1200;i++)a.step(false,30,60,1/120);
near(a.distance,0);near(a.fov,0);near(a.shakeScale,0);
const low=new SourceBoostCamera();
for(let i=0;i<120;i++)low.step(true,0,60,1/120);
near(low.distance,0);near(low.fov,0);
near(sourceDriftTarget(Math.PI/2,10),0);near(sourceDriftTarget(Math.PI/2,20),Math.PI*.075);near(sourceDriftTarget(Math.PI/2,30),Math.PI*.15);
near(sourceDriftTarget(-Math.PI/2,30),-Math.PI*.15);
const turn=new SourceTurnCamera();let p={x:0,z:0},out;
for(let i=0;i<120;i++)out=turn.step(0,0,p,0,false,1/120,i===0);
near(out.heading,0);
for(let i=0;i<240;i++){p={x:p.x+25/120,z:p.z};out=turn.step(0,Math.PI/2,p,25,false,1/120);}
assert.ok(out.heading>0&&out.heading<Math.PI/2);
assert.ok(out.bias>0);console.log('Flat-road drift candidate 90° slip at 25m/s:',out);
for(let i=0;i<240;i++){p={x:p.x,z:p.z+5/120};out=turn.step(0,Math.PI,p,5,true,1/120);}
assert.ok(Math.abs(out.heading)<.001);
const keys=['bubbi','coyote','dachs','falcata','hakuba','hibari','kestrel','pronghorn','suzaku','tabi','vantir'];
for(const key of keys){
 const r=new DynamicCamera(),base={position:{x:0,y:0,z:0},heading:0,slide:0,speed:0,topSpeed:60,reverse:false,bodyRoll:0,boostActive:false,boostPressure:0,mode:'chase',aspect:16/9,size:cameraSize(key,2.5)};
 let rest=r.step(base,1/60);assert.ok(rest.bodyVisible&&rest.fov>0);near(rest.horizontalFov,60);near(rest.pullback,0);
 for(let i=0;i<120;i++)rest=r.step({...base,speed:30,boostActive:true},1/60);
 assert.ok(rest.pullback>.85&&rest.pullback<1.01&&rest.horizontalFov>84&&rest.horizontalFov<94.01);
 for(let i=0;i<1200;i++)rest=r.step({...base,speed:30,boostActive:false},1/120);
 near(rest.pullback,0);near(rest.horizontalFov,84,1e-4);
 const blocked=r.step({...base,snap:true},1/60,{clip:()=>.3});near(blocked.arm,.3);
}
console.log('Native boost scalar targets/recurrence, pressure adapter, drift fade, five-position turn, lower-speed/zero-speed, 60/120Hz and 11 car checks passed.');
