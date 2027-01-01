using System;
using System.Numerics;

/// <summary>Independent camera reconstruction; source-derived settings, authored interpretation.
/// No gameplay input or vehicle physics are changed by this presentation-only controller.</summary>
public enum DrivingCameraView { Chase, Driver, Bonnet, Bumper, Legacy }
public readonly record struct CameraBody(float Front,float Rear,float Height)
{
    public static CameraBody For(string key,float wheelbase) => key switch {
        "bubbi"=>new(2,1.96f,1.51f),"coyote"=>new(2.19f,2.27f,1.25f),"dachs"=>new(2.06f,2.37f,1.4f),
        "falcata"=>new(2.11f,1.99f,1.09f),"hakuba"=>new(2.195f,2.225f,1.37f),"hibari"=>new(1.96f,2.08f,1.31f),
        "kestrel"=>new(2.04f,1.96f,1.42f),"pronghorn"=>new(2.305f,2.315f,1.32f),"suzaku"=>new(2.115f,2.145f,1.19f),
        "tabi"=>new(2.18f,2.24f,1.95f),"vantir"=>new(1.98f,1.86f,1.16f),
        _=>new(wheelbase/2+.615f,wheelbase/2+.615f,1.4f)
    };
}
public readonly record struct DrivingCameraInput(Vector3 Position,float Heading,float Slide,float Speed,
    bool Reverse,float BodyRoll,bool BoostActive,float BoostPressure,CameraBody Size,DrivingCameraView Mode,
    float Orbit=0,bool LookBack=false,bool ReduceShake=false,bool Snap=false);
public readonly record struct DrivingCameraPose(Vector3 Eye,Vector3 Focus,float Fov,float Roll,
    float Pullback,float BoostFov,float Shake,float Arm,bool BodyVisible);

public sealed class DynamicDrivingCamera
{
    // Recovered settings are documented in DRVSF-CAMERA-RESEARCH.md. They are not assumed to be
    // native lerp coefficients; rates below are independent frame-rate invariant choices.
    public const float SourceBoostDistanceMax=3,SourceBoostDistanceSustain=2,SourceBoostFovMax=20,SourceBoostShake=.05f;
    private bool _ready,_hasOffset,_hasFov,_hasLegacy;
    private DrivingCameraView _mode;
    private float _time,_heading,_anchorY,_terrainEye,_terrainFocus,_orbit,_arm=1,_age,_pullback,_boostFov,_shake,_roll,_fov;
    private Vector3 _eyeOffset,_focusOffset,_legacyEye;
    static float Clamp(float v,float lo,float hi)=>Math.Clamp(v,lo,hi);
    static float Mix(float a,float b,float t)=>a+(b-a)*t;
    static float E(float dt,float rate)=>1-MathF.Exp(-dt*rate);
    static float Angle(float v)=>MathF.Atan2(MathF.Sin(v),MathF.Cos(v));
    static Vector3 F(float h)=>new(MathF.Sin(h),0,-MathF.Cos(h));
    static Vector3 R(float h)=>new(MathF.Cos(h),0,MathF.Sin(h));

