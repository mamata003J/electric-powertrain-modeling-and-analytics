# Modelling and simulation

**Owner:** Mamata Nepal (Modelling & Simulation)

A simple powertrain model of the **Polestar 4 Long Range Dual Motor (2025)**, written in Python.
It works backwards from the drive cycle to the battery and simulates the signals a real car would
log (speeds, torques, powers, battery voltage, current and SoC), one row per second. These are
model outputs, not measurements. The equations are in `Model_Note.pdf` and
[`../docs/EV_Powertrain_Equations.md`](../docs/EV_Powertrain_Equations.md).

```
drive cycle -> vehicle (road load) -> gearbox -> motor -> inverter -> battery
```

## Inputs

- **Car values:** `params.py`, taken from the team sheet in
  [`../vehicle-parameters/`](../vehicle-parameters/) plus a few team assumptions
  (frontal area 2.60 m², Crr 0.009, gear ratio 9.0, gearbox efficiency 0.97).
  Each value is marked `[SHEET]`, `[TEAM]` or `[ASSUMED]`.
- **Drive cycle:** `wltp.csv`, the official WLTC Class 3 (1,800 s, 23.26 km).

## Files

| File | What it does |
|---|---|
| `params.py` | All model parameters in one place |
| `vehicle_block.py`, `gearbox_block.py`, `motor_block.py`, `inverter_block.py`, `battery_block.py` | The five model blocks |
| `drive_cycle.py` | Loads the WLTP cycle |
| `powertrain.py` | Runs the full chain on WLTP and saves the results |
| `scenarios.py` | Compares conditions (no regen, cold, hot, extra load, hills, driving style) |
| `sensitivity.py` | Changes one parameter at a time to see what matters most |
| `simulate.py`, `soc_voltage.py` | Repeat WLTP from 100 % to 10 % SoC (range, SoC and voltage chart) |
| `temperature.py` | Adjusts the parameters for outside temperature |
| `charging.py` | DC fast charging 10 % to 80 % |
| `validate.py` | Compares the model with a measured drive (CSV); ready for real car data |
| `Model_Note.pdf` | One-page summary of the model, equations and results |

## How to run

```
pip install numpy pandas matplotlib
python powertrain.py
python scenarios.py
python sensitivity.py
python soc_voltage.py
python charging.py
```

Each script prints its results and saves a CSV and/or a PNG chart in this folder.

## Main results (WLTP, full regen, 0.3 kW auxiliary load, 20 °C)

The scripts run a **team baseline**: full regenerative braking (limited to 60 kW, from 5 km/h)
and a 0.3 kW auxiliary load. This is a team assumption, not a measured setting of the car
(`params.py` itself starts with regen switched off; the scripts set the baseline).

| Result | Value |
|---|---|
| Consumption | 19.5 kWh/100 km (24.6 without regen) |
| Range, 100 % to 10 % SoC | 438 km |
| Peak battery power | 77 kW |
| Biggest effects | winter −10 °C: range −29 %; no regen: range −21 %; mass ±10 %: consumption ±6 % |
| Charging 10 % to 80 % | about 33 min at 150 kW (20 °C) |

## Limits

The model is not yet validated against measured data, and several values are assumptions,
mainly the motor and inverter efficiencies (0.90 each, assumed in the sheet). The results show the size of effects,
not the exact range of the real car. See `Model_Note.pdf` for details.
