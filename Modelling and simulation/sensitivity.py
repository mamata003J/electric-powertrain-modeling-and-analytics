"""
Sensitivity test (WLTP)
-----------------------
Change ONE parameter at a time and see how much the consumption changes.
  - most parameters: -10 % and +10 %
  - gearbox efficiency: -2 and +2 percentage points (+10 % would go above 100 %)
  - motor and inverter: their LOSSES are changed by -20 % and +20 % (the efficiency
    comes from a loss map now, so the losses are what is scaled)
Output: sensitivity_results.csv and sensitivity_results.png (tornado chart).

Run:  python sensitivity.py
"""

import csv

from params import PARAMS
from drive_cycle import load_wltp
from powertrain import run_powertrain

BASE = {**PARAMS, "regen_fraction": 1.0, "aux_power": 300.0}   # team baseline (was 0.6 regen, 500 W aux)

# (parameter, label, kind)  kind: "rel" = +-10 %, "loss" = +-20 % of the losses, "pts" = +-2 points
TESTS = [
    ("mass",              "Vehicle mass",               "rel"),
    ("Cd",                "Drag coefficient (Cd)",      "rel"),
    ("area",              "Frontal area",               "rel"),
    ("Crr",               "Rolling resistance (Crr)",   "rel"),
    ("aux_power",         "Auxiliary load",             "rel"),
    # "Regen share of braking" removed: the team baseline already uses full regen (1.0)
    ("battery_resistance", "Battery resistance",        "rel"),
    ("gearbox_eff",       "Gearbox efficiency",         "pts"),
    ("motor_eff",         "Motor efficiency",           "pts"),   # was motor losses -/+20 % (loss map)
    ("inverter_eff",      "Inverter efficiency",        "pts"),   # was inverter losses -/+20 % (loss map)
]


def consumption(params, t, v):
    return run_powertrain(t, v, params)["kwh_per_100km"]


def main():
    t, v = load_wltp()
    base = consumption(BASE, t, v)
    print(f"Baseline: {base:.2f} kWh/100 km  (WLTP, full regen, 0.3 kW aux)\n")

    rows = []
    for key, label, kind in TESTS:
        out = {}
        for sign, tag in ((-1, "low"), (+1, "high")):
            p = dict(BASE)
            if kind == "rel":
                p[key] = BASE[key] * (1 + sign * 0.10)
            elif kind == "loss":
                p[key] = BASE[key] * (1 + sign * 0.20)
            else:
                p[key] = min(BASE[key] + sign * 0.02, 1.0)
            out[tag] = (consumption(p, t, v) / base - 1) * 100
        rows.append({"parameter": label,
                     "change": {"rel": "-/+10 %", "loss": "-/+20 %", "pts": "-/+2 points"}[kind],
                     "consumption_change_low_pct": out["low"],
                     "consumption_change_high_pct": out["high"],
                     "swing_pct": abs(out["high"] - out["low"])})
    rows.sort(key=lambda r: -r["swing_pct"])

    with open("sensitivity_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(x, 2) if isinstance(x, float) else x) for k, x in r.items()})

    print(f"{'Parameter':28s}{'Change':>14s}{'low':>9s}{'high':>9s}")
    for r in rows:
        print(f"{r['parameter']:28s}{r['change']:>14s}{r['consumption_change_low_pct']:8.1f}%"
              f"{r['consumption_change_high_pct']:8.1f}%")
    print("Saved: sensitivity_results.csv")
    try:
        plot(rows, base)
    except ImportError:
        print("(matplotlib not installed, skipping chart)")


def plot(rows, base):
    import matplotlib.pyplot as plt

    ink, muted, grid = "#1f2937", "#6b7280", "#e5e7eb"
    blue, orange = "#2563eb", "#d97706"

    rows = rows[::-1]                                   # biggest effect at the top
    labels = [f"{r['parameter']}  ({r['change']})" for r in rows]
    fig, ax = plt.subplots(figsize=(9.5, 5))
    y = range(len(rows))
    for i, r in zip(y, rows):
        ax.barh(i, r["consumption_change_low_pct"], color=blue, height=0.6)
        ax.barh(i, r["consumption_change_high_pct"], color=orange, height=0.6)
        for val in (r["consumption_change_low_pct"], r["consumption_change_high_pct"]):
            ax.text(val + (0.1 if val >= 0 else -0.1), i, f"{val:+.1f}%", va="center",
                    ha="left" if val >= 0 else "right", fontsize=8, color=ink)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=9, color=ink)
    ax.axvline(0, color=muted, linewidth=1)
    ax.set_xlabel(f"Change in consumption (baseline {base:.1f} kWh/100 km)", color=ink, fontsize=9)
    lim = max(max(abs(r["consumption_change_low_pct"]), abs(r["consumption_change_high_pct"])) for r in rows)
    ax.set_xlim(-lim * 1.3, lim * 1.3)
    ax.grid(True, axis="x", color=grid)
    ax.set_axisbelow(True)
    ax.tick_params(colors=muted, labelsize=8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(grid)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=blue, label="Parameter lower"),
                       Patch(color=orange, label="Parameter higher")],
              frameon=False, fontsize=8, loc="lower right")
    ax.set_title("Sensitivity test: what changes consumption most (WLTP, stand-in car)",
                 color=ink, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig("sensitivity_results.png", dpi=150)
    print("Saved: sensitivity_results.png")


if __name__ == "__main__":
    main()
