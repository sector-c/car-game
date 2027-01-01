// Independent camera model informed by the supplied PS3 executable and sparse
// vehicle configuration. Only the lens curve and recurrence are reconstructed;
// orientation, contact handling and exact origin/boost integration are candidates.
// s = normalized velocity magnitude; original p311 default is 75.
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
export const DSF_LENS=Object.freeze({low:60,high:105,pivot:.6,weight:.6,speed:75,catchUp:.1});
export function sourceLens(s){
 const {low,high,pivot,weight}=DSF_LENS;
 const u=clamp(s/pivot),v=clamp((s-pivot)/(1-pivot));
 return clamp(low+(high-low)*(weight*(1-(1-u)**2)+(1-weight)*v*v),low,130);
}
// The native recurrence uses the positive/negative coefficient per update.
// Treat 120 updates/sec as the calibration reference (actual retail cadence unverified).
export function sourceCatchUp(old,target,dt,rate=.1){return target+(old-target)*(1-rate)**(dt*120)}
export function verticalFromHorizontal(h,aspect=16/9){
 return Math.atan(Math.tan(h*Math.PI/360)/Math.max(.3,aspect))*360/Math.PI;
}
// Matched donor indices from roster audit, p301/p302/p304/p305/p600/p601.
// p599 cancels a donor CG offset which our ground-anchor models do not use.
// Match geometry to each fictional body; the +.30 m model-origin correction and
// forward speed lead are from PC corroboration, not a PS3 runtime camera dump.
const mounts=Object.freeze({
 bubbi:[1.32,5.7,.54,-2,1,1.5],
 coyote:[1.1,5.5,.34,-2,1,1.5],
 dachs:[1.04,5.4,.31,-2,1,1.5],
 falcata:[.98,5.1,.27,-2,1,1.5],
 hakuba:[1.14,5.5,.4,-2,1,1.5],
 hibari:[1.1,5.19,.42,-2,1,1.5],
 kestrel:[1.13,5.2,.36,-2,1,1.5],
 pronghorn:[1.17,5.4,.43,-2,1,1.5],
 suzaku:[1.12,5.3,.3,-2,1,1.5],
 tabi:[1.77,6.43,.91,-2,1,1.5],
 vantir:[.96,4.77,.37,-1,1,0]
});
export function sourceMount(key){const [eyeRise,distance,focusRise,targetZ,pullback,pivotZ]=mounts[key]??[1.05,6.7,.2,-2,1,1.5];return {eyeRise,distance,focusRise,targetZ,pullback,pivotZ}}

