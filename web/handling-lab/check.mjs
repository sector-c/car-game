import assert from 'node:assert/strict';
import {Vector3} from './dist/lib/three.module.js';
import {Car,World,Handling,DEFAULTS,radians} from './dist/js/car.js';
import {DriverSf,DriverSfRide} from './dist/js/drvsf.js';
import {profiles} from './dist/js/profiles.js';
import {roster} from './dist/js/roster.js';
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

const expectedV2={rwd:[126.2,20.0,72.1],fwd:[101.0,19.9,71.5],awd:[157.5,20.9,78.1]};
for(const [k,p] of Object.entries(profiles)){
  const level=[0,0,0,0],ride0=new DriverSfRide(p);
  for(let j=0;j<120;j++)ride0.step(level,0,0);
  assert(Math.abs(ride0.height)<.001 && Math.abs(ride0.pitch)<.001 && Math.abs(ride0.roll)<.001);
  assert(Math.abs(ride0.load.reduce((a,b)=>a+b,0)-p.Mass*17)<1);
  for(let j=0;j<120;j++)ride0.step(level,0,.6);
  assert(ride0.roll<0&&ride0.load[0]+ride0.load[2]>ride0.load[1]+ride0.load[3]);
  const fall=new DriverSfRide(p,.7);let air=false,peak=0;for(let j=0;j<240;j++){fall.step(level,0,0);air||=!fall.contact.some(Boolean);peak=Math.max(peak,...fall.load)}assert(air&&peak>p.Mass*17/4&&Math.abs(fall.height)<.03);
  let sim,m,ride;
  const start=()=>{sim=new DriverSf(p);sim.advanced=true;m=new Handling(tune(k));ride=new DriverSfRide(p)};
  const tick=(input={})=>{ride.step(level,sim.longitudinalG,sim.lateralG);sim.step(m,{gas:0,brake:0,steer:0,wallPush:0,handbrake:false,...input},ride.contact,dry,1/60,ride.load);assert(Number.isFinite(m.speed+m.slide+ride.height))};
  start();for(let j=0;j<600;j++)tick({gas:1});const kmh=m.speed*3.6;assert(Math.abs(kmh-expectedV2[k][0])<.2);
  start();for(let j=0;j<900&&m.speed<20;j++)tick({gas:.8});const entryHeading=m.heading;
  for(let j=0;j<36;j++)tick({gas:.75,steer:1,handbrake:true});
  const rotation=Math.abs(radians(m.heading+m.slide-entryHeading))*180/Math.PI;
  for(let j=0;j<36;j++)tick({gas:.6,steer:1});
  const follow=Math.abs(radians(m.heading+m.slide-entryHeading))*180/Math.PI;
  for(let j=0;j<72;j++)tick({gas:.4,steer:-.6});
  for(let j=0;j<360;j++)tick({gas:.15});
  console.log('V2',k,kmh.toFixed(2),'km/h; handbrake',rotation.toFixed(1),'follow-through',follow.toFixed(1));
  assert(Math.abs(rotation-expectedV2[k][1])<1&&Math.abs(follow-expectedV2[k][2])<1);assert(Math.abs(radians(m.slide))<.25);
  for(let j=0;j<600;j++)tick({brake:1});assert(m.speed<.2);
  const world=new World({ground:[{surface:'Tarmac',at:[-100,0,-1000,100,0,-1000,100,0,100,-100,0,100],tri:[0,2,1,0,3,2]}],walls:[]});
  const car=new Car(world,tune(k));car.dsf=new DriverSf(p);car.dsf.advanced=true;car.ride=new DriverSfRide(p);car.wheelPositions=Array.from({length:4},(_,j)=>[(j%2?1:-1)*p.Track/2,(j<2?-1:1)*p.Wheelbase/2]);car.place(new Vector3(4,0,70),0);
  for(let n=0;n<30;n++)car.step();assert(!car.airborne);car.gas=1;for(let n=0;n<240;n++)car.step();assert(car.speed>15&&car.at.z<45&&Math.abs(car.at.x-4)<.05);car.steer=.35;car.gas=.3;for(let n=0;n<60;n++)car.step();assert(car.at.x>4.1);car.steer=car.gas=0;car.brake=1;for(let n=0;n<600;n++)car.step();assert(car.speed<.2);
}
console.log('V2 browser vs C# and adapter tests passed.');

const rosterExpected={bubbi:100.3,coyote:119.5,dachs:122.6,falcata:152.1,hakuba:118.4,hibari:108.8,kestrel:145.0,pronghorn:113.7,suzaku:137.2,tabi:77.1,vantir:124.7};
for(const [k,p] of Object.entries(roster)){
  const a=new DriverSf(p);a.advanced=true;const ride=new DriverSfRide(p),level=[0,0,0,0],m=new Handling(tune(p.FrontDrive===0?'rwd':p.FrontDrive===1?'fwd':'awd'));
  function tick(gas,brake){ride.step(level,a.longitudinalG,a.lateralG);a.step(m,{gas,brake,steer:0,handbrake:false,wallPush:0},ride.contact,dry,1/60,ride.load)}
  for(let j=0;j<600;j++)tick(1,0);assert(Math.abs(m.speed*3.6-rosterExpected[k])<.3);console.log(k,(m.speed*3.6).toFixed(2));
  for(let j=0;j<600;j++)tick(0,1);assert(m.speed<.2);
}
assert.equal(roster.kestrel.FrontDrive,.35); assert.equal(roster.kestrel.RelativeGears.length,6); assert.equal(roster.dachs.FrontDrive,0); assert.equal(roster.vantir.FrontDrive,0); assert.equal(roster.pronghorn.Redline,5500);
console.log('All 11 model-matched profiles pass browser parity and braking checks.');
