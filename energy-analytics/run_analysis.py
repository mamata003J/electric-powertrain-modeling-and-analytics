"""Run the whole Data & Analytics pipeline with one command:

    python run_analysis.py

Steps: 1) make the data  2) check it  3) KPIs  4) energy breakdown
       5) results per WLTC phase  6) scenarios  7) figures
All tables and figures are saved in results/ (recreated on every run).

To analyse Mamata's model output instead of my reference simulation, replace
the line `df = simulate(cycle, params)` in step 1 with 
`df = pd.read_csv("results/<her_file>.csv")`. Steps 2-5 and 7 then use her data
(see "Future integration" in the README for the columns her file needs; the
efficiency and breakdown figures need extra force, power and loss columns).
Step 6 (scenarios) still runs the reference simulation.
"""
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))
from energy_analytics import analytics as an, plots, schema
from energy_analytics.reference_sim import load_cycle, load_params, override, simulate

ROOT = Path(__file__).parent
RES, FIG = ROOT / "results", ROOT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
for old_png in FIG.glob("*.png"):      # remove old figures, so only this run's figures are left
    old_png.unlink()

# Vehicle to simulate: a file name in vehicle-parameters/ without .yaml
VEHICLE = "polestar4_lr_dual_2025"

params = load_params(ROOT / "vehicle-parameters" / f"{VEHICLE}.yaml")
cycle = load_cycle(ROOT / "input-data" / "drive-cycles" / "wltc_class3b.csv")
usable_kwh = params["battery"]["usable_capacity_kWh"]   # used for the range estimate
print(f"Vehicle: {VEHICLE}\n")

# 1) make the data (temporary reference simulation) ----------------------------
df = simulate(cycle, params)
df.to_csv(RES / "wltc_run.csv", index=False)

# 2) quality checks: stop here if the data is not trustworthy -------------------
quality = schema.validate(df)
quality.to_csv(RES / "data_quality.csv", index=False)
print(quality.to_string(index=False))
schema.stop_if_failed(quality)          # raises an error with the failed checks
print("Data quality: PASSED\n")

# 3) KPIs ----------------------------------------------------------------------
df = an.add_derived(df)
k = an.kpis(df, usable_capacity_kwh=usable_kwh)
kpi_table = pd.Series(k, name="Value").round(3)
kpi_table.to_csv(RES / "kpis.csv")
print(kpi_table.to_string(), "\n")

# 4) energy breakdown + balance check ------------------------------------------
bd = an.energy_breakdown(df)
bd.round(4).to_csv(RES / "energy_breakdown.csv")
print(bd.round(3).to_string())
print(f"Battery terminal energy (V x I): {bd.attrs['terminal_energy_kWh']:.3f} kWh")
print(f"Battery chemical energy (terminal + internal losses): {bd.attrs['chemical_energy_kWh']:.3f} kWh")
print(f"Energy balance error: {bd.attrs['balance_error_kWh']*1000:.4f} Wh\n")

# 5) per phase -----------------------------------------------------------------
ph = an.by_phase(df)
ph.round(3).to_csv(RES / "phase_analysis.csv")
print(ph.round(2).to_string(), "\n")

# 6) scenarios: change one value at a time and compare -------------------------
aux = params["auxiliary"]["power_W"]
SCENARIOS = {
    "Baseline": {},
    "No regenerative braking": {"regen.enabled": False},
    "Cabin heating +2 kW (winter)": {"auxiliary.power_W": aux + 2000},   # added to the normal 300 W
    "+200 kg payload": {"vehicle.test_mass_kg": params["vehicle"]["test_mass_kg"] + 200},
    "Drag coefficient +10 %": {"vehicle.drag_coefficient": params["vehicle"]["drag_coefficient"] * 1.1},
}
results = {name: an.kpis(simulate(cycle, override(params, ch)), usable_capacity_kwh=usable_kwh)
           for name, ch in SCENARIOS.items()}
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
