import assert from 'node:assert/strict';
import fs from 'node:fs';
import {nativeSteering} from './native-steering-reference.mjs';
import {nativeTire} from './native-tire-reference.mjs';
import {coupledPowertrain,forwardEntrySubset,wheelTarget,mapPowertrain,restPowertrain,negativeBlendShare,negativeBlendFactor} from './native-powertrain-reference.mjs';
import {h,rows,tireInput} from './tire-fixtures.mjs';
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
let n=0,stats={};
function near(label,a,b,tolerance){
  const e=Math.abs(a-b);
  assert.ok(Number.isFinite(a)&&e<=tolerance,`${label} expected ${b}, got ${a}, tolerance ${tolerance}`);
  stats[label]=Math.max(stats[label]||0,e);
}
for(const f of read('./steering-fixtures.json')){
  near('steering angle/native units',nativeSteering(f.p,f.state),f.result,1e-4);n++;
}
for(const [input,expected] of rows){
  const r=nativeTire(tireInput(input),h);
  const values=[r.side[0],r.forward[2],r.angle,r.filteredAngle,r.slip,r.filteredSlip,r.U];
  values.forEach((v,i)=>near(i<2?'tire impulse':'tire state',v,expected[i],1e-5)); n++;
}
const f=read('./powertrain-fixtures.json');
for(const {state,input,expected} of f.core){
  const r=coupledPowertrain({...f.common,...state},input);
  [r.engine,r.driven,r.accE,r.accD].forEach((v,i)=>near(i<2?'core RPM':'core rate',v,expected[i],i<2?.002:.06));n++;
}
for(const {state,input,expected} of f.entry){
  const r=forwardEntrySubset({...f.common,...state},input);
  for(const [key,v] of Object.entries(expected))near(key==='engine'||key==='driven'?'entry RPM':'entry state',r[key],v,key==='engine'||key==='driven'?.002:1e-5);n++;
}
for(const {args,expected} of f.wheel){near('wheel target speed',wheelTarget(...args),expected,1e-5);n++;}
// Negative-blend split boundaries, independent SPU interpreter outputs.
for(const [pre,delta,left,right,w] of [[10,1,.2,.8,.1499999911],[10,20,.2,.8,.00749999983],[10,20,.8,.2,.00749999983],[10,20,.5,.5,.029999999329]]){
 const r=negativeBlendShare({pre,delta,left,right,forceCap:1080,longitudinalCoefficient:9000});
 near('negative blend share',r.w,w,1e-6);assert.equal(r.rightGreater,right>left);n++;
}
for(const [x,flag,factor] of [[-1,false,1.7000000477],[1,false,.3000000119],[-1,true,.3000000119],[1,true,1.7000000477]]){
 near('negative blend factor',negativeBlendFactor(.15,x,flag),factor,1e-6);n++;
}
// Static mapper structural checks; independent source-derived constants.
const synthetic={18:600,40:800,42:6500,282:4,275:.8,276:.35,277:.5,278:.7,279:1,280:1,281:1,184:.7,183:.9,185:.85,186:.95,518:0,360:.3,361:.32,355:0,356:.0001,364:.1,357:1.2,358:.001,359:0,362:.9,516:.2,522:.5,524:.5,523:.7,569:25,570:6};
const mapped=mapPowertrain(synthetic,2);
assert.equal(mapped.ratios[0],-.2);assert.equal(mapped.baseTorque,1200);assert.equal(mapped.radius48,.64);assert.equal(mapped.inertiaE,.001);assert.equal(mapped.inertiaD,.0001);assert.equal(mapped.field74,5);assert.equal(restPowertrain(synthetic).engine,800);
console.log(JSON.stringify({sourceFixtureRows:n,maximumAbsoluteErrors:stats,mapperStructuralChecks:7},null,2));
