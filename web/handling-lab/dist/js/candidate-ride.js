import {nativeSpringScalar,nativeWheelPresentation,NativeVehicleClock,NATIVE_LINEAR_IMPULSE_SCALE,NATIVE_WORLD_SECONDS} from './native-suspension-reference.js';
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
// V17 vertical/pitch/roll comparison adapter, not the full native vehicle job.
// Keep V16 planar forces and load-transfer model available. Ground inputs still
// come from the browser heightfield, not the game's complete wheel contact query.
export class NativeSpringRide {
  constructor(p,visual={},height=0,packetCadence=false){
    Object.assign(this,{p,height,pitch:0,roll:0,verticalSpeed:0,pitchRate:0,rollRate:0,rest:[0,0,0,0],load:[0,0,0,0],compression:[0,0,0,0],deflection:[0,0,0,0],contact:[true,true,true,true],clock:new NativeVehicleClock(),carry:0,continuousGravity:0,jobCount:0});
    this.packetCadence=packetCadence;
    this.params={1:p.SpringRateReference,2:p.DamperRateReference,3:p.SuspensionTravel,4:p.MinimumRideCompression??0,25:visual.offset??0,188:visual.bump??.2,292:visual.droop??-1,469:visual.visualClamp??100000,505:p.RearSpringScale,506:p.RearDamperScale,507:p.SpringProgression,508:p.ReboundScale};
    this.presentationDatum=[];
    for(let i=0;i<4;i++){
      const target=p.Mass*17*(i<2?p.FrontWeight:1-p.FrontWeight)*.5*.04;
      let lo=0,hi=Math.max(.6,p.SuspensionTravel*2);
      for(let n=0;n<32;n++){const mid=(lo+hi)*.5;if(nativeSpringScalar(this.params,mid,0,i>=2)<target)lo=mid;else hi=mid;}
      this.rest[i]=this.compression[i]=(lo+hi)*.5;this.load[i]=target/.04;
      this.presentationDatum[i]=clamp(this.rest[i]*(1-this.params[1]/this.params[469]),this.params[4],this.params[3])-this.params[25];
    }
  }
  step(road,longitudinalG,lateralG,seconds=1/60){
    const p=this.p,dt=this.packetCadence?NATIVE_WORLD_SECONDS:1/240;
    this.carry+=seconds;
    while(this.carry+1e-8>=dt){
      this.carry-=dt;
      const raw=Array(4),velocity=Array(4);
      for(let i=0;i<4;i++){
        const arm=p.Wheelbase*(i<2?1-p.FrontWeight:-p.FrontWeight),side=p.Track*(i%2===0?-.5:.5);
        const hubHeight=this.height+this.pitch*arm-this.roll*side;
        raw[i]=Number.isFinite(road[i])?this.rest[i]+road[i]-hubHeight:-1;
        velocity[i]=this.verticalSpeed+this.pitchRate*arm-this.rollRate*side;
        this.contact[i]=raw[i]>this.params[4];
        this.compression[i]=clamp(raw[i],this.params[4],this.params[3]);
        this.deflection[i]=nativeWheelPresentation(this.params,raw[i],this.presentationDatum[i]);
      }
      if(!this.packetCadence||this.clock.step()){
        this.jobCount++;
        const impulseFraction=this.packetCadence?1:dt/.04;
        const grounded=this.contact.some(Boolean);
        let verticalImpulse=0,pitchImpulse=0,rollImpulse=0;
        for(let i=0;i<4;i++){
          const arm=p.Wheelbase*(i<2?1-p.FrontWeight:-p.FrontWeight),side=p.Track*(i%2===0?-.5:.5);
          // Match the ordinary unilateral spring branch; floor contact alone
          // is an approximation for the packet's full eligibility/material gate.
          const J=raw[i]>0?nativeSpringScalar(this.params,raw[i],velocity[i],i>=2):0;
          this.load[i]=J/.04;
          verticalImpulse+=J;pitchImpulse+=arm*J;rollImpulse-=side*J;
        }
        if(grounded){
          verticalImpulse-=p.Mass*17*.04;
          // Preserve V16's authored planar load transfer while the native tyre
          // and full world-space force consumers are studied.
          pitchImpulse+=p.Mass*longitudinalG*9.81*p.CgHeight*.04;
          rollImpulse-=p.Mass*lateralG*9.81*p.CgHeight*.04;
          this.continuousGravity=0;
        } else this.continuousGravity=-17;
        this.verticalSpeed=clamp(this.verticalSpeed+verticalImpulse*impulseFraction*NATIVE_LINEAR_IMPULSE_SCALE/p.Mass,-30,30);
        this.pitchRate=clamp(this.pitchRate+pitchImpulse*impulseFraction/p.PitchInertia,-4,4);
        this.rollRate=clamp(this.rollRate+rollImpulse*impulseFraction/p.RollInertia,-4,4);
      }
      this.verticalSpeed=clamp(this.verticalSpeed+this.continuousGravity*dt,-30,30);
      this.height+=this.verticalSpeed*dt;this.pitch=clamp(this.pitch+this.pitchRate*dt,-.55,.55);this.roll=clamp(this.roll+this.rollRate*dt,-.55,.55);
    }
  }
}
