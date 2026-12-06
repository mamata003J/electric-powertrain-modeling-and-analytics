"""
Block 4: Inverter (constant efficiency)
---------------------------------------
Input : motor electrical power (W)
Output: DC power at the battery (W). Positive = drawn from battery,
        negative = returned to battery (regen).

Two efficiency models (params["inverter_efficiency_model"]):
  "constant": motoring: dc = ac / eff;  generating: dc = ac * eff.
  "map"    : dc = ac + loss, loss = a0 + a1 * |P| + a2 * P^2 (switching and conduction losses),
             so efficiency is lower at light load.
"""

import numpy as np
from params import PARAMS


def inverter_loss(p_elec, params=PARAMS):
    """Inverter losses in W from the loss map. Zero when there is no power flow."""
    P = np.abs(np.asarray(p_elec, dtype=float))
    loss = (params["inverter_loss_a0"] + params["inverter_loss_a1"] * P
            + params["inverter_loss_a2"] * P**2)
    return params["inverter_loss_scale"] * np.where(P > 1.0, loss, 0.0)


def inverter_block(p_elec, params=PARAMS):
    eff = params["inverter_eff"]
    p_elec = np.asarray(p_elec, dtype=float)
    if params.get("inverter_efficiency_model", "constant") == "map":
        loss = inverter_loss(p_elec, params)
        p_dc = p_elec + loss
    else:
        p_dc = np.where(p_elec >= 0, p_elec / eff, p_elec * eff)
        loss = p_dc - p_elec
    return {"p_dc": p_dc, "inverter_loss": loss}


if __name__ == "__main__":
    from vehicle_block import vehicle_block, simple_profile
    from gearbox_block import gearbox_block
    from motor_block import motor_block

    # --- Test 1: steady 50 km/h on a flat road ---
    t = np.arange(0, 11, 1.0)
    v = np.full_like(t, 50 / 3.6)
    veh = vehicle_block(t, v)
    gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"])
    mot = motor_block(gb["torque_motor"], gb["speed_motor"])
    inv = inverter_block(mot["p_elec"])

    print("Steady 50 km/h:")
    print(f"  Wheel power      : {veh['p_wheel'][5] / 1000:.2f} kW")
    print(f"  Motor electrical : {mot['p_elec'][5] / 1000:.2f} kW")
    print(f"  Battery DC power : {inv['p_dc'][5] / 1000:.2f} kW")

    print("\nInverter efficiency from the loss map (motoring):")
    for kw in (1, 3, 10, 30, 100):
        P = kw * 1000.0
        print(f"  {kw:4d} kW : efficiency {P / (P + float(inverter_loss(P))):.3f}")

    # --- Test 2: accelerate / hold / brake, with 60 % regen switched on ---
    regen_params = {**PARAMS, "regen_fraction": 0.6}
    t, v = simple_profile()
    veh = vehicle_block(t, v, regen_params)
    gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"], regen_params)
    mot = motor_block(gb["torque_motor"], gb["speed_motor"], regen_params)
    inv = inverter_block(mot["p_elec"], regen_params)

    print("\nAccelerate / hold / brake, 60 % regen:")
    print(f"  Peak battery DC power : {inv['p_dc'].max() / 1000:.1f} kW")
    print(f"  Min battery DC power  : {inv['p_dc'].min() / 1000:.1f} kW (negative = charging)")
