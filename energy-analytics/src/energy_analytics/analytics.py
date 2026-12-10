"""Energy and performance analytics for EV powertrain data.

All functions take a DataFrame that follows `schema.COLUMNS` (SI units, sign
convention: + traction / discharge, - regeneration / charge) and return plain
numbers or DataFrames. They do not depend on where the data came from
(Mamata's powertrain model now, measured CAN/OBD data from the car later).

Core relationships
------------------
* Electrical power      P = V * I
* Mechanical power      P = T * omega
* Energy                E = integral P(t) dt   (sum of P x dt, using the real time step)
* Efficiency            eta = E_out / E_in     (energy-weighted, not a mean of ratios)
* Consumption           kWh/100 km = E_net [kWh] / distance [km] * 100

Energy is counted as the energy taken from the battery cells: power at the terminals
(V x I) plus the battery's internal loss (I^2 R), when the data has that loss column.
This is the same rule as in Mamata's model.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

J_PER_KWH = 3.6e6


def _dt(df: pd.DataFrame) -> np.ndarray:
    """Time step of each row [s]. The last row repeats the previous step."""
    t = df["time_s"].to_numpy(dtype=float)
    dt = np.diff(t)
    return np.append(dt, dt[-1] if len(dt) else 1.0)


def safe_divide(a, b) -> float:
    """a / b, but NaN (not a number) instead of a crash or infinity when b is 0.

    Used for every ratio below, e.g. consumption when the car did not move
    (distance 0) or regen share when the battery gave no energy.
    """
    return float(a) / float(b) if b != 0 else float("nan")


def energy_kwh(power_w, dt) -> float:
    """Energy [kWh] = sum of power [W] x time step [s], divided by 3.6 million."""
    return float(np.sum(np.asarray(power_w) * dt) / J_PER_KWH)


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    """Add cumulative distance/energy columns and instantaneous efficiencies."""
    out = df.copy()
    dt = _dt(out)
    p = out["power_battery_W"].to_numpy()
    out["distance_km"] = np.cumsum(out["speed_mps"].to_numpy() * dt) / 1000
    out["energy_traction_kWh"] = np.cumsum(np.clip(p, 0, None) * dt) / J_PER_KWH
    out["energy_regen_kWh"] = np.cumsum(np.clip(-p, 0, None) * dt) / J_PER_KWH
    out["energy_net_kWh"] = out["energy_traction_kWh"] - out["energy_regen_kWh"]

    # instantaneous efficiencies, only where the power flow is meaningful (> 2 kW)
    if {"power_motor_mech_W", "power_motor_elec_W"} <= set(out):
        mech, elec = out["power_motor_mech_W"], out["power_motor_elec_W"]
        motoring = (mech > 2000) & (elec > 0)
        generating = (mech < -2000) & (elec < 0)
        eff = pd.Series(np.nan, index=out.index)
        eff[motoring] = mech[motoring] / elec[motoring]
        eff[generating] = elec[generating] / mech[generating]
        out["eff_motor"] = eff
    if "power_wheel_W" in out:
        drive = out["power_battery_W"] - out.get("power_aux_W", 0)
        pw = out["power_wheel_W"]
        eff = pd.Series(np.nan, index=out.index)
        trac = (pw > 2000) & (drive > 0)
        eff[trac] = pw[trac] / drive[trac]
        regen = (drive < -2000) & (pw < 0)
        braking_used = pw - out.get("power_friction_brake_W", 0)   # wheel power sent to motor
        eff[regen] = drive[regen] / braking_used[regen]
        out["eff_powertrain"] = eff
    return out


def cell_power(df: pd.DataFrame) -> np.ndarray:
    """Power taken from the battery cells: terminal power + internal loss (if known)."""
    p = df["power_battery_W"].to_numpy()
    if "loss_battery_W" in df:
        p = p + df["loss_battery_W"].to_numpy()
    return p


def kpis(df: pd.DataFrame, usable_capacity_kwh: float | None = None) -> dict:
    """Headline KPIs for one run."""
    dt = _dt(df)
    v = df["speed_mps"].to_numpy()
    p = df["power_battery_W"].to_numpy()        # at the terminals: used for peak power
    pc = cell_power(df)                         # from the cells: used for energy
    distance_km = float(np.sum(v * dt) / 1000)
    duration_s = float(np.sum(dt))

    e_trac = energy_kwh(np.clip(pc, 0, None), dt)
    e_regen = energy_kwh(np.clip(-pc, 0, None), dt)
    e_net = e_trac - e_regen
    soc = df["soc"].to_numpy()
    d_soc = float(soc[0] - soc[-1])

    k = {
        "Duration [s]": duration_s,
        "Distance [km]": distance_km,
        "Average speed [km/h]": safe_divide(distance_km, duration_s / 3600),
        "Max speed [km/h]": float(v.max() * 3.6),
        "Peak traction power [kW]": float(p.max() / 1000),
        "Peak regen power [kW]": float(max(0.0, -p.min()) / 1000),   # 0 if the battery was never charged
        "Average traction power [kW]": float(p[p > 0].mean() / 1000) if (p > 0).any() else 0.0,
        "Battery energy out [kWh]": e_trac,
        "Energy regenerated [kWh]": e_regen,
        "Net battery energy [kWh]": e_net,
        "Consumption [kWh/100 km]": safe_divide(e_net, distance_km) * 100,
        "Consumption [Wh/km]": safe_divide(e_net, distance_km) * 1000,
        "Regen share of energy out [%]": safe_divide(e_regen, e_trac) * 100,
        "SOC start [%]": float(soc[0] * 100),
        "SOC end [%]": float(soc[-1] * 100),
        "SOC used [%-points]": d_soc * 100,
    }
    if usable_capacity_kwh:
        # range only makes sense if the car used energy (net > 0) and moved
        per_km = safe_divide(e_net, distance_km)
        k["Estimated range [km]"] = safe_divide(usable_capacity_kwh, per_km) if per_km > 0 else float("nan")

    if {"power_motor_mech_W", "power_motor_elec_W"} <= set(df):
        mech, elec = df["power_motor_mech_W"].to_numpy(), df["power_motor_elec_W"].to_numpy()
        mot = (mech > 0) & (elec > 0)
        k["Motor efficiency, motoring [%]"] = safe_divide(mech[mot].sum(), elec[mot].sum()) * 100
    if "power_wheel_W" in df:
        pw = df["power_wheel_W"].to_numpy()
        drive = p - df.get("power_aux_W", pd.Series(0, index=df.index)).to_numpy()
        trac = (pw > 0) & (drive > 0)
        k["Battery-to-wheel efficiency [%]"] = safe_divide(pw[trac].sum(), drive[trac].sum()) * 100
        brake = np.clip(-pw, 0, None)
        k["Braking energy at wheels [kWh]"] = energy_kwh(brake, dt)
        # share of the wheel braking energy that comes back to the battery side (DC bus),
        # incl. the part used directly by the auxiliaries while braking.
        # The energy actually stored at the battery terminals is "Energy regenerated [kWh]".
        k["Braking energy returned to DC side [% of wheel braking]"] = safe_divide(
            energy_kwh(np.clip(-drive, 0, None), dt), k["Braking energy at wheels [kWh]"]) * 100
        k["Braking energy stored at terminals [% of wheel braking]"] = safe_divide(
            e_regen, k["Braking energy at wheels [kWh]"]) * 100
    return k


def energy_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Where the battery's net (chemical) energy goes over the run.

    Two energy boundaries, do not mix them:
      * terminal energy = sum of V x I at the battery terminals (used for consumption, kWh/100 km)
      * chemical energy = terminal energy + battery internal (I^2 R) losses
        = all the energy the cells gave up. This table splits the CHEMICAL energy.

    Uses the force and loss columns. The rows sum to the chemical energy;
    `balance_error_kWh` reports how well it closes. The "Group" column puts the
    rows into four simple groups for the figure; the detailed rows stay in the CSV.
    """
    dt = _dt(df)
    v = df["speed_mps"].to_numpy()
    rows = {
        "Aerodynamic drag": energy_kwh(df["force_aero_N"] * v, dt),
        "Rolling resistance": energy_kwh(df["force_roll_N"] * v, dt),
        "Road grade": energy_kwh(df["force_grade_N"] * v, dt),
        "Kinetic energy change": energy_kwh(df["force_inertia_N"] * v, dt),
        "Friction brakes": energy_kwh(df["power_friction_brake_W"], dt),
        "Gearbox losses": energy_kwh(df["loss_gear_W"], dt),
        "Motor losses": energy_kwh(df["loss_motor_W"], dt),
        "Inverter losses": energy_kwh(df["loss_inverter_W"], dt),
        "Battery internal losses": energy_kwh(df["loss_battery_W"], dt),
        "Auxiliary load": energy_kwh(df["power_aux_W"], dt),
    }
    groups = {
        "Aerodynamic drag": "Air drag",
        "Rolling resistance": "Rolling resistance",
        "Road grade": "Road grade and speed change",       # 0 on a flat cycle that starts and ends at rest
        "Kinetic energy change": "Road grade and speed change",
        "Friction brakes": "Component and braking losses",
        "Gearbox losses": "Component and braking losses",
        "Motor losses": "Component and braking losses",
        "Inverter losses": "Component and braking losses",
        "Battery internal losses": "Component and braking losses",
        "Auxiliary load": "Auxiliaries",
    }
    out = pd.DataFrame({"Energy [kWh]": rows})
    terminal = energy_kwh(df["power_battery_W"], dt)
    chem = terminal + energy_kwh(df["loss_battery_W"], dt)
    out["Share [%]"] = out["Energy [kWh]"] / chem * 100
    out["Group"] = [groups[name] for name in out.index]
    out.attrs["terminal_energy_kWh"] = terminal
    out.attrs["chemical_energy_kWh"] = chem
    out.attrs["balance_error_kWh"] = chem - out["Energy [kWh]"].sum()
    return out


