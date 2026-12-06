"""
Block 5: Battery (voltage source that depends on SoC + internal resistance)
---------------------------------------------------------------------------
Input : DC power demand p_dc (W) per time step, and the time array t (s)
Output: current, terminal voltage, state of charge (SoC), energy used

Equations (every time step):
    Voc = battery_voc * ocv_fraction(SoC)        open-circuit voltage from the SoC curve
    P = V * I  and  V = Voc - I * R
    => I = (Voc - sqrt(Voc^2 - 4 * R * P)) / (2 * R)
    SoC_next = SoC - I * dt / capacity_in_coulombs
Negative P (regen) gives negative current, so SoC goes up.

Because Voc now depends on SoC, and SoC depends on the current, the steps have
to be calculated one after another (a loop), not all at once.
Set ocv_fraction to all 1.0 in params.py to get the old constant-voltage battery.
"""

import numpy as np
from params import PARAMS


def ocv_curve(soc, params=PARAMS):
    """Open-circuit voltage (V) at a given SoC (0..1)."""
    soc = np.clip(soc, 0.0, 1.0)
    return params["battery_voc"] * np.interp(soc, params["ocv_soc"], params["ocv_fraction"])


def battery_block(t, p_dc, params=PARAMS):
    t = np.asarray(t, dtype=float)
    p_dc = np.asarray(p_dc, dtype=float)

    r = params["battery_resistance"]
    cap_as = params["battery_capacity_kwh"] * 1000.0 / params["battery_voc"] * 3600.0  # A*s
    dt = np.diff(t, prepend=t[0])                              # first step = 0

    n = len(t)
    current = np.zeros(n)
    voltage = np.zeros(n)
    voc_arr = np.zeros(n)
    soc = np.zeros(n)
    energy_ws = 0.0

    s = params["soc_start"]
    for k in range(n):
        voc = float(ocv_curve(s, params))
        disc = voc**2 - 4.0 * r * p_dc[k]
        if disc < 0:
            raise ValueError("Power demand is too high for this battery model "
                             "(voltage would collapse). Check parameters.")
        i = (voc - np.sqrt(disc)) / (2.0 * r)
        current[k] = i
        voltage[k] = voc - i * r
        voc_arr[k] = voc
        s = s - i * dt[k] / cap_as          # SoC after this step
        soc[k] = s
        energy_ws += voc * i * dt[k]

    return {
        "current": current,
        "voltage": voltage,
        "voc": voc_arr,
        "soc": soc,
        "energy_kwh": energy_ws / 3.6e6,       # energy taken from the cells (incl. I^2 R loss)
    }


if __name__ == "__main__":
    from vehicle_block import vehicle_block, simple_profile
    from gearbox_block import gearbox_block
    from motor_block import motor_block
    from inverter_block import inverter_block

    def chain(t, v, p):
        veh = vehicle_block(t, v, p)
        gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"], p)
        mot = motor_block(gb["torque_motor"], gb["speed_motor"], p)
        inv = inverter_block(mot["p_elec"], p)
        bat = battery_block(t, inv["p_dc"], p)
        dist_km = np.sum(v * np.diff(t, prepend=t[0])) / 1000
        return inv, bat, dist_km

    # --- Test 1: the voltage curve itself ---
    print("Open-circuit voltage vs SoC:")
    for s in (1.0, 0.8, 0.5, 0.2, 0.1, 0.0):
        print(f"  SoC {s * 100:3.0f} % -> {float(ocv_curve(s)):6.1f} V")

    # --- Test 2: 10 minutes at a steady 50 km/h on a flat road ---
    t = np.arange(0, 601, 1.0)
    v = np.full_like(t, 50 / 3.6)
    inv, bat, dist = chain(t, v, PARAMS)
    print("\n10 min at steady 50 km/h:")
    print(f"  Battery DC power : {inv['p_dc'][300] / 1000:.2f} kW")
    print(f"  Open-circuit V   : {bat['voc'][300]:.1f} V")
    print(f"  Terminal voltage : {bat['voltage'][300]:.1f} V")
    print(f"  V x I check      : {bat['voltage'][300] * bat['current'][300] / 1000:.2f} kW (should equal DC power)")
    print(f"  SoC              : 100.00 % -> {bat['soc'][-1] * 100:.2f} %")
    print(f"  Consumption      : {bat['energy_kwh'] / dist * 100:.1f} kWh/100 km")

    # --- Test 3: same drive starting at 15 % SoC: the voltage is lower, current higher ---
    low = {**PARAMS, "soc_start": 0.15}
    inv, bat, dist = chain(t, v, low)
    print("\nSame drive starting at 15 % SoC:")
    print(f"  Open-circuit V   : {bat['voc'][300]:.1f} V   (lower: battery nearly empty)")
    print(f"  Current          : {bat['current'][300]:.1f} A  (higher for the same power)")

    # --- Test 4: accelerate / hold / brake, with 60 % regen ---
    regen_params = {**PARAMS, "regen_fraction": 0.6}
    t, v = simple_profile()
    inv, bat, dist = chain(t, v, regen_params)
    print("\nAccelerate / hold / brake, 60 % regen:")
    print(f"  Peak current     : {bat['current'].max():.1f} A")
    print(f"  Min current      : {bat['current'].min():.1f} A (negative = charging)")
    print(f"  Min voltage      : {bat['voltage'].min():.1f} V")
    print(f"  Final SoC        : {bat['soc'][-1] * 100:.2f} %")
