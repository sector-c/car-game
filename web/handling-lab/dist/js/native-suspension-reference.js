// Independently expressed PS3 spring/impulse and wheel-presentation reference.
// Native scalar output is an impulse in the 40 ms job, NOT force in N.
// The caller must supply a genuine wheel contact, surface normal and point velocity.
export const VEHICLE_JOB_SECONDS = .04;
const clamp=(v,l,h)=>Math.max(l,Math.min(h,v));
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const scale=(a,k)=>a.map(x=>x*k);
const add=(a,b)=>a.map((x,i)=>x+b[i]);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const length=a=>Math.hypot(...a);
const projectOut=(a,b)=>sub(a,scale(b,dot(a,b)));

export function nativeSpringScalar(p,compression,pointNormalVelocity,scaledAxle=false,bilateral=false) {
  const lo=p[4],hi=p[3];
  let k=p[1]*(scaledAxle?p[505]:1),c=p[2]*(scaledAxle?p[506]:1);
  k*=1+p[507]*clamp(compression/hi,0,1);
  let spring;
  if(compression>hi) spring=k*(hi+5*(compression-hi));
  else if(compression>lo+.1) spring=k*compression;
  else if(compression>lo) spring=k*(compression-lo)*10*(lo+.1);
  else spring=bilateral?k*(compression-lo):0;
  const d=-pointNormalVelocity*VEHICLE_JOB_SECONDS;
  if(d<=0)c*=p[508];
  const raw=spring+c*d;
  return bilateral?raw:Math.max(0,raw);
}

/** Data is in one world coordinate system; directions should be unit vectors.
 * The overlay is an input from the caller's paired-wheel adjustment.
 * bilateral names the alternate signed-force path, not a confirmed retail mode.
 */
export function nativeSpringContact(p,{compression,overlay=0,pointVelocity,bodyUp,normal,side,forward,scaledAxle=false,bilateral=false,contactWeight=1}){
  const x=compression+overlay;
  if(!bilateral&&(x<=0||contactWeight<=0||dot(bodyUp,normal)<0))
    return {impulse:bodyUp.map(()=>0),wheelVelocity:pointVelocity.slice()};
  const vn=dot(pointVelocity,normal);
  const impulse=nativeSpringScalar(p,x,vn,scaledAxle,bilateral);
  let F=scale(bodyUp,impulse);
  // Ordinary native contact direction correction; keeps impulse magnitude.
  const R=projectOut(projectOut(projectOut(F,normal),side),forward);
  const t=dot(R,bodyUp);
  if(!bilateral&&t>1e-5){
    const Q=sub(scale(bodyUp,t),R),l=length(projectOut(Q,normal));
    if(l>1e-5){
      const next=add(F,scale(Q,length(R)/l)),n=length(next);
      if(n>0)F=scale(next,length(F)/n);
    }
  }
  return {impulse:F,wheelVelocity:sub(pointVelocity,scale(bodyUp,vn))};
}

/** Ordinary, unlinked wheel compression in PPU 0x598D4C..0x598DB0. */
export function nativeWheelCompression(pointBefore,pointAfter,bodyUp){
  return dot(sub(pointAfter,pointBefore),bodyUp);
}

/** PPU visual travel helper at 0x59159C. Not the spring's physical compression.
 * setupY is the source model-specific datum; never copy retail geometry to our GLB.
 * strictDroop=false bypasses the last clamp as in the alternate native flag.
 */
export function nativeWheelPresentation(p,compression,setupY,strictDroop=true){
  const offset=clamp(compression*(1-p[1]/p[469]),p[4],p[3])-setupY-p[25];
  return strictDroop?clamp(offset,p[292],p[188]):offset;
}

// PPU 0x59B66C..0x59B690 uses these literal float32 values and a strict >.
export const NATIVE_WORLD_SECONDS=Math.fround(1/120);
export const NATIVE_LINEAR_IMPULSE_SCALE=1.732925534248352;
const jobThreshold=Math.fround(.04),jobSubtract=Math.fround(-.03166666626930237);
export class NativeVehicleClock{
  constructor(phase=0){this.phase=Math.fround(phase);}
  step(){
    const sum=Math.fround(this.phase+NATIVE_WORLD_SECONDS);
    const job=sum>jobThreshold;
    this.phase=job?Math.fround(this.phase+jobSubtract):sum;
    return job;
  }
}
