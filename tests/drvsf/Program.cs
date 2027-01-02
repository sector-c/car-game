using System;

public enum Surface { Tarmac,Tarmac2,Gravel,Gravel2,Water,Water2,Dirt,Dirt2,Tunnel,Tunnel2,Snow,Snow2,Wet,Wet2 }
public class CarTuning { public float WallLoss=1.5f; }
public struct HandlingInput { public float Gas,Brake,Steer,WallPush; public bool Handbrake,Boost; public int ManualGear; }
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
    static void Main(string[] args){
        for(int size=0;size<4;size++){
            var b=new DriverSfBoost();b.Configure(size,0);
            float duration=0;
            do {b.Step(true,true,1f/60);if(b.Active)duration+=1f/60;}while(b.Active);
            Require(Math.Abs(duration-b.Capacity/new float[]{60,38,32,28}[size])<.05,"source boost duration");
            for(int n=0;n<1200;n++)b.Step(true,true,1f/60);
            Require(!b.Active&&Math.Abs(b.Points-b.Capacity)<.01,"held button does not automatically boost after depletion");
            b.Step(false,true,1f/60);b.Step(true,true,1f/60);
            Require(b.Active,"released button can rearm");
        }
        var bs=new DriverSfSimulation(DriverSfSpec.Muscle);var bm=new HandlingModel();
        var ns=new DriverSfSimulation(DriverSfSpec.Muscle);var nm=new HandlingModel();
        Run(bs,bm,new HandlingInput{Gas=1},180);Run(ns,nm,new HandlingInput{Gas=1},180);
        Run(bs,bm,new HandlingInput{Gas=1,Boost=true},60);Run(ns,nm,new HandlingInput{Gas=1},60);
        Require(bm.Speed>nm.Speed,"boost accelerates");
        Require(ns.Boost.Points==100,"normal driving cannot spend boost");
        Console.WriteLine($"Boost candidate: {bm.Speed*3.6f:F2} versus {nm.Speed*3.6f:F2} km/h");
        // Source governor is now an explicit reference option, not a mandatory limit.
        foreach(var profileKey in new[]{"tabi","hibari"}){
            var p=DriverSfRoster.Get(profileKey);
            var road=new DriverSfSimulation(p){Advanced=true};
            var governed=new DriverSfSimulation(p){Advanced=true,UseArcadeGovernor=true};
            var rm=new HandlingModel();var gm=new HandlingModel();
            Run(road,rm,new HandlingInput{Gas=1},3600);
            Run(governed,gm,new HandlingInput{Gas=1},3600);
            Require(!road.UseArcadeGovernor && rm.Speed>p.SpeedLimit && gm.Speed<p.SpeedLimit,"opt-in road speed governor");
        }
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
        foreach(var p in new[]{DriverSfSpec.Muscle,DriverSfSpec.Compact,DriverSfSpec.Sports}){
            float[] level={0,0,0,0};
            var ride=new DriverSfRide(p);
            for(int j=0;j<120;j++)ride.Step(level,0,0);
            Require(Math.Abs(ride.Height)<.001f && Math.Abs(ride.Pitch)<.001f && Math.Abs(ride.Roll)<.001f,"stationary ride equilibrium");
            Require(Math.Abs(ride.Load.Sum()-p.Mass*17)<1,"static weight conserved");
            for(int j=0;j<120;j++)ride.Step(level,.6f,0);
            Require(ride.Pitch>0 && ride.Load[2]+ride.Load[3]>ride.Load[0]+ride.Load[1]-4000,"acceleration pitch and load transfer");
            var fresh=new DriverSfRide(p);for(int j=0;j<120;j++)fresh.Step(level,0,.6f);
            Require(fresh.Roll<0 && fresh.Load[0]+fresh.Load[2]>fresh.Load[1]+fresh.Load[3],"outside load transfer");
            ride=new DriverSfRide(p,.7f);
            float peak=0;bool airborne=false;
            for(int j=0;j<240;j++){ride.Step(level,0,0);peak=Math.Max(peak,ride.Load.Max());airborne|=!ride.Contact.Any(x=>x);}
            Require(airborne&&peak>p.Mass*17/4&&Math.Abs(ride.Height)<.03f,"airborne landing and settle");
            ride=new DriverSfRide(p);
            for(int j=0;j<15;j++)ride.Step(new[]{.12f,0,0,0},0,0);
            Require(ride.Roll>0 && ride.Pitch>0,"single front-left bump");
            var sim=new DriverSfSimulation(p){Advanced=true};var model=new HandlingModel();
            ride=new DriverSfRide(p);
            void Tick(HandlingInput i){ride.Step(level,sim.LongitudinalG,sim.LateralG);sim.Step(model,i,ride.Contact,dry,1f/60f,ride.Load);Require(float.IsFinite(model.Speed+model.Slide+ride.Height),"finite coupled state");}
            for(int j=0;j<600;j++)Tick(new HandlingInput{Gas=1});
            Console.WriteLine($"V2 {p.Label} 10s {model.Speed*3.6:F1} km/h");
            Require(model.Speed>20&&Math.Abs(model.Heading)<.1f,"V2 launch and straight symmetry");
            sim=new DriverSfSimulation(p){Advanced=true};model=new HandlingModel();ride=new DriverSfRide(p);
            for(int j=0;j<900 && model.Speed<20;j++)Tick(new HandlingInput{Gas=.8f});
            float entry=model.Speed,entryHeading=model.Heading;
            for(int j=0;j<36;j++)Tick(new HandlingInput{Gas=.75f,Steer=1,Handbrake=true});
            var peakSlip=Math.Abs(HandlingModel.ToRadians(model.Slide));
            float rotation=Math.Abs(HandlingModel.ToRadians(model.Heading+model.Slide-entryHeading))*180/MathF.PI;
            for(int j=0;j<36;j++)Tick(new HandlingInput{Gas=.6f,Steer=1});
            float followRotation=Math.Abs(HandlingModel.ToRadians(model.Heading+model.Slide-entryHeading))*180/MathF.PI;
            for(int j=0;j<72;j++)Tick(new HandlingInput{Gas=.4f,Steer=-.6f});
            for(int j=0;j<360;j++)Tick(new HandlingInput{Gas=.15f,Steer=0});
            Console.WriteLine($"V2 {p.Label} flick entry {entry*3.6:F1} km/h rotation {rotation:F1}° follow {followRotation:F1}° slip {peakSlip*180/MathF.PI:F1}° final {Math.Abs(HandlingModel.ToRadians(model.Slide))*180/MathF.PI:F1}°");
            Require(Math.Abs(HandlingModel.ToRadians(model.Slide))<.25f,"V2 recovery after countersteer");
            for(int j=0;j<600;j++)Tick(new HandlingInput{Brake=1});
            Require(model.Speed<.2f,"V2 stop");
        }
        foreach(string key in DriverSfRoster.Keys){
            var p=DriverSfRoster.Get(key);var m=new HandlingModel();
            var a=new DriverSfSimulation(p){Advanced=true};var ride=new DriverSfRide(p);
            float[] roads={0,0,0,0};
            for(int j=0;j<600;j++){ride.Step(roads,a.LongitudinalG,a.LateralG);a.Step(m,new HandlingInput{Gas=1},ride.Contact,dry,1f/60f,ride.Load);}
            Console.WriteLine($"{key}: {m.Speed*3.6:F1} km/h after 10s");
            Require(float.IsFinite(m.Speed+ride.Height) && m.Speed>8 && m.Speed<p.SpeedLimit*1.1f && Math.Abs(m.Heading)<.1f,"roster accelerating "+key);
            for(int j=0;j<600;j++){ride.Step(roads,a.LongitudinalG,a.LateralG);a.Step(m,new HandlingInput{Brake=1},ride.Contact,dry,1f/60f,ride.Load);}
            Require(m.Speed<.2f,"roster brakes to stop "+key);
        }
        if(args.Length>0) {
            var p=System.Text.Json.JsonSerializer.Deserialize<DriverSfSpec>(System.IO.File.ReadAllText(args[0]))!;
            var model=new HandlingModel();var sim=new DriverSfSimulation(p){Advanced=true};var ride=new DriverSfRide(p);float[] roads={0,0,0,0};
            for(int j=0;j<600;j++){ride.Step(roads,sim.LongitudinalG,sim.LateralG);sim.Step(model,new HandlingInput{Gas=1},ride.Contact,dry,1f/60f,ride.Load);}
            Require(float.IsFinite(model.Speed) && model.Speed>8 && Math.Abs(model.Heading)<.1f,"generated profile moves");
            Console.WriteLine($"Generated {p.Label} {model.Speed*3.6:F1} km/h in 10s");
        }
        Console.WriteLine("Driver SF candidate regression checks passed.");
    }
}
