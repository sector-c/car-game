using System;

/// <summary>Independent, arcade-simulation middle-ground candidate. Not a port of DSF's solver.
/// Selected numerical references are reduced from the supplied PS3 records; uncertain
/// parameters and assists are deliberately explicit. The scene adapter remains planar.</summary>
public sealed class DriverSfSpec
{
    public string Label { get; init; } = "1970 muscle reference (RWD)";
    public float Mass { get; init; } = 1724;
    public float YawInertia { get; init; } = 9843;
    public float Wheelbase { get; init; } = 2.794f;
    public float Track { get; init; } = 1.55f;
    public float FrontWeight { get; init; } = .55f; // estimate until CG convention verified
    public float CgHeight { get; init; } = .55f; // estimate
    public float WheelRadius { get; init; } = .32f;
    public float FrontDrive { get; init; } = 0;
    public float Lock { get; init; } = 40;
    public float IdleRpm { get; init; } = 650;
    public float Redline { get; init; } = 6500;
    public float ShiftFraction { get; init; } = .95f;
    public float ShiftTime { get; init; } = .30f;
    public float SpeedLimit { get; init; } = 53.2f; // parameter 160, converted mph to m/s
    public float RelativeRatioScale { get; init; } = .282f;
    public float[] RelativeGears { get; init; } = new[]{ .359f,.5173f,.6776f,.878f };
    public float ReverseRatio { get; init; } = .39f;
    public float TorqueScale { get; init; } = .38f; // authored calibration, not source data
    public float EngineStrength { get; init; } = 750; // game units, not physical engine Nm
    public float TorqueAtIdle { get; init; } = .60f; // PC default hypothesis
    public float TorqueAtRedline { get; init; } = .60f;
    public float TorquePeakFraction { get; init; } = .436f;
    public float RollingCoefficient { get; init; } = 14;
    public float DragCoefficient { get; init; } = .012f; // provisional
    public float LateralStiffness { get; init; } = 7500;
    public float LongitudinalStiffness { get; init; } = 7500;
    public float Grip { get; init; } = 1060;
    public float RearStiffnessScale { get; init; } = 1;
    public float SpringRateReference { get; init; } = 2100;
    public float DamperRateReference { get; init; } = 2300;
    public float SuspensionTravel { get; init; } = .28f;
    // V2 reference fields. Measured PS3 overrides; omitted fields use documented PC 1.04
    // defaults provisionally, never a fabricated zero. See DRVSF-STEERING-RIDE.md.
    public float PitchInertia { get; init; } = 8413.71f;
    public float RollInertia { get; init; } = 2077.10f;
    public float SteeringGain { get; init; } = 1.1f;
    public float CountersteerGain { get; init; } = .4f;
    public float SlipBlend { get; init; } = 2;
    public float SteeringFadeSpeed { get; init; } = 20;
    public float SteeringRate { get; init; } = 3;
    public float SlidingSteeringRate { get; init; } = 3;
    public float SlidingRateBlend { get; init; } = 2;
    public float AxleBalance { get; init; } = .5f;
    public float BalanceRate { get; init; } = .1f;
    public float AssistLow { get; init; } = .5f;
    public float AssistHigh { get; init; } = .5f;
    public float AssistSlip { get; init; } = .5f;
    public float BalanceSpeed { get; init; } = 10;
    public float AssistSpeed { get; init; } = 0;
    public float HandbrakeExtra { get; init; } = .15f;
    public float MuScale { get; init; } = 10;
    public float MuBase { get; init; } = .9f;
    public float MuExtra { get; init; } = .45f;
    public float RearSpringScale { get; init; } = 1;
    public float RearDamperScale { get; init; } = 1.15f;
    public float ReboundScale { get; init; } = 2.5f;
    public float SpringProgression { get; init; } = 0;
    public float MinimumRideCompression { get; init; } = 0;

