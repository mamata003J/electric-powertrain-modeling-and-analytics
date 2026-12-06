"""
Block 3: Electric motor (constant efficiency)
---------------------------------------------
Input : motor torque (Nm) and motor speed (rad/s) from the gearbox block
Output: mechanical power, electrical power (W), and an overload flag

Two efficiency models (params["motor_efficiency_model"]):
  "constant": motoring: electrical = mechanical / eff;  generating: electrical = mechanical * eff.
  "map"    : electrical = mechanical + losses, where the losses depend on torque and speed
             (copper loss ~ T^2, iron loss ~ w^1.5, windage ~ w^2, small constant loss).
             So efficiency is lower at light load and changes over the cycle.
             When generating, mechanical is negative, so the losses reduce what comes back.
"""

import numpy as np
from params import PARAMS


def motor_loss(torque_motor, speed_motor, params=PARAMS):
    """Motor losses in W from the loss map. Zero when the motor is not turning."""
    T = np.abs(np.asarray(torque_motor, dtype=float))
    w = np.abs(np.asarray(speed_motor, dtype=float))
    loss = (params["motor_loss_cu"] * T**2
            + params["motor_loss_iron"] * w**1.5
            + params["motor_loss_wind"] * w**2
            + params["motor_loss_const"])
    return params["motor_loss_scale"] * np.where(w > 1.0, loss, 0.0)


def motor_block(torque_motor, speed_motor, params=PARAMS):
    eff = params["motor_eff"]

    torque_motor = np.asarray(torque_motor, dtype=float)
    speed_motor = np.asarray(speed_motor, dtype=float)

    p_mech = torque_motor * speed_motor                      # W
    if params.get("motor_efficiency_model", "constant") == "map":
        loss = motor_loss(torque_motor, speed_motor, params)
        p_elec = p_mech + loss
    else:
        loss = np.where(p_mech >= 0, p_mech / eff - p_mech, p_mech * eff - p_mech)
        p_elec = p_mech + loss

    # True where the motor would be asked for more than it can deliver
    overload = (np.abs(torque_motor) > params["motor_max_torque"]) | (
        p_mech > params["motor_max_power"]
    )

    return {"p_mech": p_mech, "p_elec": p_elec, "motor_loss": loss, "overload": overload}


if __name__ == "__main__":
    from vehicle_block import vehicle_block, simple_profile
    from gearbox_block import gearbox_block

    # --- Test 1: steady 50 km/h on a flat road ---
    t = np.arange(0, 11, 1.0)
    v = np.full_like(t, 50 / 3.6)
    veh = vehicle_block(t, v)
    gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"])
    mot = motor_block(gb["torque_motor"], gb["speed_motor"])

    print("Steady 50 km/h:")
    print(f"  Wheel power      : {veh['p_wheel'][5] / 1000:.2f} kW")
    print(f"  Motor mechanical : {mot['p_mech'][5] / 1000:.2f} kW")
    print(f"  Motor electrical : {mot['p_elec'][5] / 1000:.2f} kW")
    print(f"  Overload anywhere: {bool(mot['overload'].any())}")

    # --- Efficiency map: motor efficiency at some operating points ---
    print("\nMotor efficiency from the loss map (motoring):")
    for T, rpm in ((8, 3600), (50, 3000), (150, 4000), (300, 3000), (343, 5570)):
        w = rpm * 2 * np.pi / 60
        L = float(motor_loss(T, w))
        print(f"  {T:4d} Nm at {rpm:5d} rpm : {T * w / 1000:6.1f} kW mechanical, efficiency {T * w / (T * w + L):.3f}")

    # --- Test 2: accelerate / hold / brake, with 60 % regen switched on ---
    regen_params = {**PARAMS, "regen_fraction": 0.6}
    t, v = simple_profile()
    veh = vehicle_block(t, v, regen_params)
    gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"], regen_params)
    mot = motor_block(gb["torque_motor"], gb["speed_motor"], regen_params)

    print("\nAccelerate / hold / brake, 60 % regen:")
    print(f"  Peak electrical power : {mot['p_elec'].max() / 1000:.1f} kW")
    print(f"  Min electrical power  : {mot['p_elec'].min() / 1000:.1f} kW (negative = regen)")
    print(f"  Overload anywhere     : {bool(mot['overload'].any())}")
