"""Save the dashboard as one HTML file that opens in any web browser, with no Python needed.

It runs the same team model as dashboard.py (baseline and the five preset scenarios) and writes
dashboard/Polestar4_Digital_Twin.html. Charts stay interactive (zoom, hover), but the sliders
of the live dashboard are replaced by the preset scenarios.

Run from the repository root:  python dashboard/export_static.py
"""
import html
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs

import team_model as tm

OUT = Path(__file__).resolve().parent / "Polestar4_Digital_Twin.html"

BLUE, ORANGE, AQUA, YELLOW, VIOLET = "#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"
GREY, TEXT, GRID = "#9aa3ad", "#191919", "#e6e8eb"


def style(fig, height=330, ytitle=None, xtitle=None, legend=True):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=45, b=10), plot_bgcolor="white",
                      paper_bgcolor="white", font=dict(color=TEXT, size=13), hovermode="x unified",
                      showlegend=legend, legend=dict(orientation="h", y=1.14, x=0))
    fig.update_xaxes(showgrid=False, linecolor=GRID, title=xtitle)
    fig.update_yaxes(gridcolor=GRID, zeroline=True, zerolinecolor="#c9ced4", title=ytitle)
    return fig


def chart(fig):
    return fig.to_html(full_html=False, include_plotlyjs=False,
                       config={"displaylogo": False, "responsive": True})


def table(df):
    return df.to_html(index=False, classes="tbl", border=0, escape=True)


def tiles(items):
    cells = "".join(f"<div class='tile'><div class='lab'>{html.escape(a)}</div><div class='val'>{html.escape(b)}</div>"
                    f"<div class='note'>{html.escape(c)}</div></div>" for a, b, c in items)
    return f"<div class='tiles'>{cells}</div>"


# ---------------------------------------------------------------- model runs
cycle = tm.load_cycle()
P = tm.TEAM_PARAMS
CAP = P["battery_capacity_kwh"]
base_df, base_s, base_raw = tm.run(P, cycle)
base_an = tm.analytics.add_derived(base_raw)
k = tm.analytics.kpis(base_an, usable_capacity_kwh=CAP)
bd_all = tm.analytics.energy_breakdown(base_an)
e = bd_all["Energy [kWh]"]
chem = bd_all.attrs["chemical_energy_kWh"]

PRESETS = {
    "Baseline": dict(temp=20, kg=0, speed=100, regen=True, cd=0.269, crr=0.009),
    "Finnish winter (−10 °C)": dict(temp=-10, kg=0, speed=100, regen=True, cd=0.269, crr=0.010),
    "Full car (+400 kg)": dict(temp=20, kg=400, speed=100, regen=True, cd=0.269, crr=0.009),
    "Fast driver (+15 %)": dict(temp=20, kg=0, speed=115, regen=True, cd=0.269, crr=0.009),
    "No regen": dict(temp=20, kg=0, speed=100, regen=False, cd=0.269, crr=0.009),
}


def what_if(temp, kg, speed, regen, cd, crr):
    p = dict(P) if temp == 20 else tm.params_at_temperature(P, temp)
    p.update(mass=P["mass"] + kg, Cd=cd, Crr=crr, regen_fraction=1.0 if regen else 0.0)
    return tm.run(p, cycle, speed_scale=speed / 100.0)[1]


scen = {name: what_if(**v) for name, v in PRESETS.items()}

sens_rows = []
base_c = tm.run(P, cycle, with_range=False)[1]["consumption_kwh_100km"]
for key, label, step in [("mass", "Vehicle mass ±10 %", 0.10), ("Cd", "Drag coefficient ±10 %", 0.10),
                         ("area", "Frontal area ±10 %", 0.10), ("Crr", "Rolling resistance ±10 %", 0.10),
                         ("aux_power", "Auxiliary load ±10 %", 0.10),
                         ("battery_resistance", "Battery resistance ±10 %", 0.10),
                         ("motor_eff", "Motor efficiency ±2 points", "pts"),
                         ("inverter_eff", "Inverter efficiency ±2 points", "pts"),
                         ("gearbox_eff", "Gearbox efficiency ±2 points", "pts")]:
    out = []
    for sign in (-1, 1):
        val = min(P[key] + sign * 0.02, 1.0) if step == "pts" else P[key] * (1 + sign * step)
        out.append((tm.run({**P, key: val}, cycle, with_range=False)[1]["consumption_kwh_100km"] / base_c - 1) * 100)
    sens_rows.append({"Parameter": label, "Lower": out[0], "Higher": out[1], "Swing": abs(out[1] - out[0])})