    public static DriverSfSpec Muscle => new();
    public static DriverSfSpec Compact => new() {
        Label="New Beetle convertible reference (FWD)", Mass=1500,YawInertia=7023,
        Wheelbase=2.498f,Track=1.48f,WheelRadius=.32f,FrontDrive=1,FrontWeight=.58f,
        Lock=35,Redline=6000,ShiftTime=0,SpeedLimit=53.2f,RelativeRatioScale=.196f,
        RelativeGears=new[]{.369f,.69444f,1f,1.35135f},ReverseRatio=.333f,
        EngineStrength=500,TorqueScale=.23f,TorqueAtRedline=.65f,TorquePeakFraction=.5794f,
        RollingCoefficient=6,DragCoefficient=.004f,LateralStiffness=6000,
        LongitudinalStiffness=6500,Grip=975,RearStiffnessScale=1.5f,
        SpringRateReference=2300,DamperRateReference=2400,SuspensionTravel=.25f,
        PitchInertia=5914.91f,RollInertia=1683.37f,CountersteerGain=.6f,SteeringFadeSpeed=25,
        AxleBalance=.49f,AssistLow=0,AssistHigh=.7f,AssistSpeed=10,HandbrakeExtra=0,
        RearSpringScale=.85f,RearDamperScale=1.2f };
    public static DriverSfSpec Sports => new() {
        Label="GT-R reference (AWD)",Mass=1750,YawInertia=10890,Wheelbase=2.781f,
        Track=1.58f,WheelRadius=.35f,FrontDrive=.3f,FrontWeight=.54f,
        Redline=7000,ShiftTime=.05f,SpeedLimit=68.2f,RelativeRatioScale=.27027f,
        RelativeGears=new[]{.24631f,.4255f,.59312f,.72206f,.85744f,.99283f},
        ReverseRatio=.29682f,EngineStrength=750,TorqueScale=.35f,TorqueAtIdle=.65f,TorqueAtRedline=.75f,
        TorquePeakFraction=.4016f,RollingCoefficient=8,DragCoefficient=.035f,
        LateralStiffness=12500,LongitudinalStiffness=12500,Grip=1172.5f,RearStiffnessScale=.96f,
        SpringRateReference=2800,DamperRateReference=4100,SuspensionTravel=.25f,
        PitchInertia=10800,RollInertia=1971,SteeringGain=1.5f,CountersteerGain=.6f,
        SteeringFadeSpeed=25,SteeringRate=2.5f,SlidingRateBlend=5,
        AxleBalance=.51f,AssistLow=.6f,AssistHigh=.4f,BalanceSpeed=20,AssistSpeed=10,
        HandbrakeExtra=0,RearDamperScale=1,ReboundScale=3,MinimumRideCompression=.05f };
}

// Single-player ability values measured from the owner's PS3 Lua data.
// Force integration below is an independent interpretation of the native settings.
public sealed class DriverSfBoost
{
    private static readonly float[] Capacities={100,120,140,160};
    private static readonly float[] Drain={60,38,32,28};
    private static readonly float[] Multipliers={1,1.2f,1.4f,1.6f};
    public const float StartPoints=10,StopPoints=1,RearmSeconds=.5f,Thrust=1.5f,SpeedIncrement=2.5f,RampSeconds=.05f;
    public int Size { get; private set; }
    public int Recharge { get; private set; }
    public float Capacity=>Capacities[Size];
    public float Points { get; private set; }=100;
    public bool Active { get; private set; }
    public float Pressure { get; private set; }
    private bool _releaseRequired;
    private float _cooldown;
    public void Configure(int size,int recharge)
    {
        Size=Math.Clamp(size,0,3);Recharge=Math.Clamp(recharge,0,3);Points=Capacity;
        Active=false;Pressure=0;_releaseRequired=false;_cooldown=0;
    }
    public float ChargeRate=>(Points<15?7:Points<100?9:11)*Multipliers[Recharge];
    public float Step(bool held,bool eligible,float dt)
    {
        if(!held)_releaseRequired=false;
        if(Active&&(!held||!eligible||Points<StopPoints)){Active=false;_cooldown=RearmSeconds;}
        _cooldown=Math.Max(0,_cooldown-dt);
        if(!Active&&held&&eligible&&!_releaseRequired&&_cooldown<=0&&Points>=StartPoints)
        {Active=true;_releaseRequired=true;}
        if(Active)Points=Math.Max(0,Points-Drain[Size]*dt);
        else Points=Math.Min(Capacity,Points+ChargeRate*dt);
        float target=Active?1:0;
        Pressure+=MathF.Sign(target-Pressure)*Math.Min(Math.Abs(target-Pressure),dt/RampSeconds);
        return Pressure;
    }
}

