using System;

/// <summary>Physical parameters for an independent handling experiment, in SI units.</summary>
public sealed class SimulationVehicleSpec
{
    public string Name { get; init; } = "Beetle 2.0 (2000)";
    public float Mass { get; init; } = 1228;
    public float FrontWeight { get; init; } = .54f;
    public float CgHeight { get; init; } = .525f;
    public float YawInertia { get; init; } = 2500;
    public float Wheelbase { get; init; } = 2.508f;
    public float FrontTrack { get; init; } = 1.508f;
    public float RearTrack { get; init; } = 1.494f;
    public float WheelRadius { get; init; } = .31595f;
    public float FrontDrive { get; init; } = 1;
    public float LockDegrees { get; init; } = 40;
    public float DragCoefficient { get; init; } = .340f;
    public float FrontalArea { get; init; } = 2.15f; // Estimate
    public float RollingResistance { get; init; } = .014f;
    public float FrontBrakeTorque { get; init; } = 3300; // Interpreted as Nm per axle
    public float RearBrakeTorque { get; init; } = 2000;
    public float HandbrakeTorque { get; init; } = 5000;
    public float BrakeMu { get; init; } = 1.10f; // Provisional interpretation of brake grip field
    public float RoadMu { get; init; } = 1.50f; // Provisional unit interpretation
    public float GravelMu { get; init; } = .96f;
    public float DirtMu { get; init; } = .96f;
    public float IdleRpm { get; init; } = 800;
    public float LaunchRpm { get; init; } = 2500;
    public float ShiftRpm { get; init; } = 6500;
    public float RevLimit { get; init; } = 7000;
    public float FinalDrive { get; init; } = 4.24f;
    public float FlywheelInertia { get; init; } = .101f; // Inferred kg m^2
    public float FrontWheelInertia { get; init; } = .595f;
    public float RearWheelInertia { get; init; } = .525f;
    public float Efficiency { get; init; } = .85f; // Estimate
    public float ShiftSeconds { get; init; } = .25f; // Estimate
    public float CoastTorque { get; init; } = 25; // Estimate
    public float[] GearRatios { get; init; } = new float[] { 3.78f, 2.12f, 1.36f, 1.03f, .84f };
    public float[] TorqueRpm { get; init; } = new float[] { 1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000, 5500, 6000, 6500, 7000 };
    public float[] TorqueNm { get; init; } = new float[] { 133, 148, 168.9f, 173, 171, 171, 171, 170, 163.9f, 149, 130.8f, 112.9f, 90.9f };

    public static SimulationVehicleSpec Beetle20 => new();

    public float EngineTorque(float rpm)
    {
        if (rpm <= TorqueRpm[0]) return TorqueNm[0];
        for (int i = 1; i < TorqueRpm.Length; i++)
        {
            if (rpm > TorqueRpm[i]) continue;
            float t = (rpm - TorqueRpm[i - 1]) / (TorqueRpm[i] - TorqueRpm[i - 1]);
            return TorqueNm[i - 1] + t * (TorqueNm[i] - TorqueNm[i - 1]);
        }
        return TorqueNm[TorqueNm.Length - 1];
    }

    public float CoupledRpm(float speed, int gear) =>
        MathF.Abs(speed) / WheelRadius * (60 / MathF.Tau) * GearRatios[gear - 1] * FinalDrive;
}
