import {articulatedImpulse,applyJointLimits,integrateScalarJoint,pointMotion} from './articulated-impulse.js';
import {solveArticulatedContact} from './articulated-contact.js';
const $=s=>document.querySelector(s),canvas=$('#bench'),ctx=canvas.getContext('2d'),dt=1/120;
const add=(a,b)=>a.map((v,i)=>v+b[i]),scale=(a,s)=>a.map(v=>v*s),I=(a,b,c)=>[[a,0,0],[0,b,0],[0,0,c]],rotate=(v,a)=>[v[0]*Math.cos(a)+v[2]*Math.sin(a),v[1],-v[0]*Math.sin(a)+v[2]*Math.cos(a)];
let q=0,v=0,root=[0,0,0],yaw=0,twist=[0,0,0,0,0,0],lastImpulse=0,lastHit=0,lastTime=performance.now(),acc=0;
function reset(){q=v=yaw=lastImpulse=lastHit=0;root=[0,0,0];twist=[0,0,0,0,0,0];}
$('#reset').onclick=reset;$('#kind').onchange=reset;$('#fixed').onchange=reset;
$('#speed').oninput=()=>$('#speedValue').textContent=$('#speed').value+' m/s';
function pose(){
 const kind=$('#kind').value,fixed=$('#fixed').checked,A=rotate([0,0,1],yaw),pivot=add(root,rotate([1.05,0,-.4],yaw)),jointAngle=kind==='revolute'?q:0;
 const origin=kind==='prismatic'?add(pivot,scale(A,q)):pivot,com=rotate([.75,0,0],yaw+jointAngle);
 const axis=kind==='revolute'?[0,1,0]:A;
 const links=[{parent:-1,type:'fixed',origin:root.slice(),mass:1200,inertia:I(450,950,800)},
 {parent:0,type:kind,origin:origin.slice(),axis,mass:25,inertia:I(5,8,6),comOffset:com,min:kind==='revolute'?-.65:-.3,max:kind==='revolute'?.65:.3,restitution:.20,offset:0}];
 return {links,origin,axis,kind,fixed,pivot,end:add(origin,scale(com,2))};
}
function motions(p){
 const relative=p.kind==='revolute'?[0,v,0,0,0,0]:[0,0,0,...scale(p.axis,v)];
 const child=[...twist.slice(0,3),...pointMotion(p.links,0,p.origin,twist)];
 return [twist.slice(),add(child,relative)];
}
$('#impact').onclick=()=>{
 const p=pose(),motion=motions(p),N=rotate([0,0,1],yaw+(p.kind==='revolute'?q:0)),speed=+$('#speed').value;
 // An 80 kg independent test striker approaches the target witness.
 // Even a fixed-root single-axis link has a valid combined contact matrix
 // when the other collider has finite mass and three-axis inertia.
 const striker={links:[{parent:-1,type:'fixed',origin:add(p.end,scale(N,-.4)),mass:80,inertia:I(8,8,8)}],index:0,motion:[[0,0,0,...scale(N,speed)]],rates:[0],fixedRoot:false};
 const r=solveArticulatedContact({links:p.links,index:1,fixedRoot:p.fixed,motion,rates:[0,v]},striker,{pointA:p.end,pointB:p.end,normal:N,depth:0,materialA:'Car',materialB:'Metal'});
 twist=add(twist,r.bodyA.delta.motion[0]);v+=r.bodyA.delta.rates[1];lastImpulse=r.impulse[2];lastHit=performance.now();
};
function step(){
 const p=pose(),impulse=(-70*q-8*v)*dt;
 const r=articulatedImpulse(p.links,{jointImpulse:[0,impulse],fixedRoot:p.fixed});
 const delta=r.rates[1],state=integrateScalarJoint(q,v,delta/dt,dt);q=state.q;v=state.v;
 twist=add(twist,r.motion[0]);
 const limits=applyJointLimits(p.links,[{q:0,v:0},{q,v}],{fixedRoot:p.fixed});q=limits.state[1].q;v=limits.state[1].v;twist=add(twist,limits.rootDelta);
 if(!p.fixed){root=add(root,scale(twist.slice(3),dt));yaw+=twist[1]*dt;}
}
function draw(now){
 acc+=Math.min(.05,(now-lastTime)/1000);lastTime=now;while(acc>=dt){step();acc-=dt;}
 const p=pose(),X=world=>[canvas.width/2+(world[0]-root[0])*105,canvas.height/2+(world[2]-root[2])*105];
 ctx.clearRect(0,0,720,420);
 ctx.strokeStyle='#28394d';ctx.lineWidth=1;for(let x=0;x<720;x+=35){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,420);ctx.stroke()}for(let y=0;y<420;y+=35){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(720,y);ctx.stroke()}
 ctx.save();ctx.translate(...X(root));ctx.rotate(-yaw);ctx.fillStyle='#243f65';ctx.strokeStyle='#8ac7ff';ctx.lineWidth=3;ctx.fillRect(-105,-145,210,290);ctx.strokeRect(-105,-145,210,290);ctx.fillStyle='#cbdcff';ctx.font='bold 17px system-ui';ctx.fillText(p.fixed?'FIXED ROOT':'FREE ROOT',-65,0);ctx.restore();
 const pivot=X(p.pivot),end=X(p.end),origin=X(p.origin);ctx.strokeStyle='#4ade80';ctx.lineWidth=28;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(...origin);ctx.lineTo(...end);ctx.stroke();ctx.fillStyle='#fbbf24';ctx.beginPath();ctx.arc(...pivot,8,0,Math.PI*2);ctx.fill();
 if(now-lastHit<600){ctx.strokeStyle='#ff7b7b';ctx.lineWidth=5;ctx.beginPath();ctx.moveTo(end[0],end[1]-65);ctx.lineTo(...end);ctx.stroke();ctx.fillStyle='#ff7b7b';ctx.font='bold 14px system-ui';ctx.fillText('CONTACT',end[0]-28,end[1]-78);}
 $('#position').textContent=p.kind==='revolute'?(q*180/Math.PI).toFixed(1)+'°':q.toFixed(3)+' m';
 $('#velocity').textContent=v.toFixed(2)+(p.kind==='revolute'?' rad/s':' m/s');$('#impulse').textContent=lastImpulse.toFixed(0)+' N·s';$('#rootSpeed').textContent=Math.hypot(...twist.slice(3)).toFixed(2)+' m/s';requestAnimationFrame(draw);
}
requestAnimationFrame(draw);