def by_phase(df: pd.DataFrame) -> pd.DataFrame:
    """Distance, energy and consumption per drive-cycle phase."""
    d = df.assign(_dt=_dt(df))
    d["_dist"] = d["speed_mps"] * d["_dt"]
    pc = cell_power(df)
    d["_e"] = pc * d["_dt"]
    d["_regen"] = np.clip(-pc, 0, None) * d["_dt"]
    g = d.groupby("phase", sort=False)
    out = pd.DataFrame({
        "Duration [s]": g["_dt"].sum(),
        "Distance [km]": g["_dist"].sum() / 1000,
        "Average speed [km/h]": g["_dist"].sum() / g["_dt"].sum() * 3.6,
        "Net energy [kWh]": g["_e"].sum() / J_PER_KWH,
        "Regenerated [kWh]": g["_regen"].sum() / J_PER_KWH,
    })
    # a phase with no distance gets NaN instead of a division by zero
    out["Consumption [kWh/100 km]"] = (out["Net energy [kWh]"]
                                       / out["Distance [km]"].replace(0, np.nan) * 100)
    return out


def compare(results: dict[str, dict], baseline: str) -> pd.DataFrame:
    """Compare KPI dicts of several scenarios against a baseline."""
    cols = ["Consumption [kWh/100 km]", "Energy regenerated [kWh]",
            "SOC used [%-points]", "Peak traction power [kW]", "Range [km]"]
    t = pd.DataFrame({name: {c: k.get(c, np.nan) for c in cols} for name, k in results.items()}).T
    base = t.loc[baseline, "Consumption [kWh/100 km]"]
    t["Change vs baseline [%]"] = (t["Consumption [kWh/100 km]"] / base - 1) * 100
    return t
