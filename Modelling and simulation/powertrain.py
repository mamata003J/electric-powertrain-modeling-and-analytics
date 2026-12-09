"""
Full powertrain chain
---------------------
speed profile -> vehicle -> gearbox -> motor -> inverter -> battery

Run:  python powertrain.py     (uses wltp.csv in the same folder)
"""

import csv

import numpy as np

from params import PARAMS
from drive_cycle import load_wltp, describe_cycle
from vehicle_block import vehicle_block
from gearbox_block import gearbox_block
from motor_block import motor_block
from inverter_block import inverter_block
from battery_block import battery_block


def run_powertrain(t, v, params=PARAMS, slope_deg=0.0):
    """Run the whole chain and return every signal in one dictionary."""
    veh = vehicle_block(t, v, params, slope_deg)
    gb = gearbox_block(veh["torque_wheel"], veh["speed_wheel"], params)
    mot = motor_block(gb["torque_motor"], gb["speed_motor"], params)
    inv = inverter_block(mot["p_elec"], params)

    # Auxiliary loads (lights, electronics, pumps, climate) are a constant draw
    # on the battery, in addition to what the inverter takes for driving.
    p_aux = np.full_like(inv["p_dc"], params["aux_power"])
    p_batt = inv["p_dc"] + p_aux
    bat = battery_block(t, p_batt, params)

    dt = np.diff(t, prepend=t[0])
    distance_km = np.sum(v * dt) / 1000.0

    return {
        **veh, **gb, **mot, **inv, **bat,
        "p_aux": p_aux,
        "friction_kwh": -np.sum(gb["torque_friction"] * veh["speed_wheel"] * dt) / 3.6e6,
        "p_batt": p_batt,
        "distance_km": distance_km,
        "kwh_per_100km": bat["energy_kwh"] / distance_km * 100.0,
    }


def summary(r, label=""):
    print(f"--- {label} ---")
    print(f"  Distance            : {r['distance_km']:.2f} km")
    print(f"  Peak wheel power    : {r['p_wheel'].max() / 1000:.1f} kW")
    print(f"  Auxiliary load      : {r['p_aux'][0] / 1000:.2f} kW (constant)")
    print(f"  Peak battery power  : {r['p_batt'].max() / 1000:.1f} kW")
    print(f"  Peak battery current: {r['current'].max():.0f} A")
    print(f"  Min terminal voltage: {r['voltage'].min():.1f} V")
    print(f"  Final SoC           : {r['soc'][-1] * 100:.2f} %")
    print(f"  Energy used         : {r['energy_kwh']:.3f} kWh")
    print(f"  Consumption         : {r['kwh_per_100km']:.1f} kWh/100 km")
    print(f"  Lost in friction brk: {r['friction_kwh']:.3f} kWh")
    print(f"  Motor overload steps: {int(r['overload'].sum())}")


def plot_results(t, r, filename="powertrain_results.png", title="WLTP cycle"):
    import matplotlib.pyplot as plt

    ink, muted, grid, line = "#1f2937", "#6b7280", "#e5e7eb", "#2563eb"

    panels = [
        (r["v"] * 3.6, "Speed (km/h)"),
        (r["p_wheel"] / 1000, "Wheel power (kW)"),
        (r["p_batt"] / 1000, "Battery power (kW)"),
        (r["soc"] * 100, "State of charge (%)"),
    ]
    fig, axes = plt.subplots(len(panels), 1, sharex=True, figsize=(9, 8))
    for ax, (y, label) in zip(axes, panels):
        ax.plot(t, y, color=line, linewidth=1.5)
        ax.set_ylabel(label, color=ink, fontsize=9)
        ax.grid(True, color=grid, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=muted, labelsize=8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(grid)
    axes[-1].set_xlabel("Time (s)", color=ink, fontsize=9)
    fig.suptitle(f"EV powertrain model: {title}", color=ink, fontsize=11)
    fig.tight_layout()
    fig.savefig(filename, dpi=130)
    print(f"Saved plot: {filename}")


def export_csv(t, r, filename):
    """
    Save the results as a CSV file, one row per time step, in the units used in
    the team's signal sheet (kW, rpm, %, km/h).

    Sign convention: positive = driving / battery discharging,
                     negative = braking / battery charging (regen).
    """
    rpm = 60.0 / (2.0 * np.pi)          # rad/s -> rpm
    columns = [
        ("time_s",                     t),
        ("vehicle_speed_kmh",          r["v"] * 3.6),
        ("wheel_speed_rpm",            r["speed_wheel"] * rpm),
        ("wheel_torque_Nm",            r["torque_wheel"]),
        ("wheel_power_kW",             r["p_wheel"] / 1000),
        ("motor_speed_rpm",            r["speed_motor"] * rpm),
        ("motor_torque_Nm",            r["torque_motor"]),
        ("motor_power_kW",             r["p_mech"] / 1000),       # shaft power
        ("inverter_ac_output_power_kW", r["p_elec"] / 1000),      # power to the motor
        ("inverter_dc_input_power_kW", r["p_dc"] / 1000),         # power from the battery
        ("auxiliary_power_kW",         r["p_aux"] / 1000),
        ("battery_power_kW",           r["p_batt"] / 1000),       # drive + auxiliary
        ("battery_voltage_V",          r["voltage"]),
        ("battery_current_A",          r["current"]),
        ("battery_soc_pct",            r["soc"] * 100),
    ]
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([name for name, _ in columns])
        for i in range(len(t)):
            writer.writerow([f"{values[i]:.4f}" for _, values in columns])
    print(f"Saved data: {filename}")


if __name__ == "__main__":
    t, v = load_wltp()
    describe_cycle(t, v)
    print()

    # Team baseline: full regen, 0.3 kW auxiliary load
    base = {**PARAMS, "regen_fraction": 1.0, "aux_power": 300.0}

    # No regenerative braking
    r_no = run_powertrain(t, v, {**base, "regen_fraction": 0.0})
    summary(r_no, "No regen")
    export_csv(t, r_no, "powertrain_results_wltp_no_regen.csv")

    # With regenerative braking (team baseline). The file name is kept so the dashboard still finds it.
    r_re = run_powertrain(t, v, base)
    summary(r_re, "Regen (team baseline)")
    export_csv(t, r_re, "powertrain_results_wltp_regen60.csv")

    try:
        plot_results(t, r_re, "powertrain_results_wltp.png", "WLTP cycle")
    except ImportError:
        print("(matplotlib not installed, skipping plot)")