// Recovered camera-effect scalar logic, PS3 0x213548 / 0x200490.
// The simulation's raw pressure is a separate input; the independent visual
// pressure adapter below uses the observed .05/.05/.05 tuning and 1.5/1 values.
export function sourceBoostTargets(pressure,speedRatio,released=false){
 const p=Math.max(0,pressure),s=Math.max(0,speedRatio);
 return {distance:s*(p<=1?2*p:2+2*(p-1)),
         fov:released?0:Math.max(0,Math.min(30,20*p*s))};
}
export function sourceBoostUpdate(distance,fov,pressure,speedRatio,released=false,dt=1/120){
 const t=sourceBoostTargets(pressure,speedRatio,released);
 return {distance:sourceCatchUp(distance,t.distance,dt,.01),fov:sourceCatchUp(fov,t.fov,dt,.01)};
}
export class SourceBoostCamera{
 constructor(){this.reset()}
 reset(){this.distance=0;this.fov=0;this.pressure=0;this.shakeScale=0;this.age=0;this.releaseAge=0;this.releaseFrom=0;this.held=false;this.acc=0;}
 step(active,speed,topSpeed,dt){
  const speedRatio=Math.max(0,speed)/Math.max(1,topSpeed||55.88);
  if(active&&!this.held){this.age=0;this.shakeScale=.05*.35;}
  if(!active&&this.held){this.releaseAge=0;this.releaseFrom=this.pressure;}
  this.held=active;
  this.acc+=Math.max(0,dt);
  while(this.acc+1e-10>=1/120){
   this.acc-=1/120;
   if(active){
    this.age+=1/120;
    this.pressure=this.age<.05?1.5*this.age/.05:this.age<.10?1.5-.5*(this.age-.05)/.05:1;
   }else{
    this.releaseAge+=1/120;this.pressure=this.releaseFrom*Math.max(0,1-this.releaseAge/.05);
    if(this.pressure<1e-5)this.shakeScale*=.9;
   }
   const o=sourceBoostUpdate(this.distance,this.fov,this.pressure,speedRatio,!active);
   this.distance=o.distance;this.fov=o.fov;
   if(!active&&this.pressure<1e-5&&Math.abs(this.distance)<.005&&Math.abs(this.fov)<.01*180/Math.PI){
    this.distance=0;this.fov=0;this.shakeScale=0;
   }
  }
  return {pullback:this.distance,boostFov:this.fov,shake:this.shakeScale*speedRatio,pressure:this.pressure,speedRatio};
 }
}
// The native drift target in normal forward travel is a wrapped signed lateral
// velocity angle, scaled by .3 and a 10..30 m/s fade. The final camera angle
// also depends on another native frame/weight that is not reconstructed yet.
export function sourceDriftTarget(slipAngle,speed){return Math.atan2(Math.sin(slipAngle),Math.cos(slipAngle))*.3*clamp((speed-10)*.05);}
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
const unit=(x,z,fallback)=>Math.hypot(x,z)>1e-9?{x:x/Math.hypot(x,z),z:z/Math.hypot(x,z)}:fallback;
const direction=a=>({x:Math.sin(a),z:-Math.cos(a)});
// Flat-ground adaptation of the recovered five-position history, low-motion
// body-forward bias and normalized turn-vector recurrence. 3D contact/slope
// frame construction, reverse branch and final drift weighting are authored.
export class SourceTurnCamera{
 reset(body,position){
  this.vector=direction(body);this.bias=0;this.prev={x:position.x,z:position.z};
  this.points=Array.from({length:5},()=>({...this.prev}));this.acc=0;
 }
 step(body,travel,position,speed,reverse,dt,snap=false){
  if(!this.vector||snap)this.reset(body,position);
  const start=this.prev,end={x:position.x,z:position.z},carForward=direction(body),travelForward=direction(travel);
  if(dt<=0){return {heading:wrap(Math.atan2(this.vector.x,-this.vector.z)+this.bias),bias:this.bias}}
  const prior=this.acc;this.acc+=dt;
  let e=0;
  while(this.acc+1e-10>=1/120){
   this.acc-=1/120;e+=1/120;
   const t=clamp((e-prior)/dt),p={x:start.x+(end.x-start.x)*t,z:start.z+(end.z-start.z)*t};
   this.points.shift();this.points.push(p);
   const old=this.points[0],last=this.points.at(-1);
   let dx=(last.x-old.x)/4,dz=(last.z-old.z)/4;
   // Unmoving synthetic test position with declared velocity uses velocity as
   // the history estimate. Real collisions report an actual near-zero speed.
   if(Math.hypot(dx,dz)<1e-7&&speed>1){dx=travelForward.x*speed/120;dz=travelForward.z*speed/120;}
   if(dx*dx+dz*dz<.1){dx+=.25*carForward.x;dz+=.25*carForward.z;}
   const target=reverse?carForward:unit(dx,dz,carForward);
   this.vector=unit(this.vector.x+(target.x-this.vector.x)*.0328,this.vector.z+(target.z-this.vector.z)*.0328,carForward);
   const drift=reverse?0:sourceDriftTarget(wrap(travel-body),speed);
   this.bias=wrap(this.bias+wrap(drift-this.bias)*.25);
  }
  this.prev=end;
  return {heading:wrap(Math.atan2(this.vector.x,-this.vector.z)+this.bias),bias:this.bias};
 }
}
