import os
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="EV Powertrain Digital Twin — Digital Showroom",
    page_icon="⚡",
    layout="wide",
)

# --- PATH RESOLUTION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(BASE_DIR)  # dashboard/ sits one level below the repo root

def resolve_sim_dir() -> str:
    candidates = [
        os.path.join(REPO_ROOT, "Modelling and simulation"),
        os.path.join(BASE_DIR, "Modelling and simulation"),
        BASE_DIR,
    ]
    for path in candidates:
        if os.path.exists(os.path.join(path, "powertrain_results_wltp_regen60.csv")):
            return path
    return candidates[0]

SIM_DIR = resolve_sim_dir()
if SIM_DIR not in sys.path:
    sys.path.insert(0, SIM_DIR)

# --- IMPORT MAMATA'S LIVE PHYSICS BLOCKS ---
LIVE_MODEL_AVAILABLE = False
try:
    from params import PARAMS
    from drive_cycle import load_wltp
    from powertrain import run_powertrain
    from temperature import params_at_temperature
    from charging import charge
    from simulate import drive_until_empty
    LIVE_MODEL_AVAILABLE = True
except Exception as e:
    PARAMS = {}

# --- DATA LOADING FUNCTIONS ---
@st.cache_data
def load_precomputed_data(sim_dir: str):
    df_regen = pd.read_csv(os.path.join(sim_dir, "powertrain_results_wltp_regen60.csv"))
    df_no_regen = pd.read_csv(os.path.join(sim_dir, "powertrain_results_wltp_no_regen.csv"))
    df_scenarios = pd.read_csv(os.path.join(sim_dir, "scenario_results.csv"))
    df_sensitivity = pd.read_csv(os.path.join(sim_dir, "sensitivity_results.csv"))

    for df in (df_regen, df_no_regen):
        active_drive = df["battery_power_kW"] > 0.5
        active_regen = (df["wheel_power_kW"] < -0.5) & (df["battery_power_kW"] < -0.1)
        eff = np.where(
            active_drive,
            (df["wheel_power_kW"] / df["battery_power_kW"].replace(0, np.nan)) * 100.0,
            np.where(
                active_regen,
                (np.abs(df["battery_power_kW"]) / np.abs(df["wheel_power_kW"].replace(0, np.nan))) * 100.0,
                np.nan,
            ),
        )
        df["system_efficiency_pct"] = np.clip(eff, 0.0, 100.0)

    return df_regen, df_no_regen, df_scenarios, df_sensitivity


@st.cache_data
def run_custom_digital_twin(
    ambient_temp_c: float,
    regen_pct: int,
    extra_payload_kg: float,
    road_slope_deg: float,
    speed_scale_pct: int,
):
    t, v = load_wltp(os.path.join(SIM_DIR, "wltp.csv"))
    p = params_at_temperature(PARAMS, ambient_temp_c)
    p["regen_fraction"] = regen_pct / 100.0
    p["mass"] = PARAMS["mass"] + extra_payload_kg
    vs = v * (speed_scale_pct / 100.0)

    res = run_powertrain(t, vs, p, slope_deg=road_slope_deg)
    trip = drive_until_empty(t, v, p, slope_deg=road_slope_deg, speed_scale=speed_scale_pct / 100.0, soc_end=0.10)

    rpm_factor = 60.0 / (2.0 * np.pi)
    df_custom = pd.DataFrame({
        "time_s": t,
        "vehicle_speed_kmh": res["v"] * 3.6,
        "wheel_speed_rpm": res["speed_wheel"] * rpm_factor,
        "wheel_torque_Nm": res["torque_wheel"],
        "wheel_power_kW": res["p_wheel"] / 1000.0,
        "motor_speed_rpm": res["speed_motor"] * rpm_factor,
        "motor_torque_Nm": res["torque_motor"],
        "motor_power_kW": res["p_mech"] / 1000.0,
        "inverter_ac_output_power_kW": res["p_elec"] / 1000.0,
        "inverter_dc_input_power_kW": res["p_dc"] / 1000.0,
        "auxiliary_power_kW": res["p_aux"] / 1000.0,
        "battery_power_kW": res["p_batt"] / 1000.0,
        "battery_voltage_V": res["voltage"],
        "battery_current_A": res["current"],
        "battery_soc_pct": res["soc"] * 100.0,
    })

    active_drive = df_custom["battery_power_kW"] > 0.5
    active_regen = (df_custom["wheel_power_kW"] < -0.5) & (df_custom["battery_power_kW"] < -0.1)
    eff = np.where(
        active_drive,
        (df_custom["wheel_power_kW"] / df_custom["battery_power_kW"].replace(0, np.nan)) * 100.0,
        np.where(
            active_regen,
            (np.abs(df_custom["battery_power_kW"]) / np.abs(df_custom["wheel_power_kW"].replace(0, np.nan))) * 100.0,
            np.nan,
        ),
    )
    df_custom["system_efficiency_pct"] = np.clip(eff, 0.0, 100.0)

    summary_stats = {
        "range_km": float(trip["range_km"]) if trip["range_km"] is not None else 0.0,
        "consumption_kwh_100km": float(res["kwh_per_100km"]),
        "overload_steps": int(res["overload"].sum()),
        "friction_kwh": float(res["friction_kwh"]),
        "distance_km": float(res["distance_km"]),
        "aux_kw": float(p["aux_power"] / 1000.0),
        "effective_cap_kwh": float(p["battery_capacity_kwh"]),
    }
    return df_custom, summary_stats


