using System;

/// <summary>What the driver and the world do to the car during one tick.</summary>
public struct HandlingInput
{
    /// <summary>-1 is full left, 1 is full right.</summary>
    public float Steer;
    public float Gas;
    public float Brake;
    public bool Handbrake;
    /// <summary>0 for automatic, otherwise 1 to 4.</summary>
    public int ManualGear;
    /// <summary>Front and rear surface numbers on the left side, then on the right side.</summary>
    public int FrontLeft, FrontRight, RearLeft, RearRight;
    public bool Airborne;
    /// <summary>How far a wall or another car pushed the car this tick, in meters.</summary>
    public float WallPush, CarPush;
}

/// <summary>
/// The arcade handling model. It never touches the scene, so it can also drive AI cars or replays.
/// Call Step once per tick, 60 times a second. docs/srally2/handling.md explains the ideas.
/// </summary>
public sealed class HandlingModel
{
    public const float MaxRpm = 9000;
    private const float KmhToMs = 0.278f;

    public readonly CarTuning Car;

    /// <summary>In m/s.</summary>
    public float Speed;
    public float Rpm;
    /// <summary>0 is neutral, which the car only uses in the air.</summary>
    public int Gear;
    /// <summary>Direction of travel. Turning right increases it.</summary>
    public float Heading;
    /// <summary>The slide angle the car is moving toward.</summary>
    public float Slide;
    /// <summary>The slide angle to draw, on top of Heading.</summary>
    public float VisibleSlide;
    public float SlideTurn;
    public float Steer;
    /// <summary>The gas pedal as the handling feels it. It lags more in higher gears.</summary>
    public float Power;
    /// <summary>How much Heading changed this tick.</summary>
    public float Turn;
    /// <summary>Revs above what the wheels need. It costs speed until it drains.</summary>
    public float Wheelspin;
    private float _slideShare;

    public HandlingModel(CarTuning car) => Car = car;

    /// <summary>Converts a heading or slide angle to radians.</summary>
    public static float ToRadians(float angle) => angle * (MathF.Tau / 65536);

    public static float FromRadians(float radians) => radians * (65536 / MathF.Tau);

    /// <summary>Skips the handling and just goes that way at that speed, for a car on rails. Radians and m/s.</summary>
    public void Follow(float heading, float body, float speed)
    {
        float was = Heading, share = speed / (KmhToMs * Car.TopSpeed) * 4;
        (Heading, Speed, Power) = (FromRadians(heading), speed, 1);
        Turn = Heading - was;
        Slide = VisibleSlide = FromRadians(body - heading);
        Gear = Math.Clamp(1 + (int)share, 1, 4);
        Rpm = 4500 + 4000 * (share % 1);
    }

    public void Step(in HandlingInput input)
    {
        float steer = Math.Clamp(input.Steer, -1, 1);
        float gas = Math.Clamp(input.Gas, 0, 1);
        float brake = Math.Clamp(input.Brake, 0, 1);
        float vmax = KmhToMs * Car.TopSpeed;
        float v = Speed / vmax;

        // The surface comes from the wheels on the outside of the slide.
        bool left = Slide > 0;
        SurfaceTuning front = Car.Surfaces[left ? input.FrontLeft : input.FrontRight];
        SurfaceTuning rear = Car.Surfaces[left ? input.RearLeft : input.RearRight];

        if (Gear == 0)
        {
            Power += (1 - Power) * Car.GasFollow[0];
        }
        else
        {
            Power += (gas - Power) * Car.GasFollow[Gear];
            Power += (gas - Power) * brake * 0.2f;
        }
        VisibleSlide += (Slide - VisibleSlide) * Car.BodyFollow;
        SlideTurn += (Slide - VisibleSlide) * Car.SlideTurnFollow;

        if (v < 0.1f) steer *= 10 * v;
        if (v < 0.45f)
        {
            Heading += Slide * 0.005f;
            Slide *= 0.995f;
        }
        Steer += (steer - Steer) * (1 - _slideShare);

        float scrubbed = UpdateTurn(steer, gas, v, front, rear, input);
        if (input.Airborne)
        {
            steer *= 0.1f;
            brake = 0;
        }
        UpdateSlide(steer, gas, brake, v, rear);

        float loss = 0;
        if (!input.Airborne)
        {
            loss = Math.Abs(steer) * Car.SteerLoss
                + scrubbed * Car.LostTurnLoss
                + Math.Abs(Slide) * Car.SlideLoss
                + input.WallPush * Car.WallLoss
                + input.CarPush * Car.CarLoss
                + (input.Handbrake ? Car.HandbrakeLoss : 0)
                + brake * (input.ManualGear == 0 ? Car.BrakeAutomatic : Car.BrakeManual)
                + Wheelspin * 1e-5f
                + Math.Max(front.Drag, rear.Drag);
        }
        UpdateSpeed(gas, loss, v, vmax, rear, input);

        // Keep the heading small so it stays precise in a long race.
        if (Math.Abs(Heading) > 65536) Heading -= MathF.Truncate(Heading / 65536) * 65536;
    }