public sealed class DriverSfSimulation
{
    public DriverSfSpec Spec { get; }
    public bool Assist { get; set; } = true;
    public bool Reverse { get; set; }
    public bool Advanced { get; set; }
    /// <summary>Opt-in only for comparing the original arcade speed governor.</summary>
    public bool UseArcadeGovernor { get; set; }
    public DriverSfBoost Boost { get; }=new();
    public float SteeringTarget { get; private set; }
    public float FrontGripBias { get; private set; } = .5f;
    private float _balance = .5f;
    public float WheelAngle { get; private set; }
    public float YawRate { get; private set; }
    public float LongitudinalG { get; private set; }
    public float LateralG { get; private set; }
    public float AssistYawNm { get; private set; }
    public float[] Omega { get; } = new float[4];
    public float[] NormalLoad { get; } = new float[4];
    private float _shift;
    private int _gear = 1;
    private float _rpm;
    public DriverSfSimulation(DriverSfSpec spec) { Spec=spec; _rpm=spec.IdleRpm; }

    private static float Sat(float x,float lo,float hi) => Math.Clamp(x,lo,hi);
    private static float SurfaceGrip(Surface surface) => surface switch {
        Surface.Gravel or Surface.Gravel2 => .68f,
        Surface.Dirt or Surface.Dirt2 => .65f,
        Surface.Snow or Surface.Snow2 => .38f,
        Surface.Water or Surface.Water2 => .42f,
        Surface.Wet or Surface.Wet2 => .72f,
        _ => 1f };
    private float EngineCurve(float rpm) {
        var p=Spec;
        float t=Sat((rpm-p.IdleRpm)/(p.Redline-p.IdleRpm),0,1);
        float peak=Sat(p.TorquePeakFraction,.05f,.95f);
        return t<peak?p.TorqueAtIdle+(1-p.TorqueAtIdle)*t/peak:
            1+(p.TorqueAtRedline-1)*(t-peak)/(1-peak);
    }
    private float GearRatio => 1/(Spec.RelativeRatioScale*(Reverse?Spec.ReverseRatio:Spec.RelativeGears[_gear-1]));

