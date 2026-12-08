"""
Data Generator & Loader Utility
-------------------------------
Author: Kashif Jawad Mazhar (Visualization Lead)
Project: EV Powertrain Digital Twin

This module is designed to work specifically with the advanced `dashboard.py`.
It handles:
1. Loading Mamata's pre-computed CSV files from the 'Modelling and simulation' folder.
2. Generating fallback dummy data if the real CSV files are missing (so the app doesn't crash).
3. Providing a helper to export the live "What-If" simulation results back to CSV.
"""

import os
import pandas as pd
import numpy as np

# Resolve paths relative to this script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(BASE_DIR)  # dashboard/ sits one level below the repo root
SIM_DIR = os.path.join(REPO_ROOT, "Modelling and simulation")

# Ensure the simulation directory exists
os.makedirs(SIM_DIR, exist_ok=True)

# File definitions
FILES = {
    "regen": "powertrain_results_wltp_regen60.csv",
    "no_regen": "powertrain_results_wltp_no_regen.csv",
    "scenarios": "scenario_results.csv",
    "sensitivity": "sensitivity_results.csv"
}

def generate_fallback_data():
    """Generates dummy CSV files if Mamata's real simulation data is missing."""
    print("⚠️ Real simulation data missing. Generating fallback data...")
    
    # 1. Fallback for WLTP Regen & No-Regen
    t = np.arange(0, 1800, 1)
    speed = np.clip(50 + 40 * np.sin(t / 100), 0, None) 
    power = speed * 0.4 + np.random.normal(0, 2, len(t))
    
    df_wltp = pd.DataFrame({
        "time_s": t,
        "vehicle_speed_kmh": speed,
        "wheel_power_kW": power * 0.9,
        "battery_power_kW": power,
        "battery_soc_pct": 100 - (np.cumsum(power) / 3600 / 94 * 100),
        "battery_voltage_V": 407 - (t / 1800) * 20,
        "battery_current_A": (power * 1000) / 400,
        "motor_torque_Nm": power * 2.5,
        "motor_speed_rpm": speed * 60,
        "wheel_speed_rpm": speed * 6.6,
        "inverter_dc_input_power_kW": power,
        "inverter_ac_output_power_kW": power * 0.95
    })
    df_wltp.to_csv(os.path.join(SIM_DIR, FILES["regen"]), index=False)
    df_wltp.to_csv(os.path.join(SIM_DIR, FILES["no_regen"]), index=False) # Same fallback for both

    # 2. Fallback for Scenarios
    df_scen = pd.DataFrame({
        "scenario": ["Baseline (60% regen, 0.5 kW aux)", "No regenerative braking", "Cool day (0 C)", "Winter (-10 C)", "Hot day (35 C, air conditioning)"],
        "consumption_kwh_100km": [16.57, 18.65, 19.40, 20.79, 18.39],
        "range_km": [517.79, 459.93, 405.73, 362.52, 466.28],
        "soc_end_pct": [96.29, 95.82, 95.27, 94.70, 95.88],
        "range_change_pct": [0.0, -11.17, -21.64, -29.99, -9.95]
    })
    df_scen.to_csv(os.path.join(SIM_DIR, FILES["scenarios"]), index=False)

    # 3. Fallback for Sensitivity
    df_sens = pd.DataFrame({
        "parameter": ["Vehicle mass", "Drag coefficient (Cd)", "Frontal area", "Rolling resistance (Crr)", "Gearbox efficiency"],
        "change": ["-/+10 %", "-/+10 %", "-/+10 %", "-/+10 %", "-/+2 points"],
        "consumption_change_low_pct": [-4.92, -3.70, -3.70, -2.68, 2.52],
        "consumption_change_high_pct": [4.95, 3.72, 3.72, 2.68, -2.42],
        "swing_pct": [9.87, 7.41, 7.41, 5.36, 4.95]
    })
    df_sens.to_csv(os.path.join(SIM_DIR, FILES["sensitivity"]), index=False)
    
    print(f"✅ Fallback data generated in: {SIM_DIR}")

def ensure_data_exists():
    """Checks if files exist, if not, triggers fallback generation."""
    missing_files = []
    for key, filename in FILES.items():
        if not os.path.exists(os.path.join(SIM_DIR, filename)):
            missing_files.append(filename)
    
    if missing_files:
        print(f"Missing files: {missing_files}")
        generate_fallback_data()
    else:
        print("✅ All simulation files found.")

def export_custom_simulation(df, filename="custom_digital_twin_run.csv"):
    """Saves the live 'What-If' dashboard simulation results to a CSV."""
    path = os.path.join(SIM_DIR, filename)
    df.to_csv(path, index=False)
    print(f"✅ Custom simulation exported to: {path}")
    return path

if __name__ == "__main__":
    # If run directly (e.g., python data_generator.py), it checks/creates data.
    print("Initializing Data Generator...")
    ensure_data_exists()
    print("Data Generator is ready.")