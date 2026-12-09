"""
Battery over a whole trip (WLTP repeated)
-----------------------------------------
Repeats WLTP from 100 % down to 10 % SoC and plots SoC and terminal voltage
against distance. Output: soc_voltage.png

Run:  python soc_voltage.py
"""

from params import PARAMS
from drive_cycle import load_wltp
from simulate import drive_until_empty

BASE = {**PARAMS, "regen_fraction": 1.0, "aux_power": 300.0}   # team baseline


def main():
    import matplotlib.pyplot as plt

    t, v = load_wltp()
    trip = drive_until_empty(t, v, BASE, soc_end=0.10)
    keep = trip["km"] <= trip["range_km"]                # stop the plot at 10 % SoC
    km, soc, volt = trip["km"][keep], trip["soc"][keep] * 100, trip["voltage"][keep]
    print(f"Range 100% -> 10% SoC: {trip['range_km']:.0f} km")
    print(f"Terminal voltage: {volt.max():.0f} V at the start, lowest {volt.min():.0f} V")

    ink, muted, grid, line = "#1f2937", "#6b7280", "#e5e7eb", "#2563eb"
    fig, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(9, 6))
    a1.plot(km, soc, color=line, linewidth=1.8)
    a1.set_ylabel("State of charge (%)", color=ink, fontsize=9)
    a2.plot(km, volt, color=line, linewidth=0.8)
    a2.set_ylabel("Battery terminal voltage (V)", color=ink, fontsize=9)
    a2.set_xlabel("Distance (km)  -  WLTP repeated", color=ink, fontsize=9)
    for ax in (a1, a2):
        ax.grid(True, color=grid)
        ax.set_axisbelow(True)
        ax.tick_params(colors=muted, labelsize=8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(grid)
    a1.axhline(10, color=muted, linewidth=0.8, linestyle="--")
    a1.text(km[0], 12.5, f"10 % reached at {trip['range_km']:.0f} km", ha="left", fontsize=8, color=muted)
    fig.suptitle("Battery over a whole trip: charge and voltage fall together (stand-in car)",
                 color=ink, fontsize=11)
    fig.tight_layout()
    fig.savefig("soc_voltage.png", dpi=150)
    print("Saved: soc_voltage.png")


if __name__ == "__main__":
    main()
