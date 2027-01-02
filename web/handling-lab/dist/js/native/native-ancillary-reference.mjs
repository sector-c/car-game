// Independent arithmetic expression of owner-supplied PS3 SPU boundary behavior.
// Ordinary, unattached vehicle mode, all source parameter IDs unchanged.
const clamp=(x,lo=0,hi=1)=>Math.min(hi,Math.max(lo,x));
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const mul=(a,b)=>a.map(x=>x*b);
const add=(a,b)=>a.map((x,i)=>x+b[i]);
const local=(R,x)=>R.map(r=>dot(r,x));
const world=(R,x)=>R[0].map((_,i)=>R.reduce((s,r,j)=>s+r[i]*x[j],0));
const rawAngle=2*Math.PI/4096;
function atanSource(x,z){
 if(x===0)return z<0?Math.PI:0;
 if(z===0)return Math.sign(x)*Math.PI/2;
 const a=Math.abs(x/z);
 const b=a<=1?a/(1+.28*a*a):Math.PI/2-a/(a*a+.28);
 return Math.sign(x)*(z<0?Math.PI-b:b);
}
// DB84D0 ordinary parameters: p346,347,348,350,372 are zero on normal profiles.
// p349 is conditional on D0 !=0 (ordinary D0=0). p351 includes native truncated cosine polynomial.
export function loadModifiers(p,x,R=[[1,0,0],[0,1,0],[0,0,1]]){
 const v=x.velocity,d=x.dynScale,fwd=dot(v,R[2]),speed=Math.sqrt(dot(v,v));
 const raw=local(R,v.map((f,i)=>(f-x.prior[i])*25));
 const accel=raw.map((a,i)=>x.acceleration[i]+.25*(a-x.acceleration[i]));
 let front=p[345]+(x.e60[0]*p[373]+x.e60[1]*p[374]+accel[2]*p[372])/d;
 const side=clamp(.5+accel[0]*p[496]);
 const steer=x.steer*rawAngle;
 front+=p[351]*clamp(fwd*Math.abs(Math.cos(x.heading-steer+Math.PI/2))*.03,-1,1)/d;
 let scale=1;
 if(!x.special){
  const u=local(R,x.wheelVelocity);
  const theta=dot(u,u)>.5?-atanSource(u[0]*(u[2]>=0?1:-1),Math.abs(u[2])):0;
  if(Math.abs(theta)>p[353]&&speed>p[411]){
   const q=Math.min(1,(speed-p[411])*p[412])*clamp((Math.abs(theta)-p[353])*p[354]);
   const lock=p[298]*Math.PI/180, gate=lock>.01?1-.5*Math.abs(clamp(steer/lock,-1,1)-(theta<0?-1:1)):1;
   front+=q*gate*p[352];scale+=q*p[375];
  }
 }
 front=clamp(front+(fwd*.001)**2*p[511]);scale+=(fwd*.001)**2*p[510];
 const e10=x.e10.map((a,i)=>a+clamp([front,side][i]-a,-p[344],p[344]));
 return {C0:[scale*(1-e10[0])*.5,scale*e10[0]*.5+scale*x.trailer*.25,scale*(1-e10[1])*.5,scale*e10[1]*.5],E50:accel,E10:e10};
}
// DB43C0. Ordinary = D0/E69/E6A/+178 all zero. E4 signed throttle, E8 brake.
export function controlFilter(drive,secondary,driveSpeed,forwardSpeed,idleThreshold){
 const c8=Math.max(drive,0)+secondary,cc=Math.max(-drive,0)+secondary,s=Math.abs(driveSpeed);
 if(s<idleThreshold){
  if(secondary>.1)return [c8,cc];
  if(Math.abs(drive)<.6&&driveSpeed*drive<0&&s>1)return [0,Math.abs(drive)];
  if(Math.abs(drive)<.1&&s<1)return [0,1];
  return [drive,clamp(.3-4*Math.abs(drive))*(1-s/idleThreshold)];
 }
 if(driveSpeed>0)return [c8,cc];
 return [-cc,c8];
}
// DB3160 ordinary 4-wheel, no trailer, grounded/free vehicle path.
export function brakeModifiers(p,x){
 const b=clamp(x.brake), t=x.throttle,v0=x.prior, eps=1e-5;
 if(b>=.9&&Math.abs(x.speed)<1&&Math.abs(t)<=.1)return {v84:v0,v88:v0,DC:1,E0:1,park:true};
 const max=p[365],floor=max*p[366],bias=p[393];
 let v84,DC,forceMixed=false;
 if(p[239]&&x.grounded&&Math.abs(x.speed)>p[24]&&b>=p[166]&&x.drive>0){
   v84=v0<=eps?0:v0>floor?Math.max(floor,v0-25):v0;
   DC=1-v84/max;forceMixed=true;
 }else if(b>eps){
   v84=max*(1+b*(p[366]-1));DC=.95*b*(1-p[366]);
 }else{
   v84=Math.min(max,v0+100);DC=1-v84/max;
 }
 if(!forceMixed&&x.secondary>eps)return {v84,v88:max,DC,E0:0,park:false};
 return {v84,v88:max+bias*(v84-max),DC,E0:clamp(bias*DC),park:false};
}
// DB49D0: upper speed regulator.
export function speedRegulator(p160,velocity,forward,throttle,mass){
 const ratio=Math.abs(dot(velocity,forward))/(p160*.4470193386077881);
 if(!(p160>0)||ratio<.9)return {scale:1,linearImpulse:[0,0,0]};
 if(ratio<=1)return {scale:1-throttle*((ratio-.9)*9.99999713897705)**4,linearImpulse:[0,0,0]};
 const f=-mass*Math.min(1,ratio-1)*.02;
 return {scale:1-throttle,linearImpulse:mul(velocity,f)};
}
// DB52B0: angular impulse, J is source +70 / p26.
export function angularDamping(p14,p26,omega,inertia,R){
 const J=mul(inertia,1/p26),n=R.map(c=>c[2]);
 let extra=[0,0,0];if(dot(omega,omega)>25){
  const o=local(R,omega),q=o.map(v=>Math.abs(v)>5?.9*v:v);
  extra=world(R,q.map((v,i)=>(v-o[i])*J[i]));omega=world(R,q);
 }
 return add(extra,add(mul(omega,-p14*J[1]),mul(n,p14*(J[1]-J[0])*dot(n,omega))));
}
export function primaryDrag(p509,timer,workspaceScale,velocity){
 const speed=Math.sqrt(dot(velocity,velocity));
 return speed>1e-5?mul(velocity,-speed*(p509+.6*timer)*workspaceScale):[0,0,0];
}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>mul(a,1/Math.sqrt(dot(a,a)));
// DB7E00 secondary attitude correction on weak/no wheel support.
// Native adds skew(omega*p533) directly to body basis; only predicted up column used.
export function airborneAttitude(p,x){
 const speed=Math.sqrt(dot(x.velocity,x.velocity));
 if(speed<=5||p[532]<=0||x.qualifyingCompression*2>x.wheelCount)return [0,0,0];
 const strength=clamp((speed-5)*.05);
 const up=add(x.R[1],cross(mul(x.omega,p[533]),[0,1,0]));
 const v=add(x.velocity,[0,p[141]*p[533],0]);
 const h=cross([0,1,0],v);
 if(dot(h,h)<1e-6)return [0,0,0];
 const y=cross(v,h);if(dot(y,y)<1e-6)return [0,0,0];
 const a=norm(h),b=norm(add(up,mul(a,-clamp(dot(a,up),-.5,.5)))),c=norm(y);
 const axis=cross(c,b);if(dot(axis,axis)<1e-6)return [0,0,0];
 const gain=clamp(1+(dot(c,b)-1)*p[534]);
 return mul(norm(axis),-gain*p[532]*strength*x.inertia[0]/p[26]);
}
// DB4298 gravity/acceleration output channels. Full impulse for qualifying compression, separate held acceleration otherwise.
export function gravityChannels(p0,p140,p141,qualifyingCompression){
 return qualifyingCompression?{impulse:[0,p0*p140*.04,0],acceleration:[0,0,0]}:{impulse:[0,0,0],acceleration:[0,p141,0]};
}
// DB8288 material 0x38 drag-timer wrapper. E7A is a gating flag from PPU.
export function dragTimer(timer,state,enabled,count38,wheelCount,forwardSpeed){
 if(!enabled||!count38||forwardSpeed*.04<=1e-5){
  timer-=.026666663587093353;
  if(timer<=0)state=0;
 }else if(state<0)state+=.04;
 else timer+=count38/wheelCount*forwardSpeed*.04*.02;
 return {timer:clamp(timer),state};
}
