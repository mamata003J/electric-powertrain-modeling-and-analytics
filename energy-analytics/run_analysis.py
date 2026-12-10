"""Run the whole Data & Analytics pipeline with one command:

    python run_analysis.py

Steps: 1) get the data from Mamata's model  2) check it  3) KPIs  4) energy breakdown
       5) results per WLTC phase  6) scenarios  7) figures
All tables and figures are saved in results/ (recreated on every run).

Data source: Mamata Nepal's powertrain model ("Modelling and simulation/"),
with the car values from Pratibha Gyawali's vehicle sheet (set in her params.py).
"""
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))
from energy_analytics import analytics as an, plots, schema, team_model

ROOT = Path(__file__).parent
RES, FIG = ROOT / "results", ROOT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
for old_png in FIG.glob("*.png"):      # remove old figures, so only this run's figures are left
    old_png.unlink()

# 1) data from Mamata's model (team baseline: full regen, 0.3 kW auxiliary load) ----
df, params = team_model.run()
df.to_csv(RES / "wltp_run.csv", index=False)
print("Data: Mamata's powertrain model, WLTP cycle, team baseline\n")

# 2) quality checks: stop here if the data is not trustworthy -------------------
quality = schema.validate(df)
quality.to_csv(RES / "data_quality.csv", index=False)
print(quality.to_string(index=False))
schema.stop_if_failed(quality)          # raises an error with the failed checks
print("Data quality: PASSED\n")

# 3) KPIs ----------------------------------------------------------------------
df = an.add_derived(df)
k = an.kpis(df)
k["Range [km]"] = team_model.range_km()   # Mamata's range: 100 % down to 10 % SoC
kpi_table = pd.Series(k, name="Value").round(3)
kpi_table.to_csv(RES / "kpis.csv")
print(kpi_table.to_string(), "\n")

# 4) energy breakdown + balance check ------------------------------------------
bd = an.energy_breakdown(df)
bd.round(4).to_csv(RES / "energy_breakdown.csv")
print(bd.round(3).to_string())
print(f"Energy from the battery cells: {bd.attrs['chemical_energy_kWh']:.3f} kWh "
      f"({bd.attrs['terminal_energy_kWh']:.3f} kWh at the terminals + internal loss)")
print(f"Energy balance error: {bd.attrs['balance_error_kWh']*1000:.4f} Wh\n")

# 5) per phase -----------------------------------------------------------------
ph = an.by_phase(df)
ph.round(3).to_csv(RES / "phase_analysis.csv")
print(ph.round(2).to_string(), "\n")

# 6) scenarios: change one value at a time in Mamata's model and compare --------
SCENARIOS = {
    "Baseline": {},
    "No regenerative braking": {"regen_fraction": 0.0},
    "Cabin heating +2 kW (winter)": {"aux_power": params["aux_power"] + 2000},   # on top of 300 W
    "+200 kg payload": {"mass": params["mass"] + 200},
    "Drag coefficient +10 %": {"Cd": params["Cd"] * 1.1},
}
results = {}
for name, changes in SCENARIOS.items():
    results[name] = an.kpis(team_model.run(changes)[0])
    results[name]["Range [km]"] = team_model.range_km(changes)
cmp = an.compare(results, baseline="Baseline")
cmp.round(2).to_csv(RES / "scenario_comparison.csv")
print(cmp.round(2).to_string(), "\n")

# 7) figures -------------------------------------------------------------------
plots.speed_and_power(df, FIG / "fig1_speed_and_power.png")
plots.energy_balance(k, FIG / "fig2_energy_balance.png")
plots.energy_and_soc(df, FIG / "fig2b_energy_and_soc_over_time.png")   # supporting figure
plots.efficiency(k, params, FIG / "fig3_efficiency.png")
plots.breakdown(bd, FIG / "fig4_energy_breakdown.png")
plots.phase_consumption(ph, FIG / "fig5_phase_consumption.png", k["Consumption [kWh/100 km]"])
plots.scenarios(cmp, FIG / "fig6_scenarios.png")
print("Figures written to", FIG)
