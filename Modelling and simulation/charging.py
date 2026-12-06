"""
Charging (DC fast charger)
--------------------------
Simulates charging from a start SoC to an end SoC and plots power and SoC over time.

How the charging power is limited at each moment:
  1. the charger's maximum power (charger_power_kw in params.py)
  2. the battery's own limit, which stays high up to 50 % SoC and then tapers
     down to about 10 % of the maximum at 100 % (typical lithium-ion behaviour:
     the cells must not be pushed hard when nearly full) [ASSUMED]
  3. temperature: a cold battery accepts less (the taper is scaled by the
     capacity factor from temperature.py plus an extra cold limit) [ASSUMED]
The battery equations are the same as in battery_block.py (voltage source + resistance),
with negative power meaning charging.

Run:  python charging.py            (charges 10 % -> 80 % at 20 C and at -10 C)
"""

import numpy as np

from params import PARAMS
from battery_block import ocv_curve
from temperature import params_at_temperature


def battery_accept_kw(soc, params):
    """Maximum power the battery accepts at this SoC (kW)."""
    pmax = params["charger_power_kw"]
    taper = np.interp(soc, [0.0, 0.5, 0.8, 1.0], [1.0, 1.0, 0.45, 0.10])
    cold = max(0.0, 20.0 - params.get("ambient_temp_c", 20.0))
    cold_factor = max(0.25, 1.0 - 0.02 * cold)          # 2 % less per degree below 20 C
    return pmax * taper * cold_factor


def charge(params=PARAMS, soc_start=0.10, soc_end=0.80, dt=5.0, max_time_s=4 * 3600):
    r = params["battery_resistance"]
    cap_as = params["battery_capacity_kwh"] * 1000.0 / params["battery_voc"] * 3600.0
    s = soc_start
    t = 0.0
    rows = [(0.0, s, 0.0, float(ocv_curve(s, params)))]
    energy_ws = 0.0
    while s < soc_end and t < max_time_s:
        voc = float(ocv_curve(s, params))
        p = -battery_accept_kw(s, params) * 1000.0                       # W, negative = charging
        i = (voc - np.sqrt(voc**2 - 4.0 * r * p)) / (2.0 * r)           # A, negative
        s = s - i * dt / cap_as
        t += dt
        energy_ws += -voc * i * dt
        rows.append((t, s, -p / 1000.0, voc - i * r))
    a = np.array(rows)
    return {"t": a[:, 0], "soc": a[:, 1], "power_kw": a[:, 2], "voltage": a[:, 3],
            "time_min": t / 60.0, "energy_kwh": energy_ws / 3.6e6}


def main():
    import matplotlib.pyplot as plt

    ink, muted, grid = "#1f2937", "#6b7280", "#e5e7eb"
    cases = [("20 C", PARAMS, "#2563eb"), ("-10 C", params_at_temperature(PARAMS, -10.0), "#d97706")]

    fig, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(9, 6))
    print(f"Charging 10 % -> 80 % with a {PARAMS['charger_power_kw']:.0f} kW charger")
    for label, p, color in cases:
        res = charge(p)
        print(f"  {label:>6s}: {res['time_min']:.0f} min, {res['energy_kwh']:.1f} kWh into the cells, "
              f"peak {res['power_kw'].max():.0f} kW")
        a1.plot(res["t"] / 60, res["power_kw"], color=color, linewidth=1.8, label=label)
        a2.plot(res["t"] / 60, res["soc"] * 100, color=color, linewidth=1.8, label=label)
    a1.set_ylabel("Charging power (kW)", color=ink, fontsize=9)
    a2.set_ylabel("State of charge (%)", color=ink, fontsize=9)
    a2.set_xlabel("Time (min)", color=ink, fontsize=9)
    a1.legend(frameon=False, fontsize=8)
    for ax in (a1, a2):
        ax.grid(True, color=grid)
        ax.set_axisbelow(True)
        ax.tick_params(colors=muted, labelsize=8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(grid)
    fig.suptitle("DC fast charging 10 % to 80 % (stand-in model)", color=ink, fontsize=11)
    fig.tight_layout()
    fig.savefig("charging_curve.png", dpi=150)
    print("Saved: charging_curve.png")


if __name__ == "__main__":
    main()
