using System;
using System.Collections.Generic;
using Godot;

/// <summary>
/// Finds cars that overlap, the way the arcade game does. Each car is a box. The result says how
/// deep the boxes overlap along the line between their centers.
/// </summary>
public static class CarContact
{
    private const int MaxPoints = 32;
    private static readonly List<SlideCar> Cars = new();
    private static ulong _tick = ulong.MaxValue;

    internal static void Add(SlideCar car)
    {
        // Cars slip into each other a little and get pushed apart, so Godot must not block them.
        foreach (SlideCar other in Cars)
        {
            car.AddCollisionExceptionWith(other);
            other.AddCollisionExceptionWith(car);
        }
        Cars.Add(car);
    }

    internal static void Remove(SlideCar car) => Cars.Remove(car);

    /// <summary>Checks every pair once per tick, before the first car moves.</summary>
    internal static void Update()
    {
        if (_tick == Engine.GetPhysicsFrames()) return;
        _tick = Engine.GetPhysicsFrames();
        foreach (SlideCar car in Cars) (car.Contact, car.ContactWith) = (null, null);
        for (int i = 0; i < Cars.Count; i++)
        {
            for (int j = i + 1; j < Cars.Count; j++)
            {
                SlideCar a = Cars[i], b = Cars[j];
                if (((a.CollisionMask & b.CollisionLayer) | (b.CollisionMask & a.CollisionLayer)) == 0
                    || a.GetWorld3D() != b.GetWorld3D()
                    || !a.HitBox(out Transform3D placeA, out Vector3 halfA)
                    || !b.HitBox(out Transform3D placeB, out Vector3 halfB)
                    || Overlap(placeA, halfA, placeB, halfB) is not Vector3 push) continue;
                Touch(a, b, push);
                Touch(b, a, -push);
            }
        }
    }

    /// <summary>
    /// A car touching several others only reacts to the first, as in the arcade game. One that pushes it
    /// counts before one that doesn't.
    /// </summary>
    private static void Touch(SlideCar car, SlideCar other, Vector3 push)
    {
        bool pushes = car.Yields || !other.Yields;
        if (car.Contact != null && (car.IsPushed || !pushes)) return;
        (car.Contact, car.ContactWith, car.IsPushed) = (push, other, pushes);
    }

    /// <summary>The vector that pushes a away from b, or null. The boxes may have any rotation.</summary>
    public static Vector3? Overlap(Transform3D a, Vector3 halfA, Transform3D b, Vector3 halfB)
    {
        Vector3 gap = b.Origin - a.Origin;
        if (gap.Length() >= halfA.Length() + halfB.Length()) return null;
        Vector3 sum = Vector3.Zero;
        int count = 0;
        AddCrossings(a, halfA, b, halfB, ref sum, ref count);
        AddCrossings(b, halfB, a, halfA, ref sum, ref count);
        if (count == 0) return null;
        Vector3 middle = sum / count, toward = gap.Normalized();
        // The arcade game measures each box with the other car's size. It only matters between
        // cars of different sizes.
        return Surface(b, -toward, middle, halfA) - Surface(a, toward, middle, halfB);
    }

    /// <summary>Adds the points where the edges of one box pass through the faces of the other.</summary>
    private static void AddCrossings(Transform3D box, Vector3 half, Transform3D other, Vector3 otherHalf,
        ref Vector3 sum, ref int count)
    {
        Transform3D toBox = box.AffineInverse() * other;
        Span<Vector3> corners = stackalloc Vector3[8];
        for (int i = 0; i < 8; i++)
        {
            corners[i] = toBox * (otherHalf * new Vector3((i & 1) == 0 ? 1 : -1, (i & 2) == 0 ? 1 : -1, (i & 4) == 0 ? 1 : -1));
        }
        for (int i = 0; i < 8; i++)
        {
            for (int bit = 1; bit < 8; bit <<= 1)
            {
                if ((i & bit) != 0) continue;
                Vector3 from = corners[i], to = corners[i | bit];
                for (int face = 0; face < 6; face++)
                {
                    int axis = face / 2;
                    float side = face % 2 == 0 ? -half[axis] : half[axis];
                    if (from[axis] == to[axis] || side < Math.Min(from[axis], to[axis])
                        || side > Math.Max(from[axis], to[axis])) continue;
                    Vector3 point = from.Lerp(to, (side - from[axis]) / (to[axis] - from[axis]));
                    point[axis] = side;
                    if (!OnFace(point, half, axis) || count >= MaxPoints) continue;
                    sum += box * point;
                    count++;
                }
            }
        }
    }

    /// <summary>Goes from a point inside the box until it leaves through a face.</summary>
    private static Vector3 Surface(Transform3D box, Vector3 direction, Vector3 from, Vector3 half)
    {
        Vector3 start = from * box, step = direction * box.Basis;
        for (int axis = 0; axis < 3; axis++)
        {
            if (step[axis] == 0) continue;
            float side = step[axis] > 0 ? half[axis] : -half[axis];
            Vector3 point = start + step * ((side - start[axis]) / step[axis]);
            point[axis] = side;
            if (OnFace(point, half, axis)) return box * point;
        }
        return from;
    }

    private static bool OnFace(Vector3 point, Vector3 half, int axis)
    {
        for (int k = 0; k < 3; k++)
            if (k != axis && Math.Abs(point[k]) > half[k]) return false;
        return true;
    }
}
