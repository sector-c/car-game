import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {roster} from './dist/js/roster.js';
import {MODEL_KEYS,MODEL_STEMS} from './dist/js/models.js';
const files=(await readdir('dist/models')).filter(f=>f.endsWith('.glb')).sort();
assert.deepEqual(files,MODEL_KEYS.map(k=>MODEL_STEMS[k]+'.glb').sort());
assert.deepEqual(Object.keys(roster).sort(),MODEL_KEYS.slice().sort());
const catalog=JSON.parse(await readFile('../../tools/carkit/vehicle-identities.json','utf8'));
assert.deepEqual(MODEL_STEMS,Object.fromEntries(Object.entries(catalog).map(([key,item])=>[key,item.assetStem])));
for(const key of MODEL_KEYS){
  const bytes=await readFile('dist/models/'+MODEL_STEMS[key]+'.glb');
  assert.equal(bytes.toString('ascii',0,4),'glTF');assert.equal(bytes.readUInt32LE(8),bytes.length);
  const g=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString());
  const nodes=Object.fromEntries(g.nodes.map(n=>[n.name,n]));
  const p=roster[key],hubs=['wheel_fl','wheel_fr','wheel_rl','wheel_rr'].map(k=>nodes[k]);
  assert.equal(g.nodes[g.scenes[g.scene??0].nodes[0]].name,p.Label.replace(/ \(.*\)$/,''));
  assert.ok(nodes.body_lod0?.mesh!==undefined);assert.ok(g.images.every(i=>i.bufferView!==undefined));
  for(const h of hubs){assert.ok(h.children.some(i=>g.nodes[i].name.endsWith('_lod0')));assert.ok(Math.abs(h.translation[1]-p.WheelRadius)<.005)}
  const [fl,fr,rl,rr]=hubs.map(h=>h.translation);
  assert.ok(fl[0]>0&&fr[0]<0&&fl[2]>rl[2]&&fr[2]>rr[2]);
  assert.ok(Math.abs(fl[0]-fr[0]-p.Track)<.005);
  assert.ok(Math.abs(fl[2]-rl[2]-p.Wheelbase)<.005);
  console.log(key,p.Label,p.Wheelbase,p.Track,p.WheelRadius,bytes.length+' bytes');
}
console.log('All 11 original models have embedded images, complete wheel anchors and exact profile geometry.');