sens = pd.DataFrame(sens_rows).sort_values("Swing")

# ---------------------------------------------------------------- 1. the car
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

tab1 = (tiles([("Power", "400 kW", "2 motors × 200 kW"), ("Torque", "686 Nm", "2 × 343 Nm"),
               ("Battery", "94 kWh", "usable, 407 V"), ("Test mass", "2,455 kg", "2,355 kg + driver"),
               ("Drag coefficient", "0.269", "Cd"), ("Tyres", "255/50 R20", "radius 0.3815 m")])
        + "<h3>Where each value comes from</h3>" + table(src)
        + "<p class='cap'>Official = published by Polestar · Calculated = derived from official values · "
          "Assumed / Team assumption = not measured. The team baseline (full regenerative braking, 0.3 kW "
          "auxiliary load, 20 °C) is a team assumption, not a measured setting of the car. The two motors "
          "(front and rear) are modelled as one combined 400 kW / 686 Nm motor.</p>")

# ---------------------------------------------------------------- 2. how the twin works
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
cards = "".join(f"<div class='card'><h4>{a}</h4><p>{b}</p><p><code>{c}</code></p><p><b>{d}</b></p></div>"
                for a, b, c, d in blocks)
wheel_out = e["Aerodynamic drag"] + e["Rolling resistance"] + e["Friction brakes"] + e["Road grade"] + e["Kinetic energy change"]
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
fig = go.Figure(go.Sankey(valueformat=".2f", valuesuffix=" kWh",
                          node=dict(label=labels, color=node_col, pad=18, thickness=16, line=dict(width=0)),
                          link=dict(source=src_i, target=dst_i, value=vals, color=link_col)))
fig.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10), font=dict(size=13, color=TEXT))
tab2 = (f"<p class='cap'>Every second of the drive cycle goes through the same chain, "
        f"from the wheels back to the battery.</p><div class='cards'>{cards}</div>"
        "<h3>Energy flow over one WLTC cycle (kWh)</h3>" + chart(fig)
        + f"<p class='cap'>Net energy from the cells: {chem:.2f} kWh for {k['Distance [km]']:.1f} km. Orange = lost "
          f"as heat, green = needed to move the car. Regenerative braking returned "
          f"{k['Energy regenerated [kWh]']:.2f} kWh during the cycle; the flows shown are net values.</p>")

# ---------------------------------------------------------------- 3. drive it
t = base_df["time_s"]
f_speed = go.Figure(go.Scatter(x=t, y=base_df["vehicle_speed_kmh"], name="Speed", line=dict(color=BLUE, width=2)))
style(f_speed, 260, "km/h", legend=False).update_layout(title="Vehicle speed")
f_pow = go.Figure()
f_pow.add_scatter(x=t, y=base_df["battery_power_kW"], name="Battery", line=dict(color=BLUE, width=1.6))
f_pow.add_scatter(x=t, y=base_df["wheel_power_kW"], name="Wheels", line=dict(color=AQUA, width=1.6))
style(f_pow, 300, "kW", "Time (s)").update_layout(title="Power: + driving, − regenerative braking")
f_soc = go.Figure(go.Scatter(x=t, y=base_df["battery_soc_pct"], name="SoC", line=dict(color=VIOLET, width=2)))
style(f_soc, 240, "%", "Time (s)", legend=False).update_layout(title="State of charge")
f_mot = go.Figure(go.Scatter(x=base_df["motor_speed_rpm"], y=base_df["motor_torque_Nm"], mode="markers",
                             marker=dict(color=BLUE, size=8, opacity=0.35), name="Operating point"))
style(f_mot, 300, "Torque (Nm)", "Motor speed (rpm)", legend=False).update_layout(
    title="Motor operating points (one dot per second)", hovermode="closest")
tab3 = ("<p class='cap'>The full WLTC cycle, second by second. Zoom into any part by dragging over a chart; "
        "double-click to zoom out.</p>" + chart(f_speed) + chart(f_pow)
        + "<div class='two'><div>" + chart(f_soc) + "</div><div>" + chart(f_mot) + "</div></div>")

