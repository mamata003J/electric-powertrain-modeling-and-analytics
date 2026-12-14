# Energy analytics

**Owner:** Sajib Chandra Das (Data & Analytics)
RDI 3.6 · Electric powertrain modeling, energy analytics and pilot design · LAB University of Applied Sciences

This folder analyses the results of the team's powertrain model of the showroom car, the
**Polestar 4 Long Range Dual Motor (2025)**. It answers three questions:

1. **How much energy does the car use?** (kWh/100 km, range)
2. **How much does it get back when braking?** (regeneration)
3. **Where does the energy go, and what changes it most?** (breakdown, phases, scenarios)

It checks the data first, then turns it into tables (CSV) and figures for the team and the dashboard.

## At a glance (WLTP, simulated)

| Result | Value |
|---|---|
| **Consumption** | **19.5 kWh/100 km** |
| **Range** (100 % to 10 % SoC) | **438 km** |
| Energy recovered by braking | 1.15 kWh (20 % of the energy taken) |
| Battery-to-wheel efficiency | 78.6 % |
| Peak battery power, driving / regen | 77 kW / 38 kW |
| Biggest effects | consumption: no regen +26 %, cabin heating +2 kW +22 % |

All results are **simulated, not measured**.

## Where this part fits in the team

```
vehicle-parameters/        Modelling and simulation/       energy-analytics/          dashboard/
Pratibha: car values  ->   Mamata: powertrain model   ->   Sajib: checks, KPIs,  ->   Kashif: visual
                                                           breakdown, figures
```

All data comes from **Mamata's powertrain model** (`Modelling and simulation/`), with the car
values from Pratibha's sheet as set in her `params.py`. Her files are used as they are; the
connector `src/energy_analytics/team_model.py` only runs her model with the team baseline
(full regenerative braking, 0.3 kW auxiliary load, 20 °C; a team assumption, not a measured
setting of the car), renames her signals to the analytics format and adds the
WLTC phase names. The same analytics code can later run on logged data from the real car.

## Run it

```powershell
cd energy-analytics
pip install -r ../requirements.txt

python run_analysis.py     # writes all tables and figures to results/
python -m pytest -q        # runs the 14 tests
```

You should see `Data quality: PASSED`, `Consumption [kWh/100 km] 19.525`, `Range [km] 437.913`,
`Energy balance error: 0.0000 Wh` and `14 passed`.

