# EMDT – Data & Analytics

**RDI 3.6: Electric powertrain modeling, energy analytics and pilot design**
LAB University of Applied Sciences · Electric Mobility Digital Twin (EMDT) · Autumn 2026
Data & Analytics: **Sajib Chandra Das**

## 1. Objective and my responsibility

The team builds a simple digital twin of the electric powertrain of the Polestar 4 in the
LAB showroom. **My part is Data & Analytics:** I take powertrain data (simulated now, measured
later), check that it is correct, and calculate how much energy the car uses, how much it gets
back when braking, where the energy goes, and what changes the result. The output is tables
(CSV) and figures for the team and for Kashif's dashboard.

| Member | Role |
|---|---|
| Pratibha Gyawali | Powertrain & Vehicles: vehicle parameters |
| Mamata Nepal | Simulation & Modelling: powertrain model |
| **Sajib Chandra Das** | **Data & Analytics: this repository** |
| Kashif Jawad Mazhar | Visualization: dashboard |

> **Important:** all results are **simulated, not measured**. Until the team integrates
> Mamata's model, the data comes from my own small **reference simulation**
> (`reference_sim.py`). The analytics code does not depend on where the data comes from.

## 2. The vehicle

**Polestar 4 Long Range Dual Motor (2025, Performance pack)**, the car in the LAB showroom
(checked 4 Nov 2026). Values come from Pratibha's final sheet **Polestar4_Vehicle_Parameters.docx** (in `vehicle-parameters/` at the repo root). Where the
sheet itself only had an assumed value, the team chose an engineering assumption:

