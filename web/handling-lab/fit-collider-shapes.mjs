// Fit independent collider primitives from our original model meshes.
// Only the resulting compact geometry for our models is bundled.
import {readFile,writeFile} from 'node:fs/promises';
import {MODEL_STEMS} from './dist/js/models.js';
function extrema(points,k){return [Math.min(...points.map(p=>p[k])),Math.max(...points.map(p=>p[k]))]}
function readMesh(g,bytes,offset,name){
 const node=g.nodes.find(n=>n.name===name);if(!node||node.mesh===undefined)throw Error('Missing '+name);
 const out=[];
 for(const prim of g.meshes[node.mesh].primitives){
  const a=g.accessors[prim.attributes.POSITION],v=g.bufferViews[a.bufferView];
  if(a.componentType!==5126||a.type!=='VEC3')throw Error('Unexpected model encoding');
  const start=offset+(v.byteOffset??0)+(a.byteOffset??0),stride=v.byteStride??12;
  for(let i=0;i<a.count;i++)out.push([0,1,2].map(k=>bytes.readFloatLE(start+i*stride+k*4)));
 }
 return out;
}
const round=x=>Math.round(x*10000)/10000;
const box=(name,center,half,pitch=0)=>({name,type:'box',center:center.map(round),half:half.map(round),pitch:round(pitch),material:'Car'});
function slope(name,z0,y0,z1,y1,halfWidth,thickness){
 // Correctly orient local +Z along segment; local y points up.
 const dz=z1-z0,dy=y1-y0,pitch=-Math.atan2(dy,dz);
 return box(name,[0,(y0+y1)/2,(z0+z1)/2],[halfWidth,thickness/2,Math.hypot(dy,dz)/2+.025],pitch);
}
let roster={};
for(const [key,stem] of Object.entries(MODEL_STEMS)){
 const bytes=await readFile('dist/models/'+stem+'.glb'),jsonLength=bytes.readUInt32LE(12);
 const g=JSON.parse(bytes.subarray(20,20+jsonLength).toString()),offset=20+jsonLength+8;
 const hubNames=['wheel_fl','wheel_fr','wheel_rl','wheel_rr'];
 const hubs=hubNames.map(name=>g.nodes.find(n=>n.name===name).translation);
 const midpoint=(hubs[0][2]+hubs[2][2])/2;
 const labSpace=p=>[-p[0],p[1],-p[2]+midpoint];
 const body=readMesh(g,bytes,offset,'body_lod0').map(labSpace),glass=readMesh(g,bytes,offset,'glass_lod0').map(labSpace);
 const [bx0,bx1]=extrema(body,0),[by0,by1]=extrema(body,1),[bz0,bz1]=extrema(body,2);
 const [gx0,gx1]=extrema(glass,0),[gy0,gy1]=extrema(glass,1),[gz0,gz1]=extrema(glass,2);
 const upper=glass.filter(p=>p[1]>=gy1-Math.max(.045,(gy1-gy0)*.19));
 let [rz0,rz1]=extrema(upper,2); rz0=Math.max(gz0+.045,rz0);rz1=Math.min(gz1-.045,rz1);
 if(rz1-rz0<.20){rz0=(gz0+gz1)/2-.10;rz1=(gz0+gz1)/2+.10;}
 const width=Math.max(Math.abs(bx0),Math.abs(bx1)),topWidth=Math.max(...upper.map(p=>Math.abs(p[0])));
 const cabinWidth=Math.max(.15,Math.min(Math.max(Math.abs(gx0),Math.abs(gx1)),topWidth*1.07));
 // Exclude mirrors/ornaments and very low skirt vertices from the main block.
 // The four OBBs deliberately approximate the vehicle silhouette instead of
 // using the full renderer mesh (same high-level scheme as retail).
 const low=Math.max(by0,.16),belt=gy0+.035,roof=Math.max(gy1+.045,Math.min(by1,gy1+.14));
 const thickness=Math.max(.10,(roof-belt)*.64);
 const parts=[
   box('Lower body',[0,(low+belt)/2,(bz0+bz1)/2],[width*.96,(belt-low)/2,(bz1-bz0)/2]),
   slope('Front screen',gz0,belt-thickness*.12,rz0,roof-thickness*.53,cabinWidth,thickness),
   box('Cabin / roof',[0,(belt+roof)/2,(rz0+rz1)/2],[cabinWidth,(roof-belt)/2,(rz1-rz0)/2+.025]),
   slope('Rear screen',rz1,roof-thickness*.53,gz1,belt-thickness*.12,cabinWidth,thickness)
 ];
 const wheel=readMesh(g,bytes,offset,'wheel_fl_lod0');const [wx0,wx1]=extrema(wheel,0);
 // Individual model hub and tyre half width; radius from original hub anchor.
 for(let i=0;i<4;i++)parts.push({name:hubNames[i],type:'cylinder',center:labSpace(hubs[i]).map(round),halfHeight:round((wx1-wx0)/2),radius:round(hubs[i][1]),wheel:i,material:'Tyre'});
 roster[key]={parts,bounds:[width,by1,Math.max(Math.abs(bz0),Math.abs(bz1))].map(round)};
 console.log(key,parts.map(p=>p.type==='box'?p.half:p.radius));
}
await writeFile('dist/js/collider-shapes.js','// Generated from our original model GLBs by fit-collider-shapes.mjs.\nexport const fittedShapes = '+JSON.stringify(roster,null,2)+';\n');
