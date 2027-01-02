import {Quaternion,Euler,Vector3} from '../lib/three.module.js';
import {BoostMeter} from './boost.js';
import {pressureStep,pressureInput,pressureReset} from './native-pressure.js';
import {speedGovernor,powertrainControlGain} from './native-force-reference.js';
import {NativeVehicleClock,nativeSpringScalar,nativeWheelPresentation,NATIVE_WORLD_SECONDS,NATIVE_LINEAR_IMPULSE_SCALE} from './native-suspension-reference.js';
import {nativeProfile,handlingOffsets} from './native/native-profile.mjs';
import {nativeGearboxInitial,drivenLinearSpeed} from './native/native-gearbox.mjs';
import {nativeVehicleJob} from './native/native-vehicle-job.mjs';
import {idleThreshold} from './native/native-vehicle-controls.mjs';
import {controlFilter,brakeModifiers} from './native/native-ancillary-reference.mjs';
import {add,sub,mul,dot,cross,mag,normalize,clamp} from './native/native-wheel.mjs';
import {radians,fromRadians} from './car.js';
import {worldCompound,resolveContact3D} from './collision-pilot-3d.js';
const vec=v=>new Vector3(...v),arr=v=>v.toArray(),zero=()=>[0,0,0],UP=[0,1,0],DT=1/120,TAU=Math.PI*2;
const wrap=x=>x-Math.round(x/TAU)*TAU;
// Native material values for source asphalt, gravel, mud, water. Snow has no
// ordinary named source material; our own authored test surface retains its
// explicit reduced-friction design. Dirt maps to Mud. No retail terrain copied.
const surfaceMaterial=[
 [5,1,1,0],[5,1,1,0],[7,.7,1,1],[7,.7,1,1],[17,0,1,0],[17,0,1,0],
 [4,.7,1,1],[4,.7,1,1],[5,1,1,0],[5,1,1,0],[5,.38,1,0],[5,.38,1,0],[5,.72,1,0],[5,.72,1,0]
];
const axes=q=>[[-1,0,0],[0,1,0],[0,0,-1]].map(a=>arr(vec(a).applyQuaternion(q)));
const modelAxes=q=>[[1,0,0],[0,1,0],[0,0,1]].map(a=>arr(vec(a).applyQuaternion(q)));
const rotate=(basis,local)=>basis.reduce((s,a,i)=>add(s,mul(a,local[i])),zero());
function inertiaVector(momentum,basis,J){return rotate(basis,basis.map((a,k)=>dot(a,momentum)/J[k]));}
function momentumVector(omega,basis,J){return rotate(basis,basis.map((a,k)=>dot(a,omega)*J[k]));}
// Ray against actual terrain triangles rather than sampling only at a wheel's
// x/z. World contains plane normals and two XZ triangle edge vectors.
export function wheelRay(world,start,dir,length){
 const end=add(start,mul(dir,length)),s=world.cell,seen=new Set();let best=null;
 for(let i=Math.floor(Math.min(start[0],end[0])/s);i<=Math.floor(Math.max(start[0],end[0])/s);i++)
 for(let j=Math.floor(Math.min(start[2],end[2])/s);j<=Math.floor(Math.max(start[2],end[2])/s);j++)
 for(const t of world.ground.get(i*100003+j)||[]){
  if(seen.has(t))continue;seen.add(t);const N=[t.nx,t.ny,t.nz],den=dot(dir,N);
  if(Math.abs(den)<1e-10||den>=0)continue;
  const k=dot(sub(t.a,start),N)/den;if(k<0||k>length||(best&&k>=best.distance))continue;
  const P=add(start,mul(dir,k)),px=P[0]-t.a[0],pz=P[2]-t.a[2];
  const u=(px*t.vz-pz*t.vx)/t.det,v=(t.ux*pz-t.uz*px)/t.det;
  if(u< -1e-5||v< -1e-5||u+v>1+1e-5)continue;
  best={P,N,distance:k,surface:t.surface};
 }
 return best;
}
// Source contact-matrix response on independent browser triangle terrain.
 // Wheel rays own normal suspension; body parts and bottomed wheels must
 // still collide with terrain at the world tick rather than falling through it.
