import assert from 'node:assert/strict';
import {NativePressureReference,pressureInput,pressureStep,pressureReset,STORY_PRESSURE_TUNING} from './dist/js/native-pressure.js';
const near=(a,b,e=1e-5)=>assert.ok(Math.abs(a-b)<e,`${a} vs ${b}`);
const model=new NativePressureReference();
const expected=[1.2,1.5,1.1,1,1,1,.2,0,0];
for(let i=0;i<expected.length;i++){
 const s=model.step(i<6,.04);
 near(s.pressure,expected[i]);near(s.heat,0);
 near(s.factors.thrust,1+expected[i]*1.5);
 near(s.factors.traction,1+expected[i]*.2);
 near(s.factors.topSpeed,1+expected[i]*2.5);
}
let s=pressureInput(pressureReset(),true);
let step=pressureStep(s);s=pressureInput(step.state,false); // early release still traverses timed attack/decay stages.
for(const p of [1.5,1.1,0,0]){
 step=pressureStep(s);near(step.state.pressure,p);s=step.state;
}
const hot={...STORY_PRESSURE_TUNING,heatUp:.12,coolDown:.2};
let h=pressureInput(pressureReset(),true,hot);
for(let i=0;i<3;i++)h=pressureStep(h,hot).state;
assert.equal(h.phase,2);near(h.heat,1);
let cooling=pressureStep(h,hot);assert.equal(cooling.factors.thrust,1);assert.ok(cooling.state.heat<1);
for(let i=0;i<6;i++)cooling=pressureStep(cooling.state,hot);
assert.equal(cooling.state.phase,0);near(cooling.state.pressure,0);
const f60=new NativePressureReference(),f120=new NativePressureReference();
for(let i=0;i<120;i++)f120.step(i<72,1/120);
for(let i=0;i<60;i++)f60.step(i<36,1/60);
near(f60.state.pressure,f120.state.pressure);near(f60.state.timer,f120.state.timer);
console.log('Recovered pressure targets, cooldown, factors, early release and fixed-step parity pass.');
