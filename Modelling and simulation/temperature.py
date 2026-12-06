"""
Temperature effects
-------------------
params_at_temperature(params, temp_c) returns a copy of the parameters adjusted
for the outside temperature. Nothing else in the model changes: the blocks just
get different numbers.

What changes (all [ASSUMED] simple rules, see params.py):
  1. Cabin heating / cooling : the auxiliary load rises with the difference between
                               the outside and the cabin temperature
                               (hvac_w_per_deg * |cabin - outside|).
  2. Battery resistance      : grows when it is colder than 20 C
                               (resistance_per_deg per degree).
  3. Usable battery capacity : shrinks when it is colder than 20 C
                               (capacity_per_deg per degree).
"""

import numpy as np

from params import PARAMS


def params_at_temperature(params, temp_c):
    p = dict(params)
    cold = max(0.0, 20.0 - temp_c)

    hvac = p["hvac_w_per_deg"] * abs(p["cabin_temp_c"] - temp_c)
    p["aux_power"] = params["aux_power"] + hvac
    p["battery_resistance"] = params["battery_resistance"] * float(np.exp(p["resistance_per_deg"] * cold))
    p["battery_capacity_kwh"] = params["battery_capacity_kwh"] * (1.0 - p["capacity_per_deg"] * cold)
    p["ambient_temp_c"] = temp_c
    return p


if __name__ == "__main__":
    print(f"{'Temp':>6s}{'Aux kW':>9s}{'Resistance':>12s}{'Capacity kWh':>14s}")
    for temp in (35, 20, 10, 0, -10, -20):
        p = params_at_temperature(PARAMS, temp)
        print(f"{temp:5d}C{p['aux_power'] / 1000:9.2f}{p['battery_resistance']:12.3f}{p['battery_capacity_kwh']:14.1f}")
