"""The field pumpkin, day by day, and what a calibration costs.

Third reading of the open-data check (see species_separation_vnir.py and
operating_points.py).  The 30 September table said the glasshouse library
calls 58.5 % of field pumpkin leaves pumpkin and none of the 62 above-canopy
spectra, and closed with "the canopy needs its own calibration".  This script
asks (1) whether 58.5 % is a rate or an average over something, (2) what a
calibration taken in the field buys, how many plots or which day it takes,
and what it costs on the glasshouse, and (3) the same for the canopy.

Same data, quality gate, window (400-1000 nm), SNV and linear discriminant as
the September script, which it imports.  Field leaves: 335 spectra, 12 plots,
10 measurement days (days -2 to 32 into the drought treatment); canopy: 62
spectra, 12 plots, 5 days.  The calibration adds field spectra to the pumpkin
class of the glasshouse library; held-out field spectra are always from plots
(or days) the calibration did not see.

    python analysis/new_venue_by_date.py --data /path/to/data

Writes results/new_venue_by_date.json.  About 30 s on a laptop.
"""

import argparse
import json
import pathlib
import sys

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import species_separation_vnir as S  # noqa: E402

LO, HI = 400, 1000
EARLY_MAX = 14          # days into treatment; the data have no day between 14 and 19
K_PLOTS = [1, 2, 3, 4, 6, 8]
N_DRAWS = 100
N_BOOT = 2000


def red_edge_nm(wv, X):
    """Wavelength of the steepest rise between 680 and 760 nm, per spectrum."""
    m = (wv >= 680) & (wv <= 760)
    d = np.diff(X[:, m], axis=1)
    return wv[m][:-1][d.argmax(1)] + np.median(np.diff(wv)) / 2


def ndvi(wv, X):
    nir = X[:, (wv >= 800) & (wv <= 900)].mean(1)
    red = X[:, (wv >= 660) & (wv <= 680)].mean(1)
    return (nir - red) / (nir + red)


def fit_with(Xg, yg, Xf, label):
    return S.lda(np.vstack([Xg, Xf]), np.concatenate([yg, np.full(len(Xf), label)]))


def glasshouse_cost(Xg, yg, groups, Xf, label, names):
    """Seven-way call on glasshouse leaves, test plants unseen, with the field
    spectra always in the training set under `label`."""
    pred = np.zeros(len(yg), int)
    for tr, te in GroupKFold(n_splits=5).split(Xg, yg, groups):
        pred[te] = fit_with(Xg[tr], yg[tr], Xf, label).predict(Xg[te])
    k, p = names.index("pumpkin"), names.index("poplar")
    return {"accuracy": float((pred == yg).mean()), "n_errors": int((pred != yg).sum()),
            "pumpkin_recall": float((pred[yg == k] == k).mean()),
            "poplar_called_pumpkin": int(((yg == p) & (pred == k)).sum())}


def by_day(days, hit, pred, names, pheno, wv, Rraw):
    rows = []
    for d in sorted(set(days)):
        m = days == d
        rows.append({"day": int(d), "phenological_status": int(pheno[m][0]),
                     "n": int(m.sum()), "called_pumpkin": int(hit[m].sum()),
                     "rate": float(hit[m].mean()),
                     "called": {names[c]: int((pred[m] == c).sum()) for c in range(len(names))
                                if (pred[m] == c).any()},
                     "red_edge_nm_median": float(np.median(red_edge_nm(wv, Rraw[m]))),
                     "ndvi_median": float(np.median(ndvi(wv, Rraw[m])))})
    return rows


def plot_bootstrap(hit, plots, seed=0):
    rng = np.random.default_rng(seed)
    u = np.unique(plots)
    idx = [np.where(plots == p)[0] for p in u]
    vals = []
    for _ in range(N_BOOT):
        s = rng.integers(0, len(u), len(u))
        vals.append(hit[np.concatenate([idx[i] for i in s])].mean())
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return {"n_plots": int(len(u)), "n_resamples": N_BOOT, "ci95": [float(lo), float(hi)]}


