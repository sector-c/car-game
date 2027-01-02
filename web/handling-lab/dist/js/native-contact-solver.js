// Independent mathematical transcription of DSF's ordinary contact impulse
// subroutine. The complete retail 3D contact generator and special cases
// are NOT represented by this module.
export const MATERIALS=Object.freeze({
  Default:Object.freeze({restitution:.55,friction:.84,blend:1}),
  Concrete:Object.freeze({restitution:.55,friction:.84,blend:1}),
  Car:Object.freeze({restitution:.01,friction:.35,blend:.5}),
  CarDead:Object.freeze({restitution:.01,friction:.35,blend:1}),
  CarRough:Object.freeze({restitution:.65,friction:.84,blend:1}),
  CarPanel:Object.freeze({restitution:.65,friction:.84,blend:1}),
  Tyre:Object.freeze({restitution:.8,friction:.9,blend:1}),
  Metal:Object.freeze({restitution:.6,friction:.9,blend:1}),
  Glass:Object.freeze({restitution:.4,friction:.3,blend:1}),
});
export function mixContactMaterials(a,b){
 return {friction:a.friction*b.friction,restitution:a.restitution*b.restitution,blend:(a.blend+b.blend)/2};
}
// Input is closing velocity in contact coordinates, normal on z.
// The native wrapper uses 25 times a signed separation field, saturated to
// 0..1.5; the planar candidate assumes positive overlap is that field.
export function biasedNormalVelocity(normalVelocity,overlap){
 return normalVelocity-Math.min(1.5,Math.max(0,25*overlap));
}
function inv3(m){
 const [a,b,c,d,e,f,g,h,i]=m;
 const co=[e*i-f*h,c*h-b*i,b*f-c*e,f*g-d*i,a*i-c*g,c*d-a*f,d*h-e*g,b*g-a*h,a*e-b*d];
 const det=a*co[0]+b*co[3]+c*co[6];
 if(!Number.isFinite(det)||Math.abs(det)<=1e-17||m[8]<=0)return null;
 return co.map(x=>x/det);
}
const scale=(a,s)=>a.map(x=>x*s),add=(a,b)=>a.map((x,i)=>x+b[i]);
function matvec(m,v){return [m[0]*v[0]+m[1]*v[1]+m[2]*v[2],m[3]*v[0]+m[4]*v[1]+m[5]*v[2],m[6]*v[0]+m[7]*v[1]+m[8]*v[2]];}
// K maps contact impulses to changes in relative contact velocity.
// w is [tangent0,tangent1,normal], with a negative normal when approaching.
// Wrapper rejects separating/degenerate contacts.
export function nativeContactImpulse(K,w,{friction:mu,restitution:e,blend}){
 if(w[2]>=0)return {impulse:[0,0,0],branch:'separating'};
 const inv=inv3(K);if(!inv)return {impulse:[0,0,0],branch:'degenerate'};
 const n=[0,0,-w[2]/K[8]],full=scale(matvec(inv,w),-1),d=add(full,scale(n,-1)),base=scale(n,1+e);
 const stick=add(base,scale(d,blend));
 if((mu*stick[2])**2>stick[0]**2+stick[1]**2)return {impulse:stick,branch:'stick'};
 const denom=Math.hypot(full[0],full[1])-mu*d[2];
 if(Math.abs(denom)<=1e-5)return {impulse:[0,0,0],branch:'degenerate'};
 return {impulse:add(base,scale(d,mu*base[2]/denom)),branch:'slide'};
}
