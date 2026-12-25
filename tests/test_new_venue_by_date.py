"""Pins the README section "The field pumpkin, day by day, and what a
calibration costs" to results/new_venue_by_date.json and that file to the
September result it starts from.  Standard library + pytest; no dataset."""

import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
J = json.load(open(ROOT / "results" / "new_venue_by_date.json"))
S = json.load(open(ROOT / "results" / "species_separation_vnir.json"))
README = " ".join((ROOT / "README.md").read_text().split())


def pct(v, nd=1):
    return f"{100 * v:.{nd}f}%"


def pct0(v):
    return f"{round(100 * v):.0f}%"


def day_rows():
    rows = []
    for r in J["field_leaf"]["by_day"]:
        rest = ", ".join(f"{k} {n}" for k, n in sorted(r["called"].items(), key=lambda kv: -kv[1]) if k != "pumpkin")
        rows.append(f"| {r['day']} | {r['phenological_status']} | {r['n']} | {r['called_pumpkin']} | "
                    f"{pct0(r['rate'])} | {rest} | {r['ndvi_median']:.2f} | {r['red_edge_nm_median']:.0f} |")
    return rows


def cal_day_rows():
    rows = []
    for r in J["leaf_calibration"]["by_day"]:
        rows.append(f"| {r['calibration_day']} | {r['n_calibration']} | {pct0(r['rate_other_early_days'])} | "
                    f"{pct0(r['rate_other_late_days'])} | {pct0(r['rate_other_days'])} |")
    return rows


def cal_plot_rows():
    rows = []
    for r in J["leaf_calibration"]["by_plots"]:
        b = r["rate_by_test_day_mean"]
        rows.append(f"| {r['k_plots']} | {pct0(r['rate_mean'])} ({pct0(r['rate_min'])} to {pct0(r['rate_max'])}) | "
                    f"{pct0(b['-2'])} | {pct0(b['4'])} | {pct0(b['14'])} | {pct0(b['21'])} |")
    L = J["leaf_calibration"]["leave_one_plot_out"]
    b = L["rate_by_day"]
    rows.append(f"| {L['n_calibration_plots']} (every other plot) | {pct0(L['rate'])} ({L['called_pumpkin']} of {L['n']}) | "
                f"{pct0(b['-2'])} | {pct0(b['4'])} | {pct0(b['14'])} | {pct0(b['21'])} |")
    return rows


def canopy_rows():
    C = J["canopy"]
    n = C["n"]
    lopo, lopo_l, own = (C["leave_one_plot_out_canopy_in_pumpkin_class"],
                         C["leave_one_plot_out_canopy_and_field_leaves_in_pumpkin_class"],
                         C["leave_one_plot_out_canopy_as_own_class"])
    g = C["glasshouse_cost"]
    g0 = J["leaf_calibration"]["glasshouse_cost"]
    return [
        f"| glasshouse leaves only | {J['reproduction']['field_canopy']['called_pumpkin']} of {n} | {g0['without_field_spectra']['n_errors']} |",
        f"| + all {J['reproduction']['field_leaf']['n']} field leaves, in the pumpkin class | "
        f"{C['with_all_field_leaves_in_pumpkin_class']['called_pumpkin']} of {n} | {g0['all_field_leaves_in_pumpkin_class']['n_errors']} |",
        f"| + the other plots' canopy spectra, in the pumpkin class | {lopo['called_pumpkin']} of {n} | {g['canopy_in_pumpkin_class']['n_errors']} |",
        f"| + the other plots' canopy spectra and all field leaves, in the pumpkin class | {lopo_l['called_pumpkin']} of {n} | — |",
        f"| + the other plots' canopy spectra, as an eighth class | {own['called_own_class']} of {n} (as that class) | {g['canopy_as_own_class']['n_errors']} |",
    ]


def canopy_cal_rows():
    rows = []
    for r in J["canopy"]["calibration_by_day"]:
        if r["n_calibration"] < 5:      # day 28 is one spectrum; it stays in the JSON only
            continue
        b = r["rate_by_test_day"]
        rows.append(f"| {r['calibration_day']} | {r['n_calibration']} | {pct0(r['rate_other_days'])} | "
                    + " | ".join(pct0(b[k]) for k in sorted(b, key=int)) + " |")
    return rows


