using System;
using System.Threading.Tasks;
using Godot;

public partial class DriverSfSceneCheck : Node
{
    async Task Ticks(int count)
    {
        for (int i=0; i<count; i++) await ToSignal(GetTree(), SceneTree.SignalName.PhysicsFrame);
    }
    static void Need(bool ok,string label) {
        if (!ok) throw new Exception(label);
        GD.Print("ok " + label);
    }
    public override async void _Ready()
    {
        try {
            var demo=GD.Load<PackedScene>("res://demo/demo.tscn").Instantiate<Demo>();
            AddChild(demo);
            var car=demo.Car;
            await Ticks(30);
            Need(car.DriverSfModel != null && !car.IsAirborne,"default candidate on the road");
            car.GetNode("Player").Free();
            foreach (bool advanced in new[]{true,false})
            foreach (var profile in new[]{DriverSfSpec.Muscle,DriverSfSpec.Compact,DriverSfSpec.Sports})
            {
                car.DriverSfVehicle=profile;
                car.DriverSfAdvanced=advanced;
                car.Gas=car.Steer=car.Brake=0;
                car.Place(new Transform3D(Basis.Identity,new Vector3(4,0,70)));
                await Ticks(30);
                car.Gas=1;
                await Ticks(240);
                Need(car.SpeedMs>15 && car.Position.Z < 45 && Math.Abs(car.Position.X-4)<.05, (advanced?"V2 ":"V1 ")+profile.Label+" actual motion");
                Need(car.DriverSfModel!.Omega[0]!=car.DriverSfModel.Omega[2],"independent wheel spin");
                car.Steer=.35f;car.Gas=.3f;
                await Ticks(60);
                Need(car.Position.X>4.1f,"right steering");
                car.Steer=car.Gas=0;car.Brake=1;
                await Ticks(600);
                Need(car.SpeedMs<.2f,"braking to stop");
            }
            GD.Print("DRVSF integrated scene checks passed.");
            GetTree().Quit(0);
        } catch(Exception e) { GD.PrintErr(e); GetTree().Quit(1); }
    }
}
