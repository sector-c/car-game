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

    public static DriverSfSpec Muscle => new();
    public static DriverSfSpec Compact => new() {
        Label="New Beetle convertible reference (FWD)", Mass=1500,YawInertia=7023,
        Wheelbase=2.498f,Track=1.48f,WheelRadius=.32f,FrontDrive=1,FrontWeight=.58f,
        Lock=35,Redline=6000,ShiftTime=0,SpeedLimit=53.2f,RelativeRatioScale=.196f,
        RelativeGears=new[]{.369f,.69444f,1f,1.35135f},ReverseRatio=.333f,
        EngineStrength=500,TorqueScale=.23f,TorqueAtRedline=.65f,TorquePeakFraction=.5794f,
        RollingCoefficient=6,DragCoefficient=.004f,LateralStiffness=6000,
        LongitudinalStiffness=6500,Grip=975,RearStiffnessScale=1.5f,
        SpringRateReference=2300,DamperRateReference=2400,SuspensionTravel=.25f };
    public static DriverSfSpec Sports => new() {
        Label="GT-R reference (AWD)",Mass=1750,YawInertia=10890,Wheelbase=2.781f,
        Track=1.58f,WheelRadius=.35f,FrontDrive=.3f,FrontWeight=.54f,
        Redline=7000,ShiftTime=.05f,SpeedLimit=68.2f,RelativeRatioScale=.27027f,
        RelativeGears=new[]{.24631f,.4255f,.59312f,.72206f,.85744f,.99283f},
        ReverseRatio=.29682f,EngineStrength=750,TorqueScale=.35f,TorqueAtIdle=.65f,TorqueAtRedline=.75f,
        TorquePeakFraction=.4016f,RollingCoefficient=8,DragCoefficient=.035f,
        LateralStiffness=12500,LongitudinalStiffness=12500,Grip=1172.5f,RearStiffnessScale=.96f,
        SpringRateReference=2800,DamperRateReference=4100,SuspensionTravel=.25f };
}

public sealed class DriverSfSimulation
{
    public DriverSfSpec Spec { get; }
    public bool Assist { get; set; } = true;
    public bool Reverse { get; set; }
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

    public void Step(HandlingModel m,in HandlingInput input,bool[] contact,int[] surfaces,float seconds=1f/60f) {
        var p=Spec;
        float slip = HandlingModel.ToRadians(m.Slide);
        float body = HandlingModel.ToRadians(m.Heading)+slip;
        float oldHeading=m.Heading;
        float speed=MathF.Max(0,m.Speed-input.WallPush*m.Car.WallLoss);
        float u=speed*MathF.Cos(slip), v=-speed*MathF.Sin(slip);
        float gas=Sat(input.Gas,0,1), brake=Sat(input.Brake,0,1);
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
            WheelAngle+=Sat(steerTarget-WheelAngle,-2.8f*dt,2.8f*dt);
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
            float governor=1-Sat((speed/p.SpeedLimit-.9f)/.1f,0,1);
            float torque= gas*EngineCurve(_rpm)*p.EngineStrength*25*p.WheelRadius/4;
            // Scale the game-unit approximation to a useful independent torque range.
            // Smooth limiter avoids hammering between full power and zero.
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
                NormalLoad[i]=contact[i]?load:0;
                float longitudinal=0,lateral=0;
                if(contact[i]) {
                    float slipRatio=(Omega[i]*p.WheelRadius-along)/MathF.Max(5,MathF.Abs(along));
                    float slipAngle=MathF.Atan2(across,MathF.Max(3,MathF.Abs(along)));
                    float falloff=.90f+.45f/(1+MathF.Abs(slipRatio)*3+MathF.Abs(slipAngle)*3);
                    float cap=MathF.Max(0,25*p.Grip * load/(p.Mass*gravity)*SurfaceGrip((Surface)surfaces[i])*falloff);
                    longitudinal=slipRatio*4*p.LongitudinalStiffness;
                    lateral=-slipAngle*5*p.LateralStiffness*(isFront?1:p.RearStiffnessScale);
                    if(!isFront&&input.Handbrake) lateral*=.6f;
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
                AssistYawNm=Sat((desired-YawRate)*p.YawInertia*amount,-p.Mass*3,p.Mass*3);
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
