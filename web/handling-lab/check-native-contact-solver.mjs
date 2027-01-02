import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {MATERIALS,mixContactMaterials,nativeContactImpulse,biasedNormalVelocity} from './dist/js/native-contact-solver.js';
const cases=JSON.parse(readFileSync(new URL('./contact-fixtures.json',import.meta.url)));
let maxError=0,counts={stick:0,slide:0};
for(const f of cases){
 const got=nativeContactImpulse(f.K,f.w,f);
 assert.equal(got.branch,f.branch);
 for(let i=0;i<3;i++){const error=Math.abs(got.impulse[i]-f.expected[i]);maxError=Math.max(error,maxError);assert(error<1e-4);}
 counts[f.branch]++;
}
assert(counts.stick>0&&counts.slide>0);
const cc=mixContactMaterials(MATERIALS.Car,MATERIALS.Car);
assert(Math.abs(cc.friction-.1225)<1e-8&&Math.abs(cc.restitution-.0001)<1e-8&&cc.blend===.5);
const cw=mixContactMaterials(MATERIALS.Car,MATERIALS.Concrete);
assert(Math.abs(cw.friction-.294)<1e-8&&Math.abs(cw.restitution-.0055)<1e-8&&cw.blend===.75);
assert.equal(biasedNormalVelocity(-10,.1),-11.5);assert.equal(biasedNormalVelocity(-3,.02),-3.5);assert.equal(biasedNormalVelocity(1,-.05),1);
const K=[1,0,0,0,1,0,0,0,1];
assert.deepEqual(nativeContactImpulse(K,[0,0,1],cc).impulse,[0,0,0]);
assert.deepEqual(nativeContactImpulse(Array(9).fill(0),[0,0,-1],cc).impulse,[0,0,0]);
const head=nativeContactImpulse(K,[0,0,-10],cc);assert(Math.abs(head.impulse[2]-10.001)<1e-10);
const slide=nativeContactImpulse(K,[10,0,-10],cc);assert.equal(slide.branch,'slide');assert(Math.abs(Math.abs(slide.impulse[0])/slide.impulse[2]-cc.friction)<1e-12);
console.log('Native instruction fixture comparison',counts,'max absolute error',maxError);
