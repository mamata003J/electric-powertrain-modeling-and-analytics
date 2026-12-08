"""Reference simulation: a simple test-data generator for the analytics.

This is NOT the team's powertrain model (that is Mamata's work). It is a small
backward-facing simulation that I use to produce realistic test data in the
agreed format (see schema.py), so the analytics could be built and tested
before the team model is ready. When her model is ready, its CSV output goes
into the same analytics functions and this file is no longer needed.

How it works (backward-facing): start from the drive-cycle speed and work back
to the battery:
    road forces -> wheel power -> gearbox -> motor -> inverter -> battery (+ auxiliaries)

Each 1-second interval uses the average speed and the acceleration of that
interval. This makes the kinetic energy add up exactly to zero over the cycle,
so the energy balance check in analytics.py closes.
"""
import copy

import numpy as np
import pandas as pd
import yaml


def load_params(path):
    """Read the vehicle parameters from a YAML file into a dictionary."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_cycle(path):
    """Read a drive cycle CSV with columns time_s, speed_kmh and phase."""
    return pd.read_csv(path)


def override(params, changes):
    """Return a copy of params with some values changed (used for scenarios).

    Example: override(params, {"auxiliary.power_W": 2000}) changes
    params["auxiliary"]["power_W"] to 2000 in the copy. The original stays unchanged.
    """
    new_params = copy.deepcopy(params)
    for key, value in changes.items():
        group, name = key.split(".")
        new_params[group][name] = value
    return new_params


def motor_loss(torque, omega, motor):
    """Motor losses [W] = copper + iron + windage/friction + constant part.

    loss = kc*T^2 + ki*w + kw*w^3 + c0, and zero when the motor gives no torque.
    """
    loss = (motor["loss_kc"] * torque**2 + motor["loss_ki"] * omega
            + motor["loss_kw"] * omega**3 + motor["loss_c0"])
    return np.where(np.abs(torque) > 1e-9, loss, 0.0)


def motor_loss_constant(power_mech, eta):
    """Motor losses [W] with one fixed efficiency (used when the car file gives motor.efficiency).

    Driving: electric in = mech / eta, so loss = mech * (1/eta - 1).
    Braking: electric out = mech * eta, so loss = |mech| * (1 - eta).
    """
    return np.where(power_mech >= 0, power_mech * (1 / eta - 1), -power_mech * (1 - eta))


def drive_chain(power_wheel, omega, params):
    """Go from wheel power back to the battery (DC) power, adding each loss.

    Rule used for every component: output = input x efficiency.
    Driving (power > 0): the battery side is the input, so we divide by efficiency.
    Braking (power < 0): the wheel side is the input, so we multiply by efficiency.
    """
    eta_gear = params["transmission"]["efficiency"]
    eta_inv = params["inverter"]["efficiency"]

    # gearbox
    power_mech = np.where(power_wheel >= 0, power_wheel / eta_gear, power_wheel * eta_gear)
    loss_gear = np.abs(power_mech - power_wheel)

    # motor: torque from P = T * omega, then add the losses
    with np.errstate(divide="ignore", invalid="ignore"):
        torque = np.where(omega > 1e-6, power_mech / omega, 0.0)
    if "efficiency" in params["motor"]:
        loss_mot = motor_loss_constant(power_mech, params["motor"]["efficiency"])
    else:
        loss_mot = motor_loss(torque, omega, params["motor"])
    power_elec = power_mech + loss_mot   # works for driving and braking

    # inverter
    power_dc = np.where(power_elec >= 0, power_elec / eta_inv, power_elec * eta_inv)
    loss_inv = np.abs(power_dc - power_elec)

    return {"power_mech": power_mech, "torque": torque, "power_elec": power_elec,
            "power_dc": power_dc, "loss_gear": loss_gear, "loss_motor": loss_mot,
            "loss_inverter": loss_inv}


def check_motor_limits(torque, power_mech, omega, motor):
    """Print a warning if the drive cycle asks more than the motor can give."""
    max_torque = np.abs(torque).max()
    max_power = np.abs(power_mech).max()
    max_rpm = omega.max() * 60 / (2 * np.pi)
    if max_torque > motor["peak_torque_Nm"]:
        print(f"warning: motor torque {max_torque:.0f} Nm is above the rated peak")
    if max_power > motor["peak_power_W"]:
        print(f"warning: motor power {max_power / 1000:.0f} kW is above the rated peak")
    if max_rpm > motor["max_speed_rpm"]:
        print(f"warning: motor speed {max_rpm:.0f} rpm is above the maximum")


def simulate(cycle, params):
    """Simulate the car over a drive cycle. Returns one row per second (SI units)."""
    car = params["vehicle"]
    battery = params["battery"]
    regen = params["regen"]

    # 1) speed and acceleration in each 1-second interval -------------------------
    time = cycle["time_s"].to_numpy(dtype=float)
    speed_points = cycle["speed_kmh"].to_numpy(dtype=float) / 3.6   # km/h -> m/s
    dt = np.diff(time)
    speed = (speed_points[:-1] + speed_points[1:]) / 2              # average speed [m/s]
    accel = np.diff(speed_points) / dt                              # [m/s^2]
    grade = np.zeros_like(speed)                                    # WLTC is on a flat road

    # 2) road forces at the wheels [N] and wheel power [W] -------------------------
    mass, g = car["test_mass_kg"], car["gravity_ms2"]
    f_aero = 0.5 * car["air_density_kgm3"] * car["drag_coefficient"] * car["frontal_area_m2"] * speed**2
    f_roll = np.where(speed > 0.01, car["rolling_resistance_coeff"] * mass * g * np.cos(grade), 0.0)
    f_grade = mass * g * np.sin(grade)
    f_inertia = car["rotating_mass_factor"] * mass * accel
    f_wheel = f_aero + f_roll + f_grade + f_inertia
    power_wheel = f_wheel * speed

    # motor speed [rad/s] from wheel speed and gear ratio
    omega = speed / car["wheel_radius_m"] * params["transmission"]["gear_ratio"]

    # 3) braking: split between regeneration and friction brakes -------------------
    # The motor recovers braking power only if regen is on, the car is faster than
    # min_speed_kmh, and at most max_power_W. The rest goes to the friction brakes.
    braking = power_wheel < 0
    if regen["enabled"]:
        regen_possible = braking & (speed * 3.6 >= regen["min_speed_kmh"])
        power_regen = np.where(regen_possible, np.maximum(power_wheel, -regen["max_power_W"]), 0.0)
    else:
        power_regen = np.zeros_like(power_wheel)
    power_to_motor = np.where(braking, power_regen, power_wheel)
    power_friction = np.where(braking, power_regen - power_wheel, 0.0)   # always >= 0

    chain = drive_chain(power_to_motor, omega, params)
    check_motor_limits(chain["torque"], chain["power_mech"], omega, params["motor"])

    # 4) battery: current, voltage and SOC, second by second -----------------------
    # A loop is needed because each second's SOC depends on the previous second.
    n = len(speed)
    power_aux = np.full(n, float(params["auxiliary"]["power_W"]))
    power_batt = chain["power_dc"] + power_aux        # power needed at the battery terminals
    r_int = battery["internal_resistance_ohm"]
    capacity_As = battery["capacity_Ah"] * 3600       # Ah -> ampere-seconds

    soc = np.empty(n)
    ocv = np.empty(n)
    current = np.empty(n)
    voltage = np.empty(n)
    soc_now = battery["initial_soc"]
    for k in range(n):
        # open-circuit voltage of the pack from the cell voltage curve
        ocv_now = battery["cells_in_series"] * np.interp(soc_now, battery["ocv_soc"], battery["ocv_cell_V"])
        # P = (Voc - I*R) * I  ->  R*I^2 - Voc*I + P = 0, take the realistic (smaller) root
        i_now = (ocv_now - np.sqrt(ocv_now**2 - 4 * r_int * power_batt[k])) / (2 * r_int)
        soc[k], ocv[k], current[k] = soc_now, ocv_now, i_now
        voltage[k] = ocv_now - i_now * r_int
        soc_now -= i_now * dt[k] / capacity_As       # coulomb counting

    # 5) output table in the agreed data format (see schema.py) --------------------
    out = pd.DataFrame({
        "time_s": time[:-1],
        "speed_mps": speed,
        "accel_mps2": accel,
        "force_aero_N": f_aero,
        "force_roll_N": f_roll,
        "force_grade_N": f_grade,
        "force_inertia_N": f_inertia,
        "force_wheel_N": f_wheel,
        "power_wheel_W": power_wheel,
        "power_friction_brake_W": power_friction,
        "motor_speed_radps": omega,
        "motor_torque_Nm": chain["torque"],
        "power_motor_mech_W": chain["power_mech"],
        "power_motor_elec_W": chain["power_elec"],
        "loss_gear_W": chain["loss_gear"],
        "loss_motor_W": chain["loss_motor"],
        "loss_inverter_W": chain["loss_inverter"],
        "power_aux_W": power_aux,
        "voltage_V": voltage,
        "current_A": current,
        "power_battery_W": voltage * current,
        "loss_battery_W": current**2 * r_int,
        "ocv_V": ocv,
        "soc": soc,
    })
    if "phase" in cycle:
        out.insert(3, "phase", cycle["phase"].to_numpy()[:-1])
    return out
