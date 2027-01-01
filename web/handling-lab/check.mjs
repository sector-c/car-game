import assert from 'node:assert/strict';
import {Vector3} from './dist/lib/three.module.js';
import {Car,World,Handling,DEFAULTS,radians} from './dist/js/car.js';
import {DriverSf} from './dist/js/drvsf.js';
import {profiles} from './dist/js/profiles.js';
import {tunings} from './dist/js/tunings.js';
const tune=k=>({...DEFAULTS,...tunings[k]});
const expected={rwd:126.2,fwd:101,awd:157.5};
const dry=[0,0,0,0],contact=[true,true,true,true];
for(const [k,p] of Object.entries(profiles)){
 const newModel=()=>new Handling(tune(k));
 const sim=new DriverSf(p),m=newModel(),input={gas:1,brake:0,steer:0,wallPush:0,handbrake:false};
 const run=(s,model,ticks,i=input,grounded=contact,surface=dry)=>{for(let n=0;n<ticks;n++){s.step(model,i,grounded,surface);assert(Number.isFinite(model.speed+model.heading+s.yawRate));}};
 run(sim,m,600);console.log(k,(m.speed*3.6).toFixed(2),'km/h compared to C#',expected[k]);assert(Math.abs(m.speed*3.6-expected[k])<.15);assert(Math.abs(m.heading)<.1);
 run(sim,m,600,{...input,gas:0,brake:1});assert(m.speed<.15);
 let a=newModel(),s=new DriverSf(p);run(s,a,120,input,[false,false,false,false]);assert(a.speed<.01);assert(Math.abs(s.omega[0]-s.omega[2])>1);
 s=new DriverSf(p);a=newModel();s.reverse=true;run(s,a,60,{...input,gas:.5});assert(a.speed>.5&&Math.abs(radians(a.heading))>2);
 const ys=[];for(const steer of [.4,-.4]){s=new DriverSf(p);a=newModel();run(s,a,240,{...input,gas:.7});run(s,a,90,{...input,gas:.3,steer});ys.push(s.yawRate)}assert(ys[0]>0&&ys[1]<0&&Math.abs(ys[0]+ys[1])<.02);
 const world=new World({ground:[{surface:'Tarmac',at:[-100,0,-1000,100,0,-1000,100,0,100,-100,0,100],tri:[0,2,1,0,3,2]}],walls:[]});
 const car=new Car(world,tune(k));car.dsf=new DriverSf(p);car.wheelPositions=Array.from({length:4},(_,j)=>[(j%2?1:-1)*p.Track/2,(j<2?-1:1)*p.Wheelbase/2]);car.place(new Vector3(4,0,70),0);
 for(let n=0;n<30;n++)car.step();assert(!car.airborne);car.gas=1;for(let n=0;n<240;n++)car.step();assert(car.speed>15&&car.at.z<45&&Math.abs(car.at.x-4)<.05);car.steer=.35;car.gas=.3;for(let n=0;n<60;n++)car.step();assert(car.at.x>4.1);car.steer=car.gas=0;car.brake=1;for(let n=0;n<600;n++)car.step();assert(car.speed<.2);
 const legacy=new Car(world,tune(k));legacy.gas=1;for(let n=0;n<120;n++)legacy.step();assert(legacy.speed>10);assert(Number.isFinite(legacy.model.heading));
}
console.log('All browser numerical and world-adapter checks passed.');
