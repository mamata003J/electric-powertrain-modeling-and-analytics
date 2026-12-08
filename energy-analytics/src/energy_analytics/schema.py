"""Data contract: the format every dataset must have before I analyse it.

Any data that goes into the analytics - from Mamata's model, from my reference
simulation, or later from real CAN/OBD logs of the showroom car - must use
these column names and units. validate() checks a dataset and returns a small
table of checks, so wrong data is caught before it gives wrong results.

Sign rule (used in the whole project)
-------------------------------------
* + power / current = energy flows from the battery to the wheels (driving)
* - power / current = energy flows back into the battery (regenerative braking)
* Losses are always >= 0
* All data in SI units (s, m/s, W, V, A, N, Nm, rad/s). km/h, kWh and
  kWh/100 km are only used in the results and figures.

What each analysis needs (for Mamata's model or real car data)
--------------------------------------------------------------
* KPIs, SOC, consumption, range (essential): the 6 required columns below
* Results per WLTC phase: + phase
* Efficiency KPIs (Fig 3): + power_wheel_W, power_motor_mech_W, power_motor_elec_W, power_aux_W
* Energy breakdown (Fig 4): + force_aero_N, force_roll_N, force_grade_N, force_inertia_N,
  power_friction_brake_W, loss_gear_W, loss_motor_W, loss_inverter_W, loss_battery_W, power_aux_W
"""
import numpy as np
import pandas as pd

# column name: (unit, required?, description)
# Required = the minimum that any data source (e.g. Mamata's model) must provide.
# The optional force and loss columns are needed only for the energy breakdown.
COLUMNS = {
    "time_s":            ("s",      True,  "Time since start of run"),
    "speed_mps":         ("m/s",    True,  "Vehicle speed"),
    "accel_mps2":        ("m/s^2",  False, "Vehicle acceleration"),
    "phase":             ("-",      False, "Drive-cycle phase label"),
    "force_aero_N":      ("N",      False, "Aerodynamic drag force"),
    "force_roll_N":      ("N",      False, "Rolling resistance force"),
    "force_grade_N":     ("N",      False, "Road-grade force (+ uphill)"),
    "force_inertia_N":   ("N",      False, "Inertial force (incl. rotating masses)"),
    "force_wheel_N":     ("N",      False, "Total tractive force at the wheels"),
    "power_wheel_W":     ("W",      False, "Mechanical power at the wheels (+ driving, - braking)"),
    "motor_speed_radps": ("rad/s",  False, "Motor shaft speed"),
    "motor_torque_Nm":   ("Nm",     False, "Motor shaft torque (+ motoring, - generating)"),
    "power_motor_mech_W":("W",      False, "Motor shaft mechanical power"),
    "power_motor_elec_W":("W",      False, "Motor electrical (AC side) power"),
    "voltage_V":         ("V",      True,  "Battery terminal voltage"),
    "current_A":         ("A",      True,  "Battery current (+ discharge, - charge)"),
    "power_battery_W":   ("W",      True,  "Battery terminal power = V x I"),
    "soc":               ("0-1",    True,  "Battery state of charge"),
    "ocv_V":             ("V",      False, "Battery open-circuit voltage"),
    "power_aux_W":       ("W",      False, "Auxiliary load on the HV battery"),
    "loss_gear_W":       ("W",      False, "Gearbox losses"),
    "loss_motor_W":      ("W",      False, "Motor losses"),
    "loss_inverter_W":   ("W",      False, "Inverter losses"),
    "loss_battery_W":    ("W",      False, "Battery internal (I^2 R) losses"),
    "power_friction_brake_W": ("W", False, "Braking power turned into heat in the friction brakes"),
}


def validate(df, power_tolerance=0.01):
    """Check a dataset against the data contract.

    Returns a table with one row per check: Check, Passed (True/False), Detail.
    """
    checks = []

    # 0) enough rows? (time steps, energy and SOC change need at least 2 rows)
    enough = len(df) >= 2
    checks.append(("Enough rows", enough, f"{len(df)} rows (minimum 2)"))
    if not enough:
        return pd.DataFrame(checks, columns=["Check", "Passed", "Detail"])   # can't check more

    # 1) all required columns present?
    missing = [col for col, (unit, required, desc) in COLUMNS.items() if required and col not in df]
    checks.append(("Required columns present", not missing, ", ".join(missing) or "all present"))
    if missing:
        return pd.DataFrame(checks, columns=["Check", "Passed", "Detail"])   # can't check more

    # 2) no empty values?
    n_missing = int(df.isna().sum().sum())
    checks.append(("No missing values", n_missing == 0, f"{n_missing} missing values"))

    # 3) time goes forward in equal steps?
    dt = np.diff(df["time_s"].to_numpy())
    if np.any(dt <= 0):
        checks.append(("Time checks", False, "time is not always increasing"))
    elif dt.max() - dt.min() > 1e-6:
        checks.append(("Time checks", False, f"time step is not constant ({dt.min():.3f}-{dt.max():.3f} s)"))
    else:
        checks.append(("Time checks", True, f"constant step of {dt[0]:g} s"))

    # 4) SOC between 0 and 1?
    soc = df["soc"]
    soc_ok = soc.min() >= 0 and soc.max() <= 1
    checks.append(("SOC checks", soc_ok, f"min {soc.min():.3f}, max {soc.max():.3f}"))

    # 5) battery power = voltage x current (within the tolerance)?
    error = (df["voltage_V"] * df["current_A"] - df["power_battery_W"]).abs().max()
    scale = df["power_battery_W"].abs().max() or 1.0
    checks.append(("Power checks", error / scale <= power_tolerance,
                   f"largest difference from V x I: {error:.0f} W"))

    # 6) speed never negative?
    speed_ok = bool((df["speed_mps"] >= 0).all())
    checks.append(("Speed checks", speed_ok, "no negative speed" if speed_ok else "negative speed found"))

    return pd.DataFrame(checks, columns=["Check", "Passed", "Detail"])


def all_passed(quality_table):
    """True if every check in the table from validate() passed."""
    return bool(quality_table["Passed"].all())


def stop_if_failed(quality_table):
    """Stop the program with a clear message if any data-quality check failed.

    All checks are critical: too few rows, wrong columns, gaps, bad time steps, impossible
    SOC, P != V x I or negative speed would all give wrong KPIs.
    """
    failed = quality_table[~quality_table["Passed"]]
    if len(failed) > 0:
        lines = [f"  - {row.Check}: {row.Detail}" for row in failed.itertuples()]
        raise ValueError("Data-quality check failed, analysis stopped:\n" + "\n".join(lines))