    public void Reset(){_ready=_hasOffset=_hasFov=_hasLegacy=false;_time=_age=_pullback=_boostFov=_shake=_orbit=0;_arm=1;}
    public DrivingCameraPose Step(DrivingCameraInput input,float dt,
        Func<float,float,float,float?>? terrain=null,Func<Vector3,Vector3,float,float>? clip=null)
    {
        dt=Clamp(float.IsFinite(dt)?dt:0,0,.1f);
        var mode=input.Mode;bool snap=!_ready||mode!=_mode||input.Snap;
        var p=input.Position;float speed=Math.Max(0,input.Speed),body=input.Heading+input.Slide,travel=input.Reverse?input.Heading+MathF.PI:input.Heading;
        var size=input.Size;float roof=size.Height,length=size.Front+size.Rear;
        float velocityBlend=.22f+.63f*Clamp(speed/18,0,1);
        float headingAim=mode==DrivingCameraView.Chase?(input.Reverse?body:body+Angle(travel-body)*velocityBlend):body;
        float orbitAim=input.LookBack?MathF.PI:Clamp(input.Orbit,-1,1)*1.35f;
        if(snap){
            _heading=headingAim;_orbit=orbitAim;_anchorY=p.Y;_terrainEye=_terrainFocus=0;_arm=1;_roll=0;
            _hasOffset=_hasFov=_hasLegacy=false;_mode=mode;_ready=true;
        }
        _heading=Angle(_heading+Angle(headingAim-_heading)*E(dt,mode==DrivingCameraView.Chase?3.9f:14));
        _orbit=Angle(_orbit+Angle(orbitAim-_orbit)*E(dt,10));_time+=dt;
        if(input.BoostActive){
            _age+=dt;float attack=Clamp(_age/.05f,0,1),kick=MathF.Exp(-Math.Max(0,_age-.05f)/.18f);
            _pullback=attack*(SourceBoostDistanceSustain+(SourceBoostDistanceMax-SourceBoostDistanceSustain)*kick);
            _boostFov=SourceBoostFovMax*attack;_shake=SourceBoostShake*attack;
        }else{
            _age=0;float relax=E(dt,7);_pullback=Mix(_pullback,0,relax);_boostFov=Mix(_boostFov,0,relax);_shake=Mix(_shake,0,relax);
        }
        var forward=F(_heading);var view=F(_heading+_orbit);var side=R(_heading+_orbit);var bodyF=F(body);var bodyR=R(body);
        Vector3 eyeOffset,focusOffset;float baseFov;
        float fast=Clamp(speed/42,0,1),lookBackAmount=Clamp(Math.Abs(_orbit)/MathF.PI,0,1);
        if(mode==DrivingCameraView.Legacy){
            float h=input.Heading+(input.Reverse?input.Slide:0);var f=F(h);
            eyeOffset=-f*(7.8f+2*input.BoostPressure)+Vector3.UnitY*3.5f;focusOffset=Vector3.UnitY*1.05f;
            baseFov=65+20*input.BoostPressure;_anchorY=p.Y;
        }else if(mode==DrivingCameraView.Chase){
            float near=terrain?.Invoke(p.X,p.Z,p.Y)??p.Y,raise=0,lower=0,far=Mix(32.5f,65,fast);
            foreach(float dist in new[]{Math.Min(8,far),Math.Min(16,far),far*.65f,far}){
                float? g=terrain?.Invoke(p.X+forward.X*dist,p.Z+forward.Z*dist,near);
                if(g.HasValue){float dh=(g.Value-near)*(1-dist/(far+8));raise=Math.Max(raise,dh);lower=Math.Min(lower,dh);}
            }
            float lift=Clamp(raise+lower*.3f,-1.5f,3.5f)*(1-lookBackAmount);
            _terrainEye=Mix(_terrainEye,lift*.2f,E(dt,1.2f));_terrainFocus=Mix(_terrainFocus,lift*.2f,E(dt,1.2f));
            _anchorY=Clamp(Mix(_anchorY,p.Y,E(dt,9)),p.Y-.45f,p.Y+.45f);
            float back=6.6f+length*.25f+fast*.65f+_pullback,up=2.05f+roof*.65f+_terrainEye+fast*.15f,lead=(.25f+fast*.75f)*(1-lookBackAmount);
            eyeOffset=-view*back+Vector3.UnitY*up;focusOffset=view*lead+Vector3.UnitY*(roof*.62f+.18f+_terrainFocus);
            baseFov=60+fast*10+_boostFov;
        }else{
            _anchorY=p.Y;_terrainEye=_terrainFocus=0;float z,y,x=0;
            if(mode==DrivingCameraView.Driver){z=-size.Front*.1f;x=-.22f;y=roof*.77f;}
            else if(mode==DrivingCameraView.Bonnet){z=size.Front*.52f;y=Math.Max(.78f,roof*.88f+.12f);}
            else{z=size.Front+.09f;y=Math.Max(.34f,roof*.27f);}
            eyeOffset=bodyF*z+bodyR*x+Vector3.UnitY*y;
            if(input.LookBack)eyeOffset=-bodyF*(size.Rear+.06f)+Vector3.UnitY*Math.Max(.48f,roof*.42f);
            focusOffset=eyeOffset+view*20-Vector3.UnitY*.12f;
            baseFov=(mode==DrivingCameraView.Driver?63:mode==DrivingCameraView.Bonnet?65:68)+fast*8+_boostFov*.75f;
        }
        _eyeOffset=!_hasOffset||mode!=DrivingCameraView.Chase?eyeOffset:Vector3.Lerp(_eyeOffset,eyeOffset,E(dt,11));
        _focusOffset=!_hasOffset||mode!=DrivingCameraView.Chase?focusOffset:Vector3.Lerp(_focusOffset,focusOffset,E(dt,10));_hasOffset=true;
        _fov=!_hasFov||mode==DrivingCameraView.Legacy?baseFov:Mix(_fov,baseFov,E(dt,baseFov>_fov?12:8));_hasFov=true;
        var anchor=new Vector3(p.X,_anchorY,p.Z);var pivot=anchor+Vector3.UnitY*Math.Max(.6f,roof*.6f);
        var ideal=anchor+_eyeOffset;var focus=anchor+_focusOffset;
        float hit=mode==DrivingCameraView.Chase&&clip!=null?Clamp(clip(pivot,ideal,.28f),0,1):1;
        _arm=hit<_arm?hit:Mix(_arm,hit,E(dt,5));
        var eye=mode==DrivingCameraView.Chase?Vector3.Lerp(pivot,ideal,_arm):ideal;
        if(mode==DrivingCameraView.Legacy){_legacyEye=snap||!_hasLegacy?ideal:Vector3.Lerp(_legacyEye,ideal,E(dt,11));_hasLegacy=true;eye=_legacyEye;}
        float s=mode!=DrivingCameraView.Legacy?_shake:0;
        if(s>0&&!input.ReduceShake)eye+=side*(s*MathF.Sin(_time*2*MathF.PI*9))+Vector3.UnitY*(s*.65f*MathF.Sin(_time*2*MathF.PI*13+.7f));
        float rollAim=mode==DrivingCameraView.Chase?Clamp(input.BodyRoll*.15f,-.045f,.045f):0;
        _roll=Mix(_roll,rollAim,E(dt,12));
        bool visible=mode==DrivingCameraView.Chase||mode==DrivingCameraView.Legacy||(mode==DrivingCameraView.Bonnet&&!input.LookBack);
        return new DrivingCameraPose(eye,focus,Clamp(_fov,42,99),_roll+(input.ReduceShake?0:s*.12f*MathF.Sin(_time*2*MathF.PI*7)),
            mode==DrivingCameraView.Legacy?2*input.BoostPressure:mode==DrivingCameraView.Chase?_pullback:0,
            mode==DrivingCameraView.Legacy?20*input.BoostPressure:_boostFov,input.ReduceShake?0:s,_arm,visible);
    }
}