def _in(text):
    assert " ".join(text.split()) in README, text


def test_starts_from_the_september_numbers():
    r = J["reproduction"]
    assert r["matches_stored_exactly"] is True
    assert r["field_leaf"]["called_pumpkin"] == S["new_venue"]["field_leaf"]["called_target"] == 196
    assert r["field_leaf"]["n"] == S["new_venue"]["field_leaf"]["n"] == 335
    assert r["field_canopy"]["called_pumpkin"] == S["new_venue"]["field_canopy"]["called_target"] == 0
    assert r["field_canopy"]["n"] == 62
    rows = J["field_leaf"]["by_day"]
    assert sum(r["n"] for r in rows) == 335 and sum(r["called_pumpkin"] for r in rows) == 196
    assert [r["day"] for r in rows] == sorted(r["day"] for r in rows)
    for r in rows:
        assert sum(r["called"].values()) == r["n"]
        assert abs(r["rate"] - r["called_pumpkin"] / r["n"]) < 1e-12


def test_early_and_late_split_as_stated():
    F = J["field_leaf"]
    rows = F["by_day"]
    e = [r for r in rows if r["day"] <= J["early_max_day"]]
    l = [r for r in rows if r["day"] > J["early_max_day"]]
    assert F["early"]["n"] == sum(r["n"] for r in e) and F["early"]["called_pumpkin"] == sum(r["called_pumpkin"] for r in e)
    assert F["late"]["n"] == sum(r["n"] for r in l) and F["late"]["called_pumpkin"] == sum(r["called_pumpkin"] for r in l)
    assert F["late"]["days_from"] == 19
    # the first two days are below 12 %, every day from 19 on is above 85 %
    assert all(r["rate"] < 0.12 for r in rows[:2])
    assert all(r["rate"] > 0.85 for r in l)
    # the glasshouse library covers those ages: the field leaves' phenology sits inside its range
    gp = J["glasshouse_pumpkin"]["phenological_status"]
    assert gp[0] <= min(r["phenological_status"] for r in rows) and max(r["phenological_status"] for r in rows) <= gp[1]
    # the overall rate's plot interval contains the point and is the stated width
    lo, hi = F["plot_bootstrap_of_overall_rate"]["ci95"]
    assert lo < J["reproduction"]["field_leaf"]["rate"] < hi
    assert F["plot_bootstrap_of_overall_rate"]["n_plots"] == 12
    # treatment and plot move it far less than the day does
    bt = F["by_treatment"]
    assert abs(bt["watered"]["rate"] - bt["droughted"]["rate"]) < 0.15
    assert max(p["rate"] for p in F["by_plot"].values()) - min(p["rate"] for p in F["by_plot"].values()) < 0.55
    assert rows[-1]["rate"] - rows[0]["rate"] > 0.7
    assert all(0.35 <= r["rate"] <= 0.52 for r in rows if 10 <= r["day"] <= 14)       # "near a coin"
    # NDVI 0.68 to 0.83 on every day against the glasshouse 0.88; red edge 714-718 through day 14, 706-710 from day 21
    nd = [round(r["ndvi_median"], 2) for r in rows]
    assert min(nd) == 0.68 and max(nd) == 0.83 and round(J["glasshouse_pumpkin"]["ndvi_median"], 2) == 0.88
    assert all(r["red_edge_nm_median"] in (714, 718) for r in rows if r["day"] <= 14)
    assert all(r["red_edge_nm_median"] in (706, 710) for r in rows if r["day"] >= 21)
    assert J["glasshouse_pumpkin"]["red_edge_nm_median"] == 710
    assert min(r["n"] for r in F["by_plot"].values()) == 21 and max(r["n"] for r in F["by_plot"].values()) == 30


