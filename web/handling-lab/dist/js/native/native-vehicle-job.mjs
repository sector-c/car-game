import {airborneAttitude,angularDamping,primaryDrag} from './native-ancillary-reference.mjs';
import {nativeGearboxStep,drivenLinearSpeed} from './native-gearbox.mjs';
import {negativeBlendShare,negativeBlendFactor,wheelTarget} from './native-powertrain-reference.mjs';
import {nativeTire} from './native-tire-reference.mjs';
import {nativeSteering} from './native-steering-reference.mjs';
import {prepareNativeSteering,nativeSteeringGripInput,nativeSlipAngle} from './native-steering-upstream.mjs';
import {add,sub,mul,dot,cross,mag,clamp,normalize,nativeSuspension,contactHistory,wheelVelocity,rollingResistance,accumulateWheel,wheelSlipBuildUp} from './native-wheel.mjs';
const zero=()=>[0,0,0],dt=.04,eps=1e-5,angleUnits=651.8986206054688;
const active=w=>w.depth>-.3&&w.material!==-2;
// Native differential functions use wheel pairing, not player car wheel order.
export function differentialFactors(wheels,load,pre,delta,blend,runtime,forceCap,longCoeff,disable=false){
 let factors=wheels.map(w=>w.driven?1:0);
 if(disable||Math.abs(load)<=eps||Math.abs(delta)<=eps||Math.abs(blend)<=eps)return factors;
 if(blend>0){
  let min=1,max=1,n=0;
  factors=wheels.map((w,i)=>{if(!w.driven)return 0;let f=(load+wheels[i^1].force-w.force)/load;min=Math.min(min,f);max=Math.max(max,f);n++;return f;});
  const spread=(max-min)/n;if(min<0&&Math.abs(spread)>eps)factors=factors.map((f,i)=>wheels[i].driven?(f-min)/spread:0);
 }else if(runtime[2]+runtime[3]>eps){
  const {w,rightGreater}=negativeBlendShare({left:runtime[2],right:runtime[3],pre,delta,forceCap,longitudinalCoefficient:longCoeff});
  factors=wheels.map((wheel,i)=>{
   if(!wheel.driven)return 0;
   const a=active(wheel),b=active(wheels[i^1]);
   return a?(b?negativeBlendFactor(w,wheel.lateral,rightGreater):0):(b?2:1);
  });
 }
 return factors;
}
// Ordinary DB84D0 balance adapter. Uses actual state/axes from the job. The
// selected base profiles all have p346..350,p372 == 0. Trailer and external
// control modes are outside this ordinary four-wheel adapter.
export function nativeLoad({V,previousV,localAcceleration,oldAxle,oldSide,headingState,forceFwd,forceOther,steerRaw,C8,CC,q=1,D0=0,rear1,rear3,trailer=0},h){
 const A=localAcceleration.map((x,k)=>x+.25*((V[k]-previousV[k])*25-x)), fwd=V[2],speed=mag(V),ratio=speed>.1?Math.abs(fwd)/speed:0;
 let b=.5+A[0]*h[0x3510],a=h[0x32b4]+(forceFwd*h[0x3324]+A[2]*h[0x3320]+forceOther*h[0x3328])/q;
 if(C8>.25){if(fwd<0)a+=(C8-.25)*h[0x32c8]*4/3;else if(h[0x32b8]!==0){const top=h[0x2fd0]*.44704,coef=Math.sqrt(top>0?clamp(1-.3*Math.abs(fwd)/top,.7,1):.7);a+=ratio*(C8-.25)*h[0x32b8]/q*coef*4/3;}}
 if(CC>0)a+=ratio*(CC>.9?h[0x32c0]:h[0x32bc]*(1-(CC-.45)*2.222222));if(D0)a+=ratio*h[0x32c4]/q;
 const angle=steerRaw*.0015339807;a+=h[0x32cc]/q*clamp(fwd*.03*Math.abs(Math.sin(headingState-angle)),-1,1);let grip=1;
 if(!D0){const rv=rear1.map((x,k)=>(x+rear3[k])*.5);let slip=0;if(mag(rv)**2>.5){const x=rv[0]*(rv[2]>=0?1:-1),y=Math.abs(rv[2]),f=y>1e-5?x/y:Math.sign(x)*1e9;const atan=Math.abs(f)<=1?f/(1+.28*f*f):Math.sign(f)*(Math.PI/2-Math.abs(1/f)/(1+.28/(f*f)));slip=-atan;}if(Math.abs(slip)>h[0x32d4]&&speed>h[0x33bc]){const g=clamp((Math.abs(slip)-h[0x32d4])*h[0x32d8],-1,1)*Math.min(1,(speed-h[0x33bc])*h[0x33c0]);const maxAngle=h[0x31f8]*Math.PI/180;let j=1;if(maxAngle>.01)j=1-Math.min(1,Math.abs(clamp(angle/maxAngle,-1,1)-(slip>=0?1:-1))*.5);a+=g*j*h[0x32d0];grip+=g*h[0x332c];}}
 const v2=(fwd*.001)**2;a=clamp(a+v2*h[0x354c],0,1);b=clamp(b,0,1);grip+=v2*h[0x3548];const axle=oldAxle+clamp(a-oldAxle,-h[0x32b0],h[0x32b0]),side=oldSide+clamp(b-oldSide,-h[0x32b0],h[0x32b0]);return {lanes:[grip*(1-axle)*.5,grip*axle*.5+grip*trailer*.25,grip*(1-side)*.5,grip*side*.5],axle,side,A};
}
export function loadLanes(h,state,{velocity,basis,wheels,steerUnits,frontSlip,control}){
 const local=v=>basis.map(a=>dot(a,v)),V=local(velocity);
 // Use current basis for BOTH velocity samples, preserving source world-space
 // finite difference instead of differencing frames after chassis rotation.
 const r=nativeLoad({V,previousV:local(state.prevVelocity),localAcceleration:state.accel,
 oldAxle:state.balanceA,oldSide:state.balanceB,headingState:frontSlip,forceFwd:state.forwardForce,forceOther:state.otherForward,steerRaw:steerUnits,
 C8:Math.max(control.rawDrive,0)+control.secondary,CC:Math.max(-control.rawDrive,0)+control.secondary,
 rear1:local(wheels[2].V),rear3:local(wheels[3].V)},h);
 state.prevVelocity=velocity.slice();state.accel=r.A;state.balanceA=r.axle;state.balanceB=r.side;
 return r.lanes;
}
// One 40 ms ordinary native-informed vehicle job. Body contact geometry and
// the controller packet are inputs. No render time or planar tire equations.
export function nativeVehicleJob(p,h,state,packet,control){
 const {basis,velocity,angular,center,mass,inertia}=packet,U=basis[1],Fbody=basis[2];
 const wheels=packet.wheels;
 // PPU steering preparation uses the previous front-wheel packet and the
 // current body/cache transform, before the SPU reconstructs contacts.
 for(let i=0;i<4;i++){const c=wheels[i];c.V=wheelVelocity(velocity,angular,c.point,center);c.long=dot(c.V,c.F);}
 const previous=state.wheels[0],front=wheels[0],frontRight=state.wheels[1];
 const prep=prepareNativeSteering(p,{input:control.steer,oldUnits:state.steerUnits,alternate:control.direct,basis,leftWorld:previous.V??front.V,rightWorld:frontRight.V??wheels[1].V,linearWorld:velocity,angularWorld:angular,cacheForward:Fbody,cacheVelocity:velocity,
 slipSpeed:nativeSteeringGripInput({wheelVelocity:previous.V??front.V,wheelBasis60:previous.S??front.S,wheelLongitudinal140:previous.long??front.long,wheelSurface14c:previous.target})});
 state.steerUnits=prep.alternateOutput??nativeSteering(p,prep);
 if(prep.front!==undefined)state.frontSlip=prep.front;
 // DB67B0 generates the new steering/contact basis after PPU steering.
 for(let i=0;i<4;i++){
  const c=wheels[i],old=state.wheels[i],theta=i<2?state.steerUnits/angleUnits:0;
  const ideal=mul(add(mul(basis[0],Math.cos(theta)),mul(basis[2],Math.sin(theta))),-1),down=mul(c.normal,-1),f=cross(ideal,down),back=mul(basis[2],-1);
  c.F=normalize(dot(f,f)<.01?sub(back,mul(down,dot(down,back))):f);
  c.S=normalize(cross(down,c.F));c.alignment=ideal;
  c.history=contactHistory({H:old.history,oldPoint:old.point??c.point,newPoint:c.point,N:c.normal,V:c.V,F:c.F,circ:old.target,oldMaterial:old.material,newMaterial:c.material,oldKey:old.material,newKey:c.material,oldPart:0,newPart:0,special:0,newFlag:1}).H;
  if(!active(c))c.history=zero();
  c.long=dot(c.V,c.F);c.force=old.force;
 }
 const runtime=loadLanes(h,state,{velocity,basis,wheels,steerUnits:state.steerUnits,frontSlip:state.frontSlip??0,control});
 const valid=wheels.filter(w=>w.driven&&active(w));
 const common=valid.length?valid.reduce((s,w)=>s+w.long,0)/valid.length:0;
 const forceJob=control.forceJob;
 const averages=valid.length?valid.reduce((a,w)=>{const i=wheels.indexOf(w),old=state.wheels[i];return [a[0]+(old.rawAngle??0),a[1]+(old.rawSlip??0)];},[0,0]).map(x=>x/valid.length):[0,0];
 const inhibit=Number((averages[0]>.29999998211860657||averages[1]>.699999988079071)&&Math.abs(control.drive)>.19999998807907104&&drivenLinearSpeed(state.gearbox)*control.rawDrive>0);
 state.gearbox=nativeGearboxStep(state.gearbox,{4:common,5:control.drive,6:valid.length?0:1,7:forceJob?1:0,8:control.torqueEnabled?1:0,9:control.gain,10:state.driveLoad,11:inhibit,12:0});
 const delta=drivenLinearSpeed(state.gearbox)-common,blend=1-p[497];
 const factors=differentialFactors(wheels,state.driveLoad,common,delta,blend,runtime,p[368],p[369]);
 let total=control.overspeedImpulse.slice(),torque=wheels.some(active)?add(mul(basis[0],Math.sin(p[512])*state.gearbox[0xbc]),mul(basis[2],-Math.cos(p[512])*state.gearbox[0xbc])):zero(),forwardForce=0,otherForward=0,load=0;
 const grounded=wheels.some(w=>active(w)&&w.depth>p[4]);
 if(grounded)total=add(total,[0,p[140]*p[0]*dt,0]);
 for(let i=0;i<4;i++){
  const w=wheels[i],old=state.wheels[i],c=active(w),front=i<2;
  let target=c?w.long:old.target*.99;
  if(forceJob)target=0;
  else if(w.driven)target=wheelTarget(target,delta,front,p[371],factors[i],Math.abs(blend));
  const brake=front?control.frontBrake:control.rearBrake;
  const brakeFactor=brake<.9?brake*(5/18):brake;
  target*=1-brakeFactor;
  // Wheel spring support precedes tire slip evaluation.
  const other=wheels[i^1],D=w.depth+p[498]*(Math.max(w.depth,0)-Math.max(other.depth,0));
  const spring=c?nativeSuspension({D,N:w.normal,U,F:w.F,R:basis[0],V:w.V,axleFlag:front?1:0},h):{B:zero(),V:w.V};
  const t=c?nativeTire({V:spring.V,F:w.F,S:w.S,N:w.alignment??w.S,long:w.long,circ:target,oldAngle:old.angle,oldSlip:old.slip,pressure:control.pressure,axleFlag:front?1:0,forwardFlag:w.driven?1:0,
   contactFlag:forceJob?1:0,runtime,wheel100:w.lateral,depth:w.depth,denom:.3,lowVec:w.history,steerState:w.normal[1],weightState:old.weight??0,material:w.grip,materialExtra:w.extra},h):{side:zero(),forward:zero(),forwardScalar:0,filteredAngle:0,filteredSlip:0,U:0,angle:0,slip:0};
  const roll=c?rollingResistance({V:spring.V,F:w.F,coefficient:p[13],wheelCount:wheels.length,materialMultiplier:w.rolling,governor:control.governor}):zero();
  const f=accumulateWheel({B:spring.B,C:t.side,D:t.forward,E:roll,point:w.point,center,U,depth:w.depth,minimum:p[4],verticalLever:front?p[527]??0:p[528]??0});
  total=add(total,f.linear);torque=add(torque,f.angular);
  load+=t.forwardScalar;forwardForce+=dot(t.forward,Fbody);otherForward+=dot(add(add(spring.B,t.side),roll),Fbody);
  state.wheels[i]={target,force:t.forwardScalar,angle:t.filteredAngle,slip:t.filteredSlip,point:w.point,material:w.material,history:w.history,U:t.U,spring:dot(spring.B,U),V:spring.V,S:w.S,long:w.long,rawAngle:t.angle,rawSlip:t.slip,brake:brakeFactor,weight:wheelSlipBuildUp(old.weight??0,{long:w.long,circ:target,V:spring.V,S:w.S,material:w.material,grip:w.grip,depth:w.depth})};
 }
 state.driveLoad=load;state.forwardForce=forwardForce;state.otherForward=otherForward;
 // Ancillary source force branches, verified independently.
 total=add(total,primaryDrag(p[509],0,control.governor,velocity));
 torque=add(torque,airborneAttitude(p,{velocity,omega:angular,inertia,R:basis,qualifyingCompression:wheels.filter(w=>active(w)&&w.depth>p[4]).length,wheelCount:wheels.length}));
 torque=add(torque,angularDamping(p[14],p[26],angular,inertia,basis));
 return {linear:total,angular:torque,gravity:grounded?0:p[141],runtime,common,delta,grounded};
}
