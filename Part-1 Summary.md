# Role 1 Work Summary - Powertrain and Vehicles

**Owner:** Prathibhagyawali (Powertrain & Vehicles)  

## 1. Initial Research: EV Powertrain Components & Operation

At the start of the project, before the reference vehicle was confirmed, I researched how a battery-electric vehicle powertrain operates from battery to wheels:

- **Battery pack:** stores DC energy; voltage drops under load due to internal resistance (`V_load = V_open - I × R`), power is `P = V × I`; SoC tracks usable energy and internal resistance causes heat loss.
- **Inverter:** converts DC from the battery to AC for the motor (and back during regen); controls torque by adjusting current/frequency; has switching and conduction losses.
- **Electric motor (PMSM):** converts electrical energy into mechanical torque; operates in constant torque below base speed and constant power above base speed; mechanical power is `P = T × ω` and rotational speed is `ω = 2π × RPM ÷ 60`; typical IPM peak efficiency is 95-97% (SAE 920445).
- **Drivetrain / gearbox:** reduces speed and multiplies torque (`T_wheel = T_motor × gear_ratio × η_drivetrain`); wheel radius from tyre code `r = [2 × (width × aspect ratio ÷ 100) + rim diameter × 25.4] ÷ 2`.
- **Road-load forces:** aerodynamic drag (`F_drag = ½ × ρ × Cd × A × v²`), rolling resistance (`F_roll = Crr × m × g`), gradient load (`F_grade = m × g × sin(θ)`), acceleration (`F_accel = m × a`), total force (`F_total = sum`), tractive power (`P = F × v`).
- **Drive cycle energy:** `Energy = ∫ P(t) dt` (running sum of power × time step).
- **Efficiency chain:** `η_total = η_battery × η_inverter × η_motor × η_drivetrain`.

## 2. Requirements Definition

Defined what the digital twin must represent before the vehicle was confirmed:

- **Functional:** simulate energy flow and speed/acceleration/deceleration over a drive cycle, compute torque/power at each time step, include road-load forces and regen braking, track battery SoC.
- **Data inputs:** vehicle (mass, Cd, frontal area, wheel radius), battery (voltage, capacity, SoC limits, internal resistance), motor (torque/power curves, base speed, max RPM, efficiency map), drivetrain (gear ratio, mechanical efficiency), environment, WLTP + demo cycle, and signal list (names, units, ranges, sample rate, sign convention).
- **Outputs:** time-series of torque, power, energy consumption, SoC, speed; subsystem/overall efficiencies; recovered regen energy; CSV/JSON export.
- **Integration:** align with modelling structure and analytics needs, consistent naming/units, modular subsystems.

## 3. Data Identification & Collection

Collected power, energy, and efficiency data. In the pre-vehicle phase, typical EV ranges and general literature (NASA rolling-resistance test data, SAE 920445 motor efficiency) were used. Once the reference vehicle was confirmed, these were replaced with official Polestar 4 data.

## 4. Reference Vehicle Confirmation

Confirmed vehicle: **Polestar 4 Long Range Dual Motor (2025)**. Official values sourced from Polestar specifications and technical factsheet:

- Kerb mass: 2,355 kg
- Drag coefficient: 0.269 Cd
- Tyre size: 255/50 R20
- Usable battery capacity: 94 kWh
- Nominal voltage: 407 V
- Motor peak power: 400 kW (2 × 200 kW)
- Motor peak torque: 686 Nm (2 × 343 Nm)
- Max DC charging: 200 kW
- External power: 3.3 kW
- Top speed: 200 km/h

## 5. Parameter & Signal Sheet Development

Built the final parameter and signal sheets used by simulation, analytics, and dashboard:

- **Calculated values:** wheel radius 0.3815 m from 255/50 R20; max discharge current ≈ 983 A at 407 V and ≈ 1,111 A at 360 V; wheel speed at 200 km/h corrected to 8,738 rpm (fixed earlier ÷ 2π error that gave 1,391 rpm).
- **Resolved inconsistencies:** checked battery current limit against peak motor power; corrected wheel speed range to match official tyre radius and top speed.
- **Signals defined:** battery voltage, current, SoC; motor torque, speed, power; inverter DC/AC power; wheel speed; vehicle speed; WLTP profile (0-131.3 km/h) with units, ranges, sampling rates (10-100 Hz, 1 Hz for SoC/WLTP).
- **Classification:** every parameter marked Official, Calculated, Assumed, or Not found.

## 6. Assumptions & Missing Data Handling

Values Polestar does not publish were labelled **Assumed** or **Not found**:

- Frontal area 2.60 m² (body dimensions: 0.85 × width 1.994 m × height 1.534 m).
- Rolling resistance Crr 0.009 (typical EV tyre, ≈ 217 N at 2,455 kg).
- Motor/inverter efficiency 0.90 each (typical EV baseline; flagged for real data confirmation).
- Max motor speed 16,000 rpm; regen limit 0.3 g; equal torque split; AC charging 32 A.
- Battery max voltage 407 V (nominal reference only); min voltage changes with SoC (Team 8 confirmed), ~360 V only as lower-bound range.
- Gear ratio and drivetrain efficiency remain **Not found**. Simulation placeholders: gear ratio 9.0, gearbox efficiency 0.97 (simulation-only).

**Team 8 confirmation:** All assumed values were discussed and reviewed with Team 8 in class before use and marked acceptable for the simulation baseline.

## 7. Validation Methodology & Status