# ---------------------------------------------------------------- 4. where the energy goes
bd = bd_all[bd_all["Energy [kWh]"] > 0.001].sort_values("Energy [kWh]", ascending=False)
f_wf = go.Figure(go.Waterfall(
    orientation="v", x=list(bd.index) + ["Total from cells"],
    measure=["relative"] * len(bd) + ["total"], y=list(bd["Energy [kWh]"]) + [0],
    text=[f"{s:.0f} %" for s in bd["Share [%]"]] + [f"{chem:.2f} kWh"],
    textposition="outside", connector=dict(line=dict(color=GRID)),
    increasing=dict(marker=dict(color=BLUE)), totals=dict(marker=dict(color=VIOLET))))
style(f_wf, 420, "kWh", legend=False).update_layout(title="Energy split over one cycle", hovermode="closest")
ph = tm.analytics.by_phase(base_an)
f_ph = go.Figure(go.Bar(x=ph.index, y=ph["Consumption [kWh/100 km]"], marker=dict(color=BLUE, cornerradius=4),
                        text=[f"{v:.1f}" for v in ph["Consumption [kWh/100 km]"]], textposition="outside",
                        customdata=ph["Average speed [km/h]"],
                        hovertemplate="%{x}: %{y:.1f} kWh/100 km<br>average %{customdata:.0f} km/h<extra></extra>"))
style(f_ph, 420, "kWh/100 km", legend=False).update_layout(title="Consumption per WLTC phase", hovermode="closest")
g = bd_all.groupby("Group")["Share [%]"].sum()
kpi_tab = pd.Series(k, name="Value").round(3).reset_index().rename(columns={"index": "KPI"})
tab4 = (tiles([("Consumption", f"{k['Consumption [kWh/100 km]']:.1f}", "kWh/100 km"),
               ("Range", f"{base_s['range_km']:.0f} km", "100 % → 10 % SoC"),
               ("Battery energy out", f"{k['Battery energy out [kWh]']:.2f} kWh", "one WLTC cycle"),
               ("Regenerated", f"{k['Energy regenerated [kWh]']:.2f} kWh",
                f"{k['Regen share of energy out [%]']:.0f} % of energy out"),
               ("Battery → wheel", f"{k['Battery-to-wheel efficiency [%]']:.1f} %", "efficiency")])
        + "<div class='two'><div>" + chart(f_wf)
        + f"<p class='cap'>Air drag and rolling resistance take {g.get('Air drag', 0) + g.get('Rolling resistance', 0):.0f} %. "
          f"Component and braking losses take {g.get('Component and braking losses', 0):.0f} %, mostly the motor and "
          "inverter (both 0.90 efficient in the vehicle sheet).</p></div><div>" + chart(f_ph)
        + "<p class='cap'>Extra High is the motorway part. Air drag grows with speed squared, so it costs the most "
          "per km.</p></div></div><details><summary>All KPIs</summary>" + table(kpi_tab) + "</details>")

# ---------------------------------------------------------------- 5. what if
names = list(scen)
rng = [scen[n]["range_km"] for n in names]
f_rng = go.Figure(go.Bar(x=names, y=rng, marker=dict(color=[GREY] + [BLUE] * (len(names) - 1), cornerradius=4),
                         text=[f"{r:.0f} km" for r in rng], textposition="outside"))
style(f_rng, 380, "km", legend=False).update_layout(title="Range on a full battery (100 % → 10 % SoC)",
                                                     hovermode="closest")
cons = [scen[n]["consumption_kwh_100km"] for n in names]
f_cons = go.Figure(go.Bar(x=names, y=cons, marker=dict(color=[GREY] + [BLUE] * (len(names) - 1), cornerradius=4),
                          text=[f"{c:.1f}" for c in cons], textposition="outside"))
style(f_cons, 380, "kWh/100 km", legend=False).update_layout(title="Consumption", hovermode="closest")
b0 = scen["Baseline"]
scen_tab = pd.DataFrame([{
    "Scenario": n,
    "Settings": f"{v['temp']} °C, +{v['kg']} kg, {v['speed']} % speed, regen {'on' if v['regen'] else 'off'}, "
                f"Cd {v['cd']:.3f}, Crr {v['crr']:.3f}",
    "Consumption [kWh/100 km]": f"{scen[n]['consumption_kwh_100km']:.1f}",
    "Change": f"{(scen[n]['consumption_kwh_100km'] / b0['consumption_kwh_100km'] - 1) * 100:+.1f} %",
    "Range [km]": f"{scen[n]['range_km']:.0f}",
    "Usable battery [kWh]": f"{scen[n]['capacity_kwh']:.1f}"} for n, v in PRESETS.items()])