function terrainWitness(world,part,point,threshold=0){
 const h=world.below(point[0],point[1]+3,point[1]-1,point[2]);if(!h)return null;
 const n=[h.nx??0,h.ny,h.nz??0],depth=(h.y-point[1])*n[1];
 if(depth<=threshold)return null;
 return {normal:n,depth,pointA:point,pointB:add(point,mul(n,depth)),partA:part.name,partB:'Terrain',materialA:part.material,materialB:'Concrete',feature:'terrain-plane'};
}
function terrainBodyContact(car,body,travel){
 if(!car.collision3D)return null;
 let best=null;
 for(const part of worldCompound(car.collision3D,body.origin,body.basis,travel,car.dsf.wheelAngle).parts){
  let points=[],threshold=0;
  if(part.type==='box'){
   for(const x of [-1,1])for(const y of [-1,1])for(const z of [-1,1])points.push(add(part.center,rotate(part.axes,[x*part.half[0],y*part.half[1],z*part.half[2]])));
  }else if(part.type==='cylinder'){
   // Wheel support for deep contact only. Do not count the normal ray
   // suspension load a second time at ordinary visual wheel travel.
   const h=car.world.below(part.center[0],part.center[1]+2,part.center[1]-3,part.center[2]);
   if(!h)continue;
   const n=[h.nx??0,h.ny,h.nz??0],dir=mul(n,-1),a=part.axis,d=dot(dir,a),radial=sub(dir,mul(a,d));
   points=[add(add(part.center,mul(a,Math.sign(d)*part.halfHeight)),mul(normalize(radial),part.radialRadius))];threshold=.10;
  }
  for(const point of points){const c=terrainWitness(car.world,part,point,threshold);if(c&&(!best||c.depth>best.depth))best=c;}
 }
 if(!best)return null;
 return {contact:best,result:resolveContact3D(body,null,best,{position:true})};
}
// V18 native-informed ordinary four-wheel vehicle adapter. The vehicle
// job receives the recovered packet fields; our own terrain, model stance
// and collision world remain independent. 120 Hz rigid-body stepping and
// 25 Hz native job schedule, with unit-consistent world angular momentum.
export class NativeCoupledDrive{
 constructor(p,key,presentation={}){
  Object.assign(this,{p,key,params:nativeProfile(key,p),advanced:true,assist:true,reverse:false,useArcadeGovernor:false,boost:new BoostMeter(),yawRate:0,wheelAngle:0,omega:[0,0,0,0],normalLoad:[0,0,0,0],longitudinalG:0,lateralG:0,frontGripBias:.5,balance:.5,rpm:p.IdleRpm,gear:1,clock:new NativeVehicleClock(),pressureState:pressureReset(),jobCount:0,worldCount:0,continuousGravity:0});
  const n=this.params;this.h=handlingOffsets(n);this.presentation={...n,25:presentation.offset??0,188:presentation.bump??.2,292:presentation.droop??-1,469:100000};
  this.physicalMass=p.Mass*NATIVE_LINEAR_IMPULSE_SCALE;this.rest=[];this.datum=[];this.inertia=[p.PitchInertia,p.YawInertia,p.RollInertia];
  for(let i=0;i<4;i++){
   const desired=p.Mass*17*.04*(i<2?p.FrontWeight:1-p.FrontWeight)*.5;let lo=0,hi=Math.max(.5,p.SuspensionTravel*2);
   for(let k=0;k<40;k++){const mid=(lo+hi)*.5;if(nativeSpringScalar(n,mid,0,i>=2)<desired)lo=mid;else hi=mid;}
   const rest=(lo+hi)*.5;this.rest.push(rest);this.datum.push(clamp(rest*(1-n[1]/100000),n[4],n[3])-this.presentation[25]);
  }
  this.state={steerUnits:0,gearbox:nativeGearboxInitial(n),accel:zero(),prevVelocity:zero(),balanceA:n[345],balanceB:.5,driveLoad:0,forwardForce:0,otherForward:0,wheels:Array.from({length:4},()=>({target:0,angle:0,slip:0,force:0,history:zero(),material:-2,U:0,spring:0}))};
  // Public collision adapter reads these values from the existing ride interface.
  this.ride={height:0,pitch:0,roll:0,verticalSpeed:0,pitchRate:0,rollRate:0,load:this.normalLoad.slice(),contact:[true,true,true,true],compression:this.rest.slice(),deflection:[0,0,0,0]};
  this.brake84=n[365];this.brake88=n[365];this.initialized=false;
 }
 packet(car,center,q,v,angular){
  const basis=axes(q),modelBasis=modelAxes(q),U=basis[1],X=basis[0],Z=basis[2],angle=this.state.steerUnits*Math.PI/2048,origin=sub(center,rotate(modelBasis,[0,this.p.CgHeight,-(this.p.FrontWeight-.5)*this.p.Wheelbase]));
  const wheels=Array.from({length:4},(_,i)=>{
   const [x,z]=car.wheelPositions[i],nominal=add(origin,rotate(modelBasis,[x,-this.rest[i],z]));
   const start=add(nominal,mul(U,Math.max(.5,this.params[3]+.2))),distance=Math.max(.5,this.params[3]+.2)+.3;
   const hit=wheelRay(car.world,start,mul(U,-1),distance);
   const surface=hit?.surface??car.surface[i],material=hit?surfaceMaterial[surface]??surfaceMaterial[0]:[-2,0,1,0],N=hit?.N??U,point=hit?.P??sub(nominal,mul(U,.3));
   const steer=i<2?angle:0,S0=mul(add(mul(X,Math.cos(steer)),mul(Z,Math.sin(steer))),-1),down=mul(N,-1);
   const trial=cross(S0,down),F=normalize(dot(trial,trial)<.01?sub(mul(Z,-1),mul(down,dot(down,mul(Z,-1)))):trial),S=normalize(cross(down,F));
   return {point,normal:N,depth:dot(sub(point,nominal),U),material:material[0],grip:material[1],rolling:material[2],extra:material[3],surface,F,S,alignment:S0,lateral:-x,driven:i<2?this.params[371]>=.01:this.params[371]<=.99};
  });
  return {basis,velocity:v,angular,center,mass:this.physicalMass,inertia:this.inertia,wheels,origin};
 }
 stepCar(car,input,seconds=1/60){
  let q=car.turned.clone(),m=car.model,heading=radians(m.heading);
  let v=[Math.sin(heading)*m.speed,this.ride.verticalSpeed,-Math.cos(heading)*m.speed];
  let b=axes(q),momentum=momentumVector(rotate(b,[-this.ride.pitchRate,-this.yawRate,this.ride.rollRate]),b,this.inertia);
  const cgLocal=[0,this.p.CgHeight,-(this.p.FrontWeight-.5)*this.p.Wheelbase];
  let center=add(arr(car.at),rotate(modelAxes(q),cgLocal));
  if(!this.initialized){
   this.state.prevVelocity=v.slice();for(const w of this.state.wheels)w.target=dot(v,b[2]);
   if(m.speed>1){const s=this.state.gearbox;s[0x9c]=dot(v,b[2])/(s[0x44]*s[0x48]*.10471974313259125);}
   this.initialized=true;
  }
  const steps=Math.round(seconds/DT);
  for(let k=0;k<steps;k++){
   b=axes(q);let omega=inertiaVector(momentum,b,this.inertia);
   this.boost.step(!!input.boost,!this.reverse,DT);
   // The player meter only gates native pressure input. Camera reads true
   // envelope pressure; preserve ordinary bar capacity/recharge.
   this.pressureState=pressureInput(this.pressureState,this.boost.active);
   if(this.clock.step()){
    this.jobCount++;
    const packet=this.packet(car,center,q,v,omega),fwd=dot(v,b[2]);
    const r=pressureStep(this.pressureState);this.pressureState=r.state;this.boost.pressure=r.state.pressure;
    // Signed native drive input. Our existing V toggle keeps reverse explicit;
    // service braking at very low speed does not silently select reverse.
    // Explicit reverse selector and separate service brake are lab input
    // policy. The native controller itself still implements signed reversal.
    const signed=(this.reverse?-1:1)*clamp(input.gas,0,1);
    const userBrake=clamp(input.brake,0,1),secondary=input.handbrake?1:0,raw=signed;
    const driven=drivenLinearSpeed(this.state.gearbox);
    let [drive,braking]=controlFilter(raw,secondary,driven,fwd,idleThreshold(this.state.gearbox));
    if(userBrake>1e-6){braking=Math.max(userBrake,braking);drive=input.gas>0?drive:0;}
    if(this.reverse&&drive===0)drive=-1e-7;
    const c={drive:clamp(drive,-1,1),brake:clamp(braking,0,1)};
    const avg=packet.wheels.reduce((sum,w)=>sum+dot(add(v,cross(omega,sub(w.point,center))),w.F),0)/4;
    const brake=brakeModifiers(this.params,{throttle:c.drive,brake:c.brake,secondary,drive:raw,speed:avg,prior:this.brake84,grounded:packet.wheels.slice(0,2).every(w=>w.depth>-.3&&w.material!==-2)});
    this.brake84=brake.v84;this.brake88=brake.v88;
    const gov=this.useArcadeGovernor?speedGovernor({velocity:v,forward:b[2],topSpeedMph:this.params[160],throttle:Math.abs(c.drive),mass:this.physicalMass}):{gain:1,overspeedImpulse:zero()};
    const gain=powertrainControlGain({governor:gov.gain,thrustGain:r.factors.thrust,engineTweak:1,driveControl:0});
    const out=nativeVehicleJob(this.params,this.h,this.state,packet,{rawDrive:raw,secondary,steer:input.steer,direct:!this.assist,drive:c.drive,brake:c.brake,frontBrake:brake.DC,rearBrake:brake.E0,forceJob:brake.park,torqueEnabled:true,gain,pressure:r.factors.traction,governor:gov.gain,overspeedImpulse:gov.overspeedImpulse});
    this.runtime=out.runtime;this.lastJob=out;this.continuousGravity=out.gravity;
    const dv=mul(out.linear,NATIVE_LINEAR_IMPULSE_SCALE/this.physicalMass);
    v=add(v,dv);momentum=add(momentum,out.angular);
    this.longitudinalG=dot(dv,b[2])/.04/9.81;this.lateralG=-dot(dv,b[0])/.04/9.81;
    this.rpm=this.state.gearbox[0x94];this.gear=this.state.gearbox[0x98]||-1;
    this.frontGripBias=this.state.balanceA;
    for(let i=0;i<4;i++){this.omega[i]=this.state.wheels[i].target/this.p.WheelRadius;this.normalLoad[i]=this.state.wheels[i].spring/.04;}
   }
   this.boost.pressure=this.pressureState.pressure;this.worldCount++;v[1]+=this.continuousGravity*DT;
   center=add(center,mul(v,DT));
   omega=inertiaVector(momentum,b,this.inertia);
   const rate=mag(omega);
   if(rate>1e-9)q.premultiply(new Quaternion().setFromAxisAngle(vec(mul(omega,1/rate)),rate*DT)).normalize();
   if(car.impulseCollisions&&car.collision3D){
    const mb=modelAxes(q),origin=sub(center,rotate(mb,cgLocal)),worldOmega=inertiaVector(momentum,axes(q),this.inertia);
    const body={cg:center,origin,basis:mb,velocity:v,angular:worldOmega,mass:this.physicalMass,inertia:this.inertia};
    const ground=terrainBodyContact(car,body,car.travel);
    if(ground){center=body.cg;v=body.velocity;momentum=momentumVector(body.angular,axes(q),this.inertia);
      if(ground.result.impulse>300&&ground.result.closingSpeed>1&&(!car.lastImpact||ground.result.impulse>car.lastImpact.impulse||(car.impactAge??Infinity)>1)){car.lastImpact={type:'Ground',impulse:ground.result.impulse,closingSpeed:ground.result.closingSpeed,partA:ground.contact.partA,partB:'Terrain',materialA:ground.contact.materialA,materialB:'Concrete',verticalImpulse:ground.result.worldImpulse[1]};car.impactAge=0;}
    }
   }
  }
  // Existing browser model and collision API. Euler angles are extracted after
  // integrating the full world quaternion, rather than independently updating
  // pitch, yaw and roll from planar rate approximations.
  const e=new Euler().setFromQuaternion(q,'YXZ'),body=-e.y;
  // Ignore sub-display-resolution drift at rest; otherwise a numerical
  // lateral residual rotates the camera by 90° while the HUD reads 0 km/h.
  if(Math.hypot(v[0],v[2])<.05&&input.gas<.01){v[0]=0;v[2]=0;}
  const travel=Math.hypot(v[0],v[2]),dir=travel>1e-7?Math.atan2(v[0],-v[2]):body;
  const beforeHeading=m.heading;
  Object.assign(m,{speed:travel,heading:fromRadians(wrap(dir)),slide:fromRadians(wrap(body-dir)),visibleSlide:fromRadians(wrap(body-dir)),steer:input.steer,power:input.gas,rpm:this.rpm,gear:this.gear});m.turn=fromRadians(wrap(radians(m.heading-beforeHeading)));
  const mb=modelAxes(q),omega=inertiaVector(momentum,axes(q),this.inertia);
  this.yawRate=-dot(omega,mb[1]);this.wheelAngle=this.state.steerUnits*Math.PI/2048;
  const pos=sub(center,rotate(mb,cgLocal));car.at.set(...pos);car.pitch=e.x;car.roll=-e.z;car.rise=v[1]*DT*2;
  Object.assign(this.ride,{height:pos[1],pitch:car.pitch,roll:car.roll,verticalSpeed:v[1],pitchRate:dot(omega,mb[0]),rollRate:-dot(omega,mb[2]),load:this.normalLoad.slice()});
  const packet=this.packet(car,center,q,v,omega);
  for(let i=0;i<4;i++){const w=packet.wheels[i];car.grounded[i]=w.material!==-2&&w.depth>0;car.surface[i]=w.surface;
   this.ride.contact[i]=car.grounded[i];this.ride.compression[i]=clamp(w.depth,this.params[4],this.params[3]);this.ride.deflection[i]=nativeWheelPresentation(this.presentation,w.depth,this.datum[i]);car.travel[i]=.125+this.ride.deflection[i];}
  car.airborne=!car.grounded.some(Boolean);
  car.pose();
 }
}
