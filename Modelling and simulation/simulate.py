"""
Repeat the drive cycle until the battery is nearly empty.
Used for range estimates and for the "SoC and voltage over a whole battery" chart.
"""

import numpy as np

from powertrain import run_powertrain


def drive_until_empty(t, v, params, slope_deg=0.0, speed_scale=1.0, soc_end=0.10, max_cycles=60):
    """
    Run the cycle again and again, each time starting at the SoC where the last
    one ended, until SoC reaches soc_end. Returns a dict with the whole trip
    (distance_km, soc, voltage, ...) and range_km (distance at which SoC = soc_end).
    """
    vs = v * speed_scale
    p = dict(params)
    dist0 = 0.0
    km, soc, volt, cons = [], [], [], []
    range_km = None
    for _ in range(max_cycles):
        r = run_powertrain(t, vs, p, slope_deg)
        step_km = dist0 + np.concatenate([[0.0], np.cumsum((vs[1:] + vs[:-1]) / 2 * np.diff(t))]) / 1000
        km.append(step_km)
        soc.append(r["soc"])
        volt.append(r["voltage"])
        cons.append(r["kwh_per_100km"])
        if r["soc"][-1] <= soc_end:
            s, d = r["soc"], step_km
            i = int(np.argmax(s <= soc_end))
            range_km = float(np.interp(soc_end, [s[i], s[i - 1]], [d[i], d[i - 1]])) if i > 0 else float(d[0])
            break
        dist0 = step_km[-1]
        p["soc_start"] = r["soc"][-1]
    km, soc, volt = np.concatenate(km), np.concatenate(soc), np.concatenate(volt)
    return {"km": km, "soc": soc, "voltage": volt, "range_km": range_km,
            "first_cycle_kwh_100km": cons[0]}
