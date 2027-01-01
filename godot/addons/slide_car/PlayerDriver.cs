using Godot;

/// <summary>
/// Drives the parent SlideCar from the keyboard or a gamepad. Adds its own input actions if the
/// project does not define them: steer_left, steer_right, gas, brake, handbrake.
/// </summary>
[GlobalClass]
public partial class PlayerDriver : Node
{
    /// <summary>How fast a key moves the steering, in full locks per second.</summary>
    [Export] public float SteerSpeed { get; set; } = 5;

    private float _steer;

    public override void _Ready()
    {
        Add("steer_left", JoyAxis.LeftX, -1, Key.A, Key.Left);
        Add("steer_right", JoyAxis.LeftX, 1, Key.D, Key.Right);
        Add("gas", JoyAxis.TriggerRight, 1, Key.W, Key.Up);
        Add("brake", JoyAxis.TriggerLeft, 1, Key.S, Key.Down);
        if (!InputMap.HasAction("boost")) {
            InputMap.AddAction("boost");
            InputMap.ActionAddEvent("boost", new InputEventKey { PhysicalKeycode = Key.E });
            InputMap.ActionAddEvent("boost", new InputEventJoypadButton { ButtonIndex = JoyButton.RightShoulder, Device = -1 });
        }
        if (InputMap.HasAction("handbrake")) return;
        InputMap.AddAction("handbrake");
        InputMap.ActionAddEvent("handbrake", new InputEventKey { PhysicalKeycode = Key.Space });
        InputMap.ActionAddEvent("handbrake", new InputEventJoypadButton { ButtonIndex = JoyButton.A, Device = -1 });
    }

    public override void _PhysicsProcess(double delta)
    {
        if (GetParent() is not SlideCar car) return;
        _steer = Mathf.MoveToward(_steer, Input.GetAxis("steer_left", "steer_right"),
            SteerSpeed * (float)delta);
        car.Steer = _steer;
        car.Gas = Input.GetActionStrength("gas");
        car.Brake = Input.GetActionStrength("brake");
        car.Handbrake = Input.IsActionPressed("handbrake");
        car.Boost = Input.IsActionPressed("boost");
    }

    private static void Add(string action, JoyAxis axis, float direction, params Key[] keys)
    {
        if (InputMap.HasAction(action)) return;
        InputMap.AddAction(action, 0.1f);
        InputMap.ActionAddEvent(action, new InputEventJoypadMotion { Axis = axis, AxisValue = direction, Device = -1 });
        foreach (Key key in keys) InputMap.ActionAddEvent(action, new InputEventKey { PhysicalKeycode = key });
    }
}
