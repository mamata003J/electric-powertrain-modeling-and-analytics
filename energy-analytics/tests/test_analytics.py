"""Tests: hand-calculated KPIs, energy balance closure, data-quality detection,
and the connection to Mamata's powertrain model.

    python -m pytest -q
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
from energy_analytics import analytics as an, schema, team_model


def simple_run():
    """100 s at 10 m/s, 10 kW out for 50 s then 5 kW back in for 50 s, 400 V."""
    n = 100
    p = np.r_[np.full(50, 10_000.0), np.full(50, -5_000.0)]
    return pd.DataFrame({
        "time_s": np.arange(n, dtype=float), "speed_mps": np.full(n, 10.0),
        "voltage_V": np.full(n, 400.0), "current_A": p / 400, "power_battery_W": p,
        "soc": np.linspace(0.8, 0.79, n),
    })


def test_kpis_match_hand_calculation():
    k = an.kpis(simple_run())
    assert k["Distance [km]"] == pytest.approx(1.0)
    assert k["Battery energy out [kWh]"] == pytest.approx(10_000 * 50 / 3.6e6)
    assert k["Energy regenerated [kWh]"] == pytest.approx(5_000 * 50 / 3.6e6)
    assert k["Consumption [kWh/100 km]"] == pytest.approx((500_000 - 250_000) / 3.6e6 * 100)
    assert k["Regen share of energy out [%]"] == pytest.approx(50.0)
    assert k["Peak traction power [kW]"] == pytest.approx(10.0)
    assert k["Peak regen power [kW]"] == pytest.approx(5.0)


@pytest.fixture(scope="module")
def wltp():
    """One baseline run of Mamata's model on WLTP."""
    return team_model.run()[0]


def test_wltp_distance_is_official(wltp):
    k = an.kpis(wltp)
    assert k["Distance [km]"] == pytest.approx(23.26, abs=0.01)   # GTR No. 15 value


@pytest.mark.parametrize("changes", [{}, {"regen_fraction": 0.0}, {"aux_power": 2300.0}])
def test_energy_balance_closes(changes):
    bd = an.energy_breakdown(team_model.run(changes)[0])
    assert abs(bd.attrs["balance_error_kWh"]) < 1e-9


def test_model_data_passes_quality_checks(wltp):
    assert schema.all_passed(schema.validate(wltp))


def test_same_result_as_mamatas_scripts(wltp):
    """The analytics must give the same consumption as Mamata's own model."""
    k = an.kpis(wltp)
    assert k["Consumption [kWh/100 km]"] == pytest.approx(19.53, abs=0.01)


def test_quality_checks_catch_bad_data():
    bad = simple_run()
    bad.loc[10, "time_s"] = 9.0                      # time goes backwards
    bad.loc[20, "soc"] = 1.2                         # impossible SOC
    bad.loc[30, "power_battery_W"] = 99_999          # P != V*I
    result = schema.validate(bad).set_index("Check")["Passed"]
    assert not result["Time checks"]
    assert not result["SOC checks"]
    assert not result["Power checks"]
    missing = schema.validate(bad.drop(columns="soc"))       # a required column is missing
    assert not schema.all_passed(missing)
    assert missing.set_index("Check").loc["Required columns present", "Detail"] == "soc"


def test_no_regen_uses_more_energy(wltp):
    base = an.kpis(wltp)["Consumption [kWh/100 km]"]
    off = an.kpis(team_model.run({"regen_fraction": 0.0})[0])
    assert off["Consumption [kWh/100 km]"] > base
    assert off["Energy regenerated [kWh]"] == pytest.approx(0.0, abs=1e-6)


# --- edge cases --------------------------------------------------------------

def test_car_standing_still_gives_nan_not_crash():
    """Distance 0 and no regen: ratios become NaN instead of a division-by-zero error."""
    still = simple_run()
    still["speed_mps"] = 0.0
    still["power_battery_W"] = 300.0                 # only auxiliaries, no driving, no regen
    still["current_A"] = 300.0 / 400
    k = an.kpis(still, usable_capacity_kwh=94)
    assert np.isnan(k["Consumption [kWh/100 km]"])
    assert np.isnan(k["Estimated range [km]"])
    assert k["Energy regenerated [kWh]"] == pytest.approx(0.0)


def test_program_stops_on_bad_data():
    bad = simple_run()
    bad.loc[20, "soc"] = 1.2
    with pytest.raises(ValueError, match="SOC checks"):
        schema.stop_if_failed(schema.validate(bad))
    schema.stop_if_failed(schema.validate(simple_run()))     # good data: no error


def test_breakdown_groups_keep_the_total(wltp):
    bd = an.energy_breakdown(wltp)
    grouped = bd.groupby("Group")["Energy [kWh]"].sum()
    assert grouped.sum() == pytest.approx(bd.attrs["chemical_energy_kWh"])
    # chemical energy = terminal energy + battery internal losses
    assert bd.attrs["chemical_energy_kWh"] == pytest.approx(
        bd.attrs["terminal_energy_kWh"] + bd.loc["Battery internal losses", "Energy [kWh]"])


def test_too_few_rows_is_rejected():
    one_row = simple_run().iloc[:1]
    result = schema.validate(one_row)
    assert not schema.all_passed(result)
    with pytest.raises(ValueError, match="Enough rows"):
        schema.stop_if_failed(result)


def test_peak_regen_is_zero_without_charging():
    k = an.kpis(simple_run().assign(power_battery_W=10_000.0, current_A=25.0))
    assert k["Peak regen power [kW]"] == 0.0
