# Vehicle parameters

**Owner:** Pratibha Gyawali (Powertrain & Vehicles)

This folder holds the vehicle parameter sheet for the car we model: the
**Polestar 4 Long Range Dual Motor (2025)** in the LAB Electric Mobility Showroom.
The sheet is the team's main source for all car values. The simulation
(`Modelling and simulation/params.py`), the energy analytics and the dashboard use these values.

| File | What it is |
|---|---|
| `Polestar4_Vehicle_Parameters.docx` | Parameter sheet: vehicle, powertrain and signal tables |

## Vehicle

| Parameter | Value | Type |
|---|---|---|
| Kerb mass | 2,355 kg | Official |
| Drag coefficient (Cd) | 0.269 | Official |
| Frontal area | 2.60 m² | Team assumption |
| Tyre size | 255/50 R20 | Official |
| Wheel radius | 0.3815 m | Calculated from the tyre size (rim 20 × 25.4 / 2 + 0.50 × 255 mm) |
| Rolling resistance | Crr 0.009 | Team assumption |

## Powertrain

| Parameter | Value | Type |
|---|---|---|
| Battery usable capacity | 94 kWh | Official |
| Battery nominal voltage | 407 V | Official |
| Motor peak power | 400 kW (2 × 200 kW) | Official |
| Motor peak torque | 686 Nm (2 × 343 Nm) | Official |
| Motor efficiency | 0.90 | Assumed |
| Inverter efficiency | 0.90 | Assumed |
| Max motor speed | 16,000 rpm | Assumed |
| Regenerative braking limit | 0.3 g | Assumed |
| Front / rear torque split | Equal | Assumed |
| Max DC charging power | 200 kW | Official |
| Gear ratio | not found | – |
| Drivetrain efficiency | not found | – |

The sheet also lists the signals a real car would log (battery voltage, current and SoC,
motor torque, speed and power, inverter power, wheel and vehicle speed) with their units,
ranges and sampling rates.

## How the model uses the sheet

Most values are used as they are. Where the sheet has no value, or only an estimate,
the team chose the following:

| Parameter | Value used | Why |
|---|---|---|
| Test mass | 2,455 kg | kerb mass + 100 kg driver |
| Frontal area | 2.60 m² | team assumption: 0.85 × width 1.994 m × height 1.534 m |
| Rolling resistance | Crr 0.009 | team assumption: typical EV tyre. The model computes the force as Crr × m × g, about 217 N at 2,455 kg |
| Regenerative braking | full regen, up to 60 kW, from 5 km/h | team baseline (the sheet assumed a 0.3 g limit) |
| Gear ratio | 9.0 | assumed: typical single-speed EV |
| Gearbox efficiency | 0.97 | assumed |
| Two motors | one combined 400 kW / 686 Nm motor | keeps the model simple |

The motor and inverter efficiencies (0.90 each) are the values with the most effect on
the result that still need to be confirmed with real data from the car.

The motor and inverter efficiencies (0.90 each) are the values with the most effect on the result that still need to be confirmed with real data from the car.

### Why assumed values are used and why they are acceptable

The simulation cannot run with missing inputs. Values not published by Polestar are explicitly labelled **Team assumption** or **Assumed**, each with a stated engineering basis (frontal area 2.60 m² from body dimensions, Crr 0.009 for a typical EV tyre, motor/inverter efficiency 0.90 as a typical EV drive baseline, max motor speed 16,000 rpm, regen limit 0.3 g, equal torque split). Assumed values were discussed and reviewed with Team 8 in class and marked acceptable for the simulation baseline. No assumed value is presented as official data. Where no reasonable basis exists (gear ratio, drivetrain efficiency), the parameter sheet states **Not found** rather than inventing a value.

### Simulation placeholders for missing values

Gear ratio and drivetrain efficiency are marked **Not found** in the parameter sheet because Polestar does not publish them. Because the simulation requires these inputs to run, the model uses documented placeholders — **gear ratio 9.0** (typical single-speed EV) and **gearbox efficiency 0.97** — listed in the table above. These are simulation-only assumptions, not official vehicle data, and remain adjustable when real vehicle data is confirmed.

### Battery voltage clarification

Battery minimum voltage changes with state of charge and cannot be written as a fixed parameter value (confirmed by Team 8). In the Signal Sheet, ~360 V is used only as an assumed lower-bound operating range, not as an official fixed minimum. Battery maximum voltage is not published; nominal 407 V is used as a simplified upper reference only, not the physical maximum.

## Acknowledgements

The vehicle and powertrain values in this sheet were collected with a lot of help from
the **electrical engineering team**. Thank you for your time, your
knowledge of the car and your support in finding and checking the parameters.
