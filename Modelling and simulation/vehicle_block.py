"""
Block 1: Vehicle (road load) model
----------------------------------
Input : speed profile v(t) in m/s
Output: force, power, torque and speed at the wheels

Reference car: Polestar 4 Long Range Dual Motor (2025), values in params.py.
"""

import numpy as np

# All parameters now live in params.py (one place for every block)
from params import PARAMS


def vehicle_block(t, v, params=PARAMS, slope_deg=0.0):
    """
    Calculate what the wheels must deliver to follow the speed profile.

    t         : time array in seconds (e.g. 0, 1, 2, ...)
    v         : speed array in m/s (same length as t)
    slope_deg : road slope in degrees (0 = flat, positive = uphill)

    Returns a dictionary of arrays (same length as t).
    """
    t = np.asarray(t, dtype=float)
    v = np.asarray(v, dtype=float)

    m = params["mass"]
    g = params["g"]

    # Acceleration = change in speed per second (m/s^2)
    a = np.gradient(v, t)

    slope = np.radians(slope_deg)

    # Forces in newtons
    f_roll = params["Crr"] * m * g * np.cos(slope)
    f_roll = np.where(v > 0.01, f_roll, 0.0)       # no rolling force when stopped
    f_drag = 0.5 * params["air_density"] * params["Cd"] * params["area"] * v**2
    f_slope = m * g * np.sin(slope)
    f_accel = m * a

    f_total = f_roll + f_drag + f_slope + f_accel

    # Wheel quantities
    p_wheel = f_total * v                            # W (negative = braking)
    torque_wheel = f_total * params["wheel_radius"]  # Nm
    speed_wheel = v / params["wheel_radius"]         # rad/s

    return {
        "t": t,
        "v": v,
        "a": a,
        "f_roll": f_roll,
        "f_drag": f_drag,
        "f_slope": f_slope,
        "f_accel": f_accel,
        "f_total": f_total,
        "p_wheel": p_wheel,
        "torque_wheel": torque_wheel,
        "speed_wheel": speed_wheel,
    }


def simple_profile(dt=1.0):
    """Test profile: accelerate to 50 km/h, hold, then brake to stop."""
    t = np.arange(0, 101, dt)
    v_kmh = np.interp(t, [0, 15, 75, 100], [0, 50, 50, 0])
    return t, v_kmh / 3.6   # convert km/h to m/s


if __name__ == "__main__":
    # --- Test 1: steady 50 km/h on flat road (hand check: about 3 kW) ---
    t = np.arange(0, 11, 1.0)
    v = np.full_like(t, 50 / 3.6)
    r = vehicle_block(t, v)
    print("Steady 50 km/h:")
    print(f"  Rolling force : {r['f_roll'][5]:.1f} N")
    print(f"  Drag force    : {r['f_drag'][5]:.1f} N")
    print(f"  Wheel power   : {r['p_wheel'][5] / 1000:.2f} kW  (expect about 3 kW)")

    # --- Test 2: accelerate, hold, brake ---
    t, v = simple_profile()
    r = vehicle_block(t, v)
    print("\nAccelerate / hold / brake profile:")
    print(f"  Peak wheel power  : {r['p_wheel'].max() / 1000:.1f} kW")
    print(f"  Min wheel power   : {r['p_wheel'].min() / 1000:.1f} kW (negative = braking)")

    # --- Plot (needs matplotlib) ---
    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2, 1, sharex=True, figsize=(8, 6))
        ax[0].plot(t, v * 3.6)
        ax[0].set_ylabel("Speed (km/h)")
        ax[1].plot(t, r["p_wheel"] / 1000)
        ax[1].set_ylabel("Wheel power (kW)")
        ax[1].set_xlabel("Time (s)")
        for a_ in ax:
            a_.grid(True)
        plt.tight_layout()
        plt.savefig("vehicle_block_test.png", dpi=120)
        print("\nSaved plot: vehicle_block_test.png")
    except ImportError:
        print("\n(matplotlib not installed, skipping plot)")
