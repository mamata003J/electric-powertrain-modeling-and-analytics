"""
Scenario simulation (WLTP)
--------------------------
Runs the powertrain model under different conditions and compares them.
Output: scenario_results.csv (table) and scenario_results.png (chart).

Range = how far the car drives from 100 % down to 10 % SoC, repeating the
WLTP cycle again and again (simulate.py). The battery voltage now falls as the
battery empties, so the later cycles are a little harder on the battery than
the first one, and the range comes from the real repeated run.

Run:  python scenarios.py
"""

import csv

import numpy as np

from params import PARAMS
from drive_cycle import load_wltp
from powertrain import run_powertrain
from simulate import drive_until_empty
from temperature import params_at_temperature

SOC_WINDOW = 0.90          # 100 % -> 10 %

BASE = {**PARAMS, "regen_fraction": 1.0, "aux_power": 300.0}   # team baseline (was 0.6 regen, 500 W aux)


def run_case(name, t, v, params, slope_deg=0.0, speed_scale=1.0):
    vs = v * speed_scale
    r = run_powertrain(t, vs, params, slope_deg)
    km = r["distance_km"]
    trip = drive_until_empty(t, v, params, slope_deg, speed_scale, soc_end=1.0 - SOC_WINDOW)
    return {
        "scenario": name,
        "consumption_kwh_100km": r["kwh_per_100km"],
        "range_km": trip["range_km"],
        "soc_end_pct": r["soc"][-1] * 100,
        "peak_battery_kw": r["p_batt"].max() / 1000,
        "peak_motor_torque_Nm": float(np.max(np.abs(r["torque_motor"]))),
        "overload_steps": int(r["overload"].sum()),
    }


def main():
    t, v = load_wltp()
    # Hilly route: 3 % uphill for the first half of the DISTANCE, 3 % downhill for the
    # second half, so the car ends at the same height it started (the cycle's first
    # half in time covers less distance, so the split is made by distance).
    grade = np.degrees(np.arctan(0.03))
    dist = np.cumsum(v * np.diff(t, prepend=t[0]))
    hilly = np.where(dist < dist[-1] / 2, grade, -grade)

    cases = [
        ("Baseline (full regen, 0.3 kW aux)", BASE, 0.0, 1.0),
        ("No regenerative braking",          {**BASE, "regen_fraction": 0.0}, 0.0, 1.0),
        ("Cool day (0 C)",                   params_at_temperature(BASE, 0.0), 0.0, 1.0),
        ("Winter (-10 C)",                   params_at_temperature(BASE, -10.0), 0.0, 1.0),
        ("Hot day (35 C, air conditioning)", params_at_temperature(BASE, 35.0), 0.0, 1.0),
        ("+300 kg (passengers, luggage)",    {**BASE, "mass": BASE["mass"] + 300}, 0.0, 1.0),
        ("Hilly route (3% up, then 3% down)", BASE, hilly, 1.0),
        ("Gentle driving (90% of speed)",    BASE, 0.0, 0.9),
        ("Aggressive driving (110% of speed)", BASE, 0.0, 1.1),
    ]
    rows = [run_case(n, t, v, p, s, k) for n, p, s, k in cases]

    base = rows[0]
    for r in rows:
        r["range_change_pct"] = (r["range_km"] / base["range_km"] - 1) * 100

    with open("scenario_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(x, 2) if isinstance(x, float) else x) for k, x in r.items()})

    print(f"{'Scenario':38s}{'kWh/100km':>10s}{'Range km':>10s}{'vs base':>9s}{'Peak kW':>9s}{'Overload':>9s}")
    for r in rows:
        print(f"{r['scenario']:38s}{r['consumption_kwh_100km']:10.1f}{r['range_km']:10.0f}"
              f"{r['range_change_pct']:8.1f}%{r['peak_battery_kw']:9.1f}{r['overload_steps']:9d}")
    print("Saved: scenario_results.csv")

    try:
        plot(rows)
    except ImportError:
        print("(matplotlib not installed, skipping chart)")


def plot(rows):
    import matplotlib.pyplot as plt

    ink, muted, grid = "#1f2937", "#6b7280", "#e5e7eb"
    blue, grey = "#2563eb", "#9ca3af"

    names = [r["scenario"] for r in rows][::-1]
    rng = [r["range_km"] for r in rows][::-1]
    cons = [r["consumption_kwh_100km"] for r in rows][::-1]
    colors = [grey] * (len(rows) - 1) + [blue]          # baseline highlighted

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 5.4), sharey=True)
    for ax, vals, title, fmt in ((a1, rng, "Range (km, 100% to 10% SoC)", "{:.0f}"),
                                 (a2, cons, "Consumption (kWh/100 km)", "{:.1f}")):
        ax.barh(names, vals, color=colors)
        for i, x in enumerate(vals):
            ax.text(x, i, " " + fmt.format(x), va="center", fontsize=8, color=ink)
        ax.set_title(title, fontsize=10, color=ink, loc="left")
        ax.set_xlim(0, max(vals) * 1.15)
        ax.tick_params(colors=muted, labelsize=8)
        ax.grid(True, axis="x", color=grid)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(grid)
    fig.suptitle("EV powertrain simulation: WLTP scenarios (stand-in car)", color=ink, fontsize=11)
    fig.tight_layout()
    fig.savefig("scenario_results.png", dpi=150)
    print("Saved: scenario_results.png")


if __name__ == "__main__":
    main()
