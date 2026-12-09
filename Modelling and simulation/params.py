"""
All model parameters in ONE place.

Every value is marked with where it comes from:
  [SHEET]   from the final team vehicle sheet (Vehicle_v2_29Nov.docx, Pratibha Gyawali)
  [TEAM]    team assumption (29 Nov 2026), replaces an estimate in the sheet
  [ASSUMED] the sheet has no usable value, so this is an assumption
Car: Polestar 4 Long Range Dual Motor (2025), the LAB showroom car.
Updated 9 Dec 2026 from the October draft sheet to the final sheet (old values in comments).
"""

PARAMS = {
    # --- Vehicle / road load ---
    "mass": 2455.0,            # kg    [SHEET]   kerb 2355 kg + 100 kg driver   (was 1600)
    "Cd": 0.269,               # -     [SHEET]   (was 0.29)
    "area": 2.60,              # m^2   [TEAM]    0.85 x width x height; sheet approx. 3.10   (was 2.3)
    "Crr": 0.009,              # -     [TEAM]    typical EV tyre; sheet 280 N   (was 0.010)
    "wheel_radius": 0.3815,    # m     [SHEET]   tyre 255/50 R20   (was 0.33)
    "air_density": 1.2,        # kg/m^3 [ASSUMED] standard air
    "g": 9.81,                 # m/s^2

    # --- Gearbox (single speed) ---
    "gear_ratio": 11.0,        # -     [ASSUMED] not in the final sheet; ~15,300 rpm at 200 km/h top speed   (was 9.0)
    "gearbox_eff": 0.97,       # -     [ASSUMED] drivetrain efficiency not in the final sheet   (was 0.90)

    # --- Motor ---
    "motor_efficiency_model": "constant",  # "map" = losses depend on torque and speed; "constant" = motor_eff
                                           # the final sheet gives one constant value   (was "map")
    "motor_eff": 0.90,         # -     [SHEET]   (was 0.96)
    # Motor loss map (used when the model is "map"): loss in W = copper + iron + windage + constant
    #   copper = cu * T^2 (T in Nm), iron = iron * w^1.5, windage = wind * w^2 (w in rad/s)
    # [ASSUMED] typical permanent-magnet motor, tuned so the best efficiency is about 0.96-0.97
    # and it falls at very light load, as real motors do.
    "motor_loss_cu": 0.068,
    "motor_loss_iron": 0.05,
    "motor_loss_wind": 0.0006,
    "motor_loss_const": 80.0,
    "motor_loss_scale": 1.0,   # 1.0 = as above; used by the sensitivity test
    "motor_max_torque": 686.0, # Nm    [SHEET]   2 x 343 Nm, two motors treated as one   (was 343)
    "motor_max_power": 400e3,  # W     [SHEET]   2 x 200 kW   (was 200 kW)

    # --- Inverter ---
    "inverter_efficiency_model": "constant",  # "map" = loss depends on power; "constant" = inverter_eff
                                              # the final sheet gives one constant value   (was "map")
    "inverter_eff": 0.90,      # -     [SHEET]   (was 0.96)
    # Inverter loss map: loss in W = a0 + a1 * |P| + a2 * P^2 (P in W). [ASSUMED] typical
    # IGBT/SiC inverter: about 0.96 at light load, about 0.977 at 100 kW.
    "inverter_loss_a0": 100.0,
    "inverter_loss_a1": 0.012,
    "inverter_loss_a2": 1.0e-7,
    "inverter_loss_scale": 1.0,

    # --- Regenerative braking ---
    # Share of the braking torque taken by the motor (0 = no regen, 0.6 = 60 %).
    "regen_fraction": 0.0,     #       [ASSUMED] the scripts run 0 % and 60 %
    # Regen limits: no regen below 5 km/h, fading in to full at 15 km/h;
    # the motor/battery can absorb at most 60 kW while braking.
    "regen_min_speed_kmh": 5.0,    # [ASSUMED]
    "regen_full_speed_kmh": 15.0,  # [ASSUMED]
    "regen_max_power": 60e3,       # [ASSUMED]

    # --- Battery ---
    "battery_capacity_kwh": 94.0,  # kWh [SHEET]  usable capacity
    "battery_voc": 407.0,      # V     [SHEET]   nominal voltage
    "battery_resistance": 0.07,  # ohm [ASSUMED] whole pack; scaled from 0.08 ohm (350 V, 60 kWh)
                                 #                 with resistance ~ V^2 / energy
    "aux_power": 500.0,        # W     [ASSUMED] constant load from lights, electronics, pumps
    # Open-circuit voltage of the pack versus state of charge, as a fraction of
    # battery_voc (the nominal voltage). [ASSUMED] Typical shape for an NMC lithium-ion
    # pack, scaled so that its average over 0-100 % SoC is 1.0 (so the pack still holds
    # battery_capacity_kwh in total).
    "ocv_soc":      [0.00, 0.10, 0.20, 0.50, 0.80, 1.00],
    "ocv_fraction": [0.801, 0.926, 0.965, 0.994, 1.061, 1.11],
    "soc_start": 1.0,          # 1.0 = 100 %

    # --- Temperature (used by temperature.py; 20 C = no change) ---
    "ambient_temp_c": 20.0,    #       [ASSUMED]
    "cabin_temp_c": 21.0,      # C     [ASSUMED] target cabin temperature
    "hvac_w_per_deg": 60.0,    # W/C   [ASSUMED] heating/cooling power per degree of difference
    "resistance_per_deg": 0.025,  # [ASSUMED] battery resistance grows 2.5 % per C below 20 C
    "capacity_per_deg": 0.004,    # [ASSUMED] usable capacity shrinks 0.4 % per C below 20 C

    # --- Charging (used by charging.py) ---
    "charger_power_kw": 150.0, # kW    [ASSUMED] DC fast charger
}
