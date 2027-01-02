// Independent scalar model of PS3 PPU 0x59A4EC–0x59A7F8.
// p: handling parameter IDs; angles in radians, speeds in m/s.
// This helper consumes prepared native-coordinate inputs, not browser yaw axes.
// The return value is in native angle units (2048 per pi radians).
export function nativeSteering(p,s) {
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const dt=0.04,eps=1e-5;
  const blend=(1-Math.min(Math.abs(s.bodySlip)*p[381],1))*s.speedBlend;
  const target=s.low*(1-blend)+s.high*blend;
  const t=Math.min(Math.abs(s.bodySlip)*p[391],1);
  const interp=(a,b)=>p[a]+(p[b]-p[a])*t;
  const outer=interp(385,386), near=interp(387,388),
        recenter=interp(389,390), direct=interp(494,495);
  const {old,front}=s;
  let steered=target;
  const error=target-old;
  if(Math.abs(error)>eps){
    const sign=Math.sign(error);
    steered=old;
    let rem=dt,delta=error;
    if(error*(old-front)<0){
      const toTarget=Math.abs(error)/recenter,toFront=Math.abs(front-old)/recenter;
      if(dt>=Math.min(toTarget,toFront)){
        steered=toTarget>=toFront?front:target;
        delta=toTarget>=toFront?target-front:0;
        rem=toTarget>=toFront?dt-toFront:0;
      }else{
        steered=old+sign*dt*recenter;
        delta=target-steered;
        rem=0;
      }
    }
    if(rem>eps&&Math.abs(delta)>eps){
      const gap=steered-front;
      const duration=Math.min(rem,Math.min(Math.abs(delta),Math.abs(.05-gap))/near);
      if(Math.abs(gap)<.05){
        steered+=sign*duration*near;
        delta=target-steered;
        rem-=duration;
      }
      if(rem>eps&&Math.abs(delta)>eps)steered+=sign*Math.min(Math.abs(delta)/outer,rem)*outer;
    }
  }
  const correction=(s.low-old)*dt*direct;
  const actual=steered-old;
  if((Math.abs(actual)<Math.abs(correction)||actual*correction<0)
     &&Math.abs(s.low-front*s.counter)>s.grip*p[379])steered=old+correction;
  return clamp(steered,-s.lock,s.lock)*651.8986206054688;
}
// Upstream PPU target arithmetic (disassembly-derived; not included in
// the 4,000 boundary-fixture tests). Angles use the native sign convention.
export function nativeSteeringTarget(p,{input,signedSpeed,frontSlip,bodySlip,yaw,slipSpeed,old}){
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const speedBlend=clamp((Math.abs(signedSpeed)-1)/p[470],0,1);
  const lock=p[298]*Math.PI/180;
  const low=input*lock;
  const grip=p[368]/p[367]*(p[377]+p[376]*p[378]/(p[376]+slipSpeed));
  const counter=1+speedBlend*(p[380]-1);
  let high=input*p[379]*grip+frontSlip*counter;
  if(signedSpeed>p[383])high+=yaw*p[382]*clamp((signedSpeed-p[383])/(p[384]-p[383]),0,1);
  return {front:frontSlip,bodySlip,low,high,old,counter,speedBlend,grip,lock};
}
