using Godot;

/// <summary>Which half of the keyboard a player uses.</summary>
public enum PlayerKeys { All, Left, Right }

/// <summary>
/// Drives the parent SlideCar from the keyboard or a gamepad. Adds its own input actions if the
/// project does not define them: steer_left, steer_right, gas, brake, handbrake.
/// For several players on one computer, give each a Prefix, Keys and Pad.
/// </summary>
[GlobalClass]
public partial class PlayerDriver : Node
{
    /// <summary>How fast a key moves the steering, in full locks per second.</summary>
    [Export] public float SteerSpeed { get; set; } = 5;
    /// <summary>Goes before the names of the actions, such as p2_.</summary>
    [Export] public string Prefix { get; set; } = "";
    /// <summary>Left is WASD and Space. Right is the arrows and the slash key.</summary>
    [Export] public PlayerKeys Keys { get; set; }
    /// <summary>The gamepad to listen to, or -1 for any.</summary>
    [Export] public int Pad { get; set; } = -1;

    private float _steer;

    public override void _Ready()
    {
        Add("steer_left", Axis(JoyAxis.LeftX, -1), Key.A, Key.Left);
        Add("steer_right", Axis(JoyAxis.LeftX, 1), Key.D, Key.Right);
        Add("gas", Axis(JoyAxis.TriggerRight, 1), Key.W, Key.Up);
        Add("brake", Axis(JoyAxis.TriggerLeft, 1), Key.S, Key.Down);
        Add("handbrake", new InputEventJoypadButton { ButtonIndex = JoyButton.A, Device = Pad }, Key.Space, Key.Slash);
    }

    public override void _PhysicsProcess(double delta)
    {
        if (GetParent() is not SlideCar car) return;
        _steer = Mathf.MoveToward(_steer, Input.GetAxis(Prefix + "steer_left", Prefix + "steer_right"),
            SteerSpeed * (float)delta);
        car.Steer = _steer;
        car.Gas = Input.GetActionStrength(Prefix + "gas");
        car.Brake = Input.GetActionStrength(Prefix + "brake");
        car.Handbrake = Input.IsActionPressed(Prefix + "handbrake");
    }

    private InputEventJoypadMotion Axis(JoyAxis axis, float direction) => new() { Axis = axis, AxisValue = direction, Device = Pad };

    private void Add(string name, InputEvent pad, Key left, Key right)
    {
        string action = Prefix + name;
        if (InputMap.HasAction(action)) return;
        InputMap.AddAction(action, 0.1f);
        InputMap.ActionAddEvent(action, pad);
        if (Keys != PlayerKeys.Right) InputMap.ActionAddEvent(action, new InputEventKey { PhysicalKeycode = left });
        // The slash key only counts for a player who has the right half to themselves.
        if (Keys == PlayerKeys.Right || Keys == PlayerKeys.All && right != Key.Slash) InputMap.ActionAddEvent(action, new InputEventKey { PhysicalKeycode = right });
    }
}
