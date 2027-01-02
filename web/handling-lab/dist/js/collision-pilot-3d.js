// Native-informed 3D compound collision option, independent of V14.
// Base contact law and body-pair OBB witnesses from source research.
// Wheel polygons, lab world boxes and coupling to 60 Hz handling are
// explicit adapter choices; no claim of full retail contact parity.
import {add,sub,scale,dot,cross,length,normalize,basisTransform,identity,box,cylinder,compoundBounds,compoundContact,clamp} from './contact-geometry-3d.js';
import {fittedShapes} from './collider-shapes.js';
import {collisionShape} from './collision-pilot.js';
import {MATERIALS,mixContactMaterials,biasedNormalVelocity,nativeContactImpulse} from './native-contact-solver.js';
import {nativePostImpact} from './native-collision-reference.js';
const TAU=2*Math.PI,rad=x=>x*TAU/65536,ang=x=>x*65536/TAU,wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
const zero=[0,0,0],quatBasis=q=>{
 const {x,y,z,w}=q;
 return [[1-2*(y*y+z*z),2*(x*y+z*w),2*(x*z-y*w)],
         [2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w)],
         [2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y)]];
};
const vec=v=>[v.x,v.y,v.z];
const pitchBasis=(p=0)=>[[1,0,0],[0,Math.cos(p),Math.sin(p)],[0,-Math.sin(p),Math.cos(p)]];
const yawAxis=a=>[Math.cos(a),0,-Math.sin(a)];
const profileFallback=(key,p)=>{
 const s=collisionShape(key,p),length=s.front+s.rear,h=s.height,w=s.halfWidth,center=(s.rear-s.front)/2; 
 return {parts:[
 {name:'Lower body',type:'box',center:[0,h*.36,center],half:[w,h*.25,length*.5],pitch:0,material:'Car'},
 {name:'Front screen',type:'box',center:[0,h*.67,center-length*.22],half:[w*.7,h*.16,length*.13],pitch:-.35,material:'Car'},
 {name:'Cabin / roof',type:'box',center:[0,h*.76,center],half:[w*.7,h*.24,length*.18],pitch:0,material:'Car'},
 {name:'Rear screen',type:'box',center:[0,h*.67,center+length*.22],half:[w*.7,h*.16,length*.13],pitch:.35,material:'Car'},
 ...Array.from({length:4},(_,i)=>({name:'Wheel '+i,type:'cylinder',center:[(i%2?1:-1)*p.Track/2,p.WheelRadius,(i<2?-1:1)*p.Wheelbase/2],radius:p.WheelRadius,halfHeight:.12,wheel:i,material:'Tyre'}))
 ],bounds:[w,h,Math.max(s.front,s.rear)]};
};
export function shape3D(key,p){return {...(fittedShapes[key]??profileFallback(key,p)),p,key};}
export function worldCompound(shape,origin,basis,travel=[.125,.125,.125,.125],wheelAngle=0){
 const parts=shape.parts.map(part=>{
  const pos=part.center.slice();
  if(part.type==='cylinder'){
   pos[1]+=(travel[part.wheel]??.125)-.125;
   const axis=basisTransform(basis,yawAxis(part.wheel<2?-wheelAngle:0));
   return cylinder(add(origin,basisTransform(basis,pos)),axis,part.halfHeight,part.radius,part.material,part.name);
  }
  return box(add(origin,basisTransform(basis,pos)),pitchBasis(part.pitch).map(v=>basisTransform(basis,v)),part.half,part.material,part.name);
 });
 return {parts,bound:compoundBounds(parts)};
}
export function compoundForCar(c){
 return worldCompound(c.collision3D,vec(c.at),quatBasis(c.turned),c.travel,c.dsf?.wheelAngle??0);
}
const invMass=b=>b?1/b.mass:0;
function inverseInertia(b,v){
 if(!b)return zero;
 return b.basis.reduce((sum,a,i)=>add(sum,scale(a,dot(a,v)/b.inertia[i])),zero);
}
function pointVelocity(b,p){return b?add(b.velocity,cross(b.angular,sub(p,b.cg))):zero;}
function impulseBody(b,p,j){
 if(!b)return;
 b.velocity=add(b.velocity,scale(j,invMass(b)));
 b.angular=add(b.angular,inverseInertia(b,cross(sub(p,b.cg),j)));
}
function frame(n){
 const t=normalize(cross(Math.abs(n[1])<.9?[0,1,0]:[1,0,0],n));
 return [t,cross(n,t),n];
}
// World contact impulse yields change at each witness, using fully rotated
// inverse inertia tensors; both tangents couple to the normal response.
export function resolveContact3D(a,b,c,{position=false}={}){
 const n=c.normal,axes=frame(n),ra=sub(c.pointA,a.cg),rb=b?sub(c.pointB,b.cg):zero;
 const rel=sub(pointVelocity(a,c.pointA),pointVelocity(b,c.pointB));
 const closing=dot(rel,n),inv=invMass(a)+invMass(b);
 const effect=i=>add(scale(i,inv),add(cross(inverseInertia(a,cross(ra,i)),ra),cross(inverseInertia(b,cross(rb,i)),rb)));
 const columns=axes.map(effect),K=axes.flatMap(i=>columns.map(j=>dot(i,j)));
 const material=mixContactMaterials(MATERIALS[c.materialA]??MATERIALS.Car,MATERIALS[c.materialB]??MATERIALS.Concrete);
 const result=nativeContactImpulse(K,[dot(rel,axes[0]),dot(rel,axes[1]),biasedNormalVelocity(closing,c.depth)],material);
 const j=basisTransform(axes,result.impulse);
 if(result.impulse[2]>0){impulseBody(a,c.pointA,j);impulseBody(b,c.pointB,scale(j,-1));}
 // Deep spawn-overlap guard only; ordinary response is the source separation bias.
 // Optional capped geometric correction is an independent adapter safeguard.
 if(position&&c.depth>.12){
  const correction=scale(n,Math.min(.15,(c.depth-.12)*.4)/inv);
  const da=scale(correction,invMass(a));a.origin=add(a.origin,da);a.cg=add(a.cg,da);
  if(b){const db=scale(correction,-invMass(b));b.origin=add(b.origin,db);b.cg=add(b.cg,db);}
 }
 return {impulse:Math.max(0,result.impulse[2]),closingSpeed:Math.max(0,-closing),worldImpulse:j,branch:result.branch,material,K};
}
function updateCollider(b){
 b.cg=add(b.origin,basisTransform(b.basis,[0,b.p.CgHeight,-(b.p.FrontWeight-.5)*b.p.Wheelbase]));
 b.compound=worldCompound(b.shape,b.origin,b.basis,b.car.travel,b.car.dsf?.wheelAngle??0);
}
function fromCar(c){
 const p=c.collision3D.p,travel=rad(c.model.heading),basis=quatBasis(c.turned);
 const yaw=c.dsf?.yawRate??0,pitch=c.ride?.pitchRate??c.pitchRate*60,roll=c.ride?.rollRate??c.rollRate*60;
 const vertical=c.ride?.verticalSpeed??c.rise*60;
 const orig=vec(c.at),before=vec(c.before),velocity=[Math.sin(travel)*c.speed,vertical,-Math.cos(travel)*c.speed];
 const angular=basisTransform(basis,[pitch,-yaw,-roll]);
 return {car:c,shape:c.collision3D,p,mass:c.dsf?.physicalMass??p.Mass,inertia:c.dsf?.inertia??[p.PitchInertia,p.YawInertia,p.RollInertia],origin:before,before,baseOrigin:orig,step:sub(orig,before),basis,velocity,baseVelocity:velocity,angular,baseAngular:angular,impact:0,contactSpeed:0,kind:'',last:null};
}
const wallCompound=w=>{
 const t=[w.tx,0,w.tz],n=[-w.tz,0,w.tx],up=[0,1,0],p=box([w.x+w.tx*w.length/2,(w.low+w.high)/2,w.z+w.tz*w.length/2],[n,up,t],[w.halfThickness??.75,(w.high-w.low)/2,w.length/2],'Concrete','Concrete wall');
 return {parts:[p],bound:p};
};
const nearbyWalls=(world,b)=>{
 const r=Math.max(...b.shape.bounds)+1.5,found=new Set(),s=world.cell;
 const loX=Math.floor((Math.min(b.origin[0],b.before[0])-r)/s),hiX=Math.floor((Math.max(b.origin[0],b.before[0])+r)/s),
 loZ=Math.floor((Math.min(b.origin[2],b.before[2])-r)/s),hiZ=Math.floor((Math.max(b.origin[2],b.before[2])+r)/s);
 for(let x=loX;x<=hiX;x++)for(let z=loZ;z<=hiZ;z++)for(const w of world.walls.get(x*100003+z)||[])found.add(w);
 return found;
};
function mark(a,b,result,contact,kind){
 for(const body of b?[a,b]:[a])if(result.impulse>body.impact){
  body.impact=result.impulse;body.contactSpeed=result.closingSpeed;body.kind=kind;
  body.last={partA:contact.partA,partB:contact.partB,materialA:contact.materialA,materialB:contact.materialB,point:contact.pointA,normal:contact.normal,verticalImpulse:result.worldImpulse[1],feature:contact.feature};
 }
}
function intoCar(b,dt){
 const c=b.car;
 const moved=length(sub(b.origin,b.baseOrigin))>1e-9;
 if(b.impact>0){
  // Do not erase a visible crash reading with weak resting-contact impulses.
  if(!c.lastImpact||b.impact>(c.lastImpact.impulse??0)||((c.impactAge??Infinity)>1&&b.contactSpeed>1))
   c.lastImpact={type:b.kind,impulse:b.impact,closingSpeed:b.contactSpeed,...b.last};
  if(b.contactSpeed>1)c.impactAge=0;
  const speed=Math.hypot(b.velocity[0],b.velocity[2]),travel=speed>1e-8?Math.atan2(b.velocity[0],-b.velocity[2]):rad(c.model.heading);
  const body=rad(c.model.heading+c.model.visibleSlide);c.model.speed=speed;c.model.heading=ang(wrap(travel));c.model.slide=c.model.visibleSlide=ang(wrap(body-travel));
  if(c.ride){c.ride.verticalSpeed=clamp(b.velocity[1],-30,30);c.ride.pitchRate=clamp(dot(b.angular,b.basis[0]),-4,4);c.ride.rollRate=clamp(-dot(b.angular,b.basis[2]),-4,4);}
  else{c.rise=clamp(b.velocity[1]/60,-.5,.5);c.pitchRate=clamp(dot(b.angular,b.basis[0])/60,-.067,.067);c.rollRate=clamp(-dot(b.angular,b.basis[2])/60,-.067,.067);}
 }
 if(moved){c.at.set(...b.origin);if(c.ride)c.ride.height=c.at.y;}
 c.impactAge=(c.impactAge??Infinity)+dt;
 let yaw=b.impact>0?-dot(b.angular,b.basis[1]):c.dsf?.yawRate??0;
 // Existing post-impact recurrence is retained, since controller cadence
 // has not been separately validated for this lab's 60 Hz driver.
 const damper=nativePostImpact({age:c.impactAge,previousRamp:c.impactRamp??0,localAngularMomentumY:yaw,eligible:c.impactAge<2});
 c.impactRamp=damper.ramp;c.impactControl=damper.tractionControl;
 if(c.dsf)c.dsf.yawRate=clamp(damper.localAngularMomentumY,-4,4);
 if(moved||b.impact>0)c.pose();
}
export function solveCompoundContacts(world,cars,dt=1/60,curved=false){
 const bodies=cars.filter(c=>c.collision3D).map(fromCar);
 // Two collision samples per 60 Hz handling step (120 Hz native world rate).
 // Preserve the exact existing predicted movement if no contact occurs.
 // The regular solver uses one contact per pair/sample, not artificial
 // four-pass repeated penetrations. Mid-step post-impulse movement is adapted.
 for(let k=0;k<2;k++){
  for(const a of bodies){
   const drift=scale(sub(a.velocity,a.baseVelocity),dt/2);
   a.origin=add(add(a.origin,scale(a.step,.5)),drift);
   a.basis=quatBasis(a.car.turnedBefore.clone().slerp(a.car.turned,(k+1)/2));updateCollider(a);
  }
  for(const a of bodies){
   for(const w of nearbyWalls(world,a)){
    const hit=compoundContact(a.compound,wallCompound(w),curved);
    if(hit){const r=resolveContact3D(a,null,hit,{position:true});mark(a,null,r,hit,'Wall');updateCollider(a);}
   }
  }
  for(let i=0;i<bodies.length;i++)for(let j=i+1;j<bodies.length;j++){
   const a=bodies[i],b=bodies[j],hit=compoundContact(a.compound,b.compound,curved);
   if(hit){const r=resolveContact3D(a,b,hit,{position:true});mark(a,b,r,hit,'Vehicle');updateCollider(a);updateCollider(b);}
  }
 }
 for(const b of bodies)intoCar(b,dt);
}

