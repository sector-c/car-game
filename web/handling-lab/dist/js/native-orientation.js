// Independently expressed math from the PS3 chase trace. Input vectors use
// the caller's right-handed coordinates; positive local Z is behind the view.
// Deliberately standalone until the native pivot and contact inputs are mapped.
const clamp01=x=>Math.max(0,Math.min(1,x));
const unit=(v)=>{const n=Math.hypot(...v);if(n<1e-10)throw new RangeError('Degenerate orientation input');return v.map(x=>x/n);};
const up=[0,1,0];
const add=(a,b)=>a.map((x,i)=>x+b[i]);
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const scale=(a,k)=>a.map(x=>x*k);
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const horizontal=v=>[v[0],0,v[2]];
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
const transform=(basis,v)=>add(add(scale(basis.right,v[0]),scale(basis.up,v[1])),scale(basis.back,v[2]));
const rotate=(v,axis,a)=>add(add(scale(v,Math.cos(a)),scale(cross(axis,v),Math.sin(a))),scale(axis,dot(axis,v)*(1-Math.cos(a))));
export function contactGate(old,contactCount,chassisUpY,angularY){
 const target=clamp01(contactCount)*(chassisUpY>.2?1:0)*clamp01(1-120*(Math.abs(angularY)-1.5));
 const value=old+(target-old)*(target>=old?.01:.25);
 return {value,target,effective:value<.05?0:value};
}
export function filteredDirection(previous,desired){return unit(add(scale(previous,1-.0328),scale(desired,.0328)));}
export function blendDirection(body,displacement,g){
 return g>=.99?body:g<=.01?displacement:unit(add(scale(body,g),scale(displacement,1-g)));
}
export function sourceSignedDrift(velocity,right,forward){
 const speed=Math.hypot(...velocity);
 if(speed<10)return {target:0,effectiveSpeed:speed,angle:0};
 const direction=scale(velocity,1/speed),longitudinal=dot(direction,forward);
 let angle=Math.asin(Math.max(-1,Math.min(1,dot(direction,right)))),effectiveSpeed=speed;
 if(longitudinal<0){angle=(angle<0?-Math.PI:Math.PI)-angle;effectiveSpeed=speed*clamp01(1+longitudinal);}
 return {target:wrap(.3*angle*clamp01((effectiveSpeed-10)*.05)),effectiveSpeed,angle};
}
export function driftStep(previous,target){return wrap(previous+.25*wrap(target-previous));}
export function orbitInput(x,y,override=false){
 const radius=Math.hypot(x,y);
 const gain=radius<=.05?0:y>-.25?clamp01((radius-.05)*1.1):1;
 let yaw=gain===0?0:-Math.atan2(x,y)*gain;
 if(override)yaw=yaw===0?Math.PI:wrap(yaw+Math.PI);
 return {yaw,gain};
}
export function lookBasis(eye,target,worldUp=up){
 const back=unit(sub(eye,target)),right=unit(cross(worldUp,back));
 return {right,up:cross(back,right),back};
}
export function contactFrame(normal,bodyForward){
 const right=unit(horizontal(cross(normal,bodyForward)));
 const forward=unit(cross(right,normal));
 return {right,forward,normal:cross(forward,right)};
}
// Transform both local mounts using the flat chase frame, then rotate the
// complete rig around the normal through the pivot. Horizontalize the camera
// right vector afterward. Not a replacement for native obstruction/effect chain.
export function composeChase({pivot,chaseDirection,localEye,localTarget,normal=up,yaw=0}){
 const frame=lookBasis([0,0,0],chaseDirection,up);
 const rawEye=add(pivot,transform(frame,localEye)),rawTarget=add(pivot,transform(frame,localTarget));
 const basis=lookBasis(rawEye,rawTarget,up);
 const axis=unit(normal),eye=add(pivot,rotate(sub(rawEye,pivot),axis,yaw));
 const target=add(pivot,rotate(sub(rawTarget,pivot),axis,yaw));
 const back=rotate(basis.back,axis,yaw),right=unit(horizontal(rotate(basis.right,axis,yaw)));
 return {eye,target,right,up:cross(back,right),back};
}