def test_calibration_by_day_is_asymmetric():
    rows = J["leaf_calibration"]["by_day"]
    assert [r["calibration_day"] for r in rows] == [r["day"] for r in J["field_leaf"]["by_day"]]
    for r in rows:
        b = r["rate_by_test_day"]
        # the "other days" rate is the n-weighted mean of the other test days
        ns = {str(x["day"]): x["n"] for x in J["field_leaf"]["by_day"]}
        other = [k for k in b if int(k) != r["calibration_day"]]
        assert abs(r["rate_other_days"] - sum(b[k] * ns[k] for k in other) / sum(ns[k] for k in other)) < 1e-9
    early_cal = [r for r in rows if r["calibration_day"] <= J["early_max_day"]]
    late_cal = [r for r in rows if r["calibration_day"] > J["early_max_day"]]
    # a calibration from the first fortnight carries forward; one from the last fortnight does not carry back
    # "carries forward to 93 % or better" / "from 60 % for day 19 to 34 % for day 32" / "from day 21 on ... not above 45 %"
    assert min(round(100 * r["rate_other_late_days"]) for r in early_cal) >= 93
    assert round(100 * late_cal[0]["rate_other_early_days"]) == 60 and late_cal[0]["calibration_day"] == 19
    assert round(100 * late_cal[-1]["rate_other_early_days"]) == 34 and late_cal[-1]["calibration_day"] == 32
    assert max(round(100 * r["rate_other_early_days"]) for r in late_cal if r["calibration_day"] >= 21) <= 45
    assert min(r["rate_other_early_days"] for r in early_cal) > max(r["rate_other_early_days"] for r in late_cal)
    assert round(100 * rows[0]["rate_other_late_days"]) == 98


def test_calibration_by_plots_monotone_and_costed():
    rows = J["leaf_calibration"]["by_plots"]
    assert [r["k_plots"] for r in rows] == [1, 2, 3, 4, 6, 8]
    means = [r["rate_mean"] for r in rows]
    assert means == sorted(means) and all(r["rate_min"] <= r["rate_mean"] <= r["rate_max"] for r in rows)
    assert rows[0]["rate_mean"] > J["reproduction"]["field_leaf"]["rate"] + 0.15
    assert rows[3]["rate_mean"] > 0.95
    L = J["leaf_calibration"]["leave_one_plot_out"]
    assert L["n_calibration_plots"] == 11 and L["n"] == 335
    assert abs(L["rate"] - L["called_pumpkin"] / L["n"]) < 1e-12 and L["rate"] > 0.98
    g = J["leaf_calibration"]["glasshouse_cost"]
    assert g["without_field_spectra"]["n_errors"] == S["separation"]["400-1000 nm"]["test_plants_unseen"]["n_errors"] == 168
    assert g["all_field_leaves_in_pumpkin_class"]["n_errors"] > 168
    assert g["all_field_leaves_in_pumpkin_class"]["poplar_called_pumpkin"] > g["without_field_spectra"]["poplar_called_pumpkin"]


def test_canopy_needs_its_own_class():
    C = J["canopy"]
    assert C["n"] == 62 and C["n_plots"] == 12 and sum(C["spectra_per_plot"].values()) == 62
    assert C["with_all_field_leaves_in_pumpkin_class"]["called_pumpkin"] == 0
    lopo = C["leave_one_plot_out_canopy_in_pumpkin_class"]
    assert sum(lopo["called"].values()) == 62 and abs(lopo["rate"] - lopo["called_pumpkin"] / 62) < 1e-12
    assert 0.6 < lopo["rate"] < 0.8
    assert C["leave_one_plot_out_canopy_and_field_leaves_in_pumpkin_class"]["called_pumpkin"] < lopo["called_pumpkin"]
    own = C["leave_one_plot_out_canopy_as_own_class"]
    assert own["called_own_class"] == 62 and own["called_pumpkin_leaf"] == 0 and own["called_other"] == 0
    cal = {r["calibration_day"]: r for r in C["calibration_by_day"]}
    assert cal[21]["rate_other_days"] > 0.8 and max(cal[d]["rate_other_days"] for d in (19, 25, 35)) < 0.3
    assert min(lopo["rate_by_day"].values()) == lopo["rate_by_day"]["21"]