- **Reference target:** 159 Wh/km, calculated from 94 kWh usable capacity ÷ 590 km WLTP range (battery-side; Polestar's 19.0-21.7 kWh/100 km is at the charging socket with charging losses, so not used).
- **Variant note:** Single Motor (620 km) would give 94 ÷ 620 ≈ 151.6 Wh/km.
- **Defined workflow:** confirm vehicle -> calculate reference -> prepare WLTP profile -> run model -> compare using `Error % = |model - real| ÷ real × 100` and `RMSE` -> adjust only unverified values if error is large while keeping official fixed, logging changes.

## **7. Validation Methodology & Status**

- **Reference target:** 159 Wh/km, calculated from 94 kWh usable capacity ÷ 590 km WLTP range (Polestar 4 Long Range Dual Motor, 20-inch wheels; battery-side). Polestar's 19.0-21.7 kWh/100 km figure is at the charging socket and includes charging losses, so it is not used.
- **Variant note:** Single Motor variant (620 km WLTP) would give 94 ÷ 620 ≈ 151.6 Wh/km.
- **Defined workflow:**
  1. Confirm the real reference vehicle and parameters (done).
  2. Calculate battery-side reference consumption from usable capacity ÷ WLTP range (done: 159 Wh/km).
  3. Prepare second-by-second WLTP Class 3 speed profile (0-131.3 km/h, 1 Hz) (done).
  4. Run the model over the WLTP cycle with the final parameter sheet (regen returned to battery + auxiliary load) and compute total energy ÷ distance in Wh/km.
  5. Compare using `Error % = |model - real| ÷ real × 100` ([Approximation error](https://en.wikipedia.org/wiki/Approximation_error)) and `RMSE = √(1/n Σ (model - real)²)` ([RMSE](https://en.wikipedia.org/wiki/Root-mean-square_deviation)).
  6. If error is large, adjust only unverified/assumed values (aux load, regen share, efficiencies, Crr, frontal area) while keeping official values fixed, and log every change with the new error.

**Why validation was not run in this phase:**
- Several core parameters in the final sheet remain **Assumed** (motor/inverter efficiency 0.90, Crr 0.009, frontal area 2.60 m², regen limit 0.3 g, and simulation placeholders gear ratio 9.0 / gearbox efficiency 0.97) because Polestar does not publish them. Comparing model output against 159 Wh/km before confirming these values would measure assumption uncertainty rather than real-vehicle accuracy.
- Cycle-by-cycle validation also requires real measured battery data (current, voltage, SoC over time), which is not available for the vehicle.
- Validation remains a documented plan only; no model Wh/km, error %, or RMSE result is claimed until those parameters and measured data are confirmed.

## 8. References

### Digital Twin & EV Technology
- [Tao & Qi (2019) - Make more digital twins (Nature)](https://doi.org/10.1038/d41586-019-02849-1)
- [Chan (2013) - The rise and fall of electric vehicles (IEEE)](https://doi.org/10.1109/JPROC.2013.2257631)
- [Ehsani, Gao & Longo (2021) - Modern Electric Vehicle Technology (Springer)](https://www.springer.com/gp/book/9783030712739)
- [UNECE - Worldwide Harmonized Light Vehicles Test Procedure (WLTP)](https://unece.org/transport/documents/2020/03/informal-documents/wltp-procedure)
- [Zhang et al. (2022) - Interoperability in digital twin systems (Applied Sciences)](https://doi.org/10.3390/app12052459)
- [Gabor et al. (2021) - Calibration and validation of digital twins (Springer)](https://doi.org/10.1007/978-3-030-51965-0_10)

### Powertrain Components, Physics & Formulas
- [Drag equation - Wikipedia](https://en.wikipedia.org/wiki/Drag_equation)
- [Rolling resistance - Wikipedia](https://en.wikipedia.org/wiki/Rolling_resistance)
- [Rolling resistance coefficient - Wikipedia](https://en.wikipedia.org/wiki/Rolling_resistance_coefficient)
- [Equations for internal resistance - TutorChase](https://www.tutorchase.com/notes/cie-a-level/physics/6-2-2-internal-resistance-and-emf)
- [Inclined Plane - Georgia Tech Physics Book](https://www.physics.gatech.edu/)
- [Newton's laws of motion - Wikipedia](https://en.wikipedia.org/wiki/Newton%27s_laws_of_motion)
- [Power (physics) - Wikipedia](https://en.wikipedia.org/wiki/Power_(physics))
- [Revolutions per minute - Wikipedia](https://en.wikipedia.org/wiki/Revolutions_per_minute)
- [Gear train - Wikipedia](https://en.wikipedia.org/wiki/Gear_train)
- [Mechanical efficiency - Wikipedia](https://en.wikipedia.org/wiki/Mechanical_efficiency)
- [King, Park, Clock & Watrous (1992) - Motor efficiency test data (SAE 920445)](https://www.sae.org/publications/technical-papers/content/920445/)
- [Approximation error - Wikipedia](https://en.wikipedia.org/wiki/Approximation_error)
- [Root-mean-square deviation - Wikipedia](https://en.wikipedia.org/wiki/Root-mean-square_deviation)
- NASA-TM-82836: rolling resistance test data (NASA technical report, general rolling-resistance background)

### Vehicle & Official Polestar Data
- [Polestar 4 UK specifications](https://www.polestar.com/uk/polestar-4-models/polestar-4-coupe/specifications/)
- [Polestar 4 specifications](https://www.polestar.com/en-sg/polestar-4/specifications/)
- [Polestar 4 technical factsheet (PDF)](https://www.actualidadmotor.com/wp-content/uploads/2023/04/Polestar-4-technical-factsheet-global-2023.pdf)
- [EV Database - Polestar 4 Long Range Single Motor](https://ev-database.org/car/1841/Polestar-4-Long-Range-Single-Motor)
- [DieselNet WLTP](https://dieselnet.com/standards/cycles/wltp.php)
