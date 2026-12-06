"""
Drive cycle: WLTP (WLTC Class 3)
--------------------------------
load_wltp() reads wltp.csv (next to this script): time in s, speed in km/h,
1800 s, 23.262 km, max 131.3 km/h. Source: official WLTC Class 3 speed table
(UN GTR 15, Excel file WLTP-DHC-12-07e, sheet "WLTC_class_3").
Returns (t in s, v in m/s).
"""

import os

import numpy as np

# Official WLTC Class 3 figures, used for the check
OFFICIAL = {"duration_s": 1800, "distance_km": 23.2624, "max_speed_kmh": 131.3}


def load_cycle_csv(path):
    """CSV with time (s) and speed (km/h); a header line is skipped. Returns (t, v in m/s)."""
    rows = []
    with open(path) as f:
        for line in f:
            try:
                nums = [float(p) for p in line.replace(";", ",").split(",")]
            except ValueError:
                continue                      # header or empty line
            if len(nums) >= 2:
                rows.append(nums[:2])
    data = np.array(rows)
    return data[:, 0], data[:, 1] / 3.6


def load_wltp(path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "wltp.csv")
    return load_cycle_csv(path)


def describe_cycle(t, v):
    """Print the cycle figures next to the official WLTC Class 3 values."""
    dist = float(np.sum((v[1:] + v[:-1]) / 2.0 * np.diff(t)) / 1000.0)
    rows = [("Duration (s)", t[-1], OFFICIAL["duration_s"]),
            ("Distance (km)", dist, OFFICIAL["distance_km"]),
            ("Max speed (km/h)", v.max() * 3.6, OFFICIAL["max_speed_kmh"])]
    print("Drive cycle: WLTP (WLTC Class 3)")
    print(f"  {'':20s}{'this cycle':>12s}{'official':>12s}")
    for name, mine, ref in rows:
        print(f"  {name:20s}{mine:12.3f}{ref:12.3f}")


if __name__ == "__main__":
    t, v = load_wltp()
    describe_cycle(t, v)