# --- LOAD DATA ---
try:
    df_regen, df_no_regen, df_scenarios, df_sensitivity = load_precomputed_data(SIM_DIR)
except FileNotFoundError as exc:
    st.error(f"Simulation data not found: {exc}. Please place the 'Modelling and simulation' folder in the same directory as dashboard.py.")
    st.stop()

# --- HEADER & TEAM ATTRIBUTION ---
st.title("EV Powertrain Digital Twin — Electric Mobility Showroom")
st.markdown(
    "**Final Semester Demonstration** | **Visualization & UI Lead:** Kashif Jawad Mazhar | "
    "**Powertrain & Specs:** Pratibha Gyawali | **Simulation & Modelling:** Mamata Nepal | **Data & Analytics:** Sajib Chandra Das"
)

# --- SIDEBAR CONTROLS ---
st.sidebar.header("Showroom Digital Twin Controls")
data_source_mode = st.sidebar.radio(
    "Simulation Mode:",
    options=[
        "Baseline (60% Regen, 20°C)",
        "No Regenerative Braking (0% Regen)",
        "Compare Regen vs. No-Regen",
        "Live Interactive Digital Twin (Custom What-If)",
    ],
    index=0,
)

custom_stats = None
if data_source_mode == "Live Interactive Digital Twin (Custom What-If)":
    if not LIVE_MODEL_AVAILABLE:
        st.sidebar.warning("Live physics modules unavailable. Falling back to Baseline CSV.")
        active_df = df_regen
        baseline_range = float(df_scenarios.iloc[0]["range_km"])
        est_range_km = baseline_range
        cons_100km = float(df_scenarios.iloc[0]["consumption_kwh_100km"])
    else:
        st.sidebar.markdown("**Adjust Vehicle & Environment:**")
        amb_temp = st.sidebar.slider("Ambient Temperature (°C)", -20, 40, 20, step=5)
        regen_pct = st.sidebar.slider("Regenerative Braking Share (%)", 0, 100, 60, step=10)
        payload_kg = st.sidebar.slider("Additional Payload (kg)", 0, 500, 0, step=50)
        slope_deg = st.sidebar.slider("Constant Road Grade (degrees)", -3.0, 5.0, 0.0, step=0.5)
        speed_pct = st.sidebar.slider("Driving Style / Speed Scale (%)", 80, 120, 100, step=5)

        active_df, custom_stats = run_custom_digital_twin(
            ambient_temp_c=float(amb_temp),
            regen_pct=int(regen_pct),
            extra_payload_kg=float(payload_kg),
            road_slope_deg=float(slope_deg),
            speed_scale_pct=int(speed_pct),
        )
        baseline_range = float(df_scenarios.iloc[0]["range_km"])
        est_range_km = custom_stats["range_km"]
        cons_100km = custom_stats["consumption_kwh_100km"]
elif data_source_mode == "No Regenerative Braking (0% Regen)":
    active_df = df_no_regen
    no_reg_row = df_scenarios[df_scenarios["scenario"].str.contains("No regenerative", case=False)].iloc[0]
    baseline_range = float(df_scenarios.iloc[0]["range_km"])
    est_range_km = float(no_reg_row["range_km"])
    cons_100km = float(no_reg_row["consumption_kwh_100km"])
