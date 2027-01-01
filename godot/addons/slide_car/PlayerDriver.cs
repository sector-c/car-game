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

    /// <summary>Shakes the gamepad like the arcade steering wheel: loose ground, gear changes, landings and hits.</summary>
    [Export] public bool Rumble { get; set; } = true;

    private float _steer, _speed, _shake, _pulse;
    private readonly float[] _travel = new float[4];
    private int _gear, _inAir, _thump, _tick;
    private int _inHand = -1;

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
        Shake(car);
    }

    public override void _Input(InputEvent @event)
    {
        if (@event is InputEventKey) _inHand = -1;
        else if (@event is InputEventJoypadButton || @event is InputEventJoypadMotion { AxisValue: > 0.3f or < -0.3f })
            if (Pad < 0 || @event.Device == Pad) _inHand = @event.Device;
    }

    /// <summary>The arcade's rules: random, by how the wheels move and what is under them, and a thump when something happens.</summary>
    private void Shake(SlideCar car)
    {
        float move = 0;
        for (int i = 0; i < 4; i++)
        {
            move = Mathf.Max(move, Mathf.Abs(car.WheelTravel(i) - _travel[i]));
            _travel[i] = car.WheelTravel(i);
        }
        int surface = (int)car.WheelSurface(car.Model.Slide > 0 ? 0 : 2);
        _shake = car.IsAirborne ? 0 : Mathf.Min(move * ShakeGain[surface], 20) / 20;
        if (car.IsAirborne) _inAir++;
        else
        {
            if (_inAir > 3) _thump = Mathf.Clamp(_inAir, 5, 30);
            _inAir = 0;
        }
        if (car.Gear != _gear && car.Gear > 0 && _gear > 0) _thump = Mathf.Max(_thump, 5);
        if (_speed - car.SpeedMs > 0.2f || car.Contact != null) _thump = Mathf.Max(_thump, 5);
        (_gear, _speed) = (car.Gear, car.SpeedMs);
        if (_thump > 0) _thump--;
        // A gamepad's motors are slow, so a few ticks go into each message.
        _pulse = Mathf.Max(_pulse, _thump > 0 ? 0.6f : 0);
        if (++_tick % 4 != 0) return;
        if (Rumble && _inHand >= 0)
            Input.StartJoyVibration(_inHand, _shake * (float)GD.RandRange(0.3, 0.7), _pulse, 0.1f);
        _pulse = 0;
    }

    /// <summary>By surface number.</summary>
    private static readonly float[] ShakeGain = { 500, 500, 10000, 10000, 80, 80, 12000, 12000, 400, 400, 2000, 2000, 3000, 3000 };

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
