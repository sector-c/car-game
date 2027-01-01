using System.Numerics;
void Check(bool v,string what){if(!v)throw new Exception(what);}
var input=new DrivingCameraInput(Vector3.Zero,0,0,0,false,0,false,0,CameraBody.For("kestrel",2.54f),DrivingCameraView.Chase);
DrivingCameraPose Step(DynamicDrivingCamera r,DrivingCameraInput p,float seconds,int hz=60,Func<float,float,float,float?>? terrain=null,Func<Vector3,Vector3,float,float>? clip=null){
    DrivingCameraPose pose=default;
    for(int i=0;i<MathF.Round(hz*seconds);i++)pose=r.Step(p,1f/hz,terrain,clip);
    return pose;
}
var c=new DynamicDrivingCamera();var rest=c.Step(input,1f/60);
Check(Math.Abs(rest.Eye.Z-7.6)<.001&&Math.Abs(rest.Eye.Y-2.973)<.001&&rest.Fov==60,"initial camera browser parity");
var fast=Step(c,input with{Speed=42},2);Check(Math.Abs(fast.Fov-70)<.01&&Math.Abs(fast.Eye.Z-8.25)<.001,"speed FOV browser parity");
float peak=0,wide=0;
for(int i=0;i<120;i++){var a=c.Step(input with{Speed=42,BoostActive=true,BoostPressure=1},1f/60);peak=Math.Max(peak,a.Pullback);wide=Math.Max(wide,a.Fov);}
Check(Math.Abs(peak-3)<.001&&wide>89.9f,"boost max and FOV");
var sustain=c.Step(input with{Speed=42,BoostActive=true,BoostPressure=1},1f/60);Check(Math.Abs(sustain.Pullback-2)<.001,"sustain");
var release=Step(c,input with{Speed=42},2);Check(release.Pullback<.001&&release.Shake<.001&&Math.Abs(release.Fov-70)<.01,"release");
Check(new DynamicDrivingCamera().Step(input with{BoostPressure=1,BoostActive=false},.05f).Pullback==0,"actual activation only");
var reduced=new DynamicDrivingCamera().Step(input with{BoostActive=true,ReduceShake=true},.05f);
Check(reduced.Pullback==3&&reduced.Shake==0,"reduce shake");
var turn=new DynamicDrivingCamera();turn.Step(input,1f/60);var initial=turn.Step(input with{Speed=20,Heading=MathF.PI/2},1f/60);
Check(initial.Eye.X<0&&initial.Eye.Z>0&&Math.Abs(initial.Eye.X)<2,"heading damped");
var done=Step(turn,input with{Speed=20,Heading=MathF.PI/2},3);Check(Math.Abs(done.Eye.X-(-7.90952f))<.003&&Math.Abs(done.Eye.Z)<.01,"turn browser parity");
var rear=Step(turn,input with{Speed=20,Heading=MathF.PI/2,LookBack=true},2);Check(rear.Eye.X>7,"rear look");
Check(Step(turn,input with{Speed=20,Heading=MathF.PI/2},2).Eye.X<-7,"recenter");
var wrap=new DynamicDrivingCamera();wrap.Step(input with{Heading=MathF.PI-.01f},1f/60);var w=wrap.Step(input with{Heading=-MathF.PI+.01f},1f/60);
Check(w.Eye.Z<-7&&Math.Abs(w.Eye.X)<.3,"shortest angle");
var hill=Step(new DynamicDrivingCamera(),input with{Speed=20},3,terrain:(x,z,y)=>z<-6?3:0);
Check(Math.Abs(hill.Eye.Y-3.5430585f)<.003&&hill.Focus.Y>rest.Focus.Y+.2,"terrain browser parity");
var arm=new DynamicDrivingCamera();var hit=arm.Step(input,1f/60,clip:(from,to,radius)=>.25f);Check(hit.Arm==.25f&&hit.Eye.Z<2.5f,"collision immediate");
Check(arm.Step(input,1f/60,clip:(from,to,radius)=>1).Arm<.4f,"collision recovers gradually");Check(Step(arm,input,2).Arm>.999f,"fully recovered");
foreach(var mode in Enum.GetValues<DrivingCameraView>()){var v=new DynamicDrivingCamera().Step(input with{Mode=mode},1f/60);Check(float.IsFinite(v.Fov+v.Eye.Y),"finite "+mode);Check(v.BodyVisible==(mode!=DrivingCameraView.Driver&&mode!=DrivingCameraView.Bumper),"mesh visibility "+mode);}
var a60=Step(new DynamicDrivingCamera(),input with{Speed=30,BoostActive=true},1,60);var a120=Step(new DynamicDrivingCamera(),input with{Speed=30,BoostActive=true},1,120);
Check(Math.Abs(a60.Pullback-a120.Pullback)<.03&&Math.Abs(a60.Fov-a120.Fov)<.05,"frame rate");
Console.WriteLine($"PASS dynamic camera: rest {rest.Eye}; fast {fast.Fov:F2}°; peak {peak:F3} sustain {sustain.Pullback:F3}; hill {hill.Eye.Y:F3}; independent camera matches browser sample");
