"""
Block 2: Gearbox (single speed)
-------------------------------
Input : wheel torque (Nm) and wheel speed (rad/s) from the vehicle block
Output: motor torque (Nm) and motor speed (rad/s)

Driving (torque >= 0): losses make the motor work harder -> divide by efficiency.
Braking (torque < 0) : only a share (regen_fraction) goes to the motor, and
                       losses reduce what comes back -> multiply by efficiency.

Regen limits (what a real car cannot do), applied to the motor's share:
  1. Low speed : no regen below regen_min_speed_kmh, fading in linearly up to
                 regen_full_speed_kmh (the motor produces too little braking
                 torque at very low speed, so the friction brakes take over).
  2. Torque    : the motor cannot brake harder than motor_max_torque.
  3. Power     : the motor/battery cannot absorb more than regen_max_power.
Whatever the motor cannot take goes to the friction brakes (lost as heat);
that part is returned as torque_friction (wheel torque, Nm, negative).
"""

import numpy as np
from params import PARAMS


def gearbox_block(torque_wheel, speed_wheel, params=PARAMS):
    ratio = params["gear_ratio"]
    eff = params["gearbox_eff"]
    regen = params["regen_fraction"]

    torque_wheel = np.asarray(torque_wheel, dtype=float)
    speed_wheel = np.asarray(speed_wheel, dtype=float)

    driving = torque_wheel >= 0

    # Wheel torque that the motor is responsible for (rest = friction brakes)
    torque_to_motor = np.where(driving, torque_wheel, torque_wheel * regen)

    torque_motor = np.where(
        driving,
        torque_to_motor / (ratio * eff),
        torque_to_motor * eff / ratio,
    )
    speed_motor = speed_wheel * ratio

    # --- Regen limits (braking only; torque_motor is negative there) ---
    v_kmh = speed_wheel * params["wheel_radius"] * 3.6
    v_lo = params["regen_min_speed_kmh"]
    v_hi = params["regen_full_speed_kmh"]
    fade = np.clip((v_kmh - v_lo) / (v_hi - v_lo), 0.0, 1.0)

    limit_torque = params["motor_max_torque"]
    limit_power = params["regen_max_power"] / np.maximum(speed_motor, 1e-6)
    max_regen_torque = np.minimum(limit_torque, limit_power)       # positive number

    limited = np.maximum(torque_motor * fade, -max_regen_torque)
    torque_motor = np.where(driving, torque_motor, limited)

    # Wheel torque the friction brakes must supply (<= 0)
    torque_regen_wheel = np.where(driving, 0.0, torque_motor * ratio / eff)
    torque_friction = np.where(driving, 0.0, torque_wheel - torque_regen_wheel)

    return {"torque_motor": torque_motor, "speed_motor": speed_motor,
            "torque_friction": torque_friction}


if __name__ == "__main__":
    # Test: steady 50 km/h on a flat road, fed through the vehicle block first
    from vehicle_block import vehicle_block

    t = np.arange(0, 11, 1.0)
    v = np.full_like(t, 50 / 3.6)

    veh = vehicle_block(t, v)
    gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"])

    rpm = gb["speed_motor"][5] * 60 / (2 * np.pi)
    print("Steady 50 km/h:")
    print(f"  Wheel torque : {veh['torque_wheel'][5]:.1f} Nm")
    print(f"  Motor torque : {gb['torque_motor'][5]:.1f} Nm")
    print(f"  Motor speed  : {rpm:.0f} rpm")

    # Test 2: hard stop from 100 km/h, 100 % regen requested, limits on vs off
    t = np.arange(0, 21, 1.0)
    v = np.clip(100 / 3.6 - 100 / 3.6 / 10 * (t - 2), 0, 100 / 3.6)
    v[:3] = 100 / 3.6
    p = {**PARAMS, "regen_fraction": 1.0}
    veh = vehicle_block(t, v, p)
    gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"], p)
    i = 4
    print("\nBraking from 100 km/h, all braking requested from the motor:")
    print(f"  Wheel braking torque : {veh['torque_wheel'][i]:.0f} Nm")
    print(f"  Motor torque (limited): {gb['torque_motor'][i]:.1f} Nm "
          f"(= {gb['torque_motor'][i] * gb['speed_motor'][i] / 1000:.1f} kW, limit "
          f"{-p['regen_max_power'] / 1000:.0f} kW)")
    print(f"  Friction brakes take : {gb['torque_friction'][i]:.0f} Nm at the wheel")
