// Independent candidate, translated from godot/addons/slide_car/DriverSfSimulation.cs.
import {radians,fromRadians} from './car.js';
import {BoostMeter,BOOST_THRUST,BOOST_SPEED_INCREMENT} from './boost.js';
const sat=(x,lo,hi)=>Math.min(hi,Math.max(lo,x));
const tau=2*Math.PI;
const remainder=(x,y)=>x-Math.round(x/y)*y;
const grip=[1,1,.68,.68,.42,.42,.65,.65,1,1,.38,.38,.72,.72];
export class DriverSf {
  constructor(p){Object.assign(this,{p,assist:true,reverse:false,advanced:false,useArcadeGovernor:false,frontGripBias:.5,balance:.5,steeringTarget:0,wheelAngle:0,yawRate:0,longitudinalG:0,lateralG:0,assistYawNm:0,omega:[0,0,0,0],normalLoad:[0,0,0,0],shift:0,gear:1,rpm:p.IdleRpm});}
  boost=new BoostMeter();
  get ratio(){return 1/(this.p.RelativeRatioScale*(this.reverse?this.p.ReverseRatio:this.p.RelativeGears[this.gear-1]));}
  curve(rpm){const p=this.p,t=sat((rpm-p.IdleRpm)/(p.Redline-p.IdleRpm),0,1),peak=sat(p.TorquePeakFraction,.05,.95);return t<peak?p.TorqueAtIdle+(1-p.TorqueAtIdle)*t/peak:1+(p.TorqueAtRedline-1)*(t-peak)/(1-peak);}
  step(m,i,contact,surfaces,seconds=1/60,rideLoads=null){
    const p=this.p,slip=radians(m.slide),oldHeading=m.heading;
    let body=radians(m.heading)+slip,speed=Math.max(0,m.speed-i.wallPush*m.car.WallLoss),u=speed*Math.cos(slip),v=-speed*Math.sin(slip);
    const boost=this.boost.step(Boolean(i.boost),!this.reverse,seconds);
    const gas=sat(Math.max(i.gas,boost),0,1),brake=sat(i.brake,0,1),steering=sat(i.steer,-1,1),steps=Math.max(1,Math.ceil(seconds*720)),dt=seconds/steps;
    for(let k=0;k<steps;k++){
      const gravity=17;
      let target=p.Lock*Math.PI/180*steering/(1+.0025*speed*speed);
      const bodySlip=Math.atan2(v,Math.max(2,Math.abs(u)));
      if(this.assist&&Math.abs(u)>4)target+=sat(bodySlip*.32,-.18,.18)*(i.handbrake?.35:1);
      let slew=2.8;
      if(this.advanced){
        const lock=p.Lock*Math.PI/180,frontPath=Math.atan2(v+this.yawRate*p.Wheelbase*(1-p.FrontWeight),Math.max(2,Math.abs(u))),frontSlip=frontPath-this.wheelAngle;
        const f=sat(Math.abs(frontSlip)*p.SlipBlend,0,1),b=sat((speed-1)/p.SteeringFadeSpeed,0,1);
        const mu=p.MuBase+p.MuScale*p.MuExtra/(p.MuScale+speed);
        let high=p.SteeringGain*(p.Grip/p.LateralStiffness)*mu*steering;
        if(this.assist&&!this.reverse)high+=p.CountersteerGain*bodySlip*(i.handbrake?.45:1);
        let blend=(1-f)*b;if(i.handbrake)blend*=.4;
        target=sat((1-blend)*steering*lock+blend*high,-lock,lock);
        const t=sat(Math.abs(bodySlip)*p.SlidingRateBlend,0,1);slew=p.SteeringRate+(p.SlidingSteeringRate-p.SteeringRate)*t;
        const speedFactor=speed*.001;let requested=p.AxleBalance+p.BalanceSpeed*speedFactor*speedFactor;
        if(this.assist)requested+=sat(Math.abs(bodySlip)*p.AssistSlip,0,.15)*(i.handbrake?1:-.5);
        this.balance+=sat(requested-this.balance,-p.BalanceRate*dt,p.BalanceRate*dt);this.frontGripBias=sat(this.balance,.30,.70);
      }
      this.steeringTarget=target;this.wheelAngle+=sat(target-this.wheelAngle,-slew*dt,slew*dt);
      const driveOmega=(this.omega[0]+this.omega[1])*.5*p.FrontDrive+(this.omega[2]+this.omega[3])*.5*(1-p.FrontDrive);
      const coupledRpm=Math.abs(driveOmega)*this.ratio*60/tau,roadRpm=Math.abs(u)/p.WheelRadius*this.ratio*60/tau;
      this.shift=Math.max(0,this.shift-dt);
      if(!this.reverse&&this.shift<=0){let g=this.gear;
        if(i.manualGear>0)g=sat(i.manualGear,1,p.RelativeGears.length);
        else if(roadRpm>p.Redline*p.ShiftFraction&&gas>.1&&this.gear<p.RelativeGears.length)g++;
        else if(roadRpm<p.Redline*.30&&this.gear>1)g--;
        if(g!==this.gear){this.gear=g;this.shift=p.ShiftTime;}
      }
      const launch=p.IdleRpm+gas*(p.Redline*.32-p.IdleRpm);this.rpm=sat(Math.max(launch,coupledRpm),p.IdleRpm,p.Redline);
      const speedLimit=p.SpeedLimit+BOOST_SPEED_INCREMENT*boost;
      // The original speed ceiling remains optional for source comparisons.
      const governor=this.useArcadeGovernor?1-sat((speed/speedLimit-.9)/.1,0,1):1;
      // Native thrust interpretation remains unverified: independent torque-based candidate.
      let torque=gas*this.curve(this.rpm)*p.EngineStrength*25*p.WheelRadius/4*(1+(BOOST_THRUST-1)*boost);
      torque*=p.TorqueScale*governor*governor*(1-sat((coupledRpm/p.Redline-1)/.12,0,1));if(this.shift>0)torque=0;
      torque*=this.ratio*(this.reverse?-1:1);
      let fx=-25*p.RollingCoefficient*.25*u-25*p.DragCoefficient*u*Math.abs(u),fy=-15*v,moment=0;
      const front=sat(p.FrontWeight-p.CgHeight*this.longitudinalG*9.81/(gravity*p.Wheelbase),.12,.88),left=sat(.5+p.CgHeight*this.lateralG*9.81/(gravity*p.Track),.12,.88);
      const grounded=contact.filter(Boolean).length;
      for(let j=0;j<4;j++){
        const isFront=j<2,isLeft=j%2===0,x=p.Wheelbase*(isFront?1-p.FrontWeight:-p.FrontWeight),y=p.Track*(isLeft?-.5:.5);
        const a=isFront?this.wheelAngle:0,c=Math.cos(a),s=Math.sin(a),vx=u-this.yawRate*y,vy=v+this.yawRate*x,along=vx*c+vy*s,across=-vx*s+vy*c;
        let load=p.Mass*gravity*(isFront?front:1-front)*(isLeft?left:1-left);if(this.advanced&&rideLoads) load=Math.max(0,rideLoads[j]);this.normalLoad[j]=contact[j]?load:0;
        let longitudinal=0,lateral=0;
        if(contact[j]){
          const slipRatio=(this.omega[j]*p.WheelRadius-along)/Math.max(5,Math.abs(along)),slipAngle=Math.atan2(across,Math.max(3,Math.abs(along)));
          let falloff=.90+.45/(1+Math.abs(slipRatio)*3+Math.abs(slipAngle)*3);
          if(this.advanced){
            const slipSpeed=Math.hypot(this.omega[j]*p.WheelRadius-along,across);
            falloff=i.handbrake&&!isFront?1+15*p.HandbrakeExtra/(15+slipSpeed):p.MuBase+p.MuScale*p.MuExtra/(p.MuScale+slipSpeed);
            const activity=sat(Math.abs(bodySlip)*2+Math.abs(this.wheelAngle)*2+(i.handbrake?.6:0),0,1);
            falloff*=1+activity*(isFront?2*this.frontGripBias-1:1-2*this.frontGripBias);
          }
          const cap=Math.max(0,25*p.Grip*load/(p.Mass*gravity)*(grip[surfaces[j]]??1)*falloff);
          longitudinal=slipRatio*4*p.LongitudinalStiffness;lateral=-slipAngle*5*p.LateralStiffness*(isFront?1:p.RearStiffnessScale);
          if(!isFront&&i.handbrake)lateral*=this.advanced?.4:.6;
          const mix=Math.hypot(longitudinal,lateral);if(mix>cap&&mix>0){longitudinal*=cap/mix;lateral*=cap/mix;}
        }
        const motor=torque*(isFront?p.FrontDrive:1-p.FrontDrive)*.5;
        let braking=brake*(isFront?2400:1800);if(!isFront&&i.handbrake)braking=Math.max(braking,4500);
        const newOmega=this.omega[j]+(motor-longitudinal*p.WheelRadius)*dt/2.5,brakeChange=braking*dt/2.5;
        this.omega[j]=sat(Math.sign(newOmega)*Math.max(0,Math.abs(newOmega)-brakeChange),-350,350);
        const ff=longitudinal*c-lateral*s,rf=longitudinal*s+lateral*c;fx+=ff;fy+=rf;moment+=x*rf-y*ff;
      }
      this.assistYawNm=0;if(this.assist&&grounded>=2&&Math.abs(u)>3){
        const desired=u*Math.tan(this.wheelAngle)/p.Wheelbase;let amount=i.handbrake?.18:.65,correction=desired-this.yawRate;
        if(this.advanced){
          const level=1+p.AssistSpeed*(speed*.001)**2,severity=sat(Math.abs(bodySlip)*2,0,1);
          amount=(.25+p.AssistLow+(p.AssistHigh-p.AssistLow)*severity)*level;
          if(i.handbrake)amount*=.3;
          correction=desired-this.yawRate+(i.handbrake?.1:.8)*bodySlip;
        }
        this.assistYawNm=sat(correction*p.YawInertia*amount,-p.Mass*3,p.Mass*3);moment+=this.assistYawNm;
      }
      this.yawRate=sat(this.yawRate+moment*dt/p.YawInertia,-4,4);
      this.longitudinalG+=.05*(fx/p.Mass/9.81-this.longitudinalG);this.lateralG+=.05*(fy/p.Mass/9.81-this.lateralG);
      const angle=this.yawRate*dt;body+=angle;const fwd=u+fx/p.Mass*dt,side=v+fy/p.Mass*dt;
      u=fwd*Math.cos(angle)+side*Math.sin(angle);v=side*Math.cos(angle)-fwd*Math.sin(angle);speed=Math.hypot(u,v);
    }
    if(speed<.13&&gas<.01&&contact.every(Boolean)){speed=u=v=this.yawRate=0;this.omega.fill(0);}
    const drift=speed>1e-5?Math.atan2(-v,u):0;
    Object.assign(m,{speed,slide:fromRadians(drift),visibleSlide:fromRadians(drift),heading:fromRadians(remainder(body-drift,tau)),steer:steering,power:gas,rpm:this.rpm,gear:this.reverse?-1:this.gear});m.turn=remainder(m.heading-oldHeading,65536);
  }
}

