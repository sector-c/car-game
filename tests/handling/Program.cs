using System;

// Minimal adapter for the Godot-facing state. The actual solver and vehicle profile
// are compiled from their production files by the test project.
public enum Surface { Tarmac, Tarmac2, Gravel, Gravel2, Dirt, Dirt2, Snow, Snow2, Water, Water2, Wet, Wet2 }
public struct HandlingInput
{
    public float Gas, Brake, Steer, WallPush;
    public bool Handbrake, Airborne;
    public int ManualGear;
}
public sealed class CarTuning
{
    public float WallLoss = 1.5f;
}
public sealed class HandlingModel
{
    public CarTuning Car = new();
    public float Speed, Slide, VisibleSlide, Heading, Turn, Steer, Power, Rpm;
    public int Gear;
    public static float ToRadians(float angle) => angle * (MathF.Tau / 65536);
    public static float FromRadians(float radians) => radians * (65536 / MathF.Tau);
}

public static class Program
{
    private static void Check(bool condition, string message)
    {
        if (!condition) throw new Exception(message);
    }

    public static void Main()
    {
        var spec = SimulationVehicleSpec.Beetle20;
        Check(Math.Abs(spec.EngineTorque(2500) - 173) < .01f, "Torque curve peak");
        Check(Math.Abs(spec.EngineTorque(5200) * 5200 * MathF.Tau / 60 - 86005) < 10, "Rated power");
        var contact = new[] { true, true, true, true };
        foreach (var surface in new[] { Surface.Tarmac, Surface.Gravel })
        {
            var surfaces = new[] { (int)surface, (int)surface, (int)surface, (int)surface };
            var model = new HandlingModel();
            var sim = new TyreSimulation(spec);
            float time100 = 0;
            int previousGear = 1;
            for (int frame = 1; frame <= 5400; frame++)
            {
                sim.Step(model, new HandlingInput { Gas = 1 }, contact, surfaces);
                Check(float.IsFinite(model.Speed + model.Rpm + model.Heading + model.Slide), "Non-finite state");
                Check(Math.Abs(model.Heading) < .01f && Math.Abs(model.Slide) < .01f, "Straight-line drift");
                if (model.Gear != previousGear)
                {
                    Console.WriteLine($"{surface} gear {model.Gear} at {model.Speed * 3.6f:F1} km/h, {frame / 60f:F2} s");
                    previousGear = model.Gear;
                }
                if (time100 == 0 && model.Speed >= 100 / 3.6f) time100 = frame / 60f;
            }
            Check(time100 > 8 && time100 < 13, "Acceleration outside sanity range");
            Check(model.Gear == 5 && model.Speed * 3.6f > 175 && model.Speed * 3.6f < 200, "Top-speed sanity");
            Console.WriteLine($"{surface} 0-100 {time100:F2} s, 90 s speed {model.Speed * 3.6f:F2} km/h");

            // Repeat the launch and brake at the first frame reaching 100 km/h.
            sim = new TyreSimulation(spec);
            model = new HandlingModel();
            for (int frame = 0; frame < 1800 && model.Speed < 100 / 3.6f; frame++)
                sim.Step(model, new HandlingInput { Gas = 1 }, contact, surfaces);
            Check(model.Speed >= 100 / 3.6f, "Could not reach braking start speed");
            float distance = 0;
            int stopFrame = 0;
            while (model.Speed > .08f && stopFrame++ < 1800)
            {
                sim.Step(model, new HandlingInput { Brake = 1 }, contact, surfaces);
                distance += model.Speed / 60;
            }
            Check(model.Speed <= .08f && distance > 25 && distance < 70, "Braking sanity");
            Console.WriteLine($"{surface} 100-0 {stopFrame / 60f:F2} s, {distance:F2} m");

            float[] headings = new float[2];
            for (int side = 0; side < 2; side++)
            {
                sim = new TyreSimulation(spec);
                model = new HandlingModel { Speed = 20 };
                for (int frame = 0; frame < 120; frame++)
                {
                    sim.Step(model, new HandlingInput { Gas = .3f, Steer = frame < 60 ? (side == 0 ? -.4f : .4f) : 0 }, contact, surfaces);
                    Check(float.IsFinite(model.Speed + model.Slide + model.Heading), "Non-finite cornering state");
                }
                headings[side] = model.Heading;
            }
            Check(headings[0] < 0 && headings[1] > 0, "Steering direction");
            Check(Math.Abs(headings[0] + headings[1]) < 3, "Steering symmetry");
        }
    }
}
