using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading.Tasks;
using Godot;

/// <summary>
/// godot --headless --path godot res://tests/check.tscn
/// Compares the port with drives recorded from docs/srally2/handling_model.py, then drives the
/// real car node around the demo area.
/// </summary>
public partial class Check : Node
{
    private int _failures;

    public override async void _Ready()
    {
        try
        {
            CompareDrives();
            CompareContacts();
            await DriveScene();
        }
        catch (Exception error)
        {
            GD.PrintErr(error);
            _failures++;
        }
        GD.Print(_failures == 0 ? "All checks passed." : $"{_failures} checks failed.");
        GetTree().Quit(_failures == 0 ? 0 : 1);
    }

    private void Expect(bool ok, string what)
    {
        GD.Print($"{(ok ? "ok  " : "FAIL")} {what}");
        if (!ok) _failures++;
    }

    private void CompareDrives()
    {
        string[] lines = FileAccess.GetFileAsString("res://tests/drives.txt").Split('\n', StringSplitOptions.RemoveEmptyEntries);
        string[] names = lines[0].Split(',').Skip(14).ToArray();
        var worst = new float[names.Length];
        HandlingModel model = null!;
        foreach (string line in lines.Skip(1))
        {
            string[] c = line.Split(',');
            float F(int i) => float.Parse(c[i], CultureInfo.InvariantCulture);
            int I(int i) => int.Parse(c[i], CultureInfo.InvariantCulture);
            if (c[1] == "0") model = new HandlingModel(GD.Load<CarTuning>($"res://addons/slide_car/tuning/{c[0]}.tres"));
            model.Step(new HandlingInput
            {
                Steer = F(2), Gas = F(3), Brake = F(4), Handbrake = c[5] == "1", ManualGear = I(6),
                FrontLeft = I(7), FrontRight = I(8), RearLeft = I(9), RearRight = I(10),
                Airborne = c[11] == "1", WallPush = F(12), CarPush = F(13),
            });
            float[] got =
            {
                model.Speed, model.Rpm, model.Gear, model.Heading, model.Slide, model.VisibleSlide,
                model.Steer, model.Power, model.Turn, model.Wheelspin,
            };
            for (int i = 0; i < got.Length; i++)
            {
                // The Python model only lifts negative revs back to zero on the next tick.
                float want = names[i] == "rpm" ? Math.Max(F(14 + i), 0) : F(14 + i);
                float gap = Math.Abs(got[i] - want);
                if (names[i] == "heading") gap = Math.Abs(Mathf.Wrap(got[i] - want, -32768, 32768));
                worst[i] = Math.Max(worst[i], gap);
            }
        }
        string gaps = string.Join(", ", names.Select((n, i) => $"{n} {worst[i]:g2}"));
        Expect(worst.All(x => x < 0.5f) && worst[0] < 0.001f, $"{lines.Length - 1} ticks match. Largest gaps: {gaps}");
    }

    private void CompareContacts()
    {
        string[] lines = FileAccess.GetFileAsString("res://tests/contacts.txt").Split('\n', StringSplitOptions.RemoveEmptyEntries);
        float worst = 0;
        int wrong = 0;
        foreach (string line in lines.Skip(1))
        {
            float[] v = line.Split(',').Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray();
            Vector3 V(int i) => new(v[i], v[i + 1], v[i + 2]);
            // The arcade game's yaw, pitch and roll turn the other way from Godot's.
            Transform3D Box(int i) => new(Basis.FromEuler(new Vector3(-v[i + 4], -v[i + 3], -v[i + 5])), V(i));
            Vector3? push = CarContact.Overlap(Box(0), V(6), Box(9), V(15));
            if (push.HasValue != v.Length > 18) wrong++;
            else if (push is Vector3 got) worst = Math.Max(worst, got.DistanceTo(V(18)));
        }
        Expect(wrong == 0 && worst < 0.001f, $"{lines.Length - 1} car overlaps match. Largest gap: {worst:g2} m");
    }

    private async Task Ticks(int count, Action<int>? each = null)
    {
        for (int i = 0; i < count; i++)
        {
            each?.Invoke(i);
            await ToSignal(GetTree(), SceneTree.SignalName.PhysicsFrame);
        }
    }