def test_readme_tables_and_prose():
    for row in day_rows() + cal_day_rows() + cal_plot_rows() + canopy_rows() + canopy_cal_rows():
        _in(row)
    F, L = J["field_leaf"], J["leaf_calibration"]
    lo, hi = F["plot_bootstrap_of_overall_rate"]["ci95"]
    rows = F["by_day"]
    # "lose 65 of 71 leaves" on the first two days; "nine in ten" there, "seven in ten" over the fortnight, "one in ten" after
    n2, c2 = rows[0]["n"] + rows[1]["n"], rows[0]["called_pumpkin"] + rows[1]["called_pumpkin"]
    _in(f"lose {n2 - c2} of {n2} leaves")
    assert round(10 * (1 - c2 / n2)) == 9
    assert round(10 * (1 - F["early"]["rate"])) == 7 and round(10 * (1 - F["late"]["rate"])) == 1
    _in("nine in ten of the field leaves on the first two days of the record, seven in ten over the first fortnight and one in ten from day 19 on")
    _in(f"{F['early']['called_pumpkin']} of {F['early']['n']}")
    _in(f"{F['late']['called_pumpkin']} of {F['late']['n']}")
    _in(f"{pct(F['early']['rate'])}")
    _in(f"{pct(F['late']['rate'])}")
    _in(f"[{pct(lo)}, {pct(hi)}]")
    _in(f"{pct(F['by_treatment']['droughted']['rate'])} droughted")
    _in(f"{pct(F['by_treatment']['watered']['rate'])} watered")
    _in(f"from {pct0(min(p['rate'] for p in F['by_plot'].values()))} to {pct0(max(p['rate'] for p in F['by_plot'].values()))}")
    g = J["glasshouse_pumpkin"]
    _in(f"{g['phenological_status'][0]} to {g['phenological_status'][1]}")
    _in(f"{g['ndvi_median']:.2f}")
    _in(f"{g['red_edge_nm_median']:.0f} nm")
    _in(f"{pct0(L['by_day'][0]['rate_other_late_days'])} of the leaves from day 19 on")
    _in(f"{pct0(L['by_day'][-1]['rate_other_early_days'])} of the leaves of the first fortnight")
    _in(f"{pct0(L['by_plots'][0]['rate_mean'])} ({pct0(L['by_plots'][0]['rate_min'])} to {pct0(L['by_plots'][0]['rate_max'])}")
    _in(f"{L['leave_one_plot_out']['called_pumpkin']} of {L['leave_one_plot_out']['n']}")
    gc = L["glasshouse_cost"]
    _in(f"{gc['without_field_spectra']['n_errors']} to {gc['all_field_leaves_in_pumpkin_class']['n_errors']}")
    _in(f"{gc['without_field_spectra']['poplar_called_pumpkin']} to {gc['all_field_leaves_in_pumpkin_class']['poplar_called_pumpkin']}")
    C = J["canopy"]
    _in(f"{C['leave_one_plot_out_canopy_in_pumpkin_class']['called_pumpkin']} of 62")
    _in(f"{C['leave_one_plot_out_canopy_as_own_class']['called_own_class']} of 62")
    cal = {r["calibration_day"]: r for r in C["calibration_by_day"]}
    _in(f"{pct0(cal[21]['rate_other_days'])} of the other days' canopy spectra")
    _in(f"{C['glasshouse_cost']['canopy_as_own_class']['n_errors']} errors")


if __name__ == "__main__":
    for block in (day_rows(), cal_day_rows(), cal_plot_rows(), canopy_rows(), canopy_cal_rows()):
        print("\n".join(block))
        print()
    F, L, C = J["field_leaf"], J["leaf_calibration"], J["canopy"]
    print("early", F["early"], "late", F["late"])
    print("plot ci", F["plot_bootstrap_of_overall_rate"], "trt", F["by_treatment"], "pre", F["pre_treatment"])
    print("plots", {k: round(v["rate"], 3) for k, v in F["by_plot"].items()})
    print("glass pumpkin", J["glasshouse_pumpkin"])
    print("glass cost", L["glasshouse_cost"], C["glasshouse_cost"])
    print("lopo", L["leave_one_plot_out"])
    print("canopy", {k: v for k, v in C.items() if k not in ("by_day", "calibration_by_day", "spectra_per_plot")})
    print("canopy by day", C["by_day"])
