// Original Carkit models. The Carkit nose faces +Z; the lab drives -Z.
// Native GLB pivots are kept; wheel travel and steering use the matching physics profile.
import * as THREE from '../lib/three.module.js';
import {GLTFLoader} from '../lib/GLTFLoader.js';
// Stable physics/roster keys map to canonical vehicle asset stems.
export const MODEL_STEMS=Object.freeze({
  "bubbi": "okombi_bubbli",
  "coyote": "confidential_coyote",
  "dachs": "moorlin-boyd_170f_evo_3",
  "falcata": "fuslio_arratio",
  "hakuba": "ichini_sorako_r33",
  "hibari": "motogi_shellac",
  "kestrel": "oso_motor_co_jammer_xt",
  "pronghorn": "confidential_bullit",
  "suzaku": "hontou_vxt",
  "tabi": "motogi_tabi",
  "vantir": "laconica_latudis"
});
export const MODEL_KEYS=Object.keys(MODEL_STEMS);
const HUBS=['wheel_fl','wheel_fr','wheel_rl','wheel_rr'];
const loader=new GLTFLoader(), cache=new Map(), axis=new THREE.Vector3(1,0,0);
function get(key){
  if(!cache.has(key))cache.set(key,loader.loadAsync(new URL('../models/'+MODEL_STEMS[key]+'.glb',import.meta.url).href).then(g=>g.scene).catch(err=>{cache.delete(key);throw err}));
  return cache.get(key);
}
// Mipmap filtering alone selects an excessively coarse level at grazing angles.
// Preserve authored atlases and request the GPU-supported anisotropic level.
export function sharpenLivery(root,maxAnisotropy=1){
  const level=Math.max(1,Math.min(16,Math.floor(maxAnisotropy)||1)), textures=new Set();
  root.traverse(part=>{
    if(!part.isMesh)return;
    for(const material of Array.isArray(part.material)?part.material:[part.material]){
      for(const value of Object.values(material??{}))if(value?.isTexture&&value.generateMipmaps)textures.add(value);
    }
  });
  for(const texture of textures){if(texture.anisotropy!==level){texture.anisotropy=level;texture.needsUpdate=true;}}
  return {level,textures:textures.size};
}
export async function loadOriginal(key,p,maxAnisotropy=1){
  if(!MODEL_KEYS.includes(key))throw Error('Unknown Carkit model: '+key);
  const source=await get(key),model=source.clone(true);
  model.rotation.y=Math.PI;
  const hubs=HUBS.map(name=>{
    const hub=model.getObjectByName(name);
    if(!hub)throw Error('Missing Carkit wheel anchor: '+name);
    return {hub,rest:hub.position.clone(),children:hub.children.map(w=>({w,was:w.quaternion.clone()}))};
  });
  // Carkit axle centres can be slightly offset fore/aft from the model origin.
  // Move the whole chassis to the physics axle midpoint without stretching the model.
  const midpoint=(hubs[0].rest.z+hubs[2].rest.z)/2;
  model.position.z=midpoint;
  let brake=null;
  model.traverse(part=>{
    const lod=/_lod(\d)$/.exec(part.name);
    if(lod)part.visible=lod[1]==='0';
    if(!part.isMesh)return;
    part.castShadow=part.material.name!=='glass';part.receiveShadow=true;
    if(part.name.includes('lamps_head')){part.material=part.material.clone();part.material.emissiveIntensity=0;}
    if(part.name.includes('lamps_brake'))part.material=brake??=part.material.clone();
  });
  // Match the actual wheel hub centres with this profile, not a visually generic body.
  if(Math.abs(Math.abs(hubs[0].rest.x-hubs[1].rest.x)-p.Track)>.005||
    Math.abs(Math.abs(hubs[0].rest.z-hubs[2].rest.z)-p.Wheelbase)>.005||
    Math.abs(hubs[0].rest.y-p.WheelRadius)>.005)throw Error('Carkit geometry does not match its handling profile: '+key);
  return {model,hubs,brake,filtering:sharpenLivery(model,maxAnisotropy)};
}
export function animateOriginal(original,c,wheels){
  const spin=new THREE.Quaternion();
  for(let i=0;i<4;i++){
    const h=original.hubs[i];
    h.hub.position.y=h.rest.y+c.travel[i]-.125;
    h.hub.rotation.y=i<2?-(c.dsf?.wheelAngle??c.steer*.56):0;
    // The Carkit model is rotated 180°, so its local X spin sign is reversed.
    spin.setFromAxisAngle(axis,-wheels[i].angle);
    for(const {w,was} of h.children)w.quaternion.multiplyQuaternions(spin,was);
  }
  if(original.brake)original.brake.emissiveIntensity=c.brake>.2?4:0;
}
