using System;

/// <summary>Experimental planar four-contact model. SI units, positive yaw to the right.</summary>
public sealed class TyreSimulation
{
    // Provisional test mule. No production car is represented here.
    public float Mass = 1250, FrontWeight = 0.54f, CgHeight = 0.5f, YawInertia = 1850;
    public float FrontDrive = 0.5f, BrakeBias = 0.62f, DriveForce = 6500, PowerWatts = 155000;
    public float FrontGrip = 1, RearGrip = 1, LockDegrees = 32;
    public float WheelAngle { get; private set; }
    public float YawRate { get; private set; }
    private float _longAccel, _sideAccel;

    // Original normalized response curves. Angles in degrees. No GT6 data dependency.
    private static readonly float[] Slip = { 0, 2, 5, 9, 15, 25, 45, 90 };
    private static readonly float[] Road = { 0, .48f, .87f, 1, .97f, .91f, .86f, .82f };
    private static readonly float[] Loose = { 0, .18f, .42f, .68f, .91f, 1, .96f, .9f };
    private static readonly float[] Snow = { 0, .23f, .54f, .81f, .98f, 1, .92f, .83f };

    private static float Force(Surface surface, float angle, out float mu)
    {
        var (curve, friction) = surface switch
        {
            Surface.Gravel or Surface.Gravel2 => (Loose, .78f),
            Surface.Dirt or Surface.Dirt2 => (Loose, .70f),
            Surface.Snow or Surface.Snow2 => (Snow, .39f),
            Surface.Water or Surface.Water2 => (Road, .48f),
            Surface.Wet or Surface.Wet2 => (Road, .73f),
            _ => (Road, 1.12f)
        };
        mu = friction;
        float x = MathF.Min(90, MathF.Abs(angle) * 180 / MathF.PI);
        int i = 1;
        while (i < Slip.Length - 1 && Slip[i] < x) i++;
        float t = (x - Slip[i - 1]) / (Slip[i] - Slip[i - 1]);
        return -MathF.CopySign(curve[i - 1] + t * (curve[i] - curve[i - 1]), angle);
    }

    public void Step(HandlingModel m, in HandlingInput input, bool[] contact,
        int[] surfaces, float wheelbase, float track)
    {
        const float dt = 1f / 360;
        float gas = Math.Clamp(input.Gas, 0, 1), brake = Math.Clamp(input.Brake, 0, 1);
        float oldHeading = m.Heading;
        float slip = HandlingModel.ToRadians(m.Slide);
        float body = HandlingModel.ToRadians(m.Heading) + slip;
        float speed = MathF.Max(0, m.Speed - input.WallPush * m.Car.WallLoss);
        float fwd = speed * MathF.Cos(slip), side = -speed * MathF.Sin(slip);
        float target = Math.Clamp(input.Steer, -1, 1) * LockDegrees * MathF.PI / 180
            / (1 + .003f * speed * speed);
        WheelAngle += Math.Clamp(target - WheelAngle, -.032f, .032f);
        for (int step = 0; step < 6; step++)
        {
            float drive = gas * MathF.Min(DriveForce, PowerWatts / MathF.Max(1, MathF.Abs(fwd)));
            float fx = -.42f * fwd * MathF.Abs(fwd), fy = -.65f * side * MathF.Abs(side), moment = 0;
            float frontShare = Math.Clamp(FrontWeight - CgHeight * _longAccel / (9.81f * wheelbase), .05f, .95f);
            float leftShare = Math.Clamp(.5f + CgHeight * _sideAccel / (9.81f * track), .05f, .95f);
            for (int i = 0; i < 4; i++)
            {
                if (!contact[i]) continue;
                bool front = i < 2, left = (i & 1) == 0;
                float x = wheelbase * (front ? 1 - FrontWeight : -FrontWeight);
                float y = track * (left ? -.5f : .5f);
                float load = Mass * 9.81f * (front ? frontShare : 1 - frontShare)
                    * (left ? leftShare : 1 - leftShare);
                float a = front ? WheelAngle : 0, c = MathF.Cos(a), s = MathF.Sin(a);
                float vx = fwd - YawRate * y, vy = side + YawRate * x;
                float along = vx * c + vy * s, across = vy * c - vx * s;
                float response = Force((Surface)surfaces[i],
                    MathF.Atan2(across, MathF.Max(2, MathF.Abs(along))), out float mu);
                float cap = mu * load * (front ? FrontGrip : RearGrip)
                    * MathF.Pow(load / (Mass * 9.81f * .25f), -.09f);
                float motor = drive * (front ? FrontDrive : 1 - FrontDrive) * .5f;
                float stop = brake * Mass * 6 * (front ? BrakeBias : 1 - BrakeBias);
                if (!front && input.Handbrake) { motor = 0; stop = cap * 2; }
                float drag = Math.Clamp(along * Mass * .25f / dt, -stop - load * .014f, stop + load * .014f);
                float longitudinal = Math.Clamp(motor * (1 - brake) - drag, -cap, cap);
                float lateral = response * cap;
                if (!front && input.Handbrake) lateral *= .2f;
                float scale = cap / MathF.Max(cap, MathF.Sqrt(longitudinal * longitudinal + lateral * lateral));
                longitudinal *= scale;
                lateral *= scale;
                float forwardForce = longitudinal * c - lateral * s;
                float rightForce = longitudinal * s + lateral * c;
                fx += forwardForce;
                fy += rightForce;
                moment += x * rightForce - y * forwardForce;
            }
            _longAccel += .06f * (fx / Mass - _longAccel);
            _sideAccel += .06f * (fy / Mass - _sideAccel);
            YawRate += dt * moment / YawInertia;
            float angle = YawRate * dt;
            body += angle;
            float f = fwd + fx / Mass * dt, r = side + fy / Mass * dt;
            fwd = f * MathF.Cos(angle) + r * MathF.Sin(angle);
            side = r * MathF.Cos(angle) - f * MathF.Sin(angle);
        }
        m.Speed = MathF.Sqrt(fwd * fwd + side * side);
        if (m.Speed < .08f && gas < .01f && !input.Airborne)
            m.Speed = YawRate = fwd = side = 0;
        float drift = m.Speed > .001f ? MathF.Atan2(-side, fwd) : 0;
        m.Slide = m.VisibleSlide = HandlingModel.FromRadians(drift);
        m.Heading = HandlingModel.FromRadians(MathF.IEEERemainder(body - drift, MathF.Tau));
        m.Turn = MathF.IEEERemainder(m.Heading - oldHeading, 65536);
        m.Steer = input.Steer;
        m.Power = gas;
        // Display estimates only. The force model uses a power envelope.
        m.Gear = Math.Clamp(1 + (int)(m.Speed / 16), 1, 4);
        m.Rpm = Math.Clamp(900 + 390 * m.Speed / m.Gear, 900, 8500);
    }
}
