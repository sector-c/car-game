// Partially recovered native lens, plus an independent camera rig.
import {sourceLens,sourceCatchUp,sourceMount,verticalFromHorizontal,SourceBoostCamera,SourceTurnCamera} from './native-camera.js';
// The source confirms separate dynamic chase inputs, 3 / 2 / 20 / .05 boost settings.
// Units, world-space geometry, smoothing law and speed FOV curve below are authored candidates.
export const CAMERA_MODES=['chase','driver','bonnet','bumper','sourceV9','pilot','legacy'];
export const CAMERA_NAMES={chase:'PS3 native-informed chase',sourceV9:'V9 data chase',pilot:'V8 chase',driver:'Driver eye',bonnet:'Bonnet',bumper:'Bumper',legacy:'Legacy chase'};
export const CAMERA_SOURCE=Object.freeze({fovPositive:.1,fovNegative:.1,turn:.0328,roll:1,periscopeHeight:.2,periscopeFocus:.2,periscopeFocalRatePositive:.01,periscopeFocalRateNegative:.01,periscopeEyeRatePositive:.01,periscopeEyeRateNegative:.01,terrainCheckDistance:32.5,terrainCheckVehicleOffset:65,boostDistanceMax:3,boostDistanceSustain:2,boostFovMax:20,boostShakeScale:.05});
const pi=Math.PI,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),lerp=(a,b,t)=>a+(b-a)*t,exp=(dt,rate)=>1-Math.exp(-dt*rate);
const angle=(a)=>Math.atan2(Math.sin(a),Math.cos(a));
const fwd=h=>({x:Math.sin(h),z:-Math.cos(h)}),right=h=>({x:Math.cos(h),z:Math.sin(h)});
const vec=(x=0,y=0,z=0)=>({x,y,z});
const clone=p=>vec(p.x,p.y,p.z);
const plus=(a,b)=>vec(a.x+b.x,a.y+b.y,a.z+b.z);
const mix=(a,b,t)=>vec(lerp(a.x,b.x,t),lerp(a.y,b.y,t),lerp(a.z,b.z,t));
const bodySizes={bubbi:[2,1.96,1.51],coyote:[2.19,2.27,1.25],dachs:[2.06,2.37,1.4],falcata:[2.11,1.99,1.09],hakuba:[2.195,2.225,1.37],hibari:[1.96,2.08,1.31],kestrel:[2.04,1.96,1.42],pronghorn:[2.305,2.315,1.32],suzaku:[2.115,2.145,1.19],tabi:[2.18,2.24,1.95],vantir:[1.98,1.86,1.16]};
export function cameraSize(key,wheelbase){
 const r=bodySizes[key]??[wheelbase/2+.615,wheelbase/2+.615,1.4];
 return {front:r[0],rear:r[1],height:r[2],mount:sourceMount(key)};
}
export class DynamicCamera {
 constructor(){this.reset()}
 reset(){this.sourceBoost=new SourceBoostCamera();this.sourceTurn=new SourceTurnCamera();this.ready=false;this.mode=null;this.time=0;this.boostAge=0;this.pullback=0;this.boostFov=0;this.shake=0;this.orbit=0;this.arm=1;this.legacyEye=null}
 step(input,dt,world={}){
  dt=clamp(Number.isFinite(dt)?dt:0,0,.1);
  const mode=CAMERA_MODES.includes(input.mode)?input.mode:'chase', snap=!this.ready||mode!==this.mode||input.snap;
  const moreNative=mode==='chase',native=moreNative||mode==='sourceV9', chase=native||mode==='pilot';
  const p=input.position, speed=Math.max(0,input.speed||0),body=input.heading+input.slide,travel=input.reverse?input.heading+pi:input.heading;
  const size=input.size, roof=size.height, length=size.front+size.rear;
  const velocityBlend=.22+.63*clamp(speed/18,0,1);
  // Behind the vehicle at a stop, progressively orient to its travel direction under load.
  // Reverse tracks the body rather than abruptly flipping the view by 180 degrees.
  const headingAim=chase?(input.reverse?body:body+angle(travel-body)*velocityBlend):body;
  const orbitAim=input.lookBack?pi:clamp(input.orbit||0,-1,1)*1.35;
  if(snap){
   this.heading=headingAim;this.orbit=orbitAim;this.anchorY=p.y;this.terrainEye=0;this.terrainFocus=0;this.arm=1;this.roll=0;
   this.eyeOffset=null;this.focusOffset=null;this.fov=null;this.nativeSpeed=undefined;this.mode=mode;this.ready=true;
  }
  let driftBias=0;
  if(moreNative){const t=this.sourceTurn.step(body,travel,p,speed,input.reverse,dt,snap);this.heading=t.heading;driftBias=t.bias;}
  else{this.heading+=angle(headingAim-this.heading)*exp(dt,chase?3.9:14);this.heading=angle(this.heading);}
  this.orbit+=angle(orbitAim-this.orbit)*exp(dt,10);
  this.orbit=angle(this.orbit);
  this.time+=dt;
  // Visual envelope follows actual activation, never the requested button.
  if(input.boostActive){
   this.boostAge+=dt;const attack=clamp(this.boostAge/.05,0,1),kick=Math.exp(-Math.max(0,this.boostAge-.05)/.18);
   this.pullback=attack*(CAMERA_SOURCE.boostDistanceSustain+(CAMERA_SOURCE.boostDistanceMax-CAMERA_SOURCE.boostDistanceSustain)*kick);
   this.boostFov=CAMERA_SOURCE.boostFovMax*attack;this.shake=CAMERA_SOURCE.boostShakeScale*attack;
  }else{
   this.boostAge=0;const relax=exp(dt,7);this.pullback=lerp(this.pullback,0,relax);this.boostFov=lerp(this.boostFov,0,relax);this.shake=lerp(this.shake,0,relax);
  }
  const sourceFx=this.sourceBoost.step(!!input.boostActive,speed,input.topSpeed??55.88,dt);
  const fx=moreNative?sourceFx:{pullback:this.pullback,boostFov:this.boostFov,shake:this.shake};
  const forward=fwd(this.heading),view=fwd(this.heading+this.orbit),side=right(this.heading+this.orbit),bodyF=fwd(body),bodyR=right(body);
  let eyeOffset,focusOffset,baseFov,applyBoost=mode!=='legacy';
  const fast=clamp(speed/42,0,1),lookBackAmount=clamp(Math.abs(this.orbit)/pi,0,1);
  if(mode==='legacy'){
   const h=input.heading+(input.reverse?input.slide:0),f=fwd(h),pressure=input.boostPressure||0;
   eyeOffset=vec(-f.x*(7.8+2*pressure),3.5,-f.z*(7.8+2*pressure));focusOffset=vec(0,1.05,0);baseFov=65+20*pressure;
   this.anchorY=p.y;
  }else if(chase){
   // Terrain periscope: sample along travel, carry eye and focus adaptively.
   const ground=world.height??(()=>null),near=ground(p.x,p.z,p.y)??p.y;
   let raise=0,lower=0;
   const far=lerp(CAMERA_SOURCE.terrainCheckDistance,CAMERA_SOURCE.terrainCheckVehicleOffset,fast);
   for(const dist of [Math.min(8,far),Math.min(16,far),far*.65,far]){
    const g=ground(p.x+forward.x*dist,p.z+forward.z*dist,near);
    if(g!=null){const dh=(g-near)*(1-dist/(far+8));raise=Math.max(raise,dh);lower=Math.min(lower,dh)}
   }
   const groundLift=clamp(raise+lower*.30,-1.5,3.5)*(1-lookBackAmount);
   this.terrainEye=lerp(this.terrainEye,groundLift*CAMERA_SOURCE.periscopeHeight,exp(dt,1.2));
   this.terrainFocus=lerp(this.terrainFocus,groundLift*CAMERA_SOURCE.periscopeFocus,exp(dt,1.2));
   this.anchorY=clamp(lerp(this.anchorY,p.y,exp(dt,9)),p.y-.45,p.y+.45);
   if(native){
    const m=size.mount??sourceMount(), normalized=speed/75;
    this.nativeSpeed=this.nativeSpeed==null?normalized:sourceCatchUp(this.nativeSpeed,normalized,dt);
    const speedRatio=clamp(this.nativeSpeed,0,1);
    const back=m.distance+m.pullback*speedRatio+(moreNative?0:this.pullback);
    const up=.30+m.eyeRise+m.focusRise+this.terrainEye;
    const lead=(-m.targetZ+m.pivotZ*speedRatio)*(1-lookBackAmount);
    eyeOffset=vec(-view.x*back,up,-view.z*back);
    focusOffset=vec(view.x*lead,.30+m.focusRise+this.terrainFocus,view.z*lead);
    baseFov=verticalFromHorizontal(sourceLens(this.nativeSpeed)+fx.boostFov,input.aspect??16/9);
   }else{
    const back=6.6+length*.25+fast*.65+this.pullback;
    const up=2.05+roof*.65+this.terrainEye+fast*.15;
    const lead=(.25+fast*.75)*(1-lookBackAmount);
    eyeOffset=vec(-view.x*back,up,-view.z*back);
    focusOffset=vec(view.x*lead,roof*.62+.18+this.terrainFocus,view.z*lead);
    baseFov=60+fast*10+this.boostFov;
   }
  }else{
   // Close views use the chassis' nose, not its direction of travel.
   this.anchorY=p.y;this.terrainEye=this.terrainFocus=0;
   let z=0,y=roof*.76,x=0;
   if(mode==='driver'){z=-size.front*.10;x=-.22;y=roof*.77;}
   else if(mode==='bonnet'){z=size.front*.52;y=Math.max(.78,roof*.88+.12);}
   else{z=size.front+.09;y=Math.max(.34,roof*.27);}
   eyeOffset=vec(bodyF.x*z+bodyR.x*x,y,bodyF.z*z+bodyR.z*x);
   // In a rear-look from close cameras place the eye at the rear bumper, facing backward.
   if(input.lookBack)eyeOffset=vec(-bodyF.x*(size.rear+.06),Math.max(.48,roof*.42),-bodyF.z*(size.rear+.06));
   focusOffset=plus(eyeOffset,vec(view.x*20,-.12,view.z*20));baseFov=mode==='driver'?63:mode==='bonnet'?65:68;
   baseFov+=fast*8+this.boostFov*.75;
  }
  if(!this.eyeOffset||!chase)this.eyeOffset=clone(eyeOffset);
  else this.eyeOffset=mix(this.eyeOffset,eyeOffset,exp(dt,11));
  if(!this.focusOffset||!chase)this.focusOffset=clone(focusOffset);
  else this.focusOffset=mix(this.focusOffset,focusOffset,exp(dt,10));
  if(this.fov==null||mode==='legacy'||native)this.fov=baseFov;else this.fov=lerp(this.fov,baseFov,exp(dt,baseFov>this.fov?12:8));
  const anchor=vec(p.x,this.anchorY,p.z),pivot=plus(anchor,vec(0,Math.max(.6,roof*.6),0));
  const ideal=plus(anchor,this.eyeOffset),focus=plus(anchor,this.focusOffset);
  if(moreNative){ideal.x-=view.x*fx.pullback;ideal.z-=view.z*fx.pullback;}
  // Collision snaps inward, extends softly once clear. Check after smoothing.
  const hit=chase&&world.clip?clamp(world.clip(pivot,ideal,.28),0,1):1;
  this.arm=hit<this.arm?hit:lerp(this.arm,hit,exp(dt,5));
  let eye=chase?mix(pivot,ideal,this.arm):ideal;
  if(mode==='legacy'){this.legacyEye=snap||!this.legacyEye?ideal:mix(this.legacyEye,ideal,exp(dt,11));eye=clone(this.legacyEye)}
  // Band-limited deterministic shake: no feedback into smoothed eye or steering.
  const s=applyBoost?fx.shake:0;
  if(s>0&&!input.reduceShake){eye.x+=side.x*s*Math.sin(this.time*2*pi*9);eye.z+=side.z*s*Math.sin(this.time*2*pi*9);eye.y+=s*.65*Math.sin(this.time*2*pi*13+.7);}
  const rollAim=chase?clamp((input.bodyRoll||0)*.15,-.045,.045):0;
  this.roll=lerp(this.roll,rollAim,exp(dt,12));
  return {eye,focus,fov:clamp(this.fov,native?10:42,native?150:99),horizontalFov:native?sourceLens(this.nativeSpeed)+fx.boostFov:null,roll:this.roll+(input.reduceShake?0:s*.12*Math.sin(this.time*2*pi*7)),pullback:mode==='legacy'?2*(input.boostPressure||0):chase?fx.pullback:0,boostFov:mode==='legacy'?20*(input.boostPressure||0):fx.boostFov,shake:input.reduceShake?0:s,driftBias,visualPressure:moreNative?sourceFx.pressure:null,arm:this.arm,bodyVisible:chase||mode==='legacy'||(mode==='bonnet'&&!input.lookBack),mode};
 }
}
