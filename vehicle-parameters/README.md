# Vehicle parameters

**Owner:** Prathibhagyawali (Powertrain & Vehicles)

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
| Motor peak torque | 686 (2 × 343) | Nm | Official | [Torque 686 Nm](https://www.polestar.com/en-sg/polestar-4/specifications/) and [Torque 343 Nm (253 lb-ft)](https://www.polestar.com/en-sg/polestar-4/specifications/) (single-motor variant, same motor) |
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

The simulation cannot run with missing inputs. Values not published by Polestar are explicitly labelled **Team assumption** or **Assumed**, each with a stated engineering basis: frontal area 2.60 m² from body dimensions, Crr 0.009 for a typical EV tyre, motor/inverter efficiency 0.90 as a typical EV drive baseline, max motor speed 16,000 rpm, regen limit 0.3 g, equal torque split. Assumed values were discussed and reviewed with Team 8 in class and marked acceptable for the simulation baseline. No assumed value is presented as official data. Where no reasonable basis exists (gear ratio, drivetrain efficiency), the parameter sheet states **Not found** rather than inventing a value.

### Simulation placeholders for missing values

Gear ratio and drivetrain efficiency are marked **Not found** in the parameter sheet because Polestar does not publish them. Because the simulation requires these inputs to run, the model uses documented placeholders: **gear ratio 9.0** (typical single-speed EV) and **gearbox efficiency 0.97**, listed in the table above. These are simulation-only assumptions, not official vehicle data, and remain adjustable when real vehicle data is confirmed.

### Battery voltage clarification

Battery minimum voltage changes with state of charge and cannot be written as a fixed parameter value (confirmed by Team 8). In the Signal Sheet, ~360 V is used only as an assumed lower-bound operating range, not as an official fixed minimum. Battery maximum voltage is not published; nominal 407 V is used as a simplified upper reference only, not the physical maximum.

## Role 1 Work Summary (Start to End)

### 1. Initial Research: EV Powertrain Components and Physical Operation
At the start of the project, before a specific reference vehicle was confirmed, the work began by researching how a real battery-electric vehicle powertrain operates along the full energy chain: battery → inverter → motor → drivetrain → wheels. The investigation documented the physical behaviour and governing equations of each stage:
- Battery pack behaviour: DC energy storage, terminal voltage drop under load due to internal resistance (`V_load = V_open - I × R`), power relation (`P = V × I`), state of charge tracking, and heat losses.
- Inverter operation: DC-to-AC conversion for traction, AC-to-DC conversion during regeneration, torque control through current and frequency regulation, and switching/conduction losses.
- Electric motor (PMSM) behaviour: electromechanical torque production, constant-torque region below base speed, constant-power region above base speed, mechanical power (`P = T × ω`), rotational speed (`ω = 2π × RPM ÷ 60`), and typical IPM peak efficiency of 95-97% based on SAE 920445.
- Drivetrain and gearbox operation: speed reduction and torque multiplication (`T_wheel = T_motor × gear_ratio × η_drivetrain`), wheel radius calculation from tyre specification, and mechanical losses.
- Road-load forces: aerodynamic drag (`F_drag = ½ × ρ × Cd × A × v²`), rolling resistance (`F_roll = Crr × m × g`), gradient load (`F_grade = m × g × sin(θ)`), and acceleration force (`F_accel = m × a`), summed into total tractive force and tractive power (`P = F × v`).
- Energy accounting over a drive cycle (`Energy = ∫ P(t) dt`) and the overall efficiency chain (`η_total = η_battery × η_inverter × η_motor × η_drivetrain`).
- Error and validation formulas documented for later use: relative error (`|model - real| ÷ real`) and RMSE.

### 2. Requirements Definition
Defined what the digital twin must represent before the vehicle was confirmed. The requirements covered:
- Functional scope: simulate powertrain energy flow and vehicle speed/acceleration/deceleration over a driving cycle, calculate torque and power demand at every time step, include road-load forces and regenerative braking, include subsystem efficiency losses, and track battery SoC over time.
- Data inputs: vehicle parameters (mass, drag coefficient, frontal area, wheel radius), battery data (voltage, capacity, SOC limits, internal resistance), motor data (torque/power curves, base speed, max RPM, efficiency map), drivetrain data (gear ratio, mechanical efficiency), environment data, WLTP and demo driving cycles, and signal list definitions (names, units, ranges, sample rate, sign convention).
- Output requirements: time-series of torque, power, energy consumption, SoC, and speed; subsystem and overall efficiencies; regenerated energy recovered; and exportable data (CSV or JSON) for analytics and visualization.
- Integration requirements: alignment with the simulation role's modelling structure and the analytics role's needs, consistent signal naming and units, and modularity for future subsystem updates.

### 3. Data Identification and Collection
Identified and collected relevant power, energy, and efficiency data. In the pre-vehicle phase this used typical EV reference ranges supported by general engineering literature (including NASA rolling-resistance test data and SAE 920445 motor efficiency data). Later, once the reference vehicle was confirmed, these placeholders were replaced with official manufacturer data.

### 4. Reference Vehicle Confirmation
Confirmed the reference vehicle as the **Polestar 4 Long Range Dual Motor (2025)** in the LAB Electric Mobility Showroom. Official manufacturer values were sourced from Polestar specifications and technical factsheet:
- Kerb mass: 2,355 kg
- Drag coefficient: 0.269 Cd
- Tyre size: 255/50 R20
- Usable battery capacity: 94 kWh
- Battery nominal voltage: 407 V
- Motor peak power: 400 kW (2 × 200 kW)
- Motor peak torque: 686 Nm (2 × 343 Nm)
- Max DC charging: 200 kW
- External power: 3.3 kW
- Top speed: 200 km/h

### 5. Parameter and Signal Sheet Development
Built the final parameter sheet and signal sheet that serve as the single source of vehicle and powertrain values for the simulation, analytics, and dashboard.
- Derived calculated values: wheel radius 0.3815 m from the official 255/50 R20 tyre size; maximum discharge current ≈ 983 A at 407 V and ≈ 1,111 A at 360 V; wheel speed at 200 km/h corrected to 8,738 rpm (removing an earlier erroneous ÷ 2π factor that gave 1,391 rpm).
- Resolved internal inconsistencies: the stated battery current limit was checked against peak motor power so the battery could actually deliver the required current; wheel speed range was corrected to match the official tyre radius and vehicle top speed.
- Defined signal sheet signals with units, operating ranges, sampling rates (10-100 Hz electrical/mechanical, 1 Hz SoC and WLTP profile), and source/basis for each signal: battery voltage, battery current, battery SoC, motor torque, motor speed, motor power, inverter DC input power, inverter AC output power, wheel speed, vehicle speed, and WLTP Class 3 speed profile (0-131.3 km/h).
- Classified every parameter as Official, Calculated, Assumed / Team assumption, or Not found.

### 6. Assumptions and Missing Data Handling
Values Polestar does not publish were explicitly marked as Assumed / Team assumption or Not found rather than disguised as official data:
- Frontal area 2.60 m²: estimated from body dimensions (0.85 × width 1.994 m × height 1.534 m).
- Rolling resistance Crr 0.009: typical low-rolling-resistance EV tyre value (≈ 217 N rolling force at 2,455 kg).
- Motor and inverter efficiency 0.90 each: typical EV drive baseline, flagged as the values with the most effect on the result that still need confirmation with real car data.
- Max motor speed 16,000 rpm: typical high-speed EV motor design limit.
- Regenerative braking limit 0.3 g: conservative passenger-car deceleration limit.
- Front/rear torque split equal: consistent with the official dual-motor 200 kW front / 200 kW rear layout.
- Max AC charging current 32 A: standard 3-phase AC charging current.
- Battery maximum voltage 407 V: simplified nominal reference only, not the physical maximum.
- Battery minimum voltage: changes with SoC (confirmed by Team 8); ~360 V is used only as an assumed lower-bound signal range, not a fixed parameter.
- Gear ratio and drivetrain efficiency remain Not found in the parameter sheet. Because the simulation requires these inputs, documented placeholders are used: gear ratio 9.0 (typical single-speed EV) and gearbox efficiency 0.97, explicitly labelled as simulation-only values that remain adjustable when real vehicle data is confirmed.
All assumed values were discussed and reviewed with Team 8 in class and marked acceptable for the simulation baseline.

### 7. Model Input and Validation Plan
Provided the finalized parameter sheet and signal sheet to the simulation team for the powertrain model. Documented the validation plan and reference target (159 Wh/km), along with the error percentage and RMSE formulas for later comparison against real vehicle data. Validation was not run in this phase, and no final model Wh/km or error percentage result is claimed.

