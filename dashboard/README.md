# Dashboard

**Owner:** Kashif Jawad Mazhar (Visualization)

Interactive digital twin dashboard of the **Polestar 4 Long Range Dual Motor (2025)** in the
LAB Electric Mobility Showroom. The results come from the team's chain:

vehicle parameters (sheet in `vehicle-parameters/`, entered in `Modelling and simulation/params.py`) -> powertrain model (`Modelling and simulation/`)
-> energy analytics (`energy-analytics/`) -> this dashboard.

Team baseline on the WLTP cycle: **19.5 kWh/100 km** and **438 km** range (100 % -> 10 % SoC).

## How to open it

Needs Python 3.10 or newer. From the repository root:

```
pip install -r requirements.txt
streamlit run dashboard/dashboard.py
```

The dashboard shows model results, not a live connection to the car.

## Files

| File | What it is |
|---|---|
| `dashboard.py` | Streamlit dashboard (6 tabs) |
| `team_model.py` | Connects the dashboard to the powertrain model and the energy analytics |

## Tabs

1. **The car**: key specifications and where each value comes from (Official, Calculated, Team assumption, Assumed).
2. **How the twin works**: the five model blocks (vehicle, gearbox, motor, inverter, battery) and an energy flow diagram.
3. **Drive it**: speed, power, motor and state of charge over the WLTC cycle, second by second.
4. **Where the energy goes**: energy split over one cycle and consumption per WLTC phase.
5. **What if?**: temperature, extra load, driving speed, drag, rolling resistance and regenerative braking.
6. **Can we trust it?**: verification (data checks, energy balance), a first comparison with Polestar's published figures, sensitivity and limits.

## Notes

- The baseline (full regenerative braking, 0.3 kW auxiliary load, 20 °C) is a team assumption, not a measured setting of the car.
- Model results are computed each time the dashboard starts. The car tab and the Polestar comparison figures are typed in, so update them by hand if the car values change.
