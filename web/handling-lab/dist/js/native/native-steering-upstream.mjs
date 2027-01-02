// Independent source arithmetic for ordinary PPU steering preparation 0x599D78–0x59A4EC.
// Coordinates must be native: local X lateral, local Z vehicle forward.
// `basis` gives three native chassis unit axes in world coordinates and homogeneous row.
// `leftWorld`, `rightWorld`, `linearWorld`, `angularWorld`, `cacheForward`, `cacheVelocity`
// are native four-component velocity/axis vectors (W=0 for ordinary velocities).
// `slipSpeed` is computed by nativeSteeringGripInput when wheel-contact packet fields are available.
// Returns prepared state for nativeSteering or {alternateOutput} in native angle units.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0);
const angleUnits=651.8986206054688;
export function nativeSteeringGripInput({wheelVelocity,wheelBasis60,wheelLongitudinal140,wheelSurface14c}) {
  // source 0x599B90, using the native wheel packet (do not substitute chassis velocity).
  const lateral=dot(wheelVelocity,wheelBasis60);
  return Math.hypot(lateral,wheelLongitudinal140-wheelSurface14c);
}
export function nativeSlipAngle(x,z) {
  const speed=Math.max(Math.abs(z),.5);
  if(x===0)return 0;
  if(Math.abs(speed/x)<1e-5)return -Math.sign(x)*Math.PI/2;
  const t=Math.abs(x/speed);
  const q=Math.min(t,1/t);
  let a=q/(1+.28*q*q);
  if(t>1)a=Math.PI/2-a;
  return -Math.sign(x)*a;
}
export function prepareNativeSteering(p,s) {
  const lock=p[298]*Math.PI/180;
  const old=s.oldUnits*Math.PI/2048,low=s.input*lock;
  if(s.alternate) return {alternateOutput:(old+clamp(clamp(low,-lock,lock)-old,-.16,.16))*angleUnits};
  const speed=dot(s.cacheForward,s.cacheVelocity);
  const speedBlend=clamp((Math.abs(speed)-1)/p[470],0,1);
  const local=(v)=>s.basis.map(axis=>dot(axis,v));
  const frontLocal=local(s.leftWorld.map((x,i)=>(x+s.rightWorld[i])*.5));
  let [x,,z]=frontLocal;
  if(z<0){x=-x*.5;z=-z;}
  const front=nativeSlipAngle(x,z);
  const [bodyX,,bodyZ]=local(s.linearWorld);
  const bodySlip=nativeSlipAngle(bodyX,bodyZ);
  const grip=p[368]/p[367]*(p[377]+p[376]*p[378]/(p[376]+s.slipSpeed));
  const counter=1+speedBlend*(p[380]-1);
  let high=s.input*p[379]*grip+front*counter;
  if(speed>p[383]) high+=local(s.angularWorld)[1]*p[382]*clamp((speed-p[383])/(p[384]-p[383]),0,1);
  return {front,bodySlip,low,high,old,counter,speedBlend,grip,lock};
}
