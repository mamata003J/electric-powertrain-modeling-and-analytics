# Role 1 Work Summary - Powertrain and Vehicles

**Owner:** Prathibhagyawali (Powertrain & Vehicles)  

## 1. Initial Research: EV Powertrain Components & Operation

At the beginning of the project, before the reference vehicle was confirmed, the task was to research how a real battery-electric vehicle (BEV) powertrain operates and how energy moves from the battery to the wheels. This involved studying the entire energy chain: **Battery -> Inverter -> Electric Motor -> Drivetrain/Gearbox -> Wheels**, identifying governing physical laws, component losses, and how each stage affects overall efficiency, acceleration, and energy consumption.

### Battery Pack
- Stores DC electrical energy in electrochemical cells and supplies it to the inverter.
- Terminal voltage decreases under load because of internal resistance: `V_load = V_open - I × R` ([TutorChase internal resistance](https://www.tutorchase.com/notes/cie-a-level/physics/6-2-2-internal-resistance-and-emf)).
- Power relation: `P = V × I` ([Power - Wikipedia](https://en.wikipedia.org/wiki/Power_(physics))).
- State of Charge (SoC) tracks remaining usable energy. Internal resistance causes heat (`I²R` losses) and voltage sag. Battery efficiency is therefore not 100%.

### Inverter
- Converts DC from the battery into AC for the electric motor and reverses AC back to DC during regenerative braking.
- Regulates torque by controlling current amplitude and frequency (switching).
- Switching and conduction losses mean inverter DC input power is higher than AC output power, which is why both are separate signals in the model.

### Electric Motor (PMSM)
- Converts electrical energy to mechanical torque and reverses the process during regenerative braking (acting as a generator).
- Torque production depends on motor current and magnetic interaction. Operates in constant torque below base speed and constant power above base speed.
- Mechanical power: `P = T × ω` ([Power - Wikipedia](https://en.wikipedia.org/wiki/Power_(physics))).
- Rotational speed: `ω = 2π × RPM ÷ 60` ([RPM - Wikipedia](https://en.wikipedia.org/wiki/Revolutions_per_minute)).
- Typical interior permanent magnet (IPM/PMSM) peak efficiency 95-97% ([SAE 920445](https://www.sae.org/publications/technical-papers/content/920445/)).

### Drivetrain / Gearbox
- Reduces motor speed and multiplies torque at the wheels: `T_wheel = T_motor × gear_ratio × η_drivetrain` ([Gear train](https://en.wikipedia.org/wiki/Gear_train), [Mechanical efficiency](https://en.wikipedia.org/wiki/Mechanical_efficiency)).
- Wheel radius calculated from tyre code: `r = [2 × (width × aspect ratio ÷ 100) + rim diameter × 25.4] ÷ 2`.
- Mechanical friction and gear mesh losses reduce efficiency.

### Road-Load Forces
- Aerodynamic drag: `F_drag = ½ × ρ × Cd × A × v²` ([Drag equation](https://en.wikipedia.org/wiki/Drag_equation)) - dominant at higher speeds.
- Rolling resistance: `F_roll = Crr × m × g` ([Rolling resistance](https://en.wikipedia.org/wiki/Rolling_resistance), [Rolling resistance coefficient](https://en.wikipedia.org/wiki/Rolling_resistance_coefficient)).
- Gradient load: `F_grade = m × g × sin(θ)` ([Inclined plane](https://www.physics.gatech.edu/)).
- Acceleration force: `F_accel = m × a` ([Newton's laws](https://en.wikipedia.org/wiki/Newton%27s_laws_of_motion)).
- Total tractive force and linear power: `F_total = F_roll + F_drag + F_accel + F_grade`, `P = F × v` ([Power](https://en.wikipedia.org/wiki/Power_(physics))).

### Energy Accounting and Efficiency Chain
- Over a drive cycle: `Energy = ∫ P(t) dt` (running sum of power × time step).
- Overall efficiency: `η_total = η_battery × η_inverter × η_motor × η_drivetrain`.
- Because losses multiply through the chain, accurate estimation of each stage is essential.

## 2. Requirements Definition

Before the vehicle was confirmed, defined what the digital twin must represent so that the simulation, analytics, and dashboard teams work from the same specification:

- **Functional scope:** simulate powertrain energy flow and vehicle speed/acceleration/deceleration over a driving cycle; calculate torque and power demand at every time step; include road-load forces and basic regenerative braking; include subsystem efficiency losses; track battery SoC over time.
- **Data inputs:** vehicle parameters (mass, Cd, frontal area, wheel radius); battery data (voltage, capacity, SoC limits, internal resistance); motor data (torque/power curves, base speed, max RPM, efficiency map); drivetrain data (gear ratio, mechanical efficiency); environment data; WLTP and a demo scenario; signal list definitions (names, units, ranges, sample rate, sign convention).
- **Output requirements:** time-series of torque, power, energy consumption, SoC, and speed; subsystem and overall efficiencies; regenerated energy recovered; exportable data (CSV or JSON) for analytics and visualization.
- **Integration requirements:** match the simulation role's modelling structure and the analytics role's needs; consistent naming and units; modular subsystems for future updates.

## 3. Data Identification and Collection

Identified and collected power, energy, and efficiency data. In the pre-vehicle phase, used typical EV reference ranges supported by general engineering literature (NASA rolling-resistance test data, SAE 920445 motor efficiency data). Once the reference vehicle was confirmed, these placeholders were replaced with official manufacturer data.

## 4. Reference Vehicle Confirmation

Confirmed the reference vehicle as the **Polestar 4 Long Range Dual Motor (2025)** in the LAB Electric Mobility Showroom. Official manufacturer values sourced from Polestar specifications and technical factsheet:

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

## 5. Parameter and Signal Sheet Development

Built the final parameter sheet and signal sheet that serve as the single source of vehicle and powertrain values for simulation, analytics, and dashboard:

- **Derived calculated values:** wheel radius 0.3815 m from 255/50 R20; max discharge current ≈ 983 A at 407 V and ≈ 1,111 A at 360 V; wheel speed at 200 km/h corrected to 8,738 rpm (removed earlier ÷ 2π error that gave 1,391 rpm).
- **Resolved internal inconsistencies:** checked battery current limit against peak motor power; corrected wheel speed range to match official tyre radius and top speed.
- **Defined signal sheet signals** with units, operating ranges, sampling rates (10-100 Hz electrical/mechanical, 1 Hz SoC and WLTP), and source/basis for each signal: battery voltage, battery current, battery SoC, motor torque, motor speed, motor power, inverter DC input power, inverter AC output power, wheel speed, vehicle speed, WLTP Class 3 speed profile (0-131.3 km/h).
- **Classified every parameter** as Official, Calculated, Assumed, or Not found.

## 6. Assumptions and Missing Data Handling

Values Polestar does not publish were explicitly labelled **Assumed** or **Not found**:

- **Frontal area 2.60 m²:** estimated from body dimensions (0.85 × width 1.994 m × height 1.534 m).
- **Rolling resistance Crr 0.009:** typical low-rolling-resistance EV tyre value (≈ 217 N rolling force at 2,455 kg).
- **Motor and inverter efficiency 0.90 each:** typical EV drive baseline, flagged as the values with the most effect on the result that still need confirmation with real car data.
- **Max motor speed 16,000 rpm:** typical high-speed EV motor design limit.
- **Regenerative braking limit 0.3 g:** conservative passenger-car deceleration limit.
- **Front/rear torque split equal:** consistent with official dual-motor 200 kW front / 200 kW rear layout.
- **Max AC charging current 32 A:** standard 3-phase AC charging current.
- **Battery maximum voltage 407 V:** simplified nominal reference only, not physical maximum.
- **Battery minimum voltage:** changes with SoC (confirmed by Team 8); ~360 V only as an assumed lower-bound signal range, not a fixed parameter.
- **Gear ratio and drivetrain efficiency:** remain **Not found** in the parameter sheet. Because simulation requires these inputs, documented placeholders are used: gear ratio 9.0 and gearbox efficiency 0.97 (simulation-only, adjustable).

**Team 8 confirmation:** All assumed values were discussed and reviewed with Team 8 in class before use and confirmed acceptable for the simulation baseline.

## 7. Validation Methodology and Status

- **Reference target:** 159 Wh/km, calculated from 94 kWh usable capacity ÷ 590 km WLTP range (Polestar 4 Long Range Dual Motor, 20-inch wheels; battery-side). Polestar's 19.0-21.7 kWh/100 km figure is at the charging socket and includes charging losses, so it is not used.
- **Variant note:** Single Motor variant (620 km WLTP) would give 94 ÷ 620 ≈ 151.6 Wh/km.
- **Defined workflow:**
  1. Confirm the real reference vehicle and parameters (done).
  2. Calculate battery-side reference consumption from usable capacity ÷ WLTP range (done: 159 Wh/km).
  3. Prepare second-by-second WLTP Class 3 speed profile (0-131.3 km/h, 1 Hz) (done).
  4. Run model over WLTP cycle with final parameter sheet (regen returned to battery + auxiliary load) and compute total energy ÷ distance in Wh/km.
  5. Compare using `Error % = |model - real| ÷ real × 100` ([Approximation error](https://en.wikipedia.org/wiki/Approximation_error)) and `RMSE = √(1/n Σ (model - real)²)` ([RMSE](https://en.wikipedia.org/wiki/Root-mean-square_deviation)).
  6. If error is large, adjust only unverified/assumed values (aux load, regen share, efficiencies, Crr, frontal area) while keeping official values fixed, and log every change with the new error.

**Why validation was not run in this phase:**
- Key parameters remain unconfirmed assumptions; comparing against 159 Wh/km before confirming them would measure assumption uncertainty rather than real-vehicle accuracy.
- No measured vehicle log (current, voltage, SoC over time) was available for cycle-by-cycle validation.
- Role 1 covers powertrain research, requirements, and sheets; model run output was not confirmed in this phase.
Validation remains a documented plan only; no model Wh/km, error %, or RMSE result is claimed.

 References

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