To add a scenario, add one line to `SCENARIOS` in `run_analysis.py` (any value in Mamata's `params.py`).

## How it works

```
Mamata's model -> 1 RUN         -> 2 CHECK   -> 3-6 ANALYSE  -> 7 FIGURES
                  team_model.py    schema.py    analytics.py    plots.py -> results/
```

1. **Run** Mamata's model on WLTP and collect every signal, one row per second.
2. **Check** the data: required columns, no gaps, constant time step, 0 ≤ SOC ≤ 1, P = V × I, speed ≥ 0.
   **If a check fails, the program stops** and says which one.
3. **KPIs:** energy, consumption, regeneration, SOC, efficiency, range.
4. **Energy breakdown**, with a balance check (nothing missing, nothing counted twice).
5. **Phases:** results for each WLTC phase (Low → Extra High).
6. **Scenarios:** change one value in Mamata's model, run again, compare with the baseline.
7. **Figures** in `results/figures/`.

| Quantity | Equation |
|---|---|
| Battery power | P = V × I at the terminals; energy from the cells adds the internal loss I² R |
| Energy | E = Σ P × Δt |
| Consumption | kWh/100 km = net energy from the cells / distance × 100 |
| Range | Mamata's model drives WLTP again and again from 100 % to 10 % SoC |
| Efficiency | η = energy out / energy in (summed over the cycle) |
| Loss in each part | power in − power out (gearbox, motor, inverter) |

**Sign rule:** + power / current = battery discharging (driving), − = charging (regen).
Losses are always ≥ 0. SI units inside; km/h and kWh only in the results.

## Results

| Result | Value |
|---|---|
| Distance / duration | 23.26 km / 30 min |
| Energy taken / recovered / net | 5.69 / 1.15 / 4.54 kWh |
| Braking energy at the wheels | 1.54 kWh, of which 75 % is stored back in the battery |
| SOC over one cycle | 100 % → 95.6 % |

**Where the energy goes** (4.54 kWh): component and braking losses 35 % (inverter 0.68, motor 0.64,
gearbox 0.18, battery 0.07, friction brakes 0.02 kWh), rolling resistance 31 %, air drag 31 %,
auxiliaries 3 %.

**By phase:** Low 16.3 · Medium 17.0 · High 17.6 · Extra High 23.9 kWh/100 km.

**What changes consumption** (one change at a time):

| Scenario | kWh/100 km | Range km | Change |
|---|---|---|---|
| Baseline | 19.5 | 438 | – |
| No regenerative braking | 24.6 | 347 | +26 % |
| Cabin heating +2 kW (Finnish winter) | 23.9 | 358 | +22 % |
| +200 kg payload | 20.5 | 416 | +5 % |
| Drag coefficient +10 % | 20.3 | 423 | +4 % |

All numbers come from `results/*.csv`, written by `run_analysis.py`; none are typed in by hand.
They are the same as in Mamata's own scripts (19.5 kWh/100 km, 438 km, 24.6 without regen).

## Figures

| Figure | Main message |
|---|---|
| `fig1_speed_and_power` | Accelerating takes power from the battery (blue); braking puts it back (green) |
| `fig2_energy_balance` | Energy taken − energy recovered = net energy used |
| `fig2b_energy_and_soc_over_time` | Most energy is used in the fast phases |
| `fig3_efficiency` | About 21 % is lost between battery and wheels, *if* the assumed 90 % values are right |
| `fig4_energy_breakdown` | Losses, tyres and air each take about a third |
| `fig5_phase_consumption` | Motorway driving uses the most (air drag grows with v²) |
| `fig6_scenarios` | Regen and heating matter most; mass and drag less |

## Comparison with Polestar's published figures

| | kWh/100 km | Measured at |
|---|---|---|
| Team model | **19.5** | battery |
| Polestar official (WLTP, Dual motor) | 19.0–21.7 | charging plug (includes charging losses) |
| Battery-side estimate: 94 kWh ÷ 590 km official range | 15.9 | battery |
| Battery-side estimate: 19.0 minus 10–15 % charging losses | 16.2–17.1 | battery |

Battery to battery, the model is about **14–23 % above** the official figures. Possible reasons,
not yet confirmed: the assumed 90 % motor and inverter efficiencies (typical modern values are
95–98 %), the assumed frontal area and rolling resistance, the official test conditions, and
different energy boundaries (plug, battery, cells). This is a hypothesis to check with measured
data. No value was changed to force a match.

## Using real car data later

`schema.py` defines the data format. Any file with these columns can be analysed the same way;
the quality checks run first, so a wrong file is stopped before it gives wrong results.

| Needed for | Columns |
|---|---|
| **KPIs, consumption, SOC** | `time_s, speed_mps, voltage_V, current_A, power_battery_W, soc` |
| Results per phase | `phase` |
| Efficiency (Fig 3) | `power_wheel_W, power_motor_mech_W, power_motor_elec_W, power_aux_W` |
| Energy breakdown (Fig 4) | `force_aero_N, force_roll_N, force_grade_N, force_inertia_N, power_friction_brake_W, loss_gear_W, loss_motor_W, loss_inverter_W, loss_battery_W, power_aux_W` |

## Assumptions and limitations

* Simulated, not measured. The tests show the code does what it should (**verification**);
  only real car data can show the model matches the car (**validation**).
* The car values and assumptions are the ones in Mamata's `params.py` (see `vehicle-parameters/`
  for the sheet). The motor and inverter efficiencies (0.90 each, assumed in the sheet) are the
  most uncertain values and still need confirming.
* The baseline uses full regenerative braking (limited by the model to 60 kW, from 5 km/h) and a
  0.3 kW auxiliary load. This is a team assumption, not a measured setting.
* The two motors are one combined motor with constant efficiency.
* Flat road, constant auxiliary load, 20 °C, WLTP only.

## Folder structure

```
energy-analytics/
  - run_analysis.py               main script, runs the 7 steps in order
  - src/energy_analytics/
      - team_model.py             RUN      connection to Mamata's model
      - schema.py                 CHECK    data format and quality checks
      - analytics.py              ANALYSE  KPIs, breakdown, phases, scenarios
      - plots.py                  SHOW     the figures
  - tests/test_analytics.py       14 automated tests
  - results/                      output, recreated on every run (CSV + figures/)
```

## Tests

| Test | What it checks |
|---|---|
| KPIs match a hand calculation | the basic formulas |
| WLTP distance = 23.26 km | the drive cycle matches the regulation |
| Same result as Mamata's scripts | the connection to her model is correct (19.53 kWh/100 km) |
| Energy balance closes (3 scenarios) | nothing forgotten or counted twice |
| Model data passes, broken data is rejected | the quality checks work |
| No regen → higher consumption | the results behave physically |
| Car standing still → no crash | division by zero is handled |
| Program stops on bad data | failed checks stop the analysis |
| Breakdown groups keep the total | cell energy = terminal energy + internal loss |
| Too few rows / no charging | edge cases are handled |

## Sources

* UNECE, *Global Technical Regulation No. 15 (WLTP)*: WLTC Class 3 cycle and its phases.
* Polestar, *Polestar 4 technical specifications*, https://www.polestar.com/uk/polestar-4/specifications/
* Team vehicle sheet *Polestar4_Vehicle_Parameters.docx* (P. Gyawali).
* J. Larminie, J. Lowry, *Electric Vehicle Technology Explained*, 2nd ed., Wiley, 2012.
* M. Ehsani et al., *Modern Electric, Hybrid Electric, and Fuel Cell Vehicles*, 3rd ed., CRC Press, 2018.
