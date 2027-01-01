using System;

public enum Surface { Tarmac,Tarmac2,Gravel,Gravel2,Water,Water2,Dirt,Dirt2,Tunnel,Tunnel2,Snow,Snow2,Wet,Wet2 }
public class CarTuning { public float WallLoss=1.5f; }
public struct HandlingInput { public float Gas,Brake,Steer,WallPush; public bool Handbrake; public int ManualGear; }
public class HandlingModel {
    public CarTuning Car = new();
    public float Speed,Slide,VisibleSlide,Heading,Turn,Steer,Power,Rpm;
    public int Gear;
    public static float ToRadians(float angle)=>angle*MathF.Tau/65536;
    public static float FromRadians(float radians)=>radians*65536/MathF.Tau;
}
public static class Program {
    static void Require(bool ok,string name){if(!ok)throw new Exception(name);}
    static bool[] all={true,true,true,true};
    static int[] dry={0,0,0,0};
    static void Run(DriverSfSimulation s,HandlingModel m,HandlingInput i,int ticks,bool[]? contacts=null,int[]? surfaces=null){
        for(int t=0;t<ticks;t++){
            s.Step(m,i,contacts??all,surfaces??dry);
            Require(float.IsFinite(m.Speed+m.Heading+m.Slide+m.Rpm+s.YawRate),"nonfinite state");
            for(int w=0;w<4;w++)Require(float.IsFinite(s.Omega[w])&&s.NormalLoad[w]>=0,"invalid wheel state");
        }
    }
    static void Main(){
        foreach(var p in new[]{DriverSfSpec.Muscle,DriverSfSpec.Compact,DriverSfSpec.Sports}){
            var s=new DriverSfSimulation(p);var m=new HandlingModel();
            Run(s,m,new HandlingInput(),120);
            Require(m.Speed<.1f,"stationary creep");
            Run(s,m,new HandlingInput{Gas=1},600);
            Console.WriteLine($"{p.Label}: after ten seconds {m.Speed*3.6f:F1} km/h, gear {m.Gear}, {m.Rpm:F0} RPM");
            Require(m.Speed>20&&m.Speed<p.SpeedLimit*1.15,"launch and speed governor");
            Require(Math.Abs(m.Heading)<.1f,"straight symmetry");
            var before=m.Speed;
            Run(s,m,new HandlingInput{Brake=1},180);
            Require(m.Speed<before*.8,"braking");
            Run(s,m,new HandlingInput{Brake=1},600);
            Require(m.Speed<.15f,"full stop");
            var snowModel=new HandlingModel();var snowSim=new DriverSfSimulation(p);
            Run(snowSim,snowModel,new HandlingInput{Gas=1},180,all,new[]{10,10,10,10});
            var dryModel=new HandlingModel();var drySim=new DriverSfSimulation(p);
            Run(drySim,dryModel,new HandlingInput{Gas=1},180);
            Require(snowModel.Speed<dryModel.Speed,"snow reduces grip");
            var replayModel=new HandlingModel();var replaySim=new DriverSfSimulation(p);
            Run(replaySim,replayModel,new HandlingInput{Gas=1},180);
            Require(replayModel.Speed==dryModel.Speed && replayModel.Heading==dryModel.Heading,"repeatable replay");
            float load=0;for(int j=0;j<4;j++) load+=drySim.NormalLoad[j];
            Require(Math.Abs(load-p.Mass*17)<1,"total normal load");
            var f=new DriverSfSimulation(p);var n=new HandlingModel();
            Run(f,n,new HandlingInput{Gas=1},120,new[]{false,false,false,false});
            Require(n.Speed<.01f,"airborne traction");Require(f.Omega[0]!=f.Omega[2]||p.FrontDrive==.5f,"driven wheels distinguishable");
            f=new DriverSfSimulation(p);n=new HandlingModel();f.Reverse=true;
            Run(f,n,new HandlingInput{Gas=.5f},60);
            Require(n.Speed>.5f&&MathF.Abs(HandlingModel.ToRadians(n.Heading))>2,"reverse from rest");
            float[] yaw=new float[2];
            for(int side=0;side<2;side++){
                f=new DriverSfSimulation(p);n=new HandlingModel();
                Run(f,n,new HandlingInput{Gas=.7f},240);
                Run(f,n,new HandlingInput{Gas=.3f,Steer=side==0 ? .4f : -.4f},90);
                yaw[side]=f.YawRate;
            }
            Require(yaw[0]>0&&yaw[1]<0&&Math.Abs(yaw[0]+yaw[1])<.02,"mirrored steering");
        }
        Console.WriteLine("Driver SF candidate regression checks passed.");
    }
}