    /// <summary>Turns the car. Returns the share of the wanted turn that was lost, 0 to 1.</summary>
    private float UpdateTurn(float steer, float gas, float v, SurfaceTuning front,
        SurfaceTuning rear, in HandlingInput input)
    {
        float hand = 0;
        // The handbrake only helps while steering the way the car already slides.
        if (input.Handbrake && Slide >= 0 == steer >= 0)
        {
            hand = Steer * rear.HandbrakeTurn * (1 - v);
            if (Car.GasWeakensHandbrake) hand *= 1 - Power;
            if (v < 0.1f) hand *= v;
        }
        float grip = Steer * front.Turn;
        float want = grip * ((1 - Power) * Car.TurnOffGas + (1 - v) * Car.TurnLowSpeed + Car.TurnBase)
            + SlideTurn * rear.SlideTurn + hand;
        float limit = Car.TurnLimit * (1 - v) / (want * v * gas + 1e-5f);
        Turn = MathF.CopySign(Math.Min(Math.Abs(limit), Math.Abs(want)), want);
        if (input.Airborne) Turn = 0;
        Heading += Turn;
        return want == 0 ? 0 : 1 - Math.Abs(Turn) / Math.Abs(want);
    }

    private void UpdateSlide(float steer, float gas, float brake, float v, SurfaceTuning rear)
    {
        float push = steer * Math.Abs(steer);
        if (Gear != 0) Slide += push * rear.SlideBuild * 0.9f;
        Slide += push * Car.BrakeSlide * brake;

        float recovery = Car.SlideRecovery;
        if (Math.Abs(Slide) >= rear.SlideFloor * 10) recovery *= 1 - rear.SlideHold * Power;
        float resisted = Math.Abs(recovery) * v * (1 + gas);
        if (resisted > 0) recovery = Math.Min(recovery, Car.SlideRecoveryLimit / resisted);
        Slide = Slide >= 0 ? Math.Max(Slide - recovery, 0) : Math.Min(Slide + recovery, 0);
        Slide = Math.Clamp(Slide, -Car.MaxSlide, Car.MaxSlide);
        _slideShare = Math.Abs(Slide) / Car.MaxSlide;
    }

    private void UpdateSpeed(float gas, float loss, float v, float vmax, SurfaceTuning rear,
        in HandlingInput input)
    {
        int gear = Math.Clamp(input.ManualGear, 0, 4);
        if (gear == 0)
        {
            gear = 1;
            while (gear < 4 && v >= Car.GearReach[gear] * Car.ShiftPoint) gear++;
        }
        if (input.Airborne) gear = 0;

        float reach = Car.GearReach[gear] * vmax;
        if (gear != 0 && gear != Gear)
            Wheelspin = Math.Clamp(Rpm - Speed / reach * MaxRpm, 0, MaxRpm);

        Speed -= loss;
        float roadRpm = gear == 0 ? Rpm : Speed / reach * MaxRpm;
        float wantedRpm = 500 + 8000 * gas;
        float[] inertia = wantedRpm > roadRpm ? Car.SpeedUpInertia : Car.SlowDownInertia;
        Rpm = roadRpm + (wantedRpm - roadRpm) / inertia[gear];
        if (gear != 0) Speed += (reach * Rpm / MaxRpm - Speed) * 0.5f;
        Speed = Math.Max(Speed, 0);
        Rpm = Math.Max(Rpm, 0);

        Wheelspin = gear == 0 ? 0
            : Math.Max(Wheelspin - MaxRpm / (Wheelspin * gas * rear.Wheelspin[gear] + 1), 0);
        Gear = gear;
    }
}
