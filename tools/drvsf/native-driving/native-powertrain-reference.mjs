// Independent scalar reconstruction of the SPU 0xDB1DD0..DB2160
// coupled RPM solve and the tested forward-entry subset at 0xDB18E8.
// This is a boundary reference, NOT an entire transaxle or live vehicle solver.
const RPM_TO_RAD=.10471974313259125, H=.03999999910593033;
const clamp=(v,l,h)=>Math.min(h,Math.max(l,v));
export const rpmAt=(s,speed,g)=>speed/(s.scale44*s.radius48*s.ratios[g]*RPM_TO_RAD);
export const drivenSpeed=s=>s.driven*s.scale44*s.radius48*RPM_TO_RAD;
export function torqueCurve(s,rpm){
  const x=Math.max(0,rpm-s.idle)/(s.max-s.idle);
  return Math.max(0,x<s.peakAt?s.low+x/s.peakAt*(1-s.low):1-(x-s.peakAt)/(1-s.peakAt)*(1-s.high));
}
export function coupledPowertrain(s,i){
  const g=s.ratios[s.gear],e=s.engine,d=s.driven;
  if(!g||s.inertiaE<=0||s.inertiaD<=0||!s.scale44||!s.radius48)throw new RangeError("Invalid native boundary state");
  const hE=H/s.inertiaE,hD=H/s.inertiaD,slip=e-d/g,cap=.25*s.baseTorque*s.engage*s.clutchCap;
  const K=Math.abs(slip)>.099999994?Math.sign(g)*clamp(slip*s.clutchK,-cap,cap)/slip:0;
  const target=g*rpmAt(s,i.speed,s.gear),w=d-target,T=i.load*s.radius48,match=Math.abs(w)>.000099999997;
  const L=match?Math.abs(T/w):0,Ts=match?Math.sign(T/w)*T:T;
  const lossE=s.drag0+e*s.drag1+Math.abs(e)*e*s.drag2,lossD=i.scale*d*s.dragDrive,eng=.25*s.baseTorque*s.torqueMultiplier;
  const B=1+hD*(L+K/g),A=1+hD*L,R=e+hE*i.scale*(eng-lossE),Q=d+hD*(-Ts-lossD+d*L);
  const ePred=(B*R+hE*K*Q)/(B+hE*K*g*A),eValid=Math.abs(ePred)>20000?e:ePred;
  const engine=s.flags&1?e:eValid;
  const dPred=(d+hD*(eValid*K+d*L-Ts-lossD))/B;
  let driven=Math.abs(dPred)>20000?d:dPred,accD=(driven-d)/hD;
  if(s.engage===0&&!i.driveFree){driven=target;accD=0}
  return {...s,engine,driven,accE:(engine-e)/hE,accD};
}
// Tested narrow entry path: forward control, r6=r7=1, r11=r12=0,
// no active shift-in-progress state; not a general gearbox implementation.
export function forwardEntrySubset(state,i){
  if(i.control<0||!i.driveFree||state.gear<1||state.mode8D===2||i.mode7===0||i.arg11||i.arg12)throw new RangeError("Unsupported entry branch");
  const s={...state};
  let u=clamp(i.control,0,1);
  if(s.gearFlag){
    let target=rpmAt(s,i.speed,s.gear);
    while(s.gear<s.maxGear&&target>s.max*s.shiftFactor){s.gear++;target=rpmAt(s,i.speed,s.gear)}
    while(s.gear>1&&target<s.idle){s.gear--;target=rpmAt(s,i.speed,s.gear)}
    u=s.engine>target?0:1;
  }
  s.engage=clamp(s.engage-s.ramp6C,0,1);s.mode8D=1;s.gearFlag=0;
  s.countdown=s.countdown||0;
  if(i.torqueEnabled){
    if(s.engine>s.max){s.countdown=4;u*=.5}
    if(s.countdown>0){s.countdown--;s.flagC5=1}else s.flagC5=0;
    const min=(1-s.limiter)*s.idle,ref=min+u*(s.max-min);
    const lim=clamp(1+(ref-s.engine)/Math.max(s.limiter*ref,100),0,1);
    s.torqueMultiplier=lim*torqueCurve(s,s.engine);
    if(!(s.flags&2))s.smoothed+=.8*(Math.abs(s.torqueMultiplier)-s.smoothed);
  }else{s.torqueMultiplier=0;if(!(s.flags&2))s.smoothed=0}
  s.control=u;
  return coupledPowertrain(s,i);
}
// DB9D48..84: downstream linear wheel-target adjustment (m/s).
// factor and blend come from separate distribution branches.
export function wheelTarget(old,delta,axleFlag,bias,factor,blend){
  return old+delta*(axleFlag?bias:1-bias)*(1+(factor-1)*blend);
}
// PPU 0x539B90..0x539E58 initialization mapping. Supply a fully
// resolved parameter object (VO3D overrides applied to source defaults).
// No archived vehicle data is embedded. Dynamic scale=1 for constructor.
export function mapPowertrain(p,scale=1){
  const ratio=p[275]>0?-.25*p[275]:p[275];
  const required=[18,40,42,282,275,276,277,278,279,280,281,184,183,185,186,518,360,361,355,356,364,357,358,359,362,516,522,524,523,569,570];
  for(const id of required)if(!Number.isFinite(p[id]))throw new RangeError("Missing resolved handling parameter "+id);
  return {baseTorque:p[18]*scale,idle:p[40],max:p[42],maxGear:Math.trunc(p[282]),
    ratios:[ratio,p[276],p[277],p[278],p[279],p[280],p[281]],
    field30:p[184],shiftFactor:p[183],field38:p[185],field3C:p[186],field40:p[518],
    scale44:p[360],radius48:p[361]*scale,inertiaE:p[355]>0?p[355]:.001,
    inertiaD:p[356]>0?p[356]:.001,limiter:p[364],drag0:p[357],drag1:p[358],drag2:p[359],
    dragDrive:.0020000000949949026,field68:p[362],ramp6C:1,ramp70:-.1,field74:Math.trunc(p[516]*25),
    low:p[522],peakAt:p[524],high:p[523],clutchK:p[569],clutchCap:p[570]};
}
// Rest initializer only. Native has a different moving-vehicle init branch
// when starting above the speed threshold, deliberately not inferred here.
export function restPowertrain(p,scale=1){
 const s=mapPowertrain(p,scale);
 return {...s,mode8C:1,mode8D:1,engage:0,engine:s.idle,gear:1,driven:0,control:0,smoothed:0,torqueMultiplier:0,countdown:0,accE:0,accD:0,gearFlag:0,flagC5:0,flags:0};
}