tab5 = ("<p class='cap'>Five ready-made scenarios, each a full run of the model. In the live dashboard "
        "(Start dashboard.bat) the sliders let you set any combination.</p>"
        "<div class='two'><div>" + chart(f_rng) + "</div><div>" + chart(f_cons) + "</div></div>" + table(scen_tab))

# ---------------------------------------------------------------- 6. can we trust it
err = bd_all.attrs["balance_error_kWh"]
val_tab = pd.DataFrame([
    {"Source": "Our model", "kWh/100 km": f"{base_s['consumption_kwh_100km']:.1f}", "Measured at": "battery"},
    {"Source": "Polestar official (WLTP, Dual motor)", "kWh/100 km": "19.0–21.7",
     "Measured at": "charging plug (incl. charging losses)"},
    {"Source": "Battery-side estimate: 94 kWh ÷ 590 km official range", "kWh/100 km": "15.9", "Measured at": "battery"},
    {"Source": "Battery-side estimate: 19.0 minus 10–15 % charging losses", "kWh/100 km": "16.2–17.1",
     "Measured at": "battery"}])
f_sens = go.Figure()
f_sens.add_bar(y=sens["Parameter"], x=sens["Lower"], name="Lower value", orientation="h",
               marker=dict(color=BLUE, cornerradius=3))
f_sens.add_bar(y=sens["Parameter"], x=sens["Higher"], name="Higher value", orientation="h",
               marker=dict(color=ORANGE, cornerradius=3))
style(f_sens, 380, None, "Change in consumption (%)").update_layout(barmode="overlay", hovermode="y unified")
tab6 = ("<p><b>Verification</b> (done): does the code calculate what it should? <b>Validation</b> (not yet done): "
        "does the model match the real car? That needs measured data.</p><div class='two'><div>"
        "<h3>Verification 1. Data checks on the model output</h3>" + table(tm.schema.validate(base_raw))
        + f"<h3>Verification 2. Energy balance</h3><p>Energy from the cells <b>{chem:.3f} kWh</b> = all losses and "
          f"road loads <b>{bd_all['Energy [kWh]'].sum():.3f} kWh</b>. Difference <b>{err * 1000:.1f} Wh</b> "
          f"({abs(err) / chem * 100:.2f} %). The analytics code also has 14 automated tests.</p></div><div>"
          "<h3>Validation: first comparison with Polestar's published figures</h3>" + table(val_tab)
        + "<p class='cap'>Battery to battery, the model is about 14–23 % above the official figures. Possible "
          "reasons (not yet confirmed): the assumed 90 % motor and inverter efficiencies (typical modern values are "
          "95–98 %), frontal area and rolling resistance, the official test conditions, and different energy "
          "boundaries. Real validation needs measured data from the showroom car. No value was changed to force a "
          "match.</p></div></div><h3>Which values matter most? (sensitivity)</h3>" + chart(f_sens)
        + "<h3>Limits</h3><ul>"
          "<li>Not yet compared with measured data from the showroom car (next step: OBD/CAN logging).</li>"
          "<li>Motor and inverter use one constant efficiency (0.90, assumed in the vehicle sheet); real parts vary with load.</li>"
          "<li>Frontal area, rolling resistance, gear ratio and auxiliary load are team assumptions.</li>"
          "<li>The baseline (full regenerative braking, 0.3 kW auxiliary load, 20 °C) is a team assumption, not a measured setting.</li>"
          "<li>The two motors are treated as one combined 400 kW motor.</li></ul>")

# ---------------------------------------------------------------- page
TABS = [("1 · The car", tab1), ("2 · How the twin works", tab2), ("3 · Drive it", tab3),
        ("4 · Where the energy goes", tab4), ("5 · What if?", tab5), ("6 · Can we trust it?", tab6)]
buttons = "".join(f"<button class='tb{' on' if i == 0 else ''}' onclick='show({i})'>{html.escape(n)}</button>"
                  for i, (n, _) in enumerate(TABS))
panes = "".join(f"<section class='pane' id='p{i}' style='display:{'block' if i == 0 else 'none'}'>"
                f"<h2>{html.escape(n.split('· ')[1])}</h2>{body}</section>" for i, (n, body) in enumerate(TABS))