else:
    active_df = df_regen
    baseline_range = float(df_scenarios.iloc[0]["range_km"])
    est_range_km = baseline_range
    cons_100km = float(df_scenarios.iloc[0]["consumption_kwh_100km"])

max_t = int(active_df["time_s"].max())
time_window = st.sidebar.slider(
    "WLTP Time Window (s):",
    min_value=0,
    max_value=max_t,
    value=(0, max_t),
    step=10,
)

sub_df = active_df[(active_df["time_s"] >= time_window[0]) & (active_df["time_s"] <= time_window[1])]
sub_regen = df_regen[(df_regen["time_s"] >= time_window[0]) & (df_regen["time_s"] <= time_window[1])]
sub_no_regen = df_no_regen[(df_no_regen["time_s"] >= time_window[0]) & (df_no_regen["time_s"] <= time_window[1])]

# --- TOP KPI METRICS BAR ---
dt_hr = 1.0 / 3600.0
net_energy_kwh = float((sub_df["battery_power_kW"] * dt_hr).sum())
peak_batt_kw = float(sub_df["battery_power_kW"].max())
avg_batt_kw = float(sub_df["battery_power_kW"].mean())
end_soc = float(sub_df["battery_soc_pct"].iloc[-1])
start_soc = float(sub_df["battery_soc_pct"].iloc[0])
avg_eff_pct = float(sub_df["system_efficiency_pct"].dropna().mean())
range_delta_pct = ((est_range_km / baseline_range) - 1.0) * 100.0

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Peak Battery Power", f"{peak_batt_kw:.2f} kW", f"Avg: {avg_batt_kw:.2f} kW")
k2.metric("Window Net Energy", f"{net_energy_kwh:.3f} kWh", f"{cons_100km:.2f} kWh/100 km")
k3.metric("Estimated Range (100%→10%)", f"{est_range_km:.1f} km", f"{range_delta_pct:+.1f}% vs baseline")
k4.metric("Battery End SoC", f"{end_soc:.2f} %", f"Drop: {end_soc - start_soc:+.2f} %")
k5.metric("Avg Active Efficiency", f"{avg_eff_pct:.1f} %", "Wheel / Battery")
k6.metric("Peak Motor Torque", f"{sub_df['motor_torque_Nm'].max():.1f} Nm", f"Max: {int(sub_df['motor_speed_rpm'].max())} rpm")

if custom_stats is not None:
    st.info(
        f"**Live Digital Twin Physics Run:** Aux/HVAC Load = `{custom_stats['aux_kw']:.2f} kW` | "
        f"Effective Battery Capacity = `{custom_stats['effective_cap_kwh']:.1f} kWh` | "
        f"Friction Brake Energy Lost = `{custom_stats['friction_kwh']:.3f} kWh` | "
        f"Motor Overload Steps = `{custom_stats['overload_steps']}`"
    )

st.markdown("---")

# --- ORGANIZED SHOWROOM TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Drive Cycle & Power Flow",
    "2. Battery & Motor Telemetry",
    "3. Scenarios & Sensitivity",
    "4. DC Fast Charging & Range",
    "5. Architecture, Specs & Data",
])

