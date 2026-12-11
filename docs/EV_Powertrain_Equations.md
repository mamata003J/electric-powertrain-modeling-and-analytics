# EV Powertrain Model: Equation Documentation

Backward-facing (quasi-static) model. The drive cycle dictates speed; the model
works backward to find the power drawn from the battery.

```
Drive cycle -> Road load -> Wheel -> Gearbox -> Motor -> Inverter -> Battery
```

## 1. Symbols

| Symbol | Meaning | Unit | Value in our model |
|---|---|---|---|
| m | Vehicle mass (incl. driver) | kg | 2455 |
| g | Gravity | m/s² | 9.81 |
| ρ | Air density | kg/m³ | 1.2 |
| C_rr | Rolling resistance coefficient | - | 0.009 |
| C_d | Drag coefficient | - | 0.269 |
| A | Frontal area | m² | 2.60 |
| r | Wheel radius | m | 0.3815 |
| G | Total gear ratio | - | 9.0 |
| η_g, η_m, η_inv | Gearbox, motor, inverter efficiency | - | 0.97, 0.90, 0.90 |
| v, a | Vehicle speed, acceleration | m/s, m/s² | from drive cycle |
| θ | Road slope | rad | 0 |
| V_nom | Battery nominal voltage | V | 407 |
| R | Battery internal resistance | Ω | 0.07 |
| E_batt | Usable battery capacity | kWh | 94 |
| Q_Ah | Battery capacity, 1000 · E_batt / V_nom | Ah | 231 |
| P_aux | Auxiliary load (team baseline) | W | 300 |

All values are set in `Modelling and simulation/params.py`; the scripts set the team baseline
(full regenerative braking, 0.3 kW auxiliary load).

## 2. Road load at the wheels

```
F_roll  = C_rr · m · g · cos(θ)
F_aero  = ½ · ρ · C_d · A · v²
F_grade = m · g · sin(θ)
F_inert = m · a
F_trac  = F_roll + F_aero + F_grade + F_inert
```

- F_roll is set to zero when the vehicle is stationary.
- The extra inertia of rotating parts is not included.
- Acceleration comes from the drive cycle: a = dv/dt (numerical gradient).
- Convert speed first: v [m/s] = v [km/h] / 3.6.

## 3. Wheel to motor

```
T_wheel = F_trac · r
ω_wheel = v / r
ω_motor = ω_wheel · G
```

Motor torque (sign convention: positive = traction, negative = regen):

```
Traction (T_wheel >= 0):  T_motor = T_wheel / (G · η_g)
Regen    (T_wheel <  0):  T_motor = T_wheel · η_g / G
```

**Motor limits**

```
|T_motor| <= T_peak (686 Nm)    and    P_mech <= P_peak (400 kW)
```

The model does not cut the torque at these limits. It marks every time step that exceeds
them as `overload`. On WLTP there are none.

**Regen rules**
- No regen below 5 km/h; it fades in linearly to full at 15 km/h.
- The motor takes at most 60 kW (P_mech >= -P_regen_max) and at most T_peak while braking.
- Any braking demand not covered by regen is taken by the friction brakes.

## 4. Power chain

```
P_mech = T_motor · ω_motor

Traction (P_mech >= 0):  P_dc = P_mech / (η_m · η_inv)
Regen    (P_mech <  0):  P_dc = P_mech · η_m · η_inv      (negative)

P_batt = P_dc + P_aux
```

The model uses constant efficiencies. Loss maps for the motor and inverter are also in the code
and can be switched on in `params.py`.

## 5. Battery: Rint model

```
V_oc(SOC) = V_nom · f(SOC)          (f = voltage curve, interpolated from the table below)

P_batt = V_term · I = (V_oc - R·I) · I

I      = [ V_oc - sqrt( V_oc² - 4·R·P_batt ) ] / (2R)
V_term = V_oc - R · I

SOC(t+Δt) = SOC(t) - I · Δt / (3600 · Q_Ah)
```

| SOC | 0 % | 10 % | 20 % | 50 % | 80 % | 100 % |
|---|---|---|---|---|---|---|
| f(SOC) | 0.801 | 0.926 | 0.965 | 0.994 | 1.061 | 1.11 |

- The curve is an assumed typical NMC lithium-ion shape.
- I > 0 discharge, I < 0 charge.
- If V_oc² < 4·R·P_batt the requested power is unreachable and the model stops with an error.
- R grows and the usable capacity shrinks below 20 °C (`temperature.py`).

## 6. Output metrics

```
Distance         = ∫ v dt                          [km]
Energy taken     = ∫ max(P_batt, 0) dt             [kWh]
Energy recovered = -∫ min(P_batt, 0) dt            [kWh]
Net energy       = ∫ V_oc · I dt                   [kWh]   (from the cells, incl. internal loss)
Consumption      = Net energy / Distance · 100     [kWh/100 km]
Regen share      = Energy recovered / Energy taken [%]
```

Result on WLTP (team baseline): 19.5 kWh/100 km = 195 Wh/km, measured at the battery.
Polestar's official figure is 19.0-21.7 kWh/100 km at the charging plug, about
15.9-17.1 kWh/100 km at the battery, so the model is about 14-23 % above it. See
[`energy-analytics/README.md`](../energy-analytics/README.md) for possible reasons.

## 7. Forward-facing version (later extension)

A driver model generates the torque request instead of the cycle dictating
acceleration:

```
m · dv/dt = F_trac_available - F_roll - F_aero - F_grade - F_brake
F_trac_available = T_motor · G · η_g / r
T_request = PI( v_ref - v )
```

This allows dynamic effects, driver behaviour and real controller testing, which
is useful for the digital twin.

## 8. Assumptions and limitations

1. Constant motor, inverter and gearbox efficiencies.
2. Assumed V_oc(SOC) curve; no thermal, aging or RC (transient) battery dynamics.
3. Single-speed gearbox; no slip or wheel dynamics. The two motors are one combined motor.
4. Flat road unless a slope is supplied.
5. Auxiliary load is constant.
6. The car follows the drive cycle exactly (official WLTC Class 3, `wltp.csv`).

## 9. Output signals

Columns of the CSV written by `powertrain.py` (positive = driving / discharging):

| Signal | Meaning | Unit |
|---|---|---|
| `time_s` | time | s |
| `vehicle_speed_kmh` | vehicle speed | km/h |
| `wheel_speed_rpm`, `wheel_torque_Nm`, `wheel_power_kW` | wheel speed, torque, power | rpm, Nm, kW |
| `motor_speed_rpm`, `motor_torque_Nm`, `motor_power_kW` | motor speed, torque, shaft power | rpm, Nm, kW |
| `inverter_ac_output_power_kW`, `inverter_dc_input_power_kW` | inverter AC and DC power | kW |
| `auxiliary_power_kW` | auxiliary load | kW |
| `battery_power_kW` | battery power (drive + auxiliary) | kW |
| `battery_voltage_V`, `battery_current_A` | battery terminal voltage, current | V, A |
| `battery_soc_pct` | state of charge | % |