def calibration_by_day(Xg, yg, Xf, days, K, early_max):
    """Train on the glasshouse plus the field spectra of one day; score the
    field spectra of every other day."""
    ds = sorted(set(days))
    rows = []
    for dcal in ds:
        p = fit_with(Xg, yg, Xf[days == dcal], K).predict(Xf) == K
        other = days != dcal
        rows.append({"calibration_day": int(dcal), "n_calibration": int((days == dcal).sum()),
                     "rate_other_days": float(p[other].mean()),
                     "rate_other_early_days": float(p[other & (days <= early_max)].mean())
                     if (other & (days <= early_max)).any() else None,
                     "rate_other_late_days": float(p[other & (days > early_max)].mean())
                     if (other & (days > early_max)).any() else None,
                     "rate_by_test_day": {str(int(d)): float(p[days == d].mean()) for d in ds}})
    return rows


def calibration_by_plots(Xg, yg, Xf, plots, days, K, seed=1):
    """Add the field spectra of k random plots to the pumpkin class; score the
    field spectra of the other plots.  N_DRAWS random plot sets per k."""
    rng = np.random.default_rng(seed)
    u = np.unique(plots)
    ds = sorted(set(days))
    rows = []
    for k in K_PLOTS:
        rates, by_day_acc = [], {d: [] for d in ds}
        for _ in range(N_DRAWS):
            tr = rng.choice(u, k, replace=False)
            mt = np.isin(plots, tr)
            p = fit_with(Xg, yg, Xf[mt], K).predict(Xf[~mt]) == K
            rates.append(p.mean())
            dd = days[~mt]
            for d in ds:
                if (dd == d).any():
                    by_day_acc[d].append(p[dd == d].mean())
        rows.append({"k_plots": k, "n_draws": N_DRAWS, "rate_mean": float(np.mean(rates)),
                     "rate_min": float(np.min(rates)), "rate_max": float(np.max(rates)),
                     "rate_by_test_day_mean": {str(int(d)): float(np.mean(v)) for d, v in by_day_acc.items()}})
    return rows