# TAB 1: DRIVE CYCLE & POWER FLOW
with tab1:
    st.subheader("WLTP Class 3 Drive Cycle & Powertrain Energy Flow")
    c1, c2 = st.columns(2)

    with c1:
        fig, ax = plt.subplots(figsize=(6.5, 3.3))
        ax.plot(sub_df["time_s"], sub_df["vehicle_speed_kmh"], color="#1d4ed8", linewidth=1.3)
        ax.set_title("Vehicle Speed Profile (km/h)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Speed (km/h)")
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    with c2:
        fig, ax = plt.subplots(figsize=(6.5, 3.3))
        if data_source_mode == "Compare Regen vs. No-Regen":
            ax.plot(sub_regen["time_s"], sub_regen["battery_power_kW"], label="Battery Power (60% Regen)", color="#dc2626", linewidth=1.2)
            ax.plot(sub_no_regen["time_s"], sub_no_regen["battery_power_kW"], label="Battery Power (No Regen)", color="#0284c7", linestyle="--", alpha=0.85, linewidth=1.1)
        else:
            ax.plot(sub_df["time_s"], sub_df["battery_power_kW"], label="Battery Power (kW)", color="#dc2626", linewidth=1.2)
            ax.plot(sub_df["time_s"], sub_df["wheel_power_kW"], label="Wheel Power (kW)", color="#0d9488", alpha=0.8, linewidth=1.0)
        ax.axhline(0, color="black", linewidth=0.7, linestyle="--")
        ax.set_title("Power Dynamics (+ Discharge / − Regenerative Braking)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Power (kW)")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    st.subheader("Instantaneous System Efficiency & Inverter Conversion")
    c3, c4 = st.columns(2)
    with c3:
        fig, ax = plt.subplots(figsize=(6.5, 3.0))
        ax.plot(sub_df["time_s"], sub_df["system_efficiency_pct"], color="#16a34a", linewidth=1.1)
        ax.set_ylim(0, 105)
        ax.set_title("Active Powertrain Efficiency (%)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Efficiency (%)")
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    with c4:
        fig, ax = plt.subplots(figsize=(6.5, 3.0))
        ax.plot(sub_df["time_s"], sub_df["inverter_dc_input_power_kW"], label="Inverter DC Input (kW)", color="#b45309", linewidth=1.1)
        ax.plot(sub_df["time_s"], sub_df["inverter_ac_output_power_kW"], label="Inverter AC Output (kW)", color="#4f46e5", linestyle="--", alpha=0.8, linewidth=1.0)
        ax.axhline(0, color="black", linewidth=0.7, linestyle="--")
        ax.set_title("Inverter DC vs. AC Power (kW)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Power (kW)")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

