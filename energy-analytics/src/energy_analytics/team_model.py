"""Connection to Mamata's powertrain model.

All data in the analytics comes from Mamata Nepal's model in "Modelling and simulation/"
(car values from Pratibha Gyawali's vehicle sheet, set in her params.py).
Her files are used as they are and are not changed. This module only:
  * runs her model on her WLTP cycle with the team baseline (full regen, 0.3 kW auxiliary load),
  * renames her signals to the analytics data format (SI units, + = battery discharging),
  * adds the WLTC phase names.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parents[3] / "Modelling and simulation"
if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))
sys.dont_write_bytecode = True     # leave no cache files in Mamata's folder

from params import PARAMS                    # noqa: E402  Mamata's parameters
from drive_cycle import load_wltp            # noqa: E402  Mamata's WLTP cycle
from powertrain import run_powertrain        # noqa: E402  Mamata's model
from simulate import drive_until_empty       # noqa: E402  Mamata's range run

# Team baseline, the same as in Mamata's scripts
BASELINE = {**PARAMS, "regen_fraction": 1.0, "aux_power": 300.0}

# WLTC Class 3 phases (UN GTR No. 15): last second of each phase
PHASES = [(589, "Low"), (1022, "Medium"), (1477, "High"), (1800, "Extra High")]


def phase_names(t):
    names = np.empty(len(t), dtype=object)
    start = -1
    for end, name in PHASES:
        names[(t > start) & (t <= end)] = name
        start = end
    return names


def run(changes=None):
    """Run Mamata's model with the baseline (plus any changes) and return one row per second."""
    params = {**BASELINE, **(changes or {})}
    t, v = load_wltp()
    r = run_powertrain(t, v, params)
    brakes = -r["torque_friction"] * r["speed_wheel"]          # heat in the friction brakes, W
    df = pd.DataFrame({
        "time_s": t,
        "speed_mps": r["v"],
        "accel_mps2": r["a"],
        "phase": phase_names(t),
        "force_aero_N": r["f_drag"],
        "force_roll_N": r["f_roll"],
        "force_grade_N": r["f_slope"],
        "force_inertia_N": r["f_accel"],
        "power_wheel_W": r["p_wheel"],
        "power_friction_brake_W": brakes,
        "power_motor_mech_W": r["p_mech"],
        "power_motor_elec_W": r["p_elec"],
        "loss_gear_W": r["p_mech"] - r["p_wheel"] - brakes,
        "loss_motor_W": r["p_elec"] - r["p_mech"],
        "loss_inverter_W": r["p_dc"] - r["p_elec"],
        "power_aux_W": r["p_aux"],
        "voltage_V": r["voltage"],
        "current_A": r["current"],
        "power_battery_W": r["voltage"] * r["current"],
        "loss_battery_W": r["current"] ** 2 * params["battery_resistance"],
        "soc": r["soc"],
    })
    # her model gives 1801 points (0..1800 s); the analytics use the 1800 one-second steps
    return df.iloc[:-1].reset_index(drop=True), params


def range_km(changes=None):
    """Mamata's range: WLTP repeated from 100 % down to 10 % SoC."""
    params = {**BASELINE, **(changes or {})}
    t, v = load_wltp()
    return drive_until_empty(t, v, params)["range_km"]
