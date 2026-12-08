"""The result figures (matplotlib, PNG), all in one simple style.

Kashif can restyle or rebuild these in the dashboard; the functions here define
WHAT is shown and from which columns. Every number in a figure is read from the
results (KPIs, tables); nothing is typed in by hand.

Colours mean the same thing in every figure:
  blue   = driving / energy taken from the battery
  green  = energy recovered by regenerative braking
  orange = losses
  yellow = auxiliaries (heating, electronics)
  grey   = baseline, reference or assumed values
  dark   = net result
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

BLUE, GREEN, ORANGE, YELLOW, GREY = "#2a78d6", "#1baf7a", "#eb6834", "#eda100", "#8a8984"
LIGHT_GREY, DARK = "#c9c8c3", "#33415c"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 12,
    "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.labelsize": 12, "axes.edgecolor": INK2, "axes.labelcolor": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
    "xtick.color": INK2, "ytick.color": INK2, "legend.frameon": False,
    "figure.dpi": 150, "savefig.bbox": "tight", "lines.linewidth": 1.8,
})


def _phase_lines(ax, df, names=False):
    """Dashed line where each WLTC phase starts (time in minutes); optionally the phase names."""
    if "phase" not in df:
        return
    t = df["time_s"].to_numpy() / 60
    ph = df["phase"].to_numpy()
    starts = np.r_[0, np.flatnonzero(ph[1:] != ph[:-1]) + 1]
    ends = np.r_[starts[1:], len(df)]
    for s, e in zip(starts, ends):
        if s > 0:
            ax.axvline(t[s], color=GREY, lw=1, ls="--", zorder=1)
        if names:
            ax.text((t[s] + t[e - 1]) / 2, 1.02, ph[s], transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=11, color=INK2)


def speed_and_power(df: pd.DataFrame, path: Path):
    """Fig 1: how the car is driven (speed) and what the battery delivers (power), same time axis."""
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"hspace": 0.4})
    t = df["time_s"] / 60                       # minutes

    a1.plot(t, df["speed_mps"] * 3.6, color=INK2)
    a1.set_ylabel("Speed [km/h]")
    distance_km = (df["speed_mps"] * df["time_s"].diff().fillna(1)).sum() / 1000
    a1.set_title(f"1. How the car is driven: WLTC test cycle ({t.iloc[-1] + 1/60:.0f} min, "
                 f"{distance_km:.1f} km)", pad=24)
    _phase_lines(a1, df, names=True)

    p = df["power_battery_W"] / 1000
    a2.fill_between(t, p, 0, where=p >= 0, color=BLUE, lw=0, step="mid",
                    label="Discharging: battery drives the car")
    a2.fill_between(t, p, 0, where=p < 0, color=GREEN, lw=0, step="mid",
                    label="Charging: regenerative braking")
    a2.axhline(0, color=INK, lw=1.4, zorder=3)
    a2.set_ylabel("Battery power [kW]")
    a2.set_xlabel("Time [min]")
    a2.set_title(f"Battery power: peak {p.max():.0f} kW out, {-p.min():.0f} kW back in")
    a2.legend(loc="upper left", ncol=2, fontsize=11)
    a2.set_ylim(p.min() * 1.3, p.max() * 1.35)   # room for the legend
    _phase_lines(a2, df)
    a2.set_xlim(t.iloc[0], t.iloc[-1])
    fig.savefig(path); plt.close(fig)


def energy_balance(k: dict, path: Path):
    """Fig 2: energy taken from the battery, recovered by braking, and the net result."""
    out = k["Battery energy out [kWh]"]
    back = k["Energy regenerated [kWh]"]
    net = k["Net battery energy [kWh]"]
    names = ["Taken from\nthe battery", "Recovered by\nregenerative braking", "Net energy\nused"]
    values = [out, back, net]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(names, values, color=[BLUE, GREEN, DARK], width=0.55)
    for x, val in enumerate(values):
        ax.text(x, val + out * 0.02, f"{val:.2f} kWh", ha="center", fontsize=13, fontweight="bold")
    ax.text(1, back / 2, f"{k['Regen share of energy out [%]']:.0f} %\nof energy out",
            ha="center", va="center", color="white", fontsize=11, fontweight="bold")
    ax.set_ylim(0, out * 1.18)
    ax.set_ylabel("Energy at the battery terminals [kWh]")
    ax.grid(axis="x", visible=False)
    ax.set_title(f"2. Battery energy over one WLTC cycle: {out:.2f} − {back:.2f} = {net:.2f} kWh")
    fig.savefig(path); plt.close(fig)


def energy_and_soc(df: pd.DataFrame, path: Path):
    """Fig 2b (supporting): energy added up over time, and the battery state of charge."""
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"hspace": 0.4})
    t = df["time_s"] / 60

    lines = [("energy_traction_kWh", "Taken from the battery", BLUE, "-"),
             ("energy_regen_kWh", "Recovered by braking", GREEN, "-"),
             ("energy_net_kWh", "Net used", DARK, "--")]
    for col, label, colour, style in lines:
        a1.plot(t, df[col], color=colour, ls=style, label=f"{label}: {df[col].iloc[-1]:.2f} kWh")
    a1.set_ylabel("Energy [kWh]")
    a1.set_title("2b. Battery energy, added up from the start", pad=24)
    a1.legend(loc="upper left")
    _phase_lines(a1, df, names=True)

    soc = df["soc"] * 100
    a2.plot(t, soc, color=BLUE)
    a2.set_ylabel("State of charge [%]")
    a2.set_xlabel("Time [min]")
    a2.set_title(f"Battery state of charge: {soc.iloc[0]:.1f} % → {soc.iloc[-1]:.1f} %")
    _phase_lines(a2, df)
    a2.set_xlim(t.iloc[0], t.iloc[-1])
    fig.savefig(path); plt.close(fig)


def efficiency(k: dict, params: dict, path: Path):
    """Fig 3: assumed component efficiencies (inputs) and the calculated whole-chain efficiency.

    Inverter and gearbox are the constant values from the config file. The motor value
    comes from the KPIs; with a constant motor efficiency in the config it equals that input.
    The whole chain is calculated from the simulated energy flows (driving only).
    """
    names = ["Inverter", "Motor", "Gearbox", "Whole chain\nbattery → wheels"]
    values = [params["inverter"]["efficiency"] * 100,
              k["Motor efficiency, motoring [%]"],
              params["transmission"]["efficiency"] * 100,
              k["Battery-to-wheel efficiency [%]"]]
    colours = [LIGHT_GREY, LIGHT_GREY, LIGHT_GREY, BLUE]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(names, values, color=colours, width=0.55, edgecolor=[GREY, GREY, GREY, BLUE])
    for x, val in enumerate(values):
        ax.text(x, val + 1.5, f"{val:.0f} %", ha="center", fontsize=13, fontweight="bold")
    ax.axvline(2.5, color=GREY, lw=1, ls=":")
    ax.set_ylim(0, 115)
    ax.set_ylabel("Efficiency [%]")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Patch(facecolor=LIGHT_GREY, edgecolor=GREY, label="Assumed input (not measured)"),
                       Patch(color=BLUE, label="Calculated by the model")],
              loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2)
    ax.set_title(f"3. About {100 - values[3]:.0f} % of the driving energy is lost "
                 "between battery and wheels")
    fig.savefig(path); plt.close(fig)


def breakdown(bd: pd.DataFrame, path: Path):
    """Fig 4: where the battery energy goes, in four simple groups (details stay in the CSV)."""
    total = bd.attrs["chemical_energy_kWh"]
    terminal = bd.attrs["terminal_energy_kWh"]
    g = bd.groupby("Group")["Energy [kWh]"].sum()
    g = g[g.abs() > 1e-4].sort_values()          # drop groups that are zero (flat road, start = end speed)
    colour_of = {"Rolling resistance": BLUE, "Air drag": BLUE,
                 "Component and braking losses": ORANGE, "Auxiliaries": YELLOW}
    colours = [colour_of.get(name, GREY) for name in g.index]

    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.barh(g.index, g.values, color=colours, height=0.6)
    for y, val in enumerate(g.values):
        ax.text(val + total * 0.01, y, f"{val:.2f} kWh  ({val / total * 100:.0f} %)", va="center")
    ax.set_xlim(0, g.max() * 1.45)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Energy over one WLTC cycle [kWh]")
    ax.set_title(f"4. Where the battery energy goes (total {total:.2f} kWh)")
    ax.text(0, -0.2, f"Total = energy given up by the battery cells = {terminal:.2f} kWh at the terminals "
            f"+ {total - terminal:.2f} kWh internal battery loss.\n"
            "Blue = needed to move the car, orange = losses in gearbox, motor, inverter, "
            "battery and friction brakes.",
            transform=ax.transAxes, fontsize=10, color=INK2, va="top")
    fig.savefig(path); plt.close(fig)


def phase_consumption(ph: pd.DataFrame, path: Path, overall: float):
    """Fig 5: consumption in each WLTC phase, from city to motorway."""
    c = ph["Consumption [kWh/100 km]"]
    labels = [f"{name}\navg {spd:.0f} km/h" for name, spd in zip(c.index, ph["Average speed [km/h]"])]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(labels, c.values, color=BLUE, width=0.55)
    for x, val in enumerate(c.values):
        ax.text(x, val + 0.4, f"{val:.1f}", ha="center", fontsize=13, fontweight="bold")
    ax.axhline(overall, color=DARK, lw=1.4, ls="--")
    ax.text(-0.45, overall + 0.4, f"whole cycle {overall:.1f}", ha="left", color=DARK)
    ax.set_ylim(0, c.max() * 1.2)
    ax.set_ylabel("Consumption [kWh/100 km]")
    ax.grid(axis="x", visible=False)
    ax.set_title("5. Higher speed → higher consumption (air drag grows with speed²)")
    fig.savefig(path); plt.close(fig)


def scenarios(cmp: pd.DataFrame, path: Path):
    """Fig 6: consumption when one thing is changed at a time, against the baseline."""
    c = cmp["Consumption [kWh/100 km]"]
    chg = cmp["Change vs baseline [%]"]
    base = c.iloc[0]
    colours = [GREY] + [ORANGE if d > 0 else GREEN for d in chg.values[1:]]

    fig, ax = plt.subplots(figsize=(10, 4.8))
    y = np.arange(len(c))[::-1]                  # baseline on top
    ax.barh(y, c.values, color=colours, height=0.6)
    ax.set_yticks(y, [f"{name}" for name in c.index])
    ax.get_yticklabels()[0].set_fontweight("bold")
    ax.axvline(base, color=DARK, lw=1.2, ls="--")
    for yi, val, d in zip(y, c.values, chg.values):
        txt = f"{val:.1f}" if abs(d) < 1e-9 else f"{val:.1f}   {d:+.0f} %"
        ax.text(val + 0.3, yi, txt, va="center", fontweight="bold" if abs(d) < 1e-9 else "normal")
    ax.set_xlim(0, c.max() * 1.25)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Consumption [kWh/100 km]   (dashed line = baseline)")
    ax.set_title("6. What changes the consumption? (one change at a time)")
    fig.savefig(path); plt.close(fig)