    public void Step(HandlingModel m,in HandlingInput input,bool[] contact,int[] surfaces,float seconds=1f/60f, float[]? rideLoads=null) {
        var p=Spec;
        float slip = HandlingModel.ToRadians(m.Slide);
        float body = HandlingModel.ToRadians(m.Heading)+slip;
        float oldHeading=m.Heading;
        float speed=MathF.Max(0,m.Speed-input.WallPush*m.Car.WallLoss);
        float u=speed*MathF.Cos(slip), v=-speed*MathF.Sin(slip);
        float boost=Boost.Step(input.Boost,!Reverse,seconds);
        float gas=Sat(Math.Max(input.Gas,boost),0,1), brake=Sat(input.Brake,0,1);
        float steering=Sat(input.Steer,-1,1);
        int steps=Math.Max(1,(int)MathF.Ceiling(seconds*720));
        float dt=seconds/steps;
        for(int k=0;k<steps;k++) {
            float gravity=17; // PC-reported magnitude, separately adjustable in future
            float steerTarget=p.Lock*MathF.PI/180*steering/(1+.0025f*speed*speed);
            // Bounded, optional countersteer and yaw damping. Authored, not copied from DSF.
            float bodySlip=MathF.Atan2(v,MathF.Max(2,MathF.Abs(u)));
            if(Assist && MathF.Abs(u)>4)
                steerTarget+=Sat(bodySlip*.32f,-.18f,.18f)*(input.Handbrake ? .35f : 1);
            float slew=2.8f;
            if(Advanced) {
                // Source-grounded structure: interpolate geometric lock and speed/tyre sensitive
                // steering. The exact native additional terms remain unknown.
                float lockAngle=p.Lock*MathF.PI/180;
                float frontPath=MathF.Atan2(v+YawRate*p.Wheelbase*(1-p.FrontWeight),MathF.Max(2,MathF.Abs(u)));
                float frontSlip=frontPath-WheelAngle;
                float f=Sat(MathF.Abs(frontSlip)*p.SlipBlend,0,1);
                float b=Sat((speed-1)/p.SteeringFadeSpeed,0,1);
                float mu=p.MuBase+p.MuScale*p.MuExtra/(p.MuScale+speed);
                float high=p.SteeringGain*(p.Grip/p.LateralStiffness)*mu*steering;
                if(Assist&&!Reverse) high+=p.CountersteerGain*bodySlip*(input.Handbrake ? .45f : 1);
                float blend=(1-f)*b;
                // Authored handbrake authority: release speed attenuation during a flick rather
                // than asking the normal high-speed steering map to initiate the slide.
                if(input.Handbrake) blend*=.4f;
                steerTarget=Sat((1-blend)*steering*lockAngle+blend*high,-lockAngle,lockAngle);
                float t=Sat(MathF.Abs(bodySlip)*p.SlidingRateBlend,0,1);
                slew=p.SteeringRate+(p.SlidingSteeringRate-p.SteeringRate)*t;
                // Axle-balance contribution: independently tune redistribution under slip.
                // p345/p511 support this shape; the remaining native terms are not decoded.
                float speedFactor=speed*.001f;
                float requested=p.AxleBalance+p.BalanceSpeed*speedFactor*speedFactor;
                if(Assist) requested+=Sat(MathF.Abs(bodySlip)*p.AssistSlip,0,.15f)*(input.Handbrake ? 1 : -.5f);
                _balance+=Sat(requested-_balance,-p.BalanceRate*dt,p.BalanceRate*dt);
                FrontGripBias=Sat(_balance,.30f,.70f);
            }
            SteeringTarget=steerTarget;
            WheelAngle+=Sat(steerTarget-WheelAngle,-slew*dt,slew*dt);
            float driveOmega=(Omega[0]+Omega[1])*.5f*p.FrontDrive+
                (Omega[2]+Omega[3])*.5f*(1-p.FrontDrive);
            float coupledRpm=MathF.Abs(driveOmega)*GearRatio*60/MathF.Tau;
            float roadRpm=MathF.Abs(u)/p.WheelRadius*GearRatio*60/MathF.Tau;
            _shift=MathF.Max(0,_shift-dt);
            if(!Reverse && _shift<=0) {
                int g=_gear;
                if(input.ManualGear>0) g=Math.Clamp(input.ManualGear,1,p.RelativeGears.Length);
                else if(roadRpm>p.Redline*p.ShiftFraction && gas>.1f && _gear<p.RelativeGears.Length)g++;
                else if(roadRpm<p.Redline*.30f && _gear>1)g--;
                if(g!=_gear){_gear=g;_shift=p.ShiftTime;}
            }
            // Game-unit reference conversion based on PC research; this is not the native clutch solver.
            float launch=p.IdleRpm+gas*(p.Redline*.32f-p.IdleRpm);
            _rpm=Sat(MathF.Max(launch,coupledRpm),p.IdleRpm,p.Redline);
            float speedLimit=p.SpeedLimit+DriverSfBoost.SpeedIncrement*boost;
            float governor=UseArcadeGovernor ? 1-Sat((speed/speedLimit-.9f)/.1f,0,1) : 1;
            float torque=gas*EngineCurve(_rpm)*p.EngineStrength*25*p.WheelRadius/4*(1+(DriverSfBoost.Thrust-1)*boost);
            // Scale the game-unit approximation to a useful independent torque range.
            // Retain engine over-rev protection; the road-speed governor is optional.
            torque*= p.TorqueScale*governor*governor*(1-Sat((coupledRpm/p.Redline-1)/.12f,0,1));
            if(_shift>0)torque=0;
            torque *= GearRatio*(Reverse?-1:1);
            float fx=-25*p.RollingCoefficient*.25f*u-25*p.DragCoefficient*u*MathF.Abs(u);
            float fy=-15*v, moment=0;
            float front=Sat(p.FrontWeight-p.CgHeight*LongitudinalG*9.81f/(gravity*p.Wheelbase),.12f,.88f);
            float left=Sat(.5f+p.CgHeight*LateralG*9.81f/(gravity*p.Track),.12f,.88f);
            int grounded=0;
            for(int i=0;i<4;i++)if(contact[i])grounded++;
            for(int i=0;i<4;i++) {
                bool isFront=i<2,isLeft=(i%2)==0;
                float x=p.Wheelbase*(isFront?1-p.FrontWeight:-p.FrontWeight);
                float y=p.Track*(isLeft?-.5f:.5f);
                float a=isFront?WheelAngle:0,c=MathF.Cos(a),s=MathF.Sin(a);
                float vx=u-YawRate*y,vy=v+YawRate*x;
                float along=vx*c+vy*s,across=-vx*s+vy*c;
                float load=p.Mass*gravity*(isFront?front:1-front)*(isLeft?left:1-left);
                if(Advanced&&rideLoads!=null) load=MathF.Max(0,rideLoads[i]);
                NormalLoad[i]=contact[i]?load:0;
                float longitudinal=0,lateral=0;
                if(contact[i]) {
                    float slipRatio=(Omega[i]*p.WheelRadius-along)/MathF.Max(5,MathF.Abs(along));
                    float slipAngle=MathF.Atan2(across,MathF.Max(3,MathF.Abs(along)));
                    float falloff=.90f+.45f/(1+MathF.Abs(slipRatio)*3+MathF.Abs(slipAngle)*3);
                    if(Advanced) {
                        float slipSpeed=MathF.Sqrt(MathF.Pow(Omega[i]*p.WheelRadius-along,2)+across*across);
                        falloff=input.Handbrake&&!isFront
                            ? 1+15*p.HandbrakeExtra/(15+slipSpeed)
                            : p.MuBase+p.MuScale*p.MuExtra/(p.MuScale+slipSpeed);
                        // A bounded, authored redistribution during cornering; it is not the native force law.
                        float activity=Sat(MathF.Abs(bodySlip)*2+MathF.Abs(WheelAngle)*2+(input.Handbrake ? .6f :0),0,1);
                        falloff*=1+activity*(isFront?2*FrontGripBias-1:1-2*FrontGripBias);
                    }
                    float cap=MathF.Max(0,25*p.Grip * load/(p.Mass*gravity)*SurfaceGrip((Surface)surfaces[i])*falloff);
                    longitudinal=slipRatio*4*p.LongitudinalStiffness;
                    lateral=-slipAngle*5*p.LateralStiffness*(isFront?1:p.RearStiffnessScale);
                    if(!isFront&&input.Handbrake) lateral*=Advanced ? .4f :.6f;
                    float mix=MathF.Sqrt(longitudinal*longitudinal+lateral*lateral);
                    if(mix>cap&&mix>0){longitudinal*=cap/mix;lateral*=cap/mix;}
                }
                float motor=torque*(isFront?p.FrontDrive:1-p.FrontDrive)*.5f;
                float braking=brake*(isFront?2400:1800);
                if(!isFront&&input.Handbrake)braking=MathF.Max(braking,4500);
                float newOmega=Omega[i]+(motor-longitudinal*p.WheelRadius)*dt/2.5f;
                float brakeChange=braking*dt/2.5f;
                Omega[i]=MathF.CopySign(MathF.Max(0,MathF.Abs(newOmega)-brakeChange),newOmega);
                Omega[i]=Sat(Omega[i],-350,350);
                float ff=longitudinal*c-lateral*s,rf=longitudinal*s+lateral*c;
                fx+=ff;fy+=rf;moment+=x*rf-y*ff;
            }
            // No stabilizing torque in the air. Goal is recoverable slides, not snapping to a rail.
            AssistYawNm=0;
            if(Assist&&grounded>=2&&MathF.Abs(u)>3) {
                float desired= u*MathF.Tan(WheelAngle)/p.Wheelbase;
                float amount=input.Handbrake ? .18f : .65f;
                float correction=desired-YawRate;
                if(Advanced) {
                    // Bounded yaw feedback plus lateral-slip recovery; native exact p352..354
                    // implementation remains unknown. Never rotate an airborne car artificially.
                    float level=1+p.AssistSpeed*MathF.Pow(speed*.001f,2);
                    float severity=Sat(MathF.Abs(bodySlip)*2,0,1);
                    amount=(.25f+p.AssistLow+(p.AssistHigh-p.AssistLow)*severity)*level;
                    if(input.Handbrake) amount*=.3f;
                    correction=(desired-YawRate) + (input.Handbrake? .1f:.8f)*bodySlip;
                }
                AssistYawNm=Sat(correction*p.YawInertia*amount,-p.Mass*3,p.Mass*3);
                moment+=AssistYawNm;
            }
            YawRate=Sat(YawRate+moment*dt/p.YawInertia,-4,4);
            LongitudinalG+=.05f*(fx/p.Mass/9.81f-LongitudinalG);
            LateralG+=.05f*(fy/p.Mass/9.81f-LateralG);
            float angle=YawRate*dt; body+=angle;
            float fwd=u+fx/p.Mass*dt, side=v+fy/p.Mass*dt;
            u=fwd*MathF.Cos(angle)+side*MathF.Sin(angle);
            v=side*MathF.Cos(angle)-fwd*MathF.Sin(angle);
            speed=MathF.Sqrt(u*u+v*v);
        }
        if(speed<.13f&&gas<.01f&&contact[0]&&contact[1]&&contact[2]&&contact[3]) {
            speed=u=v=YawRate=0; Array.Clear(Omega,0,Omega.Length);
        }
        float drift=speed>1e-5f?MathF.Atan2(-v,u):0;
        m.Speed=speed;m.Slide=m.VisibleSlide=HandlingModel.FromRadians(drift);
        m.Heading=HandlingModel.FromRadians(MathF.IEEERemainder(body-drift,MathF.Tau));
        m.Turn=MathF.IEEERemainder(m.Heading-oldHeading,65536);
        m.Steer=steering;m.Power=gas;m.Rpm=_rpm;m.Gear=Reverse?-1:_gear;
    }
}

