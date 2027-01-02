// Independently reconstructed SPU tire boundary, 0xDB5560.
// All handling keys are byte offsets in the native config, not p indices.
// Returns native per-job force-output vectors, NOT calibrated SI newtons.
// Orthogonal world-space vectors must have zero fourth lane.
// Numeric checks use ordinary contacts and enabled forward-force output.
export function nativeTire(i,h) {
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), dot=(a,b)=>a.reduce((s,x,k)=>s+x*b[k],0), mul=(v,k)=>v.map(x=>x*k), add=(a,b)=>a.map((x,k)=>x+b[k]), mag=v=>Math.sqrt(dot(v,v)), z=[0,0,0];
 const {V,F,S,N,long,circ,oldAngle=0,oldSlip=0,pressure=1,axleFlag=1,forwardFlag=1,contactFlag=0,runtime=[.25,.25,.25,.25],wheel100=0,depth=0,denom=1,lowVec=z,steerState=0,weightState=0,material=1,materialExtra=0,oldSideForce=z,overrideFlag=0,overrideScale=1}=i;
 const scale0=runtime[axleFlag?0:1]*4*runtime[wheel100>0?2:3];
 const reset=(side=z)=>({side,forward:z,forwardScalar:0,angle:0,filteredAngle:0,slip:0,filteredSlip:0,U:0});
 if(scale0<=0)return reset();
 if(contactFlag){const q=mul(V,.02),n=mag(q);return reset(mul(add(lowVec,n>.03?mul(q,.03/n):q),-4*(overrideFlag?overrideScale:h[0x2d50])));}
 if(!(denom>0))throw new RangeError("Contact denominator must be positive");
 const A=1-Math.max(0,h[0x2d60]-depth)/denom;if(A<1e-5)return reset();
 const W=add(V,mul(F,-circ)),speed=mag(W),c=dot(S,N),theta=h[0x33c4];let alignment=1;
 if(Math.abs(c)<Math.cos(theta)){let x=Math.abs(c),a=Math.sqrt(1-x)*(1.5707288-.2121144*x+.0742610*x*x-.0187293*x*x*x);if(c<0)a=Math.PI-a;alignment=clamp(1+(theta-Math.max(theta,Math.abs(a)))*h[0x33c8],.1,1);}
 const lat=dot(V,S),x=lat/Math.max(5,Math.abs(long)),angle=Math.abs(x)<=1?x/(1+.28*x*x):Math.sign(x)*(Math.PI/2-Math.abs(1/x)/(1+.28/(x*x)));
 const alpha=clamp(Math.abs(long)*.12,0,1);let filteredAngle=oldAngle*(1-alpha)+.1*angle*alpha;
 if(Math.abs(long)<5)filteredAngle+=.004*lat*(1-.2*Math.abs(long));if(oldAngle*filteredAngle<0&&Math.abs(filteredAngle)>=Math.abs(oldAngle))filteredAngle=-.5*oldAngle;
 const P=pressure*h[0x3310],L=h[0x330c]*(axleFlag?1:h[0x3564]),B=4*h[0x3314],cap=.1*P/L;
 if(!(P>0&&L>0&&B>0&&h[0x3330]>0))throw new RangeError("Invalid ordinary-contact parameter domain");
 filteredAngle=clamp(filteredAngle,-cap,cap);
 const slip=(circ-long)/Math.max(1.5,Math.abs(long));let m=material;if(m>1&&speed<10)m=1+(m-1)*speed*.1;
 const materialScale=clamp(1+(m-1)*h[0x3584],0,2),lateralCap=scale0*10*L*cap*alignment*materialScale;let lateral=scale0*10*L*filteredAngle*alignment,filteredSlip=oldSlip,longForce=0;
 if(Math.abs(slip)>1e-5||Math.abs(oldSlip)>1e-5){const q=Math.min(1,Math.max(.1,.04*mag(V))*(1+50*Math.abs(slip)));filteredSlip=clamp(oldSlip*(1-q)+.1*slip*q,-.1*P/B,.1*P/B);longForce=scale0*10*B*filteredSlip*alignment/Math.sqrt(1+(angle*h[0x3558])**2);lateral/=Math.sqrt(1+(slip*h[0x355c])**2);}
 const U=Math.hypot(angle/(P/L),slip/(P/B));let G=h[0x3334]+h[0x3330]*h[0x3338]/(speed+h[0x3330]);const v2=dot(V,V)*.2;
 if(v2<3)G+=G*25*clamp(2*(1.2-m),0,1)*Math.max(0,(1-Math.abs(1-2*steerState))*(1/(v2+1)-.25));
 const d=dot(V,V)>5?mul(W,-1/Math.max(1,speed)):mul(lowVec,-100/3),K=mul(d,lateralCap*G*A);
 let side,forwardForceScalar;
 if(U>=1){side=mul(S,dot(K,S));forwardForceScalar=dot(K,F);}else{side=mul(S,dot(add(mul(K,U),mul(S,-lateral*G*A*(1-U))),S));forwardForceScalar=A*longForce*G*(1-U)+U*dot(K,F);}
 let forwardScalar=forwardFlag?forwardForceScalar+(U<1?G*dot(oldSideForce,F):0):0;
 let forward=mul(F,forwardForceScalar);
 if(weightState>.5){const q=1+2*(weightState-.5)*(h[0x359c]*h[0x3598]/(h[0x359c]+Math.abs(long-circ))+h[0x3594]-1);side=mul(side,q);forward=mul(forward,q);forwardScalar*=q;}
 if(materialExtra>0){const q=clamp(1+materialExtra*(h[0x3588]-1),0,2);side=mul(side,q);forward=mul(forward,q);forwardScalar*=q;if(h[0x356c]>0){const drag=(h[0x356c]/h[0x3574]-h[0x356c]/(speed+h[0x3574]))*A*scale0,extra=mul(d,drag);side=add(side,mul(S,dot(extra,S)*h[0x3570]));forward=add(forward,mul(F,dot(extra,F)));if(forwardFlag)forwardScalar+=dot(extra,F);}}
 return {side,forward,forwardScalar,angle,filteredAngle,slip,filteredSlip,U,alignment,materialScale};
}