plotly_js = f'<script charset="utf-8">{get_plotlyjs()}</script>'

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Polestar 4 Digital Twin</title>
<style>
body {{font-family: "Segoe UI", system-ui, sans-serif; color: {TEXT}; margin: 0; background: #fff;}}
.wrap {{max-width: 1400px; margin: 0 auto; padding: 1.5rem 2rem 3rem;}}
header {{display: flex; flex-wrap: wrap; justify-content: space-between; gap: 1rem; align-items: flex-end;}}
h1 {{margin: 0; font-size: 2.2rem;}} h2 {{margin: 1.2rem 0 0.4rem;}} h3 {{margin: 1.4rem 0 0.5rem; font-size: 1.15rem;}}
.muted, .cap {{color: #555; font-size: 0.93rem;}}
.tiles {{display: flex; flex-wrap: wrap; gap: 0.8rem; margin: 0.6rem 0;}}
.tile {{flex: 1 1 150px; border: 1px solid {GRID}; border-radius: 10px; padding: 0.7rem 0.9rem;}}
.tile .lab {{font-size: 0.85rem; color: #555;}} .tile .val {{font-size: 1.7rem; font-weight: 600;}}
header .tiles {{flex-wrap: nowrap;}} header .tile {{flex: 0 0 150px;}}
.tile .note {{font-size: 0.82rem; color: #666;}}
.tabbar {{display: flex; flex-wrap: wrap; gap: 0.2rem; border-bottom: 1px solid {GRID}; margin-top: 1.2rem;
          position: sticky; top: 0; background: #fff; z-index: 10;}}
.tb {{border: 0; background: none; font: inherit; font-size: 1.02rem; padding: 0.7rem 1rem; cursor: pointer;
      border-bottom: 3px solid transparent; color: #444;}}
.tb.on {{border-bottom-color: {ORANGE}; color: {TEXT}; font-weight: 600;}}
.cards {{display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0.8rem;}}
.card {{border: 1px solid {GRID}; border-radius: 10px; padding: 0.9rem 1rem;}}
.card h4 {{margin: 0 0 0.3rem;}} .card p {{margin: 0.25rem 0; color: #444; font-size: 0.92rem;}}
.two {{display: grid; grid-template-columns: repeat(auto-fit, minmax(480px, 1fr)); gap: 1.5rem;}}
.tbl {{border-collapse: collapse; width: 100%; font-size: 0.92rem; margin: 0.4rem 0;}}
.tbl th, .tbl td {{text-align: left; padding: 0.45rem 0.6rem; border-bottom: 1px solid {GRID};}}
.tbl th {{background: #f6f7f9;}}
details {{margin-top: 1rem;}} summary {{cursor: pointer; font-weight: 600;}}
footer {{margin-top: 2.5rem; color: #777; font-size: 0.85rem;}}
</style>
{plotly_js}
</head><body><div class="wrap">
<header><div><h1>Polestar 4 Digital Twin</h1>
<div class="muted">EV powertrain model of the LAB Electric Mobility Showroom car · WLTP drive cycle · team baseline</div></div>
{tiles([("Consumption", f"{base_s['consumption_kwh_100km']:.1f}", "kWh/100 km"),
        ("Range", f"{base_s['range_km']:.0f} km", "100 % → 10 % SoC"),
        ("Regenerated", f"{k['Regen share of energy out [%]']:.0f} %", "of energy out")])}
</header>
<nav class="tabbar">{buttons}</nav>
{panes}
<footer>Team: Pratibha Gyawali (powertrain and vehicle data) · Mamata Nepal (simulation and modelling) ·
Sajib Chandra Das (data and analytics) · Kashif Jawad Mazhar (visualization).<br>
Snapshot of the live dashboard, saved {date.today():%d %b %Y} with dashboard/export_static.py.
For the live version with sliders, run Start dashboard.bat.</footer>
</div>
<script>
function show(i) {{
  document.querySelectorAll('.pane').forEach((p, j) => p.style.display = j === i ? 'block' : 'none');
  document.querySelectorAll('.tb').forEach((b, j) => b.classList.toggle('on', j === i));
  document.querySelectorAll('#p' + i + ' .js-plotly-plot').forEach(el => Plotly.Plots.resize(el));
}}
</script>
</body></html>
"""
OUT.write_text(page, encoding="utf-8")
print(f"Saved {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")
