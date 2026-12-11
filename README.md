# Electric Powertrain Modeling, Energy Analytics and Pilot Design

**Electric Vehicle (EV) Powertrain Digital Twin for the LAB Electric Mobility Showroom car**
(Polestar 4 Long Range Dual Motor, 2025)

RDI 3.6 · LAB University of Applied Sciences

The digital twin follows the car's energy from the wheels back to the battery. It shows how much
energy the car uses, how far it can drive, where the energy goes and what changes it most.
One team pipeline connects the car values, the powertrain model, the energy analytics and an
interactive dashboard. All results are simulated. Connecting the twin to data logged from the
real car is the next step.

## Team

| Member | Role | Folder |
|---|---|---|
| Pratibha Gyawali | Powertrain & Vehicles | [`vehicle-parameters/`](vehicle-parameters/README.md) |
| Mamata Nepal | Modelling & Simulation | [`Modelling and simulation/`](<Modelling and simulation/README.MD>) |
| Sajib Chandra Das | Data & Analytics | [`energy-analytics/`](energy-analytics/README.md) |
| Kashif Jawad Mazhar | Visualization | [`dashboard/`](dashboard/README.md) |

## How the parts connect

```
vehicle-parameters/   ->   Modelling and simulation/   ->   energy-analytics/   ->   dashboard/
car values (sheet)         powertrain model                 data checks, KPIs,       6-tab digital
                           vehicle > gearbox > motor        energy breakdown,        twin dashboard
                           > inverter > battery             scenarios, tests
```

1. **Vehicle parameters:** the car's values, each marked as official, calculated, team assumption or assumed.
2. **Modelling and simulation:** a five-block model drives the official WLTC Class 3 cycle and
   simulates speeds, torques, powers, battery voltage, current and state of charge (SoC) every second.
3. **Energy analytics:** checks the data, then calculates consumption, range, regeneration,
   the energy breakdown, results per cycle phase and scenario comparisons.
4. **Dashboard:** shows the car, the model, a drive through the cycle, where the energy goes,
   what-if scenarios and how far the results can be trusted.

## Main results

WLTC Class 3 cycle, full regenerative braking, 0.3 kW auxiliary load, 20 °C (team baseline).

| Result | Value |
|---|---|
| **Consumption** (energy from the battery cells) | **19.5 kWh/100 km** |
| **Range** (100 % to 10 % SoC) | **438 km** |
| Energy recovered by braking | 1.15 kWh per cycle (20 % of the energy taken) |
| Battery-to-wheel efficiency | 78.6 % |
| Peak battery power, driving / regen | 77 kW / 38 kW |
| DC charging 10 % to 80 % | about 33 min |

What changes the result most:

| Scenario | Effect |
|---|---|
| Winter, −10 °C | range −29 % |
| No regenerative braking | range −21 % |
| Cabin heating +2 kW | consumption +22 % |
| Vehicle mass ±10 % | consumption ±6 % |

Polestar's official figure is 19.0–21.7 kWh/100 km, measured at the charging plug, so it includes
charging losses. Battery to battery, the model is about 14–23 % above the official figures,
possibly because of the assumed motor and inverter efficiencies (0.90 each). Details are in
[`energy-analytics/`](energy-analytics/README.md).

## Quick start

Needs Python 3.10 or newer. From the repository root:

```
pip install -r requirements.txt

# Dashboard
streamlit run dashboard/dashboard.py

# Energy analytics: tables, figures and tests
python energy-analytics/run_analysis.py
python -m pytest energy-analytics/tests

# Powertrain model (inside its folder)
cd "Modelling and simulation"
python powertrain.py
```

## Repository structure

| Path | What is in it |
|---|---|
| `vehicle-parameters/` | Vehicle parameter sheet for the Polestar 4 |
| `Modelling and simulation/` | Five model blocks, WLTC simulation, scenarios, sensitivity, range, charging, validation script, `Model_Note.pdf` |
| `energy-analytics/` | Data format and checks, KPIs, energy breakdown, figures, 14 tests |
| `dashboard/` | Streamlit dashboard and its connection to the model |
| `docs/` | Powertrain equations and five research papers |
| `requirements.txt` | Python packages for the whole project |

## Assumptions and limits

- The baseline (full regenerative braking, 0.3 kW auxiliary load, 20 °C) is a team assumption,
  not a measured setting of the car.
- Frontal area (2.60 m²), rolling resistance (Crr 0.009), gear ratio (9.0) and the motor and inverter
  efficiencies (0.90 each) are assumptions. The two motors are modelled as one combined 400 kW motor.
- The model has not yet been validated against measured data from the car.

## Next steps

- Log a real drive with the showroom car (OBD or CAN) and compare it with the model
  (`Modelling and simulation/validate.py` is ready for this).
- Confirm the assumed values, mainly the efficiencies and the gear ratio.

## References

Research papers and the powertrain equations are in [`docs/`](docs/README.md).