| Value | Used | Source |
|---|---|---|
| Kerb mass / test mass | 2355 kg / 2455 kg | official / + 100 kg driver |
| Drag coefficient Cd | 0.269 | official (sheet) |
| Frontal area | 2.60 m² | **team assumption** (0.85 × width × height). The sheet's approx. 3.10 m² is larger than width × height (3.06 m²) |
| Rolling resistance Crr | 0.009 | **team assumption** (typical modern EV tyre). The sheet assumed 280 N (Crr 0.0116) |
| Tyre / wheel radius | 255/50 R20 / 0.3815 m | team sheet (20" wheels) |
| Battery | 94 kWh usable, 407 V nominal | official (sheet) |
| Motors | 2 × 200 kW, 2 × 343 Nm, modelled as one 400 kW motor | official (sheet) |
| Motor / inverter efficiency | 0.90 / 0.90 (constant) | **assumed** in the sheet |
| Gear ratio / gearbox efficiency | 9.0 / 0.97 | **team assumption** (not in the sheet) |
| Auxiliary load | 300 W | assumption |

Every value in `vehicle-parameters/polestar4_lr_dual_2025.yaml` is tagged with its source.
With the sheet's 3.10 m² and 280 N, the model gives 22.9 kWh/100 km and 411 km.

## 3. Workflow and main equations

```
 vehicle-parameters/  car values ─┐
                                  ├─► 1 SIMULATE ─► 2 CHECK ─► 3–6 ANALYSE ─► 7 FIGURES
 input-data/          WLTC cycle ─┘   reference_sim  schema.py   analytics.py   plots.py
                                      (temporary)    stops on bad data          → results/
```

1. **Simulate** (backward): from the cycle speed, road forces → wheel power → gearbox →
   motor → inverter → battery, adding each loss on the way.
2. **Check:** at least 2 rows, required columns, no gaps, constant time step, 0 ≤ SOC ≤ 1, P = V × I,
   speed ≥ 0. **If any check fails, the program stops** and prints which check failed.
3. **KPIs:** energy, consumption, regeneration, SOC, efficiency, range.
4. **Energy breakdown** with a balance check (nothing missing, nothing counted twice).
5. **Phases:** results for each WLTC phase (Low → Extra High).
6. **Scenarios:** change one value, run again, compare with the baseline.
7. **Figures** in `results/figures/`.

| Quantity | Equation |
|---|---|
| Road force | F = ½ ρ C<sub>d</sub> A v² + C<sub>rr</sub> m g + m g sin θ + k<sub>rot</sub> m a |
| Wheel power | P<sub>wheel</sub> = F × v |
| Component (driving / braking) | P<sub>in</sub> = P<sub>out</sub> / η  /  P<sub>out</sub> = P<sub>in</sub> × η |
| Battery | P = V × I, V = V<sub>oc</sub>(SOC) − I R, SOC falls by I Δt / capacity |
| Energy | E = Σ P × Δt (kWh = J / 3.6 × 10⁶) |
| Consumption | kWh/100 km = net battery energy / distance × 100 |
| Range | usable capacity / (net energy per km) |
| Efficiency | η = energy out / energy in (summed over the cycle) |

**Sign rule:** + power / current = battery discharging (driving); − = charging (regenerative
braking). Losses are always ≥ 0. All data in SI units; km/h and kWh only in results.

**Two energy boundaries (not mixed):**
* **Terminal energy** = Σ V × I at the battery terminals. Used for consumption and range.
* **Chemical energy** = terminal energy + battery internal (I²R) losses = what the cells give up.
  The energy breakdown (Fig 4) splits the chemical energy, so its total is a little larger.

## 4. Run it

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r ../requirements.txt

python run_analysis.py              # writes all tables and figures to results/
python -m pytest -q                 # runs the 13 tests
```

You should see `Data quality: PASSED`, `Consumption [kWh/100 km] 19.476`,
`Energy balance error: 0.0000 Wh` and `13 passed`.

* **Change the car:** set `VEHICLE` at the top of `run_analysis.py` (a file name in `vehicle-parameters/`).
* **Add a scenario:** add one line to `SCENARIOS` in `run_analysis.py`.

## 5. Latest results (simulated, WLTC Class 3b, 29 Nov 2026)

| Result | Value |
|---|---|
| Distance / duration | 23.27 km / 30 min |
| **Consumption (battery terminals)** | **19.5 kWh/100 km** |
| **Estimated range (94 kWh usable)** | **483 km** |
| Energy taken from the battery | 5.80 kWh |
| Energy recovered by braking (stored at the battery terminals) | 1.27 kWh (22 % of the energy taken) |
| Braking energy at the wheels | 1.68 kWh: 78 % comes back to the battery side (DC), 76 % is stored at the terminals (the rest feeds the auxiliaries while braking) |
| Net battery energy | 4.53 kWh (terminals) · 4.61 kWh (chemical, + 0.08 kWh internal loss) |
| Peak battery power: driving / regen | 81 kW / 39 kW |
| Battery-to-wheel efficiency (calculated) | 78.6 % |
| SOC | 90.0 % → 85.8 % |

**Where the energy goes (chemical energy 4.61 kWh):** component and braking losses 1.66 kWh
(36 %: inverter 0.72, motor 0.67, gearbox 0.19, battery 0.08, friction brakes 0.007), rolling
resistance 1.40 kWh (30 %), air drag 1.40 kWh (30 %), auxiliaries 0.15 kWh (3 %).

**By phase:** Low 16.3 · Medium 17.1 · High 17.7 · Extra High 23.6 kWh/100 km.

**What changes consumption** (one change at a time):

| Scenario | kWh/100 km | Change |
|---|---|---|
| Baseline | 19.5 | – |
| No regenerative braking | 25.1 | +29 % |
| Cabin heating +2 kW (on top of the normal 300 W, Finnish winter) | 23.8 | +22 % |
| +200 kg payload | 20.5 | +5 % |
| Drag coefficient +10 % | 20.2 | +4 % |

All numbers are in `results/*.csv` and are written by `run_analysis.py`; none are typed in by hand.

## 6. The figures

| Figure | What it shows | Main message |
|---|---|---|
| `fig1_speed_and_power` | Speed and battery power on the same time axis (min) | Accelerating = blue (battery gives power), braking = green (battery charged) |
| `fig2_energy_balance` | Energy taken, recovered and net | 5.80 − 1.27 = 4.53 kWh: braking gives back 22 % |
| `fig2b_energy_and_soc_over_time` | Supporting: energy added up over time, and SOC | Most energy is used in the fast phases |
| `fig3_efficiency` | Assumed component efficiencies (grey) vs calculated whole chain (blue) | About 21 % is lost between battery and wheels, *if* the assumed 90 % values are right |
| `fig4_energy_breakdown` | Energy in four groups | Losses, tyres and air each take about a third |
| `fig5_phase_consumption` | Consumption per WLTC phase | Motorway driving uses the most (air drag ∝ v²) |
| `fig6_scenarios` | One change at a time vs the baseline | Regen and heating matter most; mass and drag less |

## 7. Comparison and validation

### Two model implementations agree

Mamata's powertrain model (`Modelling and simulation/` in this repository), written separately
from mine, gives **19.5 kWh/100 km** (19.53) on WLTP with the same car values (mine: **19.48**,
0.3 % apart). This is **agreement between two model implementations**: it shows that both codes
calculate the same physics in the same way. It is **not** real-world validation, because both use
the same assumed values.

The range differs only by definition: mine is the full 94 kWh usable divided by the consumption
(**483 km**); hers drives WLTP repeatedly from 100 % down to 10 % SoC (**438 km**).

### Comparison with Polestar's published figures

| | kWh/100 km | Measured at |
|---|---|---|
| This model | **19.5** | battery terminals |
| Polestar official (WLTP, Dual motor) | 19.0–21.7 | charging plug (includes charging losses) |
| Battery-side estimate 1: 94 kWh usable ÷ 590 km official range | 15.9 | battery |
| Battery-side estimate 2: 19.0 minus typical charging losses (10–15 %) | 16.2–17.1 | battery |

The plug-side figure includes charging losses, so the fair comparison is battery to battery.
Then the model is about **14–22 % above** the estimated 15.9–17.1 kWh/100 km.

**Possible reasons (not confirmed):**
* Motor and inverter efficiency of 90 % each (assumed). Typical modern values are 95–98 %.
  In one what-if run with 97 % for the inverter and a loss formula for the motor, the model
  gave 16.7 kWh/100 km, so these two values may explain much of the gap.
* Frontal area, rolling resistance, gear ratio and auxiliary load are assumed.
* The official test uses its own test mass, road-load values and procedure, which are not public here.
* The battery-side estimates themselves are rough (assumed charging loss).

I have **not** changed any value to force a match.

## 8. Future integration (not done yet)

For now the reference simulation stays. To analyse Mamata's model later, replace one line in
`run_analysis.py`: `df = simulate(cycle, params)` → `df = pd.read_csv("<her_file>.csv")`.
Two things to know:
* Her file must follow the data contract in `schema.py` (same column names, SI units, sign
  rule). The 6 essential columns are enough for the KPIs; the **efficiency and breakdown
  figures need the extra force, power and loss columns** below. If her model does not write
  them yet, she needs to add them (or those two figures are left out).
* **The scenarios (step 6) still run the reference simulation**, because they must re-run a
  model with changed values. To use her model there too, her model would be called in step 6.

| Needed for | Columns |
|---|---|
| **Essential** (KPIs, consumption, SOC, range) | `time_s, speed_mps, voltage_V, current_A, power_battery_W, soc` |
| Results per phase | `phase` |
| Efficiency (Fig 3) | `power_wheel_W, power_motor_mech_W, power_motor_elec_W, power_aux_W` |
| Energy breakdown (Fig 4) | `force_aero_N, force_roll_N, force_grade_N, force_inertia_N, power_friction_brake_W, loss_gear_W, loss_motor_W, loss_inverter_W, loss_battery_W, power_aux_W` |

The quality checks run first, so a wrong file is stopped before it gives wrong results. The CSV
files in `results/` (one row per KPI, scenario or phase, clear column names with units) are
ready for Kashif's dashboard.

## 9. Assumptions and limitations

* Results are simulated, not measured. Tests show the code does what I intended
  (**verification**); they do not prove the model matches the real car (**validation**).
* Several values are **assumed**: frontal area, Crr, gear ratio, gearbox / motor / inverter
  efficiency, battery resistance and OCV curve, auxiliary power, regen limit (50 kW, ≥ 5 km/h).
* The two motors are one combined motor with constant efficiency; the front/rear split is not modelled.
* Regenerative braking is ideal up to its limit, so the regen benefit is an upper estimate.
* Simple battery model: no temperature effects. Flat road, constant auxiliaries, WLTC only.
* Consumption is at the battery terminals, not at the charging plug.

## 10. Remaining steps before team integration

1. Confirm the assumed values with Pratibha (efficiencies, frontal area).
2. Agree the data contract with Mamata and run the analysis on her output file.
3. Give the result CSVs to Kashif for the dashboard.
4. Optional: a sensitivity analysis (change each assumed value by ±10 %).
5. Pilot: analyse logged data from the showroom car with the same code.

## Project structure

```
energy-analytics/
├── run_analysis.py           main script – runs the 7 steps in order
├── vehicle-parameters/
│   └── polestar4_lr_dual_2025.yaml     showroom car (used), each value tagged with its source
├── input-data/drive-cycles/wltc_class3b.csv  official WLTC Class 3b speed profile
├── src/energy_analytics/
│   ├── reference_sim.py      MAKE     test data (temporary, until the team model is integrated)
│   ├── schema.py             CHECK    data contract and quality checks
│   ├── analytics.py          ANALYSE  KPIs, energy breakdown, phases, scenarios
│   └── plots.py              SHOW     the figures
├── tests/test_analytics.py   13 automated tests
└── results/                  output – recreated on every run (CSV + figures/)
```

## Tests

| Test | What it checks |
|---|---|
| KPIs match a hand calculation | the basic formulas are correct |
| WLTC distance = 23.266 km | the drive cycle matches the regulation |
| Energy balance closes (3 scenarios) | no energy is forgotten or counted twice |
| Simulation output passes the checks | good data is accepted |
| Broken data is rejected | bad data is caught |
| No regen → higher consumption | the model behaves physically |
| Car standing still → NaN, no crash | division by zero is handled |
| Program stops on bad data | failed checks stop the analysis |
| Breakdown groups keep the total | chemical = terminal + internal loss |
| Too few rows is rejected | a file with 1 row is stopped |
| Peak regen is 0 without charging | no negative peak values |

## Sources

* UNECE, *Global Technical Regulation No. 15 (WLTP)* – WLTC Class 3b definition.
* European Commission JRC, `wltp` – https://github.com/JRCSTU/wltp (EUPL 1.1) – speed-profile data.
* Polestar, *Polestar 4 technical specifications* – https://www.polestar.com/uk/polestar-4/specifications/
* EVKX, *Polestar 4 Long range Dual motor* – https://evkx.net/models/polestar/4/4_long_range_dual_motor/specifications
* Team vehicle sheet *Polestar4_Vehicle_Parameters.docx* (P. Gyawali, 29 Nov 2026).
* J. Larminie, J. Lowry, *Electric Vehicle Technology Explained*, 2nd ed., Wiley, 2012.
* M. Ehsani et al., *Modern Electric, Hybrid Electric, and Fuel Cell Vehicles*, 3rd ed., CRC Press, 2018.