    private async Task DriveScene()
    {
        var demo = GD.Load<PackedScene>("res://demo/demo.tscn").Instantiate<Demo>();
        AddChild(demo);
        SlideCar car = demo.Car;
        await Ticks(5);
        Input.ParseInputEvent(new InputEventKey { PhysicalKeycode = Key.W, Pressed = true });
        Input.ParseInputEvent(new InputEventKey { PhysicalKeycode = Key.D, Pressed = true });
        await Ticks(30);
        Expect(car.SpeedMs > 5 && car.Steer == 1, "the W and D keys drive the car");
        car.GetNode("Player").Free();
        async Task Start(float x, float z, float degrees = 0)
        {
            car.Steer = car.Gas = car.Brake = 0;
            car.Handbrake = false;
            car.Place(new Transform3D(new Basis(Vector3.Up, -Mathf.DegToRad(degrees)), new Vector3(x, 0, z)));
            await Ticks(30);
        }

        await Start(0, 80);
        Expect(Math.Abs(car.Position.Y) < 0.01f && !car.IsAirborne, $"rests on the road, height {car.Position.Y:0.000}");
        Camera3D camera = GetViewport().GetCamera3D();
        Vector3 eye = car.ToLocal(camera.GlobalPosition);
        Expect(Math.Abs(eye.X) < 0.01f && Math.Abs(eye.Z - 4.94f) < 0.03f && Math.Abs(eye.Y - 2.16f) < 0.03f && Math.Abs(camera.GlobalRotationDegrees.X + 5) < 0.1f,
            $"the camera sits {eye.Z:0.00} m behind and {eye.Y:0.00} m up, and looks {-camera.GlobalRotationDegrees.X:0.0} degrees down");
        car.Gas = 1;
        int hundred = -1;
        await Ticks(200, i => { if (hundred < 0 && car.SpeedMs * 3.6f >= 100) hundred = i; });
        Expect(hundred is > 90 and < 115, $"0-100 km/h in {hundred / 60f:0.00} s");
        Expect(Math.Abs(car.Position.X) < 0.01f && car.Position.Z < 0, "drives straight along -Z");
        Expect(Math.Abs(car.WheelTravel(0)) < 0.02f, "suspension stays level on flat road");

        await Start(60, 80);
        car.Gas = 1;
        await Ticks(150);
        float speed = car.SpeedMs;
        car.Steer = 1;
        await Ticks(60);
        Expect(car.WheelSurface(2) == Surface.Gravel, "reads the surface under the wheels");
        Expect(car.SlideAngle > 0.6f, $"full lock on gravel slides {Mathf.RadToDeg(car.SlideAngle):0} degrees");
        Expect(car.Position.X > 61 && (-car.GlobalBasis.Z).X > 0.2f, "steering right goes right");
        Vector3 nose = -car.GetNode<Node3D>("Body").GlobalBasis.Z;
        Expect(nose.X > (-car.GlobalBasis.Z).X, "the nose points further into the turn than the travel direction");
        Expect(car.WheelTravel(0) > car.WheelTravel(1), "the car leans on its outer wheels");
        Expect(car.SpeedMs > speed, "a slide costs almost no speed with the gas held");
        car.Steer = 0;
        await Ticks(20);
        float held = car.SlideAngle;
        car.Gas = 0;
        await Ticks(180);
        Expect(held > 0.6f && car.SlideAngle < 0.2f, "the gas holds the slide and lifting off ends it");

        await Start(15, -120);
        car.Gas = 1;
        int air = 0;
        float top = 0, airHeading = 0, landHeading = 0;
        await Ticks(240, _ =>
        {
            car.Steer = car.IsAirborne ? 1 : 0;
            if (!car.IsAirborne) return;
            if (air++ == 0) airHeading = car.Model.Heading;
            landHeading = car.Model.Heading;
            top = Math.Max(top, car.Position.Y);
        });
        Expect(air > 20, $"jumps for {air / 60f:0.00} s, {top:0.00} m high");
        Expect(airHeading == landHeading, "cannot steer in the air");
        Expect(Math.Abs(car.Position.Y) < 0.05f, "lands and settles");

        foreach (int degrees in new[] { 10, 40, 90 })
        {
            await Start(-60, 80);
            car.Gas = 1;
            await Ticks(240);
            car.Model.Heading = HandlingModel.FromRadians(Mathf.DegToRad(-degrees));
            float before = 0, heading = car.Model.Heading;
            int touching = 0;
            await Ticks(900, i =>
            {
                float now = car.SpeedMs;
                if (touching == 0 && now < before) touching = i;
                if (touching == 0) before = now;
            });
            Expect(car.SpeedMs < before && car.Model.Heading == heading && car.Position.X > -90,
                $"wall at {degrees} degrees: {before * 3.6f:0} down to {car.SpeedMs * 3.6f:0} km/h, heading unchanged");
        }

        SlideCar other = demo.GetChildren().OfType<SlideCar>().First(c => c != car);
        async Task<float> Hit(string what, float x, float z, float degrees, float speed, float otherSpeed, int ticks = 180, float limit = 1)
        {
            other.Place(new Transform3D(Basis.Identity, new Vector3(-12, 0, 0)));
            await Start(-12 + x, z, degrees);
            car.Gas = other.Gas = 0;
            car.Model.Speed = speed / 3.6f;
            other.Model.Speed = otherSpeed / 3.6f;
            float heading = car.Model.Heading, otherHeading = other.Model.Heading, deepest = 0;
            int touching = 0;
            await Ticks(ticks, _ =>
            {
                if (car.Contact is not Vector3 push) return;
                touching++;
                deepest = Math.Max(deepest, push.Length());
            });
            GD.Print($"     {what}: touched {touching} ticks, {deepest:0.00} m deep, {speed:0} to {car.SpeedMs * 3.6f:0} km/h,"
                + $" other car {otherSpeed:0} to {other.SpeedMs * 3.6f:0} km/h and now {other.Position - new Vector3(-12, 0, 0)}");
            Expect(touching > 0 && car.Model.Heading == heading && other.Model.Heading == otherHeading,
                $"{what}: hits, and neither car turns");
            Expect(deepest < limit && Math.Abs(other.Position.Y) < 0.05f, $"{what}: the cars never sink far into each other");
            return other.Position.X + 12;
        }
        await Hit("rear end", 0, 8, 0, 120, 60, 60);
        Expect(car.Position.Z > other.Position.Z, "the car behind stays behind");
        await Hit("parked car", 0.3f, 20, 0, 60, 0);
        Expect(other.Position.Z < -0.5f, $"pushes a parked car {-other.Position.Z:0.0} m");
        await Hit("head on", 0.2f, -25, 180, 120, 120, limit: 2.5f);
        Expect(car.Position.X + 12 > 1 && other.Position.X + 12 < -1, "a fast head-on hit throws both cars sideways");
        float moved = await Hit("side swipe", -3, 0, 8, 100, 100);
        Expect(moved > 0.2f, $"a side swipe moves the other car {moved:0.0} m sideways");
    }
}
