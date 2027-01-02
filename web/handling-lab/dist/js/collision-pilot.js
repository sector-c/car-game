// Experimental planar contact adapter. Geometry and mass are ours;
// point impulse primitives and post-impact yaw damper are source-informed,
// restitution/friction/manifold choices are independent test values.
import {nativePostImpact} from './native-collision-reference.js';
import {MATERIALS,mixContactMaterials,biasedNormalVelocity,nativeContactImpulse} from './native-contact-solver.js';
const TAU=Math.PI*2,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
const rad=a=>a*TAU/65536,headingToUnits=a=>a*65536/TAU;
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],mul=(a,s)=>[a[0]*s,a[1]*s];
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1],cross=(a,b)=>a[0]*b[1]-a[1]*b[0],yawCross=(a,w)=>[-a[1]*w,a[0]*w];
const forward=h=>[Math.sin(h),-Math.cos(h)],right=h=>[Math.cos(h),Math.sin(h)];
// Source spec width, fore/aft measuring from axle midpoint, total height.
// Visual collision proxies intentionally exclude mirrors and lamps.
const bodySizes={bubbi:[1.81,2,1.96,1.51],coyote:[1.80,2.19,2.27,1.25],dachs:[1.78,2.06,2.37,1.40],falcata:[1.90,2.11,1.99,1.09],hakuba:[1.76,2.195,2.225,1.37],hibari:[1.72,1.96,2.08,1.31],kestrel:[1.77,2.04,1.96,1.42],pronghorn:[1.84,2.305,2.315,1.32],suzaku:[1.84,2.115,2.145,1.19],tabi:[1.74,2.18,2.24,1.95],vantir:[1.84,1.98,1.86,1.16]};
export function collisionShape(key,p){const [width,front,rear,height]=bodySizes[key]??[p.Track+.24,p.Wheelbase/2+.615,p.Wheelbase/2+.615,1.4];return {halfWidth:width/2,front,rear,height,mass:p.Mass,inertia:p.YawInertia,cgOffset:(p.FrontWeight-.5)*p.Wheelbase};}
export function makeOBB(origin,yaw,shape){
 const f=forward(yaw),r=right(yaw),halfLength=(shape.front+shape.rear)/2,center=add(origin,mul(f,(shape.front-shape.rear)/2));
 const corners=[add(add(center,mul(r,shape.halfWidth)),mul(f,halfLength)),add(add(center,mul(r,-shape.halfWidth)),mul(f,halfLength)),add(add(center,mul(r,-shape.halfWidth)),mul(f,-halfLength)),add(add(center,mul(r,shape.halfWidth)),mul(f,-halfLength))];
 return {center,f,r,halfLength,halfWidth:shape.halfWidth,corners};
}
function extent(b,axis){return b.halfWidth*Math.abs(dot(b.r,axis))+b.halfLength*Math.abs(dot(b.f,axis));}
function clip(poly,axis,limit){
 if(!poly.length)return [];
 const out=[];for(let i=0;i<poly.length;i++){
  const a=poly[i],b=poly[(i+1)%poly.length],da=dot(a,axis)-limit,db=dot(b,axis)-limit;
  if(da<=1e-8)out.push(a);
  if((da<0)!==(db<0))out.push(add(a,mul(sub(b,a),da/(da-db))));
 }return out;
}
export function boxContact(a,b){
 const delta=sub(a.center,b.center);let depth=Infinity,n=null;
 for(const u of [a.r,a.f,b.r,b.f]){
  const d=dot(delta,u),overlap=extent(a,u)+extent(b,u)-Math.abs(d);
  if(overlap<=0)return null;
  if(overlap<depth){depth=overlap;n=mul(u,d>=0?1:-1);}
 }
 let poly=a.corners;
 for(const axis of [b.r,mul(b.r,-1),b.f,mul(b.f,-1)])poly=clip(poly,axis,dot(b.center,axis)+extent(b,axis));
 const point=poly.length?mul(poly.reduce(add,[0,0]),1/poly.length):mul(add(a.center,b.center),.5);
 return {normal:n,depth,point};
}
export function wallContact(box,before,wall){
 const t=[wall.tx,wall.tz],start=[wall.x,wall.z];let n=[-t[1],t[0]];
 if(dot(sub(before,start),n)<0)n=mul(n,-1);
 const along=dot(sub(box.center,start),t),span=extent(box,t);
 if(along+span<0||along-span>wall.length)return null;
 const rad=extent(box,n),thickness=wall.halfThickness??.75,d=dot(sub(box.center,start),n);
 if(d>=rad+thickness)return null;
 // With discrete integration, prevent tunnelling across the thin wall,
 // but never pull a body across a distant wall.
 if(d<-(rad+thickness+Math.hypot(...sub(box.center,before))))return null;
 const facePoints=box.corners.filter(p=>Math.abs(dot(sub(p,box.center),n)+rad)<1e-6);
 const support=facePoints.length?mul(facePoints.reduce(add,[0,0]),1/facePoints.length):box.center;
 const u=clamp(dot(sub(support,start),t),0,wall.length);
 return {normal:n,depth:rad+thickness-d,point:add(add(start,mul(t,u)),mul(n,thickness))};
}
function lever(body,point){return sub(point,add(body.origin,mul(forward(body.angle??0),body.shape?.cgOffset??0)));}
function pointVelocity(body,point){return add(body.velocity,yawCross(lever(body,point),body.yawRate));}
const inverseMass=b=>b?1/b.mass:0,inverseI=b=>b?1/b.inertia:0;
function impart(b,J,p){
 if(!b)return;
 b.velocity=add(b.velocity,mul(J,inverseMass(b)));
 b.yawRate+=cross(lever(b,p),J)*inverseI(b);
}
export function resolvePoint(a,b,contact,{restitution=.10,friction=.32,position=true}={}){
 const {point,normal:n}=contact,ra=lever(a,point),rb=b?lever(b,point):[0,0];
 const relative=sub(pointVelocity(a,point),b?pointVelocity(b,point):[0,0]);
 const closing=dot(relative,n),inv=inverseMass(a)+inverseMass(b);
 let impulse=0,tangentImpulse=0;
 if(closing<0){
  const e=closing<-.6?restitution:0;
  const effective=inv+cross(ra,n)**2*inverseI(a)+cross(rb,n)**2*inverseI(b);
  impulse=-(1+e)*closing/effective;
  impart(a,mul(n,impulse),point);impart(b,mul(n,-impulse),point);
  const tangent=[-n[1],n[0]],newRelative=sub(pointVelocity(a,point),b?pointVelocity(b,point):[0,0]);
  const d=inv+cross(ra,tangent)**2*inverseI(a)+cross(rb,tangent)**2*inverseI(b);
  tangentImpulse=clamp(-dot(newRelative,tangent)/d,-friction*impulse,friction*impulse);
  impart(a,mul(tangent,tangentImpulse),point);impart(b,mul(tangent,-tangentImpulse),point);
 }
 if(position&&contact.depth>.002){
  const correction=mul(n,(contact.depth-.001)*.9/inv);
  a.origin=add(a.origin,mul(correction,inverseMass(a)));
  if(b)b.origin=sub(b.origin,mul(correction,inverseMass(b)));
 }
 return {impulse,tangentImpulse,closingSpeed:Math.max(0,-closing)};
}
// Native planar comparison: contact coordinates [horizontal tangent, unused
// vertical tangent, normal]. The full 3-by-3 source math is preserved, but
// the current lab contributes only horizontal translation and yaw inertia.
// Named Car/Concrete materials are chosen for our own collision proxies.
export function resolveNativePoint(a,b,contact,{position=true,materialA=MATERIALS.Car,materialB=b?MATERIALS.Car:MATERIALS.Concrete}={}){
 const {point,normal:n}=contact,ra=lever(a,point),rb=b?lever(b,point):[0,0],t=[-n[1],n[0]];
 const relative=sub(pointVelocity(a,point),b?pointVelocity(b,point):[0,0]);
 const closing=dot(relative,n),inv=inverseMass(a)+inverseMass(b);
 const rnt=cross(ra,n),rtt=cross(ra,t),snt=cross(rb,n),stt=cross(rb,t);
 const ia=inverseI(a),ib=inverseI(b),tt=inv+rtt*rtt*ia+stt*stt*ib,nn=inv+rnt*rnt*ia+snt*snt*ib,tn=rtt*rnt*ia+stt*snt*ib;
 const K=[tt,0,tn,0,inv,0,tn,0,nn],material=mixContactMaterials(materialA,materialB);
 const result=nativeContactImpulse(K,[dot(relative,t),0,biasedNormalVelocity(closing,contact.depth)],material);
 const [tangentImpulse,,impulse]=result.impulse;
 if(impulse>0){
  const j=add(mul(n,impulse),mul(t,tangentImpulse));impart(a,j,point);impart(b,mul(j,-1),point);
 }
 // Still an independent discrete OBB adapter, with the same correction and
 // iteration policy as V12. The original 3D manifold is not recovered here.
 if(position&&contact.depth>.002){
  const correction=mul(n,(contact.depth-.001)*.9/inv);
  a.origin=add(a.origin,mul(correction,inverseMass(a)));if(b)b.origin=sub(b.origin,mul(correction,inverseMass(b)));
 }
 return {impulse:Math.max(0,impulse),tangentImpulse,closingSpeed:Math.max(0,-closing),branch:result.branch,material};
}
function verticalOverlap(a,b){return a.y+.18<b.y+b.shape.height&&b.y+.18<a.y+a.shape.height;}
function nearbyWalls(world,a){
 const radius=Math.hypot(a.shape.halfWidth,Math.max(a.shape.front,a.shape.rear))+.8,minX=Math.min(a.origin[0],a.before[0])-radius,maxX=Math.max(a.origin[0],a.before[0])+radius,minZ=Math.min(a.origin[1],a.before[1])-radius,maxZ=Math.max(a.origin[1],a.before[1])+radius;
 const found=new Set(),s=world.cell;
 for(let x=Math.floor(minX/s);x<=Math.floor(maxX/s);x++)for(let z=Math.floor(minZ/s);z<=Math.floor(maxZ/s);z++)for(const w of world.walls.get(x*100003+z)||[])found.add(w);
 return found;
}
function fromCar(c){
 const body=rad(c.model.heading+c.model.visibleSlide),travel=rad(c.model.heading);
 return {car:c,origin:[c.at.x,c.at.z],before:[c.before.x,c.before.z],y:c.at.y,angle:body,velocity:mul(forward(travel),c.model.speed),yawRate:c.dsf?.yawRate??0,shape:c.collisionShape,mass:c.dsf?.physicalMass??c.collisionShape.mass,inertia:c.dsf?.inertia?.[1]??c.collisionShape.inertia,impact:0,kind:'',contactSpeed:0};
}
function mark(a,b,hit,kind){
 if(hit.impulse>a.impact){a.impact=hit.impulse;a.contactSpeed=hit.closingSpeed;a.kind=kind;}
 if(b&&hit.impulse>b.impact){b.impact=hit.impulse;b.contactSpeed=hit.closingSpeed;b.kind=kind;}
}
function intoCar(a,dt){
 const c=a.car;
 if(a.impact>0){c.lastImpact={type:a.kind,impulse:a.impact,closingSpeed:a.contactSpeed};if(a.contactSpeed>1)c.impactAge=0;}
 c.impactAge=(c.impactAge??Infinity)+dt;
 // 60 Hz calls are a pilot adapter, not a claim that native job dispatch
 // invokes the post-impact recurrence at this exact cadence.
 const damper=nativePostImpact({age:c.impactAge,previousRamp:c.impactRamp??0,localAngularMomentumY:a.yawRate,eligible:c.impactAge<2});
 c.impactRamp=damper.ramp;c.impactControl=damper.tractionControl;a.yawRate=damper.localAngularMomentumY;
 const moved=Math.abs(c.at.x-a.origin[0])+Math.abs(c.at.z-a.origin[1])>1e-10;
 if(moved){c.at.x=a.origin[0];c.at.z=a.origin[1];}
 if(a.impact>0){
  const speed=Math.hypot(...a.velocity),travel=speed>1e-8?Math.atan2(a.velocity[0],-a.velocity[1]):a.angle;
  c.model.speed=speed;c.model.heading=headingToUnits(wrap(travel));c.model.slide=c.model.visibleSlide=headingToUnits(wrap(a.angle-travel));
 }
 if(c.dsf)c.dsf.yawRate=clamp(a.yawRate,-4,4);
 if(moved||a.impact>0)c.pose();
}
export function solvePilotContacts(world,cars,dt=1/60,native=false){
 const bodies=cars.filter(c=>c.collisionShape).map(fromCar);
 // Small, deterministic sequential impulse solve over penetrations. A
 // continuous, full 3D contact manifold is still outside this pilot.
 for(let k=0;k<4;k++){
  for(const a of bodies){
   for(const w of nearbyWalls(world,a)){
    if(a.y+.18>=w.high||a.y+a.shape.height<=w.low)continue;
    const hit=wallContact(makeOBB(a.origin,a.angle,a.shape),a.before,w);
    if(hit)mark(a,null,(native?resolveNativePoint(a,null,hit):resolvePoint(a,null,hit,{restitution:.12,friction:.28})),'Wall');
   }
  }
  for(let i=0;i<bodies.length;i++)for(let j=i+1;j<bodies.length;j++){
   const a=bodies[i],b=bodies[j];if(!verticalOverlap(a,b))continue;
   const hit=boxContact(makeOBB(a.origin,a.angle,a.shape),makeOBB(b.origin,b.angle,b.shape));
   if(hit)mark(a,b,native?resolveNativePoint(a,b,hit):resolvePoint(a,b,hit),'Vehicle');
  }
 }
 for(const a of bodies)intoCar(a,dt);
}

