// Independently expressed physical sub-equations of the PS3 SPURS vehicle job.
// These resolve the downstream native controls, not the entire chassis solver.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
export const WORLD_MPS_PER_CONFIG_MPH=Math.fround(0.4470193386077881);
const GOVERNOR_START=Math.fround(.9),GOVERNOR_SCALE=Math.fround(9.99999713897705);
// Source uses the longitudinal projection, rather than total speed or HUD speed.
export function speedGovernor({velocity,forward,topSpeedMph,throttle,mass=0}){
  if(!(topSpeedMph>0))return {ratio:0,gain:1,overspeedImpulse:[0,0,0]};
  const ratio=Math.abs(dot(velocity,forward))/(topSpeedMph*WORLD_MPS_PER_CONFIG_MPH);
  if(ratio<GOVERNOR_START)return {ratio,gain:1,overspeedImpulse:[0,0,0]};
  if(ratio<=1){
    const curve=((ratio-GOVERNOR_START)*GOVERNOR_SCALE)**4;
    return {ratio,gain:1-curve*throttle,overspeedImpulse:[0,0,0]};
  }
  const magnitude=velocity.reduce((s,v)=>s+v*v,0);
  const scale=magnitude>0?-.02*mass*clamp(ratio-1,0,1):0;
  return {ratio,gain:1-throttle,overspeedImpulse:velocity.map(v=>v*scale)};
}
// Native powertrain gain is evaluated before the coupled engine/clutch/driveline solve.
// It is not final road wheel torque. The scalar fields names are corroborated by PC research.
export function powertrainControlGain({governor,thrustGain,engineTweak=1,driveControl=0}){
  return (driveControl>.9?.8:1)*engineTweak*governor*thrustGain;
}
// Traction enters a cap on a filtered lateral slip-related state after multiplication
// with three runtime scalars. Keep these inputs explicit, rather than assuming
// every p368 grip coefficient or every friction axis should be scaled.
export function lateralSlipCap({slip,p367,p368,p517=1,rear=false,controlA0=1,control94=1,control98=1,tractionGain=1}){
  const stiffness=p367*(rear?p517:1);
  if(!(stiffness>0))throw new RangeError('Invalid lateral stiffness');
  const control=controlA0*control94*control98*tractionGain;
  const cap=.1*p368*control/stiffness;
  const limited=clamp(slip,-cap,cap);
  return {control,stiffness,cap,limited};
}
