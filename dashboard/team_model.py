"""Connects the team's work for the dashboard.

Car values   : Pratibha Gyawali's final vehicle sheet (vehicle-parameters/Polestar4_Vehicle_Parameters.docx),
               as set in Mamata's params.py
Model        : Mamata Nepal's powertrain model ("Modelling and simulation/"), used as it is
Analytics    : Sajib Chandra Das's energy analytics (energy-analytics/)
Drive cycle  : WLTP (WLTC Class 3), Mamata's wltp.csv

Mamata's files are not changed. The dashboard runs her model with the team baseline
(full regen, 0.3 kW auxiliary load), the same as her own scripts.
"""
import os
import sys

import numpy as np
import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM_DIR = os.path.join(REPO_ROOT, "Modelling and simulation")
ANALYTICS_SRC = os.path.join(REPO_ROOT, "energy-analytics", "src")
for path in (SIM_DIR, ANALYTICS_SRC):
    if path not in sys.path:
        sys.path.insert(0, path)
sys.dont_write_bytecode = True     # leave no cache files in Mamata's folder

from params import PARAMS                          # noqa: E402  Mamata
from drive_cycle import load_wltp                  # noqa: E402  Mamata
from powertrain import run_powertrain              # noqa: E402  Mamata
from simulate import drive_until_empty             # noqa: E402  Mamata
from temperature import params_at_temperature      # noqa: E402  Mamata
from charging import charge                        # noqa: E402  Mamata
from energy_analytics import analytics, schema     # noqa: E402  Sajib
from energy_analytics.team_model import phase_names  # noqa: E402  Sajib

# Team baseline, the same as in Mamata's scripts
TEAM_PARAMS = {**PARAMS, "regen_fraction": 1.0, "aux_power": 300.0}


def load_cycle():
    """WLTP: time_s, speed_kmh, phase."""
    t, v = load_wltp()
    return pd.DataFrame({"time_s": t, "speed_kmh": v * 3.6, "phase": phase_names(t)})


def run(params, cycle, slope_deg=0.0, speed_scale=1.0, with_range=True):
    """Run Mamata's model once and return (signals table for the charts, summary, analytics data)."""
    t = cycle["time_s"].to_numpy(dtype=float)
    v = cycle["speed_kmh"].to_numpy(dtype=float) / 3.6 * speed_scale
    r = run_powertrain(t, v, params, slope_deg=slope_deg)

    rpm = 60.0 / (2.0 * np.pi)
    df = pd.DataFrame({
        "time_s": t,
        "phase": cycle["phase"].to_numpy(),
        "vehicle_speed_kmh": r["v"] * 3.6,
        "wheel_speed_rpm": r["speed_wheel"] * rpm,
        "wheel_torque_Nm": r["torque_wheel"],
        "wheel_power_kW": r["p_wheel"] / 1000.0,
        "motor_speed_rpm": r["speed_motor"] * rpm,
        "motor_torque_Nm": r["torque_motor"],
        "motor_power_kW": r["p_mech"] / 1000.0,
        "inverter_ac_output_power_kW": r["p_elec"] / 1000.0,
        "inverter_dc_input_power_kW": r["p_dc"] / 1000.0,
        "auxiliary_power_kW": r["p_aux"] / 1000.0,
        "battery_power_kW": r["voltage"] * r["current"] / 1000.0,   # at the battery terminals
        "battery_voltage_V": r["voltage"],
        "battery_current_A": r["current"],
        "battery_soc_pct": r["soc"] * 100.0,
    })
    drive = df["battery_power_kW"] > 0.5
    regen = (df["wheel_power_kW"] < -0.5) & (df["battery_power_kW"] < -0.1)
    eff = np.where(drive, df["wheel_power_kW"] / df["battery_power_kW"].where(drive) * 100.0,
                   np.where(regen, df["battery_power_kW"].abs() / df["wheel_power_kW"].abs().where(regen) * 100.0,
                            np.nan))
    df["system_efficiency_pct"] = np.clip(eff, 0.0, 100.0)

    analytics_df = to_analytics_format(cycle, r, params)
    k = analytics.kpis(analytics_df)
    summary = {
        "consumption_kwh_100km": k["Consumption [kWh/100 km]"],
        # Mamata's range: the cycle repeated from 100 % down to 10 % SoC
        "range_km": drive_until_empty(t, v / speed_scale, params, slope_deg, speed_scale)["range_km"]
                    if with_range else float("nan"),
        "distance_km": k["Distance [km]"],
        "friction_kwh": float(r["friction_kwh"]),
        "overload_steps": int(r["overload"].sum()),
        "aux_kw": float(params["aux_power"]) / 1000.0,
        "capacity_kwh": float(params["battery_capacity_kwh"]),
    }
    return df, summary, analytics_df


def to_analytics_format(cycle, r, params):
    """Mamata's signals renamed to the analytics data format (no physics changed).
    Each loss = power in - power out."""
    heat_brakes = -r["torque_friction"] * r["speed_wheel"]
    out = pd.DataFrame({
        "time_s": cycle["time_s"].to_numpy(dtype=float),
        "speed_mps": r["v"],
        "accel_mps2": r["a"],
        "phase": cycle["phase"].to_numpy(),
        "force_aero_N": r["f_drag"],
        "force_roll_N": r["f_roll"],
        "force_grade_N": r["f_slope"],
        "force_inertia_N": r["f_accel"],
        "power_wheel_W": r["p_wheel"],
        "power_friction_brake_W": heat_brakes,
        "power_motor_mech_W": r["p_mech"],
        "power_motor_elec_W": r["p_elec"],
        "loss_gear_W": r["p_mech"] - r["p_wheel"] - heat_brakes,
        "loss_motor_W": r["p_elec"] - r["p_mech"],
        "loss_inverter_W": r["p_dc"] - r["p_elec"],
        "power_aux_W": r["p_aux"],
        "voltage_V": r["voltage"],
        "current_A": r["current"],
        "power_battery_W": r["voltage"] * r["current"],
        "loss_battery_W": r["current"] ** 2 * params["battery_resistance"],
        "soc": r["soc"],
    })
    # 1801 points (0..1800 s): keep the 1800 one-second steps the analytics expect
    return out.iloc[:-1].reset_index(drop=True)
