using System;

/// <summary>Experimental planar four-contact model. SI units, positive yaw to the right.</summary>
public sealed class TyreSimulation
{
    public SimulationVehicleSpec Vehicle { get; }
    public float FrontDrive { get; }
    public float WheelAngle { get; private set; }
    public float YawRate { get; private set; }
    public float LongitudinalG => _longAccel / 9.81f;
    public float LateralG => _sideAccel / 9.81f;
    private float _longAccel, _sideAccel, _shiftTime;
    private int _gear = 1;
    private float _rpm;

    public TyreSimulation(SimulationVehicleSpec vehicle, float? frontDrive = null)
    {
        Vehicle = vehicle;
        FrontDrive = Math.Clamp(frontDrive ?? vehicle.FrontDrive, 0, 1);
        _rpm = vehicle.IdleRpm;
    }

    // Approximate clutch and automatic gearbox. Engine RPM follows the driven axle's speed.
    private float Drive(float fwd, float gas, float dt, int manualGear, bool grounded)
    {
        var v = Vehicle;
        float coupledRpm = v.CoupledRpm(fwd, _gear);
        int next = _gear;
        if (manualGear > 0) next = Math.Clamp(manualGear, 1, v.GearRatios.Length);
        else if (_shiftTime <= 0 && grounded && fwd >= 0)
        {
            if (coupledRpm >= v.ShiftRpm && _gear < v.GearRatios.Length) next++;
            else if (_gear > 1 && coupledRpm < 2100 &&
                v.CoupledRpm(fwd, _gear - 1) < v.ShiftRpm * .9f) next--;
        }
        if (next != _gear)
        {
            _gear = next;
            _shiftTime = v.ShiftSeconds;
            coupledRpm = v.CoupledRpm(fwd, _gear);
        }
        _shiftTime = MathF.Max(0, _shiftTime - dt);
        float launchRpm = v.IdleRpm + gas * (v.LaunchRpm - v.IdleRpm);
        _rpm = Math.Clamp(MathF.Max(coupledRpm, launchRpm), v.IdleRpm, v.RevLimit);
        if (_shiftTime > 0 || !grounded) return 0;
        float torque = gas * (coupledRpm >= v.RevLimit ? 0 : v.EngineTorque(_rpm));
        if (fwd > 1 && coupledRpm > v.IdleRpm)
            torque -= (1 - gas) * v.CoastTorque;
        return torque * v.GearRatios[_gear - 1] * v.FinalDrive * v.Efficiency / v.WheelRadius;
    }

    // Original normalized response curves. Angles in degrees. Curve shapes are independent; peak friction is set by the vehicle profile.
    private static readonly float[] Slip = { 0, 2, 5, 9, 15, 25, 45, 90 };
    private static readonly float[] Road = { 0, .48f, .87f, 1, .97f, .91f, .86f, .82f };
    private static readonly float[] Loose = { 0, .18f, .42f, .68f, .91f, 1, .96f, .9f };
    private static readonly float[] Snow = { 0, .23f, .54f, .81f, .98f, 1, .92f, .83f };

    private float Force(Surface surface, float angle, out float mu)
    {
        var (curve, friction) = surface switch
        {
            Surface.Gravel or Surface.Gravel2 => (Loose, Vehicle.GravelMu),
            Surface.Dirt or Surface.Dirt2 => (Loose, Vehicle.DirtMu),
            Surface.Snow or Surface.Snow2 => (Snow, .39f),
            Surface.Water or Surface.Water2 => (Road, .48f),
            Surface.Wet or Surface.Wet2 => (Road, .73f),
            _ => (Road, Vehicle.RoadMu)
        };
        mu = friction;
        float x = MathF.Min(90, MathF.Abs(angle) * 180 / MathF.PI);
        int i = 1;
        while (i < Slip.Length - 1 && Slip[i] < x) i++;
        float t = (x - Slip[i - 1]) / (Slip[i] - Slip[i - 1]);
        return -MathF.CopySign(curve[i - 1] + t * (curve[i] - curve[i - 1]), angle);
    }

