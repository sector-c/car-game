import assert from 'node:assert/strict';
import fs from 'node:fs';
import {nativeSpringContact,nativeSpringScalar,nativeWheelCompression,nativeWheelPresentation} from './dist/js/native-suspension-reference.js';
const scalar=JSON.parse(fs.readFileSync(new URL('./native-spring-fixtures.json',import.meta.url)));
const vector=JSON.parse(fs.readFileSync(new URL('./native-spring-vector-fixtures.json',import.meta.url)));
const inp=f=>({compression:f.x,overlay:f.overlay,pointVelocity:f.v,bodyUp:f.up,normal:f.norm,side:f.side??[1,0,0,0],forward:f.forward??[0,0,1,0],scaledAxle:!f.axle,bilateral:!!f.mode,contactWeight:f.contact});
const norm=v=>Math.hypot(...v);
for(const f of scalar){
  const v=f.v.reduce((s,x,i)=>s+x*f.norm[i],0);
  const pass=f.mode|| (f.x+f.overlay>0&&f.contact>0&&f.up.reduce((s,x,i)=>s+x*f.norm[i],0)>=0);
  const a=pass?nativeSpringScalar(f.p,f.x+f.overlay,v,!f.axle,!!f.mode):0;
  assert.ok(Math.abs(a-f.impulse)/Math.max(1,Math.abs(f.impulse))<1e-4,'scalar source fixture');
}
for(const f of vector){
  const r=nativeSpringContact(f.p,inp(f));
  assert.ok(norm(r.impulse.map((x,i)=>x-f.impulse[i]))/Math.max(1,norm(f.impulse))<3e-4,'contact force source fixture');
  assert.ok(norm(r.wheelVelocity.map((x,i)=>x-f.wheelVelocity[i]))<1e-4,'wheel velocity source fixture');
}
const p={1:2000,2:2100,3:.3,4:.05,25:.02,188:.09,292:-.12,469:100000,505:1,506:1,507:0,508:2.5};
const eq=(x,y)=>assert.ok(Math.abs(x-y)<1e-9);
eq(nativeSpringScalar(p,.05,0),0);
eq(nativeSpringScalar(p,.10,0),150);
eq(nativeSpringScalar(p,.15,0),300);
eq(nativeSpringScalar(p,.3,0),600);
eq(nativeSpringScalar(p,.4,0),1600);
eq(nativeSpringScalar(p,.2,-1),484);
eq(nativeSpringScalar(p,.2,1),190);
eq(nativeSpringScalar(p,.2,10),0);
eq(nativeSpringScalar(p,.02,0,false,true),-60);
eq(nativeWheelCompression([0,1,0],[0,1.25,0],[0,1,0]),.25);
eq(nativeWheelPresentation(p,.64,.15),.09);
eq(nativeWheelPresentation(p,-.2,.15),-.12);
eq(nativeWheelPresentation(p,.2,.15),.026);
eq(nativeWheelPresentation(p,.64,.15,false),.13);
console.log('Native suspension: '+scalar.length+' scalar and '+vector.length+' vector instruction fixtures, spring boundaries, unilateral/bilateral force, and PPU wheel presentation checks passed.');