/// <summary>Four corner sprung-body approximation in meters and seconds. Road height samples
/// are independent of rendering. Forces are passed to longitudinal and lateral tyre solver.
/// Spring scale comes from the PC impulse unit; interpreting damping as compression delta is
/// provisional. No unsprung mass, continuous 3D contact patch or curb collision yet.</summary>
public sealed class DriverSfRide
{
    private readonly DriverSfSpec _p;
    private readonly float[] _rest = new float[4];
    public float Height { get; private set; }
    public float Pitch { get; private set; }
    public float Roll { get; private set; }
    public float VerticalSpeed { get; private set; }
    public float PitchRate { get; private set; }
    public float RollRate { get; private set; }
    public float[] Load { get; } = new float[4];
    public float[] Compression { get; } = new float[4];
    public float[] Deflection { get; } = new float[4];
    public bool[] Contact { get; } = new bool[4];
    const float Gravity=17f;
    public DriverSfRide(DriverSfSpec p,float height=0) {
        _p=p;Height=height;
        for(int i=0;i<4;i++){
            bool front=i<2;
            float target=p.Mass*Gravity*(front?p.FrontWeight:1-p.FrontWeight)*.5f;
            float lo=0,hi=MathF.Max(.6f,p.SuspensionTravel*2);
            for(int n=0;n<28;n++){float mid=(lo+hi)*.5f;if(Spring(i,mid)<target)lo=mid;else hi=mid;}
            _rest[i]=Compression[i]=(lo+hi)*.5f;Load[i]=target;
        }
    }
    private float Spring(int i,float c) {
        float k=_p.SpringRateReference*25*(i<2?1:_p.RearSpringScale);
        float travel=_p.SuspensionTravel;
        float normal=Math.Clamp(c,0,travel);
        return k*(normal*(1+_p.SpringProgression*normal/travel)+5*MathF.Max(0,c-travel));
    }
    public void Step(float[] road,float longitudinalG,float lateralG,float seconds=1f/60f) {
        int steps=Math.Max(1,(int)MathF.Ceiling(seconds*240));float dt=seconds/steps;
        var p=_p;
        for(int n=0;n<steps;n++){
            float force=0,pitchMoment=0,rollMoment=0;
            for(int i=0;i<4;i++){
                float arm=p.Wheelbase*(i<2?1-p.FrontWeight:-p.FrontWeight);
                float side=p.Track*(i%2==0?-.5f:.5f);
                float hubHeight=Height+Pitch*arm-Roll*side;
                float c=float.IsFinite(road[i])?_rest[i]+road[i]-hubHeight:-1;
                float speed=-(VerticalSpeed+PitchRate*arm-RollRate*side);
                float damping=p.DamperRateReference*(i<2?1:p.RearDamperScale)*(speed<0?p.ReboundScale:1);
                float normal=c>0?Math.Clamp(Spring(i,c)+damping*speed,0,p.Mass*Gravity*2):0;
                Load[i]=normal;Contact[i]=c>0;Compression[i]=Math.Clamp(c,0,p.SuspensionTravel);
                Deflection[i]=Compression[i]-_rest[i];
                force+=normal;pitchMoment+=arm*normal;rollMoment-=side*normal;
            }
            // Force at road level accelerates the sprung body about its center of mass.
            if(Contact[0]||Contact[1]||Contact[2]||Contact[3]){
                pitchMoment+=p.Mass*longitudinalG*9.81f*p.CgHeight;
                rollMoment-=p.Mass*lateralG*9.81f*p.CgHeight;
            }
            VerticalSpeed=Math.Clamp(VerticalSpeed+(force/p.Mass-Gravity)*dt,-30,30);
            PitchRate=Math.Clamp(PitchRate+pitchMoment/p.PitchInertia*dt,-4,4);
            RollRate=Math.Clamp(RollRate+rollMoment/p.RollInertia*dt,-4,4);
            Height+=VerticalSpeed*dt;
            Pitch=Math.Clamp(Pitch+PitchRate*dt,-.55f,.55f);
            Roll=Math.Clamp(Roll+RollRate*dt,-.55f,.55f);
        }
    }
}
