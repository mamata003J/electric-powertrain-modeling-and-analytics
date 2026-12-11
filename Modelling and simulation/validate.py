"""
Validation: compare the model with measured data
------------------------------------------------
Takes a CSV of a real drive (from the REST API, InfluxDB, OBD logger... exported to CSV),
feeds the MEASURED SPEED into the model, and compares what the model predicts with
what was MEASURED on the battery.

Needed columns (rename them in COLUMNS below if yours are called something else):
    time        time in seconds (any step size; it is resampled to 1 s)
    speed_kmh   vehicle speed in km/h                          (model input)
    current_A   battery current, positive = discharging         (compared)
    voltage_V   battery terminal voltage                        (compared, optional)
    soc_pct     state of charge in %                            (compared, optional)

Run:  python validate.py my_drive.csv
      python validate.py            (self-test on SYNTHETIC data, to check the script works)

How to read the result: the errors tell you how far the model is from the real car.
Large errors are normal at first, because the car values are still assumptions.
The compared signals are also a good way to find which parameters to adjust.
"""

import csv
import sys

import numpy as np

from params import PARAMS
from powertrain import run_powertrain

COLUMNS = {"time": "time_s", "speed": "speed_kmh", "current": "current_A",
           "voltage": "voltage_V", "soc": "soc_pct"}

# Team baseline, the same as in the other scripts
BASE = {**PARAMS, "regen_fraction": 1.0, "aux_power": 300.0}


def load_measured(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    col = lambda name: np.array([float(r[COLUMNS[name]]) for r in rows]) if COLUMNS[name] in rows[0] else None
    return {k: col(k) for k in COLUMNS}


def resample(t, y, t_new):
    return None if y is None else np.interp(t_new, t, y)


def metrics(name, unit, model, meas):
    err = model - meas
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err**2)))
    bias = float(np.mean(err))
    print(f"  {name:10s}  MAE {mae:8.2f} {unit:3s}  RMSE {rmse:8.2f} {unit:3s}  bias {bias:+8.2f} {unit}")


def validate(data, params=BASE, plot_file="validation.png"):
    t = data["time"] - data["time"][0]
    t1 = np.arange(0.0, t[-1], 1.0)
    speed = resample(t, data["speed"], t1) / 3.6
    res = run_powertrain(t1, speed, params)

    print(f"Drive: {t1[-1] / 60:.1f} min, {res['distance_km']:.2f} km")
    print(f"Model prediction vs measurement ({len(t1)} points at 1 s):")
    meas = {k: resample(t, data[k], t1) for k in ("current", "voltage", "soc")}
    if meas["current"] is not None:
        metrics("current", "A", res["current"], meas["current"])
        if meas["voltage"] is not None:      # energy at the battery terminals, both sides
            e_model = float(np.sum(res["voltage"] * res["current"]) / 3.6e6)
            e_meas = float(np.sum(meas["voltage"] * meas["current"]) / 3.6e6)
        else:                                # no measured voltage: use the model's
            e_model = res["energy_kwh"]
            e_meas = float(np.sum(res["voc"] * meas["current"]) / 3.6e6)
        print(f"  energy      model {e_model:.3f} kWh   measured {e_meas:.3f} kWh   "
              f"difference {(e_model / e_meas - 1) * 100:+.1f} %")
    if meas["voltage"] is not None:
        metrics("voltage", "V", res["voltage"], meas["voltage"])
    if meas["soc"] is not None:
        drop_model = (res["soc"][0] - res["soc"][-1]) * 100
        drop_meas = meas["soc"][0] - meas["soc"][-1]
        print(f"  SoC drop    model {drop_model:.2f} %   measured {drop_meas:.2f} %")

    try:
        import matplotlib.pyplot as plt
        ink, muted, grid = "#1f2937", "#6b7280", "#e5e7eb"
        panels = [("Speed (km/h)", speed * 3.6, None)]
        if meas["current"] is not None:
            panels.append(("Battery current (A)", res["current"], meas["current"]))
        if meas["voltage"] is not None:
            panels.append(("Battery voltage (V)", res["voltage"], meas["voltage"]))
        if meas["soc"] is not None:
            panels.append(("SoC (%)", res["soc"] * 100, meas["soc"]))
        fig, axes = plt.subplots(len(panels), 1, sharex=True, figsize=(9, 2.2 * len(panels) + 1))
        for ax, (label, mod, me) in zip(np.atleast_1d(axes), panels):
            if me is not None:
                ax.plot(t1, me, color="#9ca3af", linewidth=1.2, label="measured")
                ax.plot(t1, mod, color="#2563eb", linewidth=1.2, label="model")
                ax.legend(frameon=False, fontsize=8)
            else:
                ax.plot(t1, mod, color="#2563eb", linewidth=1.2)
            ax.set_ylabel(label, color=ink, fontsize=9)
            ax.grid(True, color=grid)
            ax.tick_params(colors=muted, labelsize=8)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
        np.atleast_1d(axes)[-1].set_xlabel("Time (s)", color=ink, fontsize=9)
        fig.suptitle("Model vs measured data", color=ink, fontsize=11)
        fig.tight_layout()
        fig.savefig(plot_file, dpi=140)
        print(f"Saved: {plot_file}")
    except ImportError:
        pass


def selftest():
    """SYNTHETIC data (model output + noise + a 5 % error), only to test this script."""
    from drive_cycle import load_wltp
    rng = np.random.default_rng(1)
    t, v = load_wltp()
    r = run_powertrain(t, v, BASE)
    data = {"time": t, "speed": v * 3.6,
            "current": r["current"] * 1.05 + rng.normal(0, 3, len(t)),
            "voltage": r["voltage"] + rng.normal(0, 1.0, len(t)),
            "soc": r["soc"] * 100}
    print("SELF-TEST on SYNTHETIC data (not a real car)\n")
    validate(data, plot_file="validation_selftest.png")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        validate(load_measured(sys.argv[1]))
    else:
        selftest()
