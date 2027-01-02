// Independently expressed native rigid-body primitives and post-impact damper.
// This does not claim the entire retail contact generator/constraint solver.
const add=(a,b)=>a.map((x,i)=>x+b[i]);
const scale=(a,s)=>a.map(x=>x*s);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export function contactPointVelocity(linearVelocity,angularVelocity,lever){
 return add(linearVelocity,cross(angularVelocity,lever));
}
export function applyWorldImpulse(linearVelocity,angularMomentum,inverseMass,impulse,lever){
 return {linearVelocity:add(linearVelocity,scale(impulse,inverseMass)),angularMomentum:add(angularMomentum,cross(lever,impulse))};
}
// Scalar portion of 0x59AAD8. Eligibility depends on the native vehicle/motion
// flags and recent-impact timestamp; callers supply it explicitly.
export function nativePostImpact({age,previousRamp,localAngularMomentumY,strength=1,eligible=true}){
 if(!eligible||age<0||age>=2)return {ramp:0,weight:0,yawFactor:1,localAngularMomentumY,tractionControl:1};
 const ramp=Math.min(1,previousRamp+.15);
 const weight=ramp*Math.min(1,2-age);
 const yawFactor=1-Math.min(1,strength*.05)*weight;
 return {ramp,weight,yawFactor,localAngularMomentumY:localAngularMomentumY*yawFactor,tractionControl:1+.33*weight};
}
