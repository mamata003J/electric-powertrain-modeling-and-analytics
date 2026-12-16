# Vehicle parameters

**Owner:** Prathibha Gyawali (Powertrain & Vehicles)

This folder holds the vehicle parameter sheet for the car we model: the **Polestar 4 Long Range Dual Motor (2025)** in the LAB Electric Mobility Showroom. The sheet is the team's main source for all car values. The simulation (`Modelling and simulation/params.py`), the energy analytics and the dashboard use these values.

| File | What it is |
| :--- | :--- |
| `Polestar4_Vehicle_Parameters.docx` | Parameter sheet: vehicle, powertrain and signal tables |

## Vehicle

| Parameter | Value | Unit | Type | Source |
| :--- | :--- | :--- | :--- | :--- |
| Vehicle mass | 2,355 (kerb) | kg | Official | [Curb weight 2,355 kg](https://www.polestar.com/uk/polestar-4-models/polestar-4-coupe/specifications/) |
| Drag coefficient (Cd) | 0.269 | - | Official | [Drag coefficient 0.269 Cd](https://www.actualidadmotor.com/wp-content/uploads/2023/04/Polestar-4-technical-factsheet-global-2023.pdf) |
| Frontal area | Approx. 2.60 | m² | Assumed | Not published in the Polestar specification page or factsheet; approximate value only |
| Tyre size | 255/50R20 | - | Official | [255/50R20](https://www.polestar.com/uk/polestar-4-models/polestar-4-coupe/specifications/) |
| Wheel radius | 0.3815 | m | Calculated | r = [508 + 2 × (255 × 0.50)] ÷ 2 = 381.5 mm, from the tyre size above |
| Rolling resistance (Crr) | 0.009 | - | Assumed | Design assumption |

## Powertrain Parameters

| Parameter | Value | Unit | Type | Source |
| :--- | :--- | :--- | :--- | :--- |
| Battery usable capacity | 94 | kWh | Official | [Capacity (useable) 94 kWh](https://www.actualidadmotor.com/wp-content/uploads/2023/04/Polestar-4-technical-factsheet-global-2023.pdf) and [Useable Capacity 94.0 kWh](https://ev-database.org/car/1841/Polestar-4-Long-Range-Single-Motor) |
| Battery nominal voltage | 407 | V | Official | [Nominal Voltage 407 V](https://www.polestar.com/uk/polestar-4-models/polestar-4-coupe/specifications/) |
| Motor peak power | 400 (2 × 200) | kW | Official | [Power 400 kW / 544 hp](https://www.polestar.com/en-sg/polestar-4/specifications/) and [Dual motor: 200 kW front, 200 kW rear](https://www.polestar.com/en-sg/polestar-4/specifications/) |
| Motor peak torque | 686 (2 × 343) | Nm | Official | [Torque 686 Nm](https://www.polestar.com/en-sg/polestar-4/specifications/) and [Torque 343 Nm (253 lb-ft)](https://www.polestar.com/en-sg/polestar-4/specifications/) |
| Gear ratio | NOT FOUND | - | Not Found | Not published; factsheet only states [Single speed with disconnect clutch](https://www.actualidadmotor.com/wp-content/uploads/2023/04/Polestar-4-technical-factsheet-global-2023.pdf) |
| Motor efficiency | 0.90 | - | Assumed | Design assumption |
| Inverter efficiency | 0.90 | - | Assumed | Design assumption |
| Drivetrain efficiency | NOT FOUND | - | Not Found | - |
| Battery maximum voltage | 407 | V | Assumed | Max pack voltage not published; nominal 407 V used as simplified upper reference, not physical maximum |
| Battery minimum voltage | Changes with SoC | V | Assumed | No published fixed value; varies with state of charge (confirmed by Team 8). ~360 V is used only as lower-bound signal range assumption |
| Max motor speed | 16,000 | rpm | Assumed | Design assumption |
| Regenerative braking limit | 0.3 | g | Assumed | Design assumption |
| Front / rear torque split | Equal | - | Assumed | Assumed equal; consistent with [Dual motor: 200 kW front, 200 kW rear](https://www.polestar.com/en-sg/polestar-4/specifications/) |
| Max DC charging power | 200 | kW | Official | [DC charging: Up to 200 kW](https://www.polestar.com/en-sg/polestar-4/specifications/) |
| Max battery discharge current | ≥ 1,000 (2 × 500) | A | Calculated | I = P ÷ V: 400 kW ÷ 407 V ≈ 983 A (≈ 2 × 491 A); ≈ 1,111 A at 360 V, so ≥ 1,000 A is used as the design figure |
| Max AC charging current | 32 | A | Assumed | Basis: standard 3-phase 32 A AC charging current. Manufacturer charge-time notes depend on conditions/tapering and are not used as model inputs |
| External power output | 3.3 | kW | Official | [Vehicle-to-Load: Up to 3.3 kW (16A 1-phase 230V)](https://www.polestar.com/en-sg/polestar-4/specifications/) |

## Signal Sheet

| Signal | Unit | Range | Sampling Rate | Source / basis |
| :--- | :--- | :--- | :--- | :--- |
| Battery voltage | V | Range around 360-407 | 10-100 Hz | Upper reference: nominal 407 V (simplified; physical max voltage not published); ~360 V is assumed lower-bound signal range (min voltage changes with SoC, confirmed by Team 8) |
| Battery current | A | Charging about -500, discharge at least +1,000 | 10-100 Hz | Calculated: 200 kW ÷ 407 V ≈ 491 A (charge, from DC charging up to 200 kW); 400 kW ÷ 407 V ≈ 983 A, ≈ 1,111 A at 360 V (discharge) |
| Battery SOC | % | 0-100 | 1 Hz | Definition of state of charge |
| Motor torque | Nm | 0-343 per motor; 0-686 system | 10-100 Hz | [Torque 686 Nm](https://www.polestar.com/en-sg/polestar-4/specifications/) and [Torque 343 Nm (253 lb-ft)](https://www.polestar.com/en-sg/polestar-4/specifications/) |
| Motor speed | rpm | 0-16,000 | 10-100 Hz | Design assumption (see Max motor speed) |
| Motor power | kW | 0-200 per motor; 0-400 system | 10-100 Hz | [Power 400 kW / 544 hp](https://www.polestar.com/en-sg/polestar-4/specifications/) and [Dual motor: 200 kW front, 200 kW rear](https://www.polestar.com/en-sg/polestar-4/specifications/) |
| Inverter DC input power | kW | ≥ 400 (exact value NOT FOUND) | 10-100 Hz | Not published; lower bound taken from the 400 kW motor peak power |
| Inverter AC output power | kW | ≥ 400 (exact value NOT FOUND) | 10-100 Hz | Not published; lower bound taken from the 400 kW motor peak power |
| Wheel speed | rpm | 0-8,738 | 10-100 Hz | Calculated: (200 km/h ÷ 3.6) ÷ 0.3815 m × 60 ≈ 8,738 rpm |
| Vehicle speed | km/h | 0-200 | 10-100 Hz | [Top speed 200 km/h](https://www.polestar.com/en-sg/polestar-4/specifications/) |
| WLTP speed profile | km/h | 0-131.3 | 1 Hz | [Extra-high, up to 131.3 km/h](https://dieselnet.com/standards/cycles/wltp.php) (WLTC Class 3 maximum speed) |

## How the model uses the sheet

Most values are used as they are. Where the sheet has no value, or only an estimate, the team chose the following:

| Parameter | Value used | Why |
| :--- | :--- | :--- |
| Test mass | 2,455 kg | kerb mass + 100 kg driver |
| Frontal area | 2.60 m² | team assumption: 0.85 × width 1.994 m × height 1.534 m |
| Rolling resistance | Crr 0.009 | team assumption: typical EV tyre. The model computes the force as Crr × m × g, about 217 N at 2,455 kg |
| Regenerative braking | full regen, up to 60 kW, from 5 km/h | team baseline (the sheet assumed a 0.3 g limit) |
| Gear ratio | 9.0 | assumed: typical single-speed EV |
| Gearbox efficiency | 0.97 | assumed |
| Two motors | one combined 400 kW / 686 Nm motor | keeps the model simple |

The motor and inverter efficiencies (0.90 each) are the values with the most effect on the result that still need to be confirmed with real data from the car.

### Why assumed values are used and why they are acceptable

The simulation cannot run with missing inputs. Values not published by Polestar are explicitly labelled **Team assumption** or **Assumed**, each with a stated engineering basis: frontal area 2.60 m² from body dimensions, Crr 0.009 for a typical EV tyre, motor/inverter efficiency 0.90 as a typical EV drive baseline, max motor speed 16,000 rpm, regen limit 0.3 g, equal torque split. **All assumed values were discussed and reviewed with Team 8 in class and confirmed acceptable for the simulation baseline before use.** No assumed value is presented as official data. Where no reasonable basis exists (gear ratio, drivetrain efficiency), the parameter sheet states **Not found** rather than inventing a value.

### Simulation placeholders for missing values

Gear ratio and drivetrain efficiency are marked **Not found** in the parameter sheet because Polestar does not publish them. Because the simulation requires these inputs to run, the model uses documented placeholders: **gear ratio 9.0** (typical single-speed EV) and **gearbox efficiency 0.97**, listed in the table above. These are simulation-only assumptions, not official vehicle data, and remain adjustable when real vehicle data is confirmed.

### Battery voltage clarification

Battery minimum voltage changes with state of charge and cannot be written as a fixed parameter value (confirmed by Team 8). In the Signal Sheet, ~360 V is used only as an assumed lower-bound operating range, not as an official fixed minimum. Battery maximum voltage is not published; nominal 407 V is used as a simplified upper reference only, not the physical maximum.

### Additional Notes for Review

- **Regen baseline vs sheet limit:** The sheet records an assumed regenerative braking limit of 0.3 g, while the simulation baseline uses full regen up to 60 kW from 5 km/h. This is explicitly documented under "How the model uses the sheet" as a simulation baseline, not a contradiction.
- **External power and frontal area classification:** External power output (3.3 kW) is Official (Polestar Vehicle-to-Load specification), while frontal area (2.60 m²) is Assumed because Polestar does not publish it (estimated from body dimensions).

## References

### Vehicle & Official Polestar Data
- [Polestar 4 UK specifications](https://www.polestar.com/uk/polestar-4-models/polestar-4-coupe/specifications/)
- [Polestar 4 specifications](https://www.polestar.com/en-sg/polestar-4/specifications/)
- [Polestar 4 technical factsheet (PDF)](https://www.actualidadmotor.com/wp-content/uploads/2023/04/Polestar-4-technical-factsheet-global-2023.pdf)
- [EV Database - Polestar 4 Long Range Single Motor](https://ev-database.org/car/1841/Polestar-4-Long-Range-Single-Motor)
- [DieselNet WLTP](https://dieselnet.com/standards/cycles/wltp.php)
