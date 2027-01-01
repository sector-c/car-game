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