    public void Step(HandlingModel m, in HandlingInput input, bool[] contact,
        int[] surfaces)
    {
        const float dt = 1f / 360;
        var v = Vehicle;
        float wheelbase = v.Wheelbase, track = (v.FrontTrack + v.RearTrack) * .5f;
        bool grounded = contact[0] || contact[1] || contact[2] || contact[3];
        float gas = Math.Clamp(input.Gas, 0, 1), brake = Math.Clamp(input.Brake, 0, 1);
        float oldHeading = m.Heading;
        float slip = HandlingModel.ToRadians(m.Slide);
        float body = HandlingModel.ToRadians(m.Heading) + slip;
        float speed = MathF.Max(0, m.Speed - input.WallPush * m.Car.WallLoss);
        float fwd = speed * MathF.Cos(slip), side = -speed * MathF.Sin(slip);
        float target = Math.Clamp(input.Steer, -1, 1) * v.LockDegrees * MathF.PI / 180
            / (1 + .003f * speed * speed);
        WheelAngle += Math.Clamp(target - WheelAngle, -.032f, .032f);
        for (int step = 0; step < 6; step++)
        {
            float drive = Drive(fwd, gas * (1 - brake), dt, input.ManualGear, grounded);
            float fx = -.5f * 1.225f * v.DragCoefficient * v.FrontalArea * fwd * MathF.Abs(fwd), fy = -.65f * side * MathF.Abs(side), moment = 0;
            float frontShare = Math.Clamp(v.FrontWeight - v.CgHeight * _longAccel / (9.81f * wheelbase), .05f, .95f);
            float leftShare = Math.Clamp(.5f + v.CgHeight * _sideAccel / (9.81f * track), .05f, .95f);
            for (int i = 0; i < 4; i++)
            {
                if (!contact[i]) continue;
                bool front = i < 2, left = (i & 1) == 0;
                float x = wheelbase * (front ? 1 - v.FrontWeight : -v.FrontWeight);
                float y = (front ? v.FrontTrack : v.RearTrack) * (left ? -.5f : .5f);
                float load = v.Mass * 9.81f * (front ? frontShare : 1 - frontShare)
                    * (left ? leftShare : 1 - leftShare);
                float a = front ? WheelAngle : 0, c = MathF.Cos(a), s = MathF.Sin(a);
                float vx = fwd - YawRate * y, vy = side + YawRate * x;
                float along = vx * c + vy * s, across = vy * c - vx * s;
                float response = Force((Surface)surfaces[i],
                    MathF.Atan2(across, MathF.Max(2, MathF.Abs(along))), out float mu);
                float cap = mu * load
                    * MathF.Pow(load / (v.Mass * 9.81f * .25f), -.09f);
                float motor = drive * (front ? FrontDrive : 1 - FrontDrive) * .5f;
                float stop = brake * (front ? v.FrontBrakeTorque : v.RearBrakeTorque) / (2 * v.WheelRadius);
                if (!front && input.Handbrake) { motor = 0; stop = MathF.Max(stop, v.HandbrakeTorque / (2 * v.WheelRadius)); }
                float drag = Math.Clamp(along * v.Mass * .25f / dt, -stop - load * v.RollingResistance, stop + load * v.RollingResistance);
                float longCap = brake > 0 ? cap * MathF.Min(1, v.BrakeMu / mu) : cap;
                float longitudinal = Math.Clamp(motor - drag, -longCap, longCap);
                float lateral = response * cap;
                if (!front && input.Handbrake) lateral *= .2f;
                float scale = 1 / MathF.Max(1, MathF.Sqrt(
                    (longitudinal / longCap) * (longitudinal / longCap) + (lateral / cap) * (lateral / cap)));
                longitudinal *= scale;
                lateral *= scale;
                float forwardForce = longitudinal * c - lateral * s;
                float rightForce = longitudinal * s + lateral * c;
                fx += forwardForce;
                fy += rightForce;
                moment += x * rightForce - y * forwardForce;
            }
            // Equivalent mass of rotating tyres and a partly coupled flywheel.
            float ratio = v.GearRatios[_gear - 1] * v.FinalDrive;
            float coupling = _shiftTime > 0 ? 0 : Math.Clamp(v.CoupledRpm(fwd, _gear)
                / (v.IdleRpm + gas * (v.LaunchRpm - v.IdleRpm)), 0, 1);
            float effectiveMass = v.Mass + (2 * (v.FrontWheelInertia + v.RearWheelInertia)
                + v.FlywheelInertia * ratio * ratio * coupling) / (v.WheelRadius * v.WheelRadius);
            _longAccel += .06f * (fx / effectiveMass - _longAccel);
            _sideAccel += .06f * (fy / v.Mass - _sideAccel);
            YawRate += dt * moment / v.YawInertia;
            float angle = YawRate * dt;
            body += angle;
            float f = fwd + fx / effectiveMass * dt, r = side + fy / v.Mass * dt;
            fwd = f * MathF.Cos(angle) + r * MathF.Sin(angle);
            side = r * MathF.Cos(angle) - f * MathF.Sin(angle);
        }
        m.Speed = MathF.Sqrt(fwd * fwd + side * side);
        if (m.Speed < .08f && (gas < .01f || brake > .99f) && !input.Airborne)
            m.Speed = YawRate = fwd = side = 0;
        float drift = m.Speed > .001f ? MathF.Atan2(-side, fwd) : 0;
        m.Slide = m.VisibleSlide = HandlingModel.FromRadians(drift);
        m.Heading = HandlingModel.FromRadians(MathF.IEEERemainder(body - drift, MathF.Tau));
        m.Turn = MathF.IEEERemainder(m.Heading - oldHeading, 65536);
        m.Steer = input.Steer;
        m.Power = gas;
        m.Gear = _gear;
        m.Rpm = _rpm;
    }
}
