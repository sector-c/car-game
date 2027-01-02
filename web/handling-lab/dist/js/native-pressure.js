// Independent scalar reference for the recovered PS3 SPU pressure state machine.
// This is not the lab's drive-force model. The native gains' downstream
// interpretation is intentionally not applied as a guessed speed or torque rule.
const F=Math.fround;
const dt=F(.04);
export const NATIVE_PRESSURE_STEP=dt;
export const STORY_PRESSURE_TUNING=Object.freeze({
 heatUp:F(-1),coolDown:F(.05),attack:F(.05),release:F(.05),decay:F(.05),
 maximum:F(1.5),thrust:F(1.5),topSpeed:F(2.5),traction:F(.2),
});
export function pressureReset(){return {phase:0,pressure:0,timer:0,heat:0}}
function parameters(t){
 const out={};for(const k of Object.keys(STORY_PRESSURE_TUNING))out[k]=F(t[k]);
 if(!(out.attack>0&&out.decay>0&&out.release>=0&&out.coolDown>=0&&out.maximum>=1))throw new RangeError('Invalid reference pressure tuning');
 return out;
}
// Native input code activates the pulse timer only when transitioning off->on.
// The bar, lockout and button eligibility remain separate.
export function pressureInput(s,held,tuning=STORY_PRESSURE_TUNING){
 const q=parameters(tuning);
 if(held&&s.phase===0)return {...s,phase:1,timer:F(F(q.attack+q.decay)+q.release)};
 if(!held&&s.phase===1)return {...s,phase:0};
 return {...s};
}
export function pressureStep(s,tuning=STORY_PRESSURE_TUNING){
 const q=parameters(tuning);
 let phase=s.phase,p=F(s.pressure),timer=F(s.timer),heat=F(s.heat);
 const gain=q.heatUp>0?F(dt/q.heatUp):0,loss=q.coolDown>0?F(dt/q.coolDown):0;
 let factors={thrust:1,traction:1,topSpeed:1};
 if(timer<=0){
  if(heat>0)heat=Math.max(0,F(heat-loss));
 }else if(phase===2){
  heat=F(heat-loss);
  p=Math.max(0,F(p-F(dt/q.decay)));
  if(heat<=0){phase=0;p=0;timer=0;heat=0;}
 }else{
  if(timer>q.release){
   if(timer<F(q.release+q.decay))p=Math.max(1,F(p+F(F(1-q.maximum)/q.decay)*dt));
   else p=Math.min(q.maximum,F(p+F(q.maximum/q.attack)*dt));
   timer=F(timer-dt);heat=Math.min(1,F(heat+gain));
  }else if(phase===1&&heat<1){
   timer=q.release;p=1;heat=Math.min(1,F(heat+gain));
  }else{
   timer=F(timer-dt);heat=Math.max(0,F(heat-loss));
   p=Math.max(0,F(p-F(dt/q.decay)));
  }
  if(heat>=1){phase=2;timer=F(q.coolDown*p);}
  if(timer>0)factors={thrust:F(1+p*q.thrust),traction:F(1+p*q.traction),topSpeed:F(1+p*q.topSpeed)};
  else{phase=0;p=0;timer=0;}
 }
 return {state:{phase,pressure:p,timer,heat},factors};
}
// Local 25 Hz adapter for experiments: time step and equations are recovered,
// input sampling latency against the retail job scheduler still needs capture.
export class NativePressureReference{
 constructor(tuning=STORY_PRESSURE_TUNING){this.tuning=parameters(tuning);this.reset();}
 reset(){this.state=pressureReset();this.factors={thrust:1,traction:1,topSpeed:1};this.acc=0;}
 step(held,dtSeconds){
  if(!Number.isFinite(dtSeconds)||dtSeconds<0)throw new RangeError('Invalid elapsed time');
  this.state=pressureInput(this.state,held,this.tuning);this.acc+=dtSeconds;
  while(this.acc+1e-10>=.04){
   this.acc-=.04;const result=pressureStep(this.state,this.tuning);
   this.state=result.state;this.factors=result.factors;
  }
  return {...this.state,factors:{...this.factors}};
 }
}
