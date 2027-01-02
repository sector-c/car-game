// Contact-space adapter for the recovered articulated impulse recursion.
// Inputs are a pair of world-space link trees and their current body twists.
// The original rigid-body lab does not use this module until a model has real
// articulated part pivots. The independent diagnostic bench exercises it.
import {articulatedImpulse,articulatedPointResponse,pointWrench,pointMotion} from './articulated-impulse.js';
import {MATERIALS,mixContactMaterials,biasedNormalVelocity,nativeContactImpulse} from './native-contact-solver.js';
import {add,sub,scale,dot,cross,normalize} from './contact-geometry-3d.js';
function contactFrame(n){
 const normal=normalize(n),t=normalize(cross(Math.abs(normal[1])<.9?[0,1,0]:[1,0,0],normal));
 return [t,cross(normal,t),normal];
}
const zero=[0,0,0],zeroK=Array(9).fill(0);
function response(actor,point,frame){
 if(!actor)return zeroK;
 return articulatedPointResponse(actor.links,actor.index,point,frame,{fixedRoot:actor.fixedRoot});
}
function currentVelocity(actor,point){
 if(!actor)return zero;
 return pointMotion(actor.links,actor.index,point,actor.motion[actor.index]);
}
function apply(actor,point,J){
 if(!actor)return null;
 const response=articulatedImpulse(actor.links,{fixedRoot:actor.fixedRoot,external:pointWrench(actor.links,actor.index,point,J)});
 return {motion:actor.motion.map((v,i)=>add(v,response.motion[i])),rates:actor.rates.map((v,i)=>Math.max(-100,Math.min(100,v+response.rates[i]))),delta:response};
}
// Normal B→A, two world witnesses, positive depth. A or B null for static.
// Produces velocity and joint-rate changes for each tree, no geometry edits.
export function solveArticulatedContact(a,b,c){
 const axes=contactFrame(c.normal),K=add(response(a,c.pointA,axes),response(b,c.pointB,axes));
 const w=sub(currentVelocity(a,c.pointA),currentVelocity(b,c.pointB));
 const wLocal=axes.map(n=>dot(w,n));wLocal[2]=biasedNormalVelocity(wLocal[2],c.depth);
 const mat=mixContactMaterials(MATERIALS[c.materialA]??MATERIALS.Car,MATERIALS[c.materialB]??MATERIALS.Concrete);
 const r=nativeContactImpulse(K,wLocal,mat),J=axes.reduce((v,n,i)=>add(v,scale(n,r.impulse[i])),zero);
 return {...r,K,worldImpulse:J,bodyA:apply(a,c.pointA,J),bodyB:apply(b,c.pointB,scale(J,-1))};
}