# TAB 2: BATTERY & MOTOR TELEMETRY
with tab2:
    st.subheader("Battery Pack Telemetry (SoC, Terminal Voltage & Current)")
    b1, b2, b3 = st.columns(3)

    with b1:
        fig, ax = plt.subplots(figsize=(5, 3.1))
        if data_source_mode == "Compare Regen vs. No-Regen":
            ax.plot(sub_regen["time_s"], sub_regen["battery_soc_pct"], label="60% Regen", color="#ea580c", linewidth=1.4)
            ax.plot(sub_no_regen["time_s"], sub_no_regen["battery_soc_pct"], label="No Regen", color="#475569", linestyle="--", linewidth=1.3)
            ax.legend(fontsize=8)
        else:
            ax.plot(sub_df["time_s"], sub_df["battery_soc_pct"], color="#ea580c", linewidth=1.4)
        ax.set_title("State of Charge (%)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("SoC (%)")
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    with b2:
        fig, ax = plt.subplots(figsize=(5, 3.1))
        ax.plot(sub_df["time_s"], sub_df["battery_voltage_V"], color="#2563eb", linewidth=1.1)
        ax.set_title("Battery Terminal Voltage (V)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Voltage (V)")
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    with b3:
        fig, ax = plt.subplots(figsize=(5, 3.1))
        ax.plot(sub_df["time_s"], sub_df["battery_current_A"], color="#7c3aed", linewidth=1.1)
        ax.axhline(0, color="black", linewidth=0.7, linestyle="--")
        ax.set_title("Battery Current (A)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Current (A)")
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    st.subheader("Electric Motor & Wheel Operating Profiles")
    m1, m2 = st.columns(2)
    with m1:
        fig, ax = plt.subplots(figsize=(6.5, 3.1))
        ax.plot(sub_df["time_s"], sub_df["motor_speed_rpm"], label="Motor Speed (rpm)", color="#6d28d9", linewidth=1.2)
        ax.plot(sub_df["time_s"], sub_df["wheel_speed_rpm"], label="Wheel Speed (rpm)", color="#0ea5e9", linewidth=1.1)
        ax.set_title("Motor vs. Wheel Speed (Gear Ratio = 9.0)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Speed (rpm)")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    with m2:
        fig, ax = plt.subplots(figsize=(6.5, 3.1))
        ax.plot(sub_df["time_s"], sub_df["motor_torque_Nm"], label="Motor Torque (Nm)", color="#15803d", linewidth=1.1)
        ax.axhline(0, color="black", linewidth=0.7, linestyle="--")
        ax.set_title("Motor Shaft Torque (Nm)")
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Torque (Nm)")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

# TAB 3: SCENARIOS & SENSITIVITY
with tab3:
    st.subheader("Operating Scenarios & Parameter Sensitivity (WLTP Model)")
    sc_col, se_col = st.columns(2)

    with sc_col:
        st.markdown("**Driving & Weather Scenarios (Range 100% → 10% SoC)**")
        sc_plot = df_scenarios.sort_values("range_km", ascending=True)
        colors = ["#2563eb" if "Baseline" in s else "#94a3b8" for s in sc_plot["scenario"]]
        fig, ax = plt.subplots(figsize=(6.5, 4.3))
        ax.barh(sc_plot["scenario"], sc_plot["range_km"], color=colors)
        for idx, val in enumerate(sc_plot["range_km"]):
            ax.text(val + 5, idx, f"{val:.0f} km", va="center", fontsize=8)
        ax.set_xlim(0, sc_plot["range_km"].max() * 1.15)
        ax.set_xlabel("Estimated Range (km)")
        ax.grid(True, axis="x", linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
        st.dataframe(df_scenarios, use_container_width=True, hide_index=True)

    with se_col:
        st.markdown("**Parameter Sensitivity Impact on Consumption (kWh/100 km)**")
        se_plot = df_sensitivity.sort_values("swing_pct", ascending=True)
        y_pos = np.arange(len(se_plot))
        fig, ax = plt.subplots(figsize=(6.5, 4.3))
        ax.barh(y_pos, se_plot["consumption_change_low_pct"], color="#2563eb", label="Parameter Lower")
        ax.barh(y_pos, se_plot["consumption_change_high_pct"], color="#d97706", label="Parameter Higher")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(se_plot["parameter"])
        ax.axvline(0, color="black", linewidth=0.8)
        ax.set_xlabel("Change in Consumption (%)")
        ax.legend(loc="lower right", fontsize=8)
        ax.grid(True, axis="x", linestyle="--", alpha=0.4)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
        st.dataframe(df_sensitivity, use_container_width=True, hide_index=True)

# TAB 4: DC FAST CHARGING & FULL TRIP DEPLETION
with tab4:
    st.subheader("DC Fast Charging Curve (10% → 80% SoC) & Full-Trip Depletion")
    if LIVE_MODEL_AVAILABLE:
        c_ctrl1, c_ctrl2 = st.columns(2)
        charger_kw = c_ctrl1.slider("DC Fast Charger Rating (kW)", 50, 250, 150, step=25)
        charge_temp = c_ctrl2.selectbox("Ambient Temperature Comparison", ["20°C vs. -10°C (Standard)", "20°C vs. 0°C"])

        cold_t = -10.0 if "-10" in charge_temp else 0.0
        p_warm = {**PARAMS, "charger_power_kw": float(charger_kw)}
        p_cold = {**params_at_temperature(PARAMS, cold_t), "charger_power_kw": float(charger_kw)}

        res_warm = charge(p_warm, soc_start=0.10, soc_end=0.80)
        res_cold = charge(p_cold, soc_start=0.10, soc_end=0.80)

        m_c1, m_c2, m_c3, m_c4 = st.columns(4)
        m_c1.metric("Charge Time (20°C)", f"{res_warm['time_min']:.1f} min", f"Peak: {res_warm['power_kw'].max():.0f} kW")
        m_c2.metric(f"Charge Time ({int(cold_t)}°C)", f"{res_cold['time_min']:.1f} min", f"+{res_cold['time_min'] - res_warm['time_min']:.1f} min slower")
        m_c3.metric("Energy Added (20°C)", f"{res_warm['energy_kwh']:.1f} kWh", "10% → 80% SoC")
        m_c4.metric(f"Energy Added ({int(cold_t)}°C)", f"{res_cold['energy_kwh']:.1f} kWh", "Cold capacity taper")

        ch1, ch2 = st.columns(2)
        with ch1:
            fig, ax = plt.subplots(figsize=(6.5, 3.3))
            ax.plot(res_warm["t"] / 60.0, res_warm["power_kw"], label="20°C", color="#2563eb", linewidth=1.6)
            ax.plot(res_cold["t"] / 60.0, res_cold["power_kw"], label=f"{int(cold_t)}°C", color="#d97706", linewidth=1.6)
            ax.set_title("DC Charging Power Taper (kW)")
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("Charging Power (kW)")
            ax.legend(fontsize=8)
            ax.grid(True, linestyle="--", alpha=0.4)
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

        with ch2:
            fig, ax = plt.subplots(figsize=(6.5, 3.3))
            ax.plot(res_warm["t"] / 60.0, res_warm["soc"] * 100.0, label="20°C", color="#2563eb", linewidth=1.6)
            ax.plot(res_cold["t"] / 60.0, res_cold["soc"] * 100.0, label=f"{int(cold_t)}°C", color="#d97706", linewidth=1.6)
            ax.set_title("Battery SoC Recovery (%)")
            ax.set_xlabel("Time (min)")
            ax.set_ylabel("SoC (%)")
            ax.legend(fontsize=8)
            ax.grid(True, linestyle="--", alpha=0.4)
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
    else:
        soc_img = os.path.join(SIM_DIR, "soc_voltage.png")
        chg_img = os.path.join(SIM_DIR, "charging_curve.png")
        if os.path.exists(chg_img):
            st.image(chg_img, caption="DC Fast Charging Curve (10% to 80% SoC)")
        if os.path.exists(soc_img):
            st.image(soc_img, caption="Full-Trip SoC & Voltage Depletion")

# TAB 5: ARCHITECTURE, SPECS & RAW DATA
with tab5:
    st.subheader("System Architecture, Model Parameters & Raw Simulation Signals")
    
    st.info(
        r"**Digital Twin Signal Chain:** WLTP Speed Profile (1 Hz) → Vehicle Road Load ($F_{roll} + F_{drag} + F_{slope} + F_{accel}$) → "
        r"Single-Speed Gearbox (ratio = 9.0, $\eta$ = 0.90) → PMSM Motor (Loss Map) → Inverter (DC/AC Loss Map) → "
        r"Battery Pack (94 kWh, 407 V nominal, OCV-SoC curve + internal resistance + 0.5 kW auxiliary load)."
    )

    spec_col1, spec_col2 = st.columns(2)
    with spec_col1:
        st.markdown("**Team Reference Sheet vs. Simulation Stand-In Parameters**")
        spec_table = pd.DataFrame([
            {"Parameter": "Battery Usable Capacity", "Polestar Ref Sheet": "94 kWh", "Simulation Model (params.py)": "94.0 kWh [SHEET]"},
            {"Parameter": "Battery Nominal Voltage", "Polestar Ref Sheet": "407 V", "Simulation Model (params.py)": "407.0 V [SHEET]"},
            {"Parameter": "Motor Peak Power", "Polestar Ref Sheet": "400 kW (2×200 kW)", "Simulation Model (params.py)": "200 kW [SHEET]"},
            {"Parameter": "Motor Peak Torque", "Polestar Ref Sheet": "686 Nm (2×343 Nm)", "Simulation Model (params.py)": "343 Nm [SHEET]"},
            {"Parameter": "Vehicle Kerb Mass", "Polestar Ref Sheet": "2,355 kg", "Simulation Model (params.py)": "1,600 kg [MID]"},
            {"Parameter": "Drag Coefficient (Cd) / Area", "Polestar Ref Sheet": "0.269 / ~3.10 m²", "Simulation Model (params.py)": "0.29 / 2.30 m² [MID]"},
            {"Parameter": "Gear Ratio / Drivetrain Eff.", "Polestar Ref Sheet": "Not Found", "Simulation Model (params.py)": "9.0 [ASSUMED] / 0.90 [SHEET]"},
        ])
        st.dataframe(spec_table, use_container_width=True, hide_index=True)

    with spec_col2:
        st.markdown("**Model Scope & Validation Readiness**")
        st.markdown(
            "- **Time Resolution:** 1 Hz backward-facing quasi-static simulation across the 1,800 s (23.26 km) WLTC Class 3 cycle.\n"
            "- **Regenerative Braking:** Models speed fade-in (5–15 km/h), motor torque limit, and 60 kW regen power cap.\n"
            "- **Validation Status:** Unvalidated stand-in parameters; ready for real-vehicle telemetry via `validate.py`."
        )

    st.markdown("---")
    st.markdown("**Filtered 1 Hz Simulation Telemetry Table**")
    st.dataframe(sub_df, use_container_width=True)
    csv_bytes = sub_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered Simulation CSV",
        data=csv_bytes,
        file_name="digital_twin_wltp_filtered.csv",
        mime="text/csv",
    )