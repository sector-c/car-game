import fs from 'node:fs';
import assert from 'node:assert/strict';
import {loadModifiers,controlFilter,brakeModifiers,speedRegulator,primaryDrag,angularDamping,airborneAttitude} from './dist/js/native/native-ancillary-reference.mjs';
let max=0,total=0;
function compare(a,b){let error=Math.max(...a.map((x,i)=>Math.abs(x-b[i])));max=Math.max(max,error);total++;assert.ok(error<1e-5,JSON.stringify({a,b,error}));}
let data=JSON.parse(fs.readFileSync(new URL('./native-coupled-fixtures/load-fixtures.json',import.meta.url)));
for(let f of data.fixtures){let q=loadModifiers(data.parameters,f.input); for(let k of Object.keys(q))compare(q[k],f.source[k]);}
data=JSON.parse(fs.readFileSync(new URL('./native-coupled-fixtures/controls-fixtures.json',import.meta.url)));
for(let [x,y] of data){try{compare(controlFilter(...x.slice(0,4),1000*.3*.3*Math.PI/30*2.5),y)}catch(e){console.log(x,y);throw e;}}
data=JSON.parse(fs.readFileSync(new URL('./native-coupled-fixtures/brake-fixtures.json',import.meta.url)));
for(let [x,y] of data){let [drive,secondary,throttle,brake,speed,prior,p239,grounded,flag]=x;const q=brakeModifiers({365:100,366:.25,393:1.5,24:5,166:.9,239:p239},{drive,secondary,throttle,brake,speed,prior,grounded});compare([q.v84,q.v88,q.DC,q.E0,+q.park,+q.park],y);}
console.log(total+' boundaries, max error '+max);

let forceMax=0;data=JSON.parse(fs.readFileSync(new URL('./native-coupled-fixtures/force-fixtures.json',import.meta.url)));
for(let [k,x,y] of data){let v=k==='angular'?angularDamping(...x):k==='drag'?primaryDrag(...x):speedRegulator(...x);if(k==='speed')v=[v.scale,...v.linearImpulse];const error=Math.max(...v.map((n,i)=>Math.abs(n-y[i])));forceMax=Math.max(forceMax,error);assert.ok(error<.001,JSON.stringify({k,v,y,error}));}console.log(data.length+' force boundaries, max absolute error '+forceMax);

data=JSON.parse(fs.readFileSync(new URL('./native-coupled-fixtures/airborne-fixtures.json',import.meta.url)));let airborneMax=0;for(let [x,y] of data.fixtures){let v=airborneAttitude(data.parameters,x);const error=Math.max(...v.map((a,i)=>Math.abs(a-y[i])));airborneMax=Math.max(airborneMax,error);assert.ok(error<1e-4,JSON.stringify({x,v,y,error}));}console.log(data.fixtures.length+' airborne boundaries, max absolute error '+airborneMax);
