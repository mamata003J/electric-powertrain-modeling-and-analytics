"""EV Powertrain Digital Twin - Electric Mobility Showroom dashboard.

Polestar 4 Long Range Dual Motor. Every number is computed live:
  car values (Pratibha Gyawali) -> powertrain model (Mamata Nepal) -> energy analytics (Sajib Chandra Das)
  -> this dashboard (Kashif Jawad Mazhar). The connection is in team_model.py.

Run from the repository root:  streamlit run dashboard/dashboard.py
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import team_model as tm

st.set_page_config(page_title="Polestar 4 Digital Twin", page_icon="⚡", layout="wide",
                   initial_sidebar_state="collapsed")

# ---------------------------------------------------------------- look and feel
BLUE, ORANGE, AQUA, YELLOW, VIOLET = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"
GREY, TEXT, GRID = "#9aa3ad", "#191919", "#e6e8eb"

st.markdown("""
<style>
.block-container {padding-top: 3rem; max-width: 1400px;}
div[data-testid="stMetricValue"] {font-size: 1.9rem;}
.stTabs [data-baseweb="tab"] {font-size: 1.05rem; padding: 0.6rem 1.0rem;}
.card {border: 1px solid #e6e8eb; border-radius: 10px; padding: 0.9rem 1rem; min-height: 170px;}
.card h4 {margin: 0 0 0.3rem 0; font-size: 1.0rem;}
.card p {margin: 0.2rem 0; color: #444; font-size: 0.92rem;}
.muted {color: #666; font-size: 0.95rem;}
</style>
""", unsafe_allow_html=True)


def style(fig, height=330, ytitle=None, xtitle=None, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=45, b=10), plot_bgcolor="white",
                      paper_bgcolor="white", font=dict(color=TEXT, size=13), hovermode="x unified",
                      showlegend=legend, legend=dict(orientation="h", y=1.14, x=0))
    fig.update_xaxes(showgrid=False, linecolor=GRID, title=xtitle)
    fig.update_yaxes(gridcolor=GRID, zeroline=True, zerolinecolor="#c9ced4", title=ytitle)
    return fig


def show(fig):
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


# ---------------------------------------------------------------- model runs (cached)
@st.cache_data
def baseline():
    df, s, an = tm.run(tm.TEAM_PARAMS, tm.load_cycle())
    return df, s, an


@st.cache_data
def what_if(temp_c, extra_kg, speed_pct, regen_on, cd, crr):
    # 20 C is the baseline: no heating or cooling change
    p = dict(tm.TEAM_PARAMS) if temp_c == 20 else tm.params_at_temperature(tm.TEAM_PARAMS, temp_c)
    p.update(mass=tm.TEAM_PARAMS["mass"] + extra_kg, Cd=cd, Crr=crr,
             regen_fraction=1.0 if regen_on else 0.0)
    df, s, an = tm.run(p, tm.load_cycle(), speed_scale=speed_pct / 100.0)
    return df, s, tm.analytics.add_derived(an)


@st.cache_data
def sensitivity():
    cycle, base_p = tm.load_cycle(), tm.TEAM_PARAMS
    base = tm.run(base_p, cycle, with_range=False)[1]["consumption_kwh_100km"]
    tests = [("mass", "Vehicle mass ±10 %", 0.10), ("Cd", "Drag coefficient ±10 %", 0.10),
             ("area", "Frontal area ±10 %", 0.10), ("Crr", "Rolling resistance ±10 %", 0.10),
             ("aux_power", "Auxiliary load ±10 %", 0.10),
             ("battery_resistance", "Battery resistance ±10 %", 0.10),
             ("motor_eff", "Motor efficiency ±2 points", "pts"),
             ("inverter_eff", "Inverter efficiency ±2 points", "pts"),
             ("gearbox_eff", "Gearbox efficiency ±2 points", "pts")]
    rows = []
    for key, label, step in tests:
        out = []
        for sign in (-1, 1):
            val = min(base_p[key] + sign * 0.02, 1.0) if step == "pts" else base_p[key] * (1 + sign * step)
            out.append((tm.run({**base_p, key: val}, cycle, with_range=False)[1]["consumption_kwh_100km"] / base - 1) * 100)
        rows.append({"Parameter": label, "Lower value [%]": out[0], "Higher value [%]": out[1]})
    df = pd.DataFrame(rows)
    df["Swing"] = (df["Higher value [%]"] - df["Lower value [%]"]).abs()
    return df.sort_values("Swing")


base_df, base_s, base_raw = baseline()
base_an = tm.analytics.add_derived(base_raw)
P = tm.TEAM_PARAMS
CAP = P["battery_capacity_kwh"]
base_k = tm.analytics.kpis(base_an, usable_capacity_kwh=CAP)
base_bd = tm.analytics.energy_breakdown(base_an)

# ---------------------------------------------------------------- header
h1, h2 = st.columns([3, 2])
with h1:
    st.title("Polestar 4 Digital Twin")
    st.markdown("<span class='muted'>EV powertrain model of the LAB Electric Mobility Showroom car · "
                "WLTP drive cycle · every value computed live</span>", unsafe_allow_html=True)
with h2:
    c1, c2, c3 = st.columns(3)
    c1.metric("Consumption", f"{base_s['consumption_kwh_100km']:.1f}", "kWh/100 km", delta_color="off")
    c2.metric("Range", f"{base_s['range_km']:.0f} km", "100 % → 10 % SoC", delta_color="off")
    c3.metric("Regenerated", f"{base_k['Regen share of energy out [%]']:.0f} %", "of energy out", delta_color="off")

with st.sidebar:
    st.markdown("**Team**")
    st.markdown("Pratibha Gyawali · Powertrain & vehicle data  \nMamata Nepal · Simulation & modelling  \n"
                "Sajib Chandra Das · Data & analytics  \nKashif Jawad Mazhar · Visualization")

tabs = st.tabs(["1 · The car", "2 · How the twin works", "3 · Drive it", "4 · Where the energy goes",
                "5 · What if?", "6 · Can we trust it?"])

# ================================================================ 1. THE CAR
with tabs[0]:
    st.subheader("Polestar 4 Long Range Dual Motor (2025)")
    st.caption("The two motors (front and rear) are modelled as one combined 400 kW / 686 Nm motor.")
    cols = st.columns(6)
    for col, (label, value, note) in zip(cols, [
            ("Power", "400 kW", "2 motors × 200 kW"), ("Torque", "686 Nm", "2 × 343 Nm"),
            ("Battery", "94 kWh", "usable, 407 V"), ("Test mass", "2,455 kg", "2,355 kg + driver"),
            ("Drag coefficient", "0.269", "Cd"), ("Tyres", "255/50 R20", "radius 0.3815 m")]):
        col.metric(label, value, note, delta_color="off")

    st.markdown("#### Where each value comes from")
    src = pd.DataFrame([
        ("Usable battery capacity", "94 kWh", "Official"),
        ("Nominal battery voltage", "407 V", "Official"),
        ("Motor peak power", "400 kW (2 × 200 kW), one combined motor", "Official"),
        ("Motor peak torque", "686 Nm (2 × 343 Nm)", "Official"),
        ("Mass", "2,455 kg", "Official kerb mass 2,355 kg + 100 kg driver (team assumption)"),
        ("Drag coefficient Cd", "0.269", "Official"),
        ("Wheel radius", "0.3815 m", "Calculated from the official tyre size 255/50 R20"),
        ("Frontal area", "2.60 m²", "Team assumption (0.85 × width × height)"),
        ("Rolling resistance", "Crr 0.009", "Team assumption (typical EV tyre)"),
        ("Motor / inverter efficiency", "0.90 / 0.90", "Assumed"),
        ("Gear ratio / gearbox efficiency", f"{P['gear_ratio']:.1f} / {P['gearbox_eff']:.2f}", "Team assumption"),
        ("Auxiliary load", "0.3 kW", "Team assumption"),
        ("Regenerative braking", "full regen, up to 60 kW, from 5 km/h", "Team assumption"),
    ], columns=["Parameter", "Value used in the model", "Source"])
    st.dataframe(src, width="stretch", hide_index=True)
    st.caption("Official = published by Polestar · Calculated = derived from official values · "
               "Assumed / Team assumption = not measured. The team baseline (full regenerative braking, "
               "0.3 kW auxiliary load, 20 °C) is a team assumption, not a measured setting of the car.")

# ================================================================ 2. HOW THE TWIN WORKS
with tabs[1]:
    st.subheader("From drive cycle to battery: five blocks in a chain")
    st.caption("Every second of the drive cycle goes through the same chain, "
               "from the wheels back to the battery.")
    e = base_bd["Energy [kWh]"]
    blocks = [
        ("1 · Vehicle", "Road load at the wheels", "F = ½ρ·Cd·A·v² + Crr·m·g + m·a",
         f"{e['Aerodynamic drag'] + e['Rolling resistance']:.2f} kWh to air and tyres"),
        ("2 · Gearbox", f"Ratio {P['gear_ratio']:.0f}, η {P['gearbox_eff']:.2f}", "T_motor = T_wheel / (i·η)",
         f"{e['Gearbox losses']:.2f} kWh lost"),
        ("3 · Motor", f"{P['motor_max_power'] / 1e3:.0f} kW, η {P['motor_eff']:.2f}", "P_elec = P_mech / η",
         f"{e['Motor losses']:.2f} kWh lost"),
        ("4 · Inverter", f"η {P['inverter_eff']:.2f}", "P_dc = P_ac / η", f"{e['Inverter losses']:.2f} kWh lost"),
        ("5 · Battery", f"{CAP:.0f} kWh, {P['battery_voc']:.0f} V", "I = (V_oc − √(V_oc² − 4RP)) / 2R",
         f"{e['Battery internal losses']:.2f} kWh lost, SoC tracked"),
    ]
    cols = st.columns(5)
    for col, (name, spec, eq, live) in zip(cols, blocks):
        col.markdown(f"<div class='card'><h4>{name}</h4><p>{spec}</p><p><code>{eq}</code></p>"
                     f"<p><b>{live}</b></p></div>", unsafe_allow_html=True)

    st.markdown("#### Energy flow over one WLTC cycle (kWh)")
    chem = base_bd.attrs["chemical_energy_kWh"]
    wheel_out = (e["Aerodynamic drag"] + e["Rolling resistance"] + e["Friction brakes"]
                 + e["Road grade"] + e["Kinetic energy change"])
    gear_in = wheel_out + e["Gearbox losses"]
    motor_in = gear_in + e["Motor losses"]
    inv_in = motor_in + e["Inverter losses"]
    labels = ["Battery cells", "Battery heat", "Auxiliaries", "Inverter", "Inverter loss", "Motor",
              "Motor loss", "Gearbox", "Gearbox loss", "Wheels", "Air drag", "Rolling resistance", "Friction brakes"]
    src_i = [0, 0, 0, 3, 3, 5, 5, 7, 7, 9, 9, 9]
    dst_i = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    vals = [e["Battery internal losses"], e["Auxiliary load"], inv_in, e["Inverter losses"], motor_in,
            e["Motor losses"], gear_in, e["Gearbox losses"], wheel_out, e["Aerodynamic drag"],
            e["Rolling resistance"], e["Friction brakes"]]
    losses = {"Battery heat", "Inverter loss", "Motor loss", "Gearbox loss", "Friction brakes"}
    node_col = [ORANGE if l in losses else (AQUA if l in ("Air drag", "Rolling resistance") else
                (YELLOW if l == "Auxiliaries" else BLUE)) for l in labels]
    link_col = ["rgba(244,114,48,0.30)" if labels[d] in losses else "rgba(37,125,224,0.25)" for d in dst_i]
    fig = go.Figure(go.Sankey(
        valueformat=".2f", valuesuffix=" kWh",
        node=dict(label=labels, color=node_col, pad=18, thickness=16, line=dict(width=0)),
        link=dict(source=src_i, target=dst_i, value=vals, color=link_col)))
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10), font=dict(size=13, color=TEXT))
    show(fig)
    st.caption(f"Net energy from the cells: {chem:.2f} kWh for {base_k['Distance [km]']:.1f} km. Orange = lost as heat, "
               f"green = needed to move the car. Regenerative braking returned {base_k['Energy regenerated [kWh]']:.2f} kWh "
               "during the cycle; the flows shown are net values.")

# ================================================================ 3. DRIVE IT
with tabs[2]:
    st.subheader("Drive the WLTC cycle second by second")
    t_sel = st.slider("Time in the cycle (s): move it to follow the car", 0, int(base_df["time_s"].max()), 1500, step=1)
    row = base_df.iloc[int(t_sel)]
    m = st.columns(6)
    m[0].metric("Speed", f"{row['vehicle_speed_kmh']:.0f} km/h", f"phase: {row['phase']}", delta_color="off")
    m[1].metric("Wheel power", f"{row['wheel_power_kW']:.1f} kW")
    m[2].metric("Motor", f"{row['motor_speed_rpm']:.0f} rpm", f"{row['motor_torque_Nm']:.0f} Nm", delta_color="off")
    m[3].metric("Battery power", f"{row['battery_power_kW']:.1f} kW",
                "charging (regen)" if row["battery_power_kW"] < 0 else "discharging", delta_color="off")
    m[4].metric("Battery", f"{row['battery_voltage_V']:.0f} V", f"{row['battery_current_A']:.0f} A", delta_color="off")
    m[5].metric("State of charge", f"{row['battery_soc_pct']:.2f} %")

    left, right = st.columns([3, 2])
    with left:
        fig = go.Figure()
        fig.add_scatter(x=base_df["time_s"], y=base_df["vehicle_speed_kmh"], name="Speed",
                        line=dict(color=BLUE, width=2))
        fig.add_vline(x=t_sel, line=dict(color=TEXT, width=1, dash="dot"))
        show(style(fig, 260, "km/h", legend=False).update_layout(title="Vehicle speed"))
        fig = go.Figure()
        fig.add_scatter(x=base_df["time_s"], y=base_df["battery_power_kW"], name="Battery",
                        line=dict(color=BLUE, width=1.6))
        fig.add_scatter(x=base_df["time_s"], y=base_df["wheel_power_kW"], name="Wheels",
                        line=dict(color=AQUA, width=1.6))
        fig.add_vline(x=t_sel, line=dict(color=TEXT, width=1, dash="dot"))
        show(style(fig, 280, "kW", "Time (s)").update_layout(title="Power: + driving, − regenerative braking"))
    with right:
        stages = ["Battery (DC)", "Inverter → motor (AC)", "Motor shaft", "Wheels"]
        powers = [row["battery_power_kW"], row["inverter_ac_output_power_kW"], row["motor_power_kW"],
                  row["wheel_power_kW"]]
        fig = go.Figure(go.Bar(x=powers, y=stages, orientation="h",
                               marker=dict(color=[BLUE if p >= 0 else AQUA for p in powers], cornerradius=4),
                               text=[f"{p:.1f} kW" for p in powers], textposition="outside"))
        lim = max(10.0, max(abs(p) for p in powers) * 1.4)
        style(fig, 300, None, "kW", legend=False).update_layout(
            title="Power at each stage right now", hovermode="closest", xaxis=dict(range=[-lim, lim]))
        fig.update_yaxes(autorange="reversed")
        show(fig)
        st.caption("Blue: energy flows from the battery to the wheels. Green: braking energy flows back "
                   "to the battery. The gap between two bars is lost as heat in that part.")
        fig = go.Figure()
        fig.add_scatter(x=base_df["time_s"], y=base_df["battery_soc_pct"], name="SoC", line=dict(color=VIOLET, width=2))
        fig.add_vline(x=t_sel, line=dict(color=TEXT, width=1, dash="dot"))
        show(style(fig, 230, "%", "Time (s)", legend=False).update_layout(title="State of charge"))

# ================================================================ 4. WHERE THE ENERGY GOES
with tabs[3]:
    st.subheader("Energy analytics: where does the energy go?")
    k = base_k
    m = st.columns(5)
    m[0].metric("Consumption", f"{k['Consumption [kWh/100 km]']:.1f} kWh/100 km")
    m[1].metric("Range (100 % → 10 % SoC)", f"{base_s['range_km']:.0f} km")
    m[2].metric("Battery energy out", f"{k['Battery energy out [kWh]']:.2f} kWh")
    m[3].metric("Regenerated", f"{k['Energy regenerated [kWh]']:.2f} kWh",
                f"{k['Regen share of energy out [%]']:.0f} % of energy out", delta_color="off")
    m[4].metric("Battery → wheel efficiency", f"{k['Battery-to-wheel efficiency [%]']:.1f} %")

    left, right = st.columns(2)
    with left:
        bd = base_bd[base_bd["Energy [kWh]"] > 0.001].sort_values("Energy [kWh]", ascending=False)
        fig = go.Figure(go.Waterfall(
            orientation="v", x=list(bd.index) + ["Total from cells"],
            measure=["relative"] * len(bd) + ["total"], y=list(bd["Energy [kWh]"]) + [0],
            text=[f"{s:.0f} %" for s in bd["Share [%]"]] + [f"{base_bd.attrs['chemical_energy_kWh']:.2f} kWh"],
            textposition="outside", connector=dict(line=dict(color=GRID)),
            increasing=dict(marker=dict(color=BLUE)), totals=dict(marker=dict(color=VIOLET))))
        style(fig, 420, "kWh", legend=False).update_layout(title="Energy split over one cycle", hovermode="closest")
        show(fig)
        g = base_bd.groupby("Group")["Share [%]"].sum()
        st.caption(f"Air drag and rolling resistance take {g.get('Air drag', 0) + g.get('Rolling resistance', 0):.0f} %. "
                   f"Component and braking losses take {g.get('Component and braking losses', 0):.0f} %, "
                   "mostly the motor and inverter (both 0.90 efficient in the vehicle sheet).")
    with right:
        ph = tm.analytics.by_phase(base_an)
        fig = go.Figure(go.Bar(x=ph.index, y=ph["Consumption [kWh/100 km]"], marker=dict(color=BLUE, cornerradius=4),
                               text=[f"{v:.1f}" for v in ph["Consumption [kWh/100 km]"]], textposition="outside",
                               customdata=ph["Average speed [km/h]"],
                               hovertemplate="%{x}: %{y:.1f} kWh/100 km<br>average %{customdata:.0f} km/h<extra></extra>"))
        style(fig, 420, "kWh/100 km", legend=False).update_layout(title="Consumption per WLTC phase",
                                                                  hovermode="closest")
        show(fig)
        st.caption("Extra High is the motorway part. Air drag grows with speed squared, so it costs the most per km.")

    with st.expander("All KPIs"):
        st.dataframe(pd.Series(k, name="Value").round(3), width="stretch")

# ================================================================ 5. WHAT IF?
PRESETS = {
    "Baseline": dict(temp=20, kg=0, speed=100, regen=True, cd=0.269, crr=0.009),
    "Finnish winter (−10 °C)": dict(temp=-10, kg=0, speed=100, regen=True, cd=0.269, crr=0.010),
    "Full car (+400 kg)": dict(temp=20, kg=400, speed=100, regen=True, cd=0.269, crr=0.009),
    "Fast driver (+15 %)": dict(temp=20, kg=0, speed=115, regen=True, cd=0.269, crr=0.009),
    "No regen": dict(temp=20, kg=0, speed=100, regen=False, cd=0.269, crr=0.009),
}


def apply_preset(name):
    for key, val in PRESETS[name].items():
        st.session_state[f"wi_{key}"] = val


for key, val in PRESETS["Baseline"].items():
    st.session_state.setdefault(f"wi_{key}", val)

with tabs[4]:
    st.subheader("What if? Change the conditions and the twin recalculates")
    bcols = st.columns(len(PRESETS))
    for col, name in zip(bcols, PRESETS):
        col.button(name, on_click=apply_preset, args=(name,), width="stretch")

    s1, s2, s3 = st.columns(3)
    temp = s1.slider("Outside temperature (°C)", -20, 40, step=5, key="wi_temp")
    kg = s2.slider("Extra load (kg)", 0, 500, step=50, key="wi_kg")
    speed = s3.slider("Driving speed (% of WLTC)", 80, 120, step=5, key="wi_speed")
    s4, s5, s6 = st.columns(3)
    cd = s4.slider("Drag coefficient Cd", 0.200, 0.350, step=0.005, key="wi_cd", format="%.3f")
    crr = s5.slider("Rolling resistance Crr", 0.0060, 0.0140, step=0.0005, key="wi_crr", format="%.4f")
    s6.markdown("&nbsp;")
    regen = s6.toggle("Regenerative braking", key="wi_regen")

    w_df, w_s, w_an = what_if(temp, kg, speed, regen, cd, crr)
    d_cons = (w_s["consumption_kwh_100km"] / base_s["consumption_kwh_100km"] - 1) * 100
    m = st.columns(4)
    m[0].metric("Consumption", f"{w_s['consumption_kwh_100km']:.1f} kWh/100 km", f"{d_cons:+.1f} %",
                delta_color="inverse")
    m[1].metric("Range", f"{w_s['range_km']:.0f} km", f"{w_s['range_km'] - base_s['range_km']:+.0f} km")
    m[2].metric("Heating, cooling and aux", f"{w_s['aux_kw']:.2f} kW")
    m[3].metric("Usable battery", f"{w_s['capacity_kwh']:.1f} kWh", "less when cold", delta_color="off")

    left, right = st.columns(2)
    with left:
        fig = go.Figure(go.Bar(x=["Baseline", "Your scenario"], y=[base_s["range_km"], w_s["range_km"]],
                               marker=dict(color=[GREY, BLUE], cornerradius=4),
                               text=[f"{base_s['range_km']:.0f} km", f"{w_s['range_km']:.0f} km"],
                               textposition="outside"))
        style(fig, 360, "km", legend=False).update_layout(title="Range on a full battery", hovermode="closest")
        show(fig)
    with right:
        wb = tm.analytics.energy_breakdown(w_an)["Energy [kWh]"] / w_s["distance_km"] * 100
        bb = base_bd["Energy [kWh]"] / base_s["distance_km"] * 100
        keep = [i for i in bb.index if max(abs(bb[i]), abs(wb[i])) > 0.05]
        fig = go.Figure()
        fig.add_bar(y=keep, x=bb[keep], name="Baseline", orientation="h", marker=dict(color=GREY, cornerradius=3))
        fig.add_bar(y=keep, x=wb[keep], name="Your scenario", orientation="h", marker=dict(color=BLUE, cornerradius=3))
        style(fig, 360, None, "kWh per 100 km").update_layout(title="What changed", barmode="group",
                                                             hovermode="y unified", bargap=0.25)
        fig.update_yaxes(autorange="reversed")
        show(fig)

# ================================================================ 6. CAN WE TRUST IT?
with tabs[5]:
    st.subheader("Can we trust the numbers?")
    st.markdown("**Verification** (done): does the code calculate what it should? "
                "**Validation** (not yet done): does the model match the real car? That needs measured data.")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Verification 1. Data checks on the model output")
        st.dataframe(tm.schema.validate(base_raw), width="stretch", hide_index=True)
        err = base_bd.attrs["balance_error_kWh"]
        st.markdown("#### Verification 2. Energy balance")
        st.markdown(f"Energy from the cells **{base_bd.attrs['chemical_energy_kWh']:.3f} kWh** = all losses and road "
                    f"loads **{base_bd['Energy [kWh]'].sum():.3f} kWh**. Difference **{err * 1000:.1f} Wh** "
                    f"({abs(err) / base_bd.attrs['chemical_energy_kWh'] * 100:.2f} %). "
                    "The analytics code also has 14 automated tests.")
    with right:
        st.markdown("#### Validation: first comparison with Polestar's published figures")
        st.dataframe(pd.DataFrame([
            {"Source": "Our model", "kWh/100 km": f"{base_s['consumption_kwh_100km']:.1f}", "Measured at": "battery"},
            {"Source": "Polestar official (WLTP, Dual motor)", "kWh/100 km": "19.0–21.7",
             "Measured at": "charging plug (incl. charging losses)"},
            {"Source": "Battery-side estimate: 94 kWh ÷ 590 km official range", "kWh/100 km": "15.9",
             "Measured at": "battery"},
            {"Source": "Battery-side estimate: 19.0 minus 10–15 % charging losses", "kWh/100 km": "16.2–17.1",
             "Measured at": "battery"},
        ]), width="stretch", hide_index=True)
        st.caption("Battery to battery, the model is about 14–23 % above the official figures. Possible reasons "
                   "(not yet confirmed): the assumed 90 % motor and inverter efficiencies (typical modern values "
                   "are 95–98 %), frontal area and rolling resistance, the official test conditions, and different "
                   "energy boundaries. Real validation needs measured data from the showroom car. "
                   "No value was changed to force a match.")

    st.markdown("#### Which values matter most? (sensitivity)")
    sens = sensitivity()
    fig = go.Figure()
    fig.add_bar(y=sens["Parameter"], x=sens["Lower value [%]"], name="Lower value", orientation="h",
                marker=dict(color=BLUE, cornerradius=3))
    fig.add_bar(y=sens["Parameter"], x=sens["Higher value [%]"], name="Higher value", orientation="h",
                marker=dict(color=ORANGE, cornerradius=3))
    style(fig, 380, None, "Change in consumption (%)").update_layout(barmode="overlay", hovermode="y unified")
    show(fig)

    st.markdown("#### Limits")
    st.markdown(
        "- Not yet compared with measured data from the showroom car (next step: OBD/CAN logging).\n"
        "- Motor and inverter use one constant efficiency (0.90, assumed in the vehicle sheet); real parts vary with load.\n"
        "- Frontal area, rolling resistance, gear ratio and auxiliary load are team assumptions.\n"
        "- The baseline (full regenerative braking, 0.3 kW auxiliary load, 20 °C) is a team assumption, not a measured setting.\n"
        "- The two motors are treated as one combined 400 kW motor.")
