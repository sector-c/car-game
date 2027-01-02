// Independently expressed, measured-input reference to PS3 chase math.
// No original game bytes. All rates per native update, not per render frame.
// World/body conventions: Y up; bodyForward points travel-forward;
// positive camera-local Z points back. Ordinary chase mode (modeBlend=0).
const clamp=(x,lo,hi)=>Math.max(lo,Math.min(hi,x));
const c01=x=>clamp(x,0,1);
const add=(a,b)=>a.map((v,i)=>v+b[i]);
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const mul=(a,k)=>a.map(v=>v*k);
const dot=(a,b)=>a.reduce((r,v,i)=>r+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=a=>{const n=Math.hypot(...a);if(n<1e-12)throw new RangeError("Degenerate vector");return mul(a,1/n)};
const proj=(a,n)=>sub(a,mul(n,dot(a,n)));
const wrap=x=>{while(x>Math.PI)x-=2*Math.PI;while(x< -Math.PI)x+=2*Math.PI;return x};
const smoothAngle=(a,b,k)=>wrap(a+k*wrap(b-a));
const smooth=(a,b,k)=>a+(b-a)*k;
const rotateY=(a,x)=>[a[0]*Math.cos(x)+a[2]*Math.sin(x),a[1],-a[0]*Math.sin(x)+a[2]*Math.cos(x)];

export function contactGate(old,count,upY,angularY){
 const target=c01(count)*(upY>.2?1:0)*c01(1-.5*(Math.abs(angularY)-1.5));
 const value=smooth(old,target,target>=old?.01:.25);
 return {target,value,effective:value<.05?0:value};
}
export function steerWeight(old,speed,forwardBody,velocity){
 const target=c01((speed-10)*.1)*c01((dot(forwardBody,velocity)/Math.max(speed,1)+.3)*5);
 return {target,value:smooth(old,target,target>=old?.01:.25)};
}
export function pivotStep({rawPosition,bodyForward,bodyUp,velocity,p598=0,p599=0,p601=1.5,oldSpeedPivot=0,previousSteerWeight=1,modeBlend=0}){
 const target=p601*(1-previousSteerWeight)*clamp(dot(bodyForward,velocity)*.05,-1,1);
 const speedPivot=smooth(oldSpeedPivot,target,.05);
 const pivot=add(rawPosition,mul(add(mul(bodyUp,p599),mul(bodyForward,p598+speedPivot)),1-modeBlend));
 return {target,speedPivot,pivot};
}
export function rearDirectionTarget(rawPosition,previousRearReference,normal){
 return unit(proj(sub(rawPosition,previousRearReference),normal));
}
export function rearReference(rawPosition,chaseDirection,p302){
 return sub(rawPosition,mul(chaseDirection,p302));
}
// measured noise here is output of the source's 2D gradient-noise sampler;
// set to 0 for a clean comparison. Noise disabled if G<.75.
export function accelerationStep({velocity,previousVelocity,oldFilteredAcceleration=[0,0,0],speed=Math.hypot(...velocity),contactWeight=1,spatialNoise=0}){
 const a=mul(sub(velocity,previousVelocity),120);
 if(contactWeight>=.75)a[1]+=Math.max(0,spatialNoise*1.5)*speed;
 return a.map((v,i)=>smooth(oldFilteredAcceleration[i],v,.015));
}
export function normalMount({p300=0,p301=1.05,p302=6.7,p303=0,p304=.2,p305=-2,p600=1,filteredSpeed=0,speedPivot=0,rotatedChaseDirection,bodyForward,filteredAccelerationY=0,controllerPitch=0,p555=0,p556=0,p557=0,p558=0}){
 const ay=-.01*filteredAccelerationY;
 const compensation=speedPivot*dot(rotatedChaseDirection,bodyForward);
 return {eye:[p300,p301+ay*(ay>=0?3:1)+controllerPitch*p555,p302-p600*c01(filteredSpeed)+compensation+controllerPitch*p556],
         target:[p303,p304+controllerPitch*p557,p305+controllerPitch*p558],compensation};
}
// Native rational atan approximation: exact quadrant conventions; ideal
// JS arithmetic, not PPC single-precision rounding.
function atanPrincipal(x){return x/(1+.28*x*x)}
function fastAtan2(x,y){if(x===0)return y>=0?0:Math.PI;if(y===0)return x>=0?Math.PI/2:-Math.PI/2;const a=Math.abs(x/y),t=a<=1?atanPrincipal(a):Math.PI/2-atanPrincipal(1/a);return (x<0?-1:1)*(y>=0?t:Math.PI-t)}
export function orbitInput(x,y,override=false){
 const radius=Math.hypot(x,y);
 if(radius<=.05)return {yaw:override?Math.PI:0,gain:0};
 const gain=y>-.25?c01((radius-.05)*1.1):1;
 let yaw=-fastAtan2(x,y)*gain;
 if(override)yaw-= (yaw<0?-1:1)*Math.PI;
 return {yaw,gain};
}
export function orbitStep({x,y,override=false,angle=0,returnWeight=0,previousGain=0,relativeAngle=0,chaseDirection=[0,0,1],bodyForward=[0,0,1]}){
 const {yaw,gain}=orbitInput(x,y,override);
 let target=yaw,compensatingYaw=0,repositionDirection=null;
 if(gain>0){
   target-=relativeAngle*c01(gain);
   if(gain<previousGain&&previousGain>.05){
     compensatingYaw=relativeAngle*(gain/previousGain-1)*.25*gain;
     repositionDirection=rotateY(chaseDirection,compensatingYaw);
   }
 } else if(previousGain>.05){
   compensatingYaw=-.25*relativeAngle;
   repositionDirection=bodyForward;
 }
 target=wrap(target);
 const error=wrap(angle-target);
 let next=angle;
 if(Math.abs(error*(1-returnWeight))>.5)next=target;
 else if(x*x+y*y<=.0025&&!override){
   if(Math.abs(angle)>1e-5)next=smoothAngle(smoothAngle(angle,target,.1),target,.1);
 }else next=smoothAngle(angle,target,.1*(1-.95*returnWeight));
 const nextWeight=c01(returnWeight-.015+.5*Math.abs(wrap(next-angle)));
 return {target,gain,returnWeight:nextWeight,frameYaw:next,angle:wrap(next-compensatingYaw),compensatingYaw,repositionDirection};
}