def leave_one_plot_out(Xg, yg, Xf, plots, K, label=None, extra=None):
    """Every plot scored with the other plots' field spectra in the training
    set under `label` (default: the pumpkin class); `extra` spectra, if given,
    are always in the training set under the pumpkin class."""
    label = K if label is None else label
    pred = np.zeros(len(plots), int)
    for p in np.unique(plots):
        mt = plots != p
        Xtr = [Xg, Xf[mt]]
        ytr = [yg, np.full(mt.sum(), label)]
        if extra is not None:
            Xtr.append(extra)
            ytr.append(np.full(len(extra), K))
        pred[~mt] = S.lda(np.vstack(Xtr), np.concatenate(ytr)).predict(Xf[~mt])
    return pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--stored", default="results/species_separation_vnir.json")
    ap.add_argument("--out", default="results/new_venue_by_date.json")
    a = ap.parse_args()
    d = pathlib.Path(a.data)
    meta = pd.read_csv(d / "crops_meta.csv", low_memory=False)
    z = np.load(d / "crops_spec.npz")
    wl, R = z["wl"].astype(float), z["R"].astype(float)
    keep = S.physically_possible(wl, R)
    meta, R = meta[keep].reset_index(drop=True), R[keep]

    species = meta["Common Name"].map(S.SHORT).to_numpy()
    names = sorted(set(species))
    y_all = np.array([names.index(s) for s in species])
    K = names.index("pumpkin")
    glass = (meta["Measurement Venue"] == "glasshouse").to_numpy()
    leaf = (meta["Paired_Spectra"] == "leaf").to_numpy()
    plant = (meta["Common Name"] + "|" + meta["Plant"].astype(str)).to_numpy()
    w = (wl >= LO) & (wl <= HI)
    wv = wl[w]

    g = glass & leaf
    Xg, yg, pg = S.snv(R[g][:, w]), y_all[g], plant[g]
    mg = meta[g].reset_index(drop=True)
    gp = (mg["Common Name"] == "field pumpkin").to_numpy()
    fl, fc = (~glass) & leaf, (~glass) & ~leaf
    Xfl, Xfc = S.snv(R[fl][:, w]), S.snv(R[fc][:, w])
    Rfl = R[fl][:, w]
    ml, mc = meta[fl].reset_index(drop=True), meta[fc].reset_index(drop=True)
    day_l = ml["Days_Into_Treatment"].astype(int).to_numpy()
    day_c = mc["Days_Into_Treatment"].astype(int).to_numpy()
    plot_l = ml["Plot"].astype(float).astype(int).to_numpy()
    plot_c = mc["Plot"].astype(float).astype(int).to_numpy()
    pheno_l = ml["Phenological Status"].astype(int).to_numpy()

    # --- the September model, and its field numbers reproduced exactly
    base = S.lda(Xg, yg)
    pred_l, pred_c = base.predict(Xfl), base.predict(Xfc)
    hit_l, hit_c = pred_l == K, pred_c == K
    stored = json.load(open(a.stored))["new_venue"]
    assert int(hit_l.sum()) == stored["field_leaf"]["called_target"] and len(hit_l) == stored["field_leaf"]["n"]
    assert int(hit_c.sum()) == stored["field_canopy"]["called_target"] and len(hit_c) == stored["field_canopy"]["n"]

    out = {"window": f"{LO}-{HI} nm", "target": "pumpkin", "early_max_day": EARLY_MAX,
           "reproduction": {"field_leaf": {"called_pumpkin": int(hit_l.sum()), "n": int(len(hit_l)),
                                           "rate": float(hit_l.mean())},
                            "field_canopy": {"called_pumpkin": int(hit_c.sum()), "n": int(len(hit_c))},
                            "matches_stored_exactly": True}}

    # --- 1. the field leaves, day by day
    out["glasshouse_pumpkin"] = {
        "n": int(gp.sum()), "plants": int(mg.loc[gp, "Plant"].nunique()),
        "days_into_treatment": [int(mg.loc[gp, "Days_Into_Treatment"].min()), int(mg.loc[gp, "Days_Into_Treatment"].max())],
        "phenological_status": [int(mg.loc[gp, "Phenological Status"].min()), int(mg.loc[gp, "Phenological Status"].max())],
        "red_edge_nm_median": float(np.median(red_edge_nm(wv, R[g][:, w][gp]))),
        "ndvi_median": float(np.median(ndvi(wv, R[g][:, w][gp])))}
    rows = by_day(day_l, hit_l, pred_l, names, pheno_l, wv, Rfl)
    early, late = day_l <= EARLY_MAX, day_l > EARLY_MAX
    trt = ml["Treatment"].to_numpy()
    pre = (ml["Pre_or_Post_Treatment"] == "pre").to_numpy()
    out["field_leaf"] = {
        "n_plots": int(len(np.unique(plot_l))), "n_days": int(len(rows)), "by_day": rows,
        "early": {"days_up_to": EARLY_MAX, "n": int(early.sum()), "called_pumpkin": int(hit_l[early].sum()),
                  "rate": float(hit_l[early].mean())},
        "late": {"days_from": int(day_l[late].min()), "n": int(late.sum()), "called_pumpkin": int(hit_l[late].sum()),
                 "rate": float(hit_l[late].mean())},
        "by_treatment": {t: {"n": int((trt == t).sum()), "rate": float(hit_l[trt == t].mean())} for t in sorted(set(trt))},
        "pre_treatment": {"n": int(pre.sum()), "rate": float(hit_l[pre].mean())},
        "by_plot": {str(p): {"n": int((plot_l == p).sum()), "rate": float(hit_l[plot_l == p].mean()),
                             "treatment": str(trt[plot_l == p][0])} for p in np.unique(plot_l)},
        "plot_bootstrap_of_overall_rate": plot_bootstrap(hit_l, plot_l)}

    # --- 2. a calibration taken in the field: by day, by number of plots
    out["leaf_calibration"] = {
        "by_day": calibration_by_day(Xg, yg, Xfl, day_l, K, EARLY_MAX),
        "by_plots": calibration_by_plots(Xg, yg, Xfl, plot_l, day_l, K)}
    lopo = leave_one_plot_out(Xg, yg, Xfl, plot_l, K)
    out["leaf_calibration"]["leave_one_plot_out"] = {
        "n_calibration_plots": int(len(np.unique(plot_l)) - 1),
        "called_pumpkin": int((lopo == K).sum()), "n": int(len(lopo)), "rate": float((lopo == K).mean()),
        "rate_by_day": {str(int(d)): float((lopo[day_l == d] == K).mean()) for d in sorted(set(day_l))}}
    out["leaf_calibration"]["glasshouse_cost"] = {
        "without_field_spectra": glasshouse_cost(Xg, yg, pg, Xfl[:0], K, names),
        "all_field_leaves_in_pumpkin_class": glasshouse_cost(Xg, yg, pg, Xfl, K, names)}

    # --- 3. the canopy
    canopy_rows = by_day(day_c, hit_c, pred_c, names, mc["Phenological Status"].astype(int).to_numpy(), wv, R[fc][:, w])
    for r in canopy_rows:
        r.pop("red_edge_nm_median"), r.pop("ndvi_median")
    with_leaves = fit_with(Xg, yg, Xfl, K).predict(Xfc)
    lopo_c = leave_one_plot_out(Xg, yg, Xfc, plot_c, K)
    lopo_cl = leave_one_plot_out(Xg, yg, Xfc, plot_c, K, extra=Xfl)
    own = leave_one_plot_out(Xg, yg, Xfc, plot_c, K, label=len(names))
    out["canopy"] = {
        "n": int(len(hit_c)), "n_plots": int(len(np.unique(plot_c))), "by_day": canopy_rows,
        "spectra_per_plot": {str(p): int((plot_c == p).sum()) for p in np.unique(plot_c)},
        "with_all_field_leaves_in_pumpkin_class": {"called_pumpkin": int((with_leaves == K).sum()),
                                                   "called": {names[c]: int((with_leaves == c).sum()) for c in range(len(names)) if (with_leaves == c).any()}},
        "leave_one_plot_out_canopy_in_pumpkin_class": {
            "called_pumpkin": int((lopo_c == K).sum()), "rate": float((lopo_c == K).mean()),
            "called": {names[c]: int((lopo_c == c).sum()) for c in range(len(names)) if (lopo_c == c).any()},
            "rate_by_day": {str(int(d)): float((lopo_c[day_c == d] == K).mean()) for d in sorted(set(day_c))}},
        "leave_one_plot_out_canopy_and_field_leaves_in_pumpkin_class": {
            "called_pumpkin": int((lopo_cl == K).sum()), "rate": float((lopo_cl == K).mean())},
        "leave_one_plot_out_canopy_as_own_class": {
            "called_own_class": int((own == len(names)).sum()), "called_pumpkin_leaf": int((own == K).sum()),
            "called_other": int(((own != K) & (own != len(names))).sum()), "rate": float((own == len(names)).mean())},
        "calibration_by_day": calibration_by_day(Xg, yg, Xfc, day_c, K, EARLY_MAX),
        "glasshouse_cost": {
            "canopy_in_pumpkin_class": glasshouse_cost(Xg, yg, pg, Xfc, K, names),
            "canopy_as_own_class": glasshouse_cost(Xg, yg, pg, Xfc, len(names), names)}}
    for r in out["canopy"]["calibration_by_day"]:
        r.pop("rate_other_early_days"), r.pop("rate_other_late_days")

    pathlib.Path(a.out).parent.mkdir(exist_ok=True)
    with open(a.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "leaf_calibration"}, indent=1)[:4000])


if __name__ == "__main__":
    main()