// Port of the V2 four-corner ride model; world height samples remain adapter-owned.
export class DriverSfRide {
  constructor(p,height=0){
    Object.assign(this,{p,height,pitch:0,roll:0,verticalSpeed:0,pitchRate:0,rollRate:0,rest:[0,0,0,0],load:[0,0,0,0],compression:[0,0,0,0],deflection:[0,0,0,0],contact:[false,false,false,false]});
    for(let i=0;i<4;i++){const target=p.Mass*17*(i<2?p.FrontWeight:1-p.FrontWeight)*.5;let lo=0,hi=Math.max(.6,p.SuspensionTravel*2);
      for(let n=0;n<28;n++){const mid=(lo+hi)*.5;if(this.spring(i,mid)<target)lo=mid;else hi=mid;}
      this.rest[i]=this.compression[i]=(lo+hi)*.5;this.load[i]=target;
    }
  }
  spring(i,c){const p=this.p,k=p.SpringRateReference*25*(i<2?1:p.RearSpringScale),travel=p.SuspensionTravel,normal=sat(c,0,travel);return k*(normal*(1+p.SpringProgression*normal/travel)+5*Math.max(0,c-travel))}
  step(road,longitudinalG,lateralG,seconds=1/60){
    const p=this.p,steps=Math.max(1,Math.ceil(seconds*240)),dt=seconds/steps;
    for(let n=0;n<steps;n++){
      let force=0,pitchMoment=0,rollMoment=0;
      for(let i=0;i<4;i++){
        const arm=p.Wheelbase*(i<2?1-p.FrontWeight:-p.FrontWeight),side=p.Track*(i%2===0?-.5:.5);
        const hubHeight=this.height+this.pitch*arm-this.roll*side,c=Number.isFinite(road[i])?this.rest[i]+road[i]-hubHeight:-1;
        const speed=-(this.verticalSpeed+this.pitchRate*arm-this.rollRate*side);
        const damping=p.DamperRateReference*(i<2?1:p.RearDamperScale)*(speed<0?p.ReboundScale:1);
        const normal=c>0?sat(this.spring(i,c)+damping*speed,0,p.Mass*17*2):0;
        this.load[i]=normal;this.contact[i]=c>0;this.compression[i]=sat(c,0,p.SuspensionTravel);this.deflection[i]=this.compression[i]-this.rest[i];
        force+=normal;pitchMoment+=arm*normal;rollMoment-=side*normal;
      }
      if(this.contact.some(Boolean)){pitchMoment+=p.Mass*longitudinalG*9.81*p.CgHeight;rollMoment-=p.Mass*lateralG*9.81*p.CgHeight;}
      this.verticalSpeed=sat(this.verticalSpeed+(force/p.Mass-17)*dt,-30,30);
      this.pitchRate=sat(this.pitchRate+pitchMoment/p.PitchInertia*dt,-4,4);this.rollRate=sat(this.rollRate+rollMoment/p.RollInertia*dt,-4,4);
      this.height+=this.verticalSpeed*dt;this.pitch=sat(this.pitch+this.pitchRate*dt,-.55,.55);this.roll=sat(this.roll+this.rollRate*dt,-.55,.55);
    }
  }
}
