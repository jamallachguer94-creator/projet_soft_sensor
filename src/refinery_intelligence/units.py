"""Reproducible NOx, SRU and C4 experiments on the course simulators (all data simulated).

Protocol, identical for the three units:

* chronological split of the raw timeline into train / validation / control, with the
  target shift (C4) purged at each boundary;
* cleaning: ``-9999`` marking, centred rolling Hampel filter whose scale floor is learned
  on the train block only, interpolation of holes of at most three samples (offline step);
* every model is fitted on the train block against the *analyser* measurement;
* hyper-parameters and the retained model are chosen on the validation block, against the
  analyser measurement;
* the control block is scored against the simulator truth, after every choice is frozen.
  Simulator truth, injected-anomaly masks and the C4 feed composition are never inputs.
"""
from __future__ import annotations

import importlib
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cross_decomposition import PLSRegression
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.preprocessing import StandardScaler

from .benchmark import compare_regression_predictions

TP_DIR = Path(__file__).resolve().parents[2] / "tp"
if str(TP_DIR) not in sys.path:
    sys.path.insert(0, str(TP_DIR))
ms = importlib.import_module("mon_softsensor")
simulateurs = importlib.import_module("simulateurs")

N_STEPS_FAULT = ("maintenance", "bias", "drift", "freeze")
CUSUM_K = 1.0
CUSUM_MARGIN = 1.5
CUSUM_H_MIN = 10.0
NOMINAL_COVERAGE = 0.90

SPECS = {
    "nox": {
        "title": "Cheminées de raffinerie · NOx", "unit": "mg/Nm³", "split": (0.45, 0.20),
        "targets": ["NOx"], "delta": 0, "reference": "Linéaire (moindres carrés)",
        "mlp_hidden": (8, 11, 16),
    },
    "sru": {
        "title": "Récupération du soufre · H₂S / SO₂", "unit": "% mol",
        "split": (3000 / 7800, 1000 / 7800), "targets": ["H2S", "SO2"], "delta": 0,
        "reference": "Linéaire (moindres carrés)", "mlp_hidden": (8, 16),
    },
    "c4": {
        "title": "Débutaniseur · C4", "unit": "% mol", "split": (0.50, 0.20),
        "targets": ["C4"], "delta": 6, "reference": "Analyseur seul (retardé)",
        "mlp_hidden": (4, 8, 16),
    },
}
# Baselines are shown for comparison but can never be selected.
NOT_SELECTABLE = {"Moyenne (baseline)", "Formule d'experts", "Analyseur seul (retardé)"}


# --------------------------------------------------------------------------- data
def clean_frame(raw: pd.DataFrame, train_end: int, k: float = 6.0, window: int = 41) -> pd.DataFrame:
    """Rolling Hampel + short-gap repair. The scale floor comes from the train block only."""
    clean = ms.marquer_invalides(raw)
    for column in clean.columns:
        series = clean[column]
        median = series.rolling(window, center=True, min_periods=5).median()
        deviation = (series - median).abs()
        sigma = 1.4826 * deviation.rolling(window, center=True, min_periods=5).median()
        train = series.iloc[:train_end]
        floor = 0.5 * 1.4826 * (train - train.median()).abs().median()
        clean.loc[deviation > k * np.maximum(sigma, floor), column] = np.nan
    return ms.reparer(clean, 3)


def prepare(unit: str, seed: int) -> dict:
    """Simulate one history and build the feature sets, targets and block indices."""
    spec = SPECS[unit]
    process = simulateurs.PROCEDES[unit]
    data = process.generer(graine=seed)
    n = len(data.X)
    first, second = spec["split"]
    train_end, val_end = int(first * n), int((first + second) * n)
    x = clean_frame(data.X, train_end)
    y = clean_frame(data.y_mesure, train_end)
    if unit == "c4":
        x = x.drop(columns=["u6_T_pied", "u7_T_pied"]).assign(
            u67_T_pied=x[["u6_T_pied", "u7_T_pied"]].mean(axis=1))

    columns = list(x.columns)
    feature_sets = {}
    if unit == "nox":
        feature_sets["statique"] = ms.construire_regresseurs(x, {c: [0] for c in columns})
    elif unit == "sru":
        feature_sets["statique"] = ms.construire_regresseurs(x, {c: [0] for c in columns})
        feature_sets["retards"] = ms.construire_regresseurs(x, {c: [0, 5, 7, 9] for c in columns})
    else:
        nma = ms.construire_regresseurs(x, {c: [0, 4, 8] for c in columns})
        published = ms.construire_regresseurs(y[["C4"]].rename(columns={"C4": "y_pub"}),
                                              {"y_pub": [0, 3, 6]})
        feature_sets["nma"] = nma
        feature_sets["narx"] = pd.concat([nma, published], axis=1)

    delta = spec["delta"]
    positions = np.arange(n)
    finite_x = np.ones(n, bool)
    for frame in feature_sets.values():
        finite_x &= np.isfinite(frame.to_numpy(float)).all(axis=1)

    targets = {}
    for name in spec["targets"]:
        measured = y[name].shift(-delta).to_numpy(float)
        labelled = finite_x & np.isfinite(measured)
        targets[name] = {
            "measured": measured,
            "truth": data.y_vrai[name].to_numpy(float),
            "train": positions[(positions < train_end - delta) & labelled],
            "validation": positions[(positions >= train_end) & (positions < val_end - delta) & labelled],
            # Control rows only need finite inputs: the score uses the simulator truth.
            "control": positions[(positions >= val_end) & (positions < n - delta) & finite_x],
        }
    return {"unit": unit, "seed": seed, "data": data, "process": process, "x": x, "y": y,
            "features": feature_sets, "targets": targets, "train_end": train_end, "val_end": val_end}


# --------------------------------------------------------------------------- models
class _Scaled:
    """Estimator wrapper: inputs and target standardised with train statistics."""

    def __init__(self, estimator):
        self.estimator = estimator

    def fit(self, x, y):
        self.scaler = StandardScaler().fit(x)
        self.mean, self.std = float(np.mean(y)), float(np.std(y)) or 1.0
        self.estimator.fit(self.scaler.transform(x), (y - self.mean) / self.std)
        return self

    def predict(self, x):
        raw = np.asarray(self.estimator.predict(self.scaler.transform(x))).reshape(-1)
        return raw * self.std + self.mean


def _grid(family: str, n_features: int, seed: int):
    if family == "Ridge":
        return [({"alpha": a}, _Scaled(Ridge(alpha=a))) for a in (0.01, 0.1, 1.0, 10.0, 100.0)]
    if family == "ElasticNet":
        return [({"alpha": a, "l1_ratio": r}, _Scaled(ElasticNet(alpha=a, l1_ratio=r, max_iter=20000)))
                for a in (1e-4, 1e-3, 1e-2) for r in (0.2, 0.8)]
    if family == "PLS":
        sizes = sorted({min(c, n_features) for c in (2, 4, 8, 12, 18)})
        return [({"n_components": c}, _Scaled(PLSRegression(n_components=c))) for c in sizes]
    if family == "Random Forest":
        return [({"min_samples_leaf": leaf}, RandomForestRegressor(
            n_estimators=100, min_samples_leaf=leaf, max_features=0.6, random_state=seed, n_jobs=1))
            for leaf in (2, 8)]
    if family == "Extra Trees":
        return [({"min_samples_leaf": leaf}, ExtraTreesRegressor(
            n_estimators=100, min_samples_leaf=leaf, random_state=seed, n_jobs=1)) for leaf in (2, 8)]
    if family == "HistGradientBoosting":
        return [({"learning_rate": rate, "max_depth": depth}, HistGradientBoostingRegressor(
            max_iter=250, learning_rate=rate, max_depth=depth, early_stopping=False, random_state=seed))
            for rate in (0.05, 0.1) for depth in (3, None)]
    raise KeyError(family)


class _Linear:
    def fit(self, x, y):
        self.coef = ms.moindres_carres(x, y)
        return self

    def predict(self, x):
        return ms.predire_lineaire(self.coef, x)


def fit_candidate(family, prepared, target, feature_key, seed):
    """Fit one family; choose its hyper-parameters on validation (analyser target)."""
    block = prepared["targets"][target]
    frame = prepared["features"][feature_key].to_numpy(float)
    x_train, y_train = frame[block["train"]], block["measured"][block["train"]]
    x_val, y_val = frame[block["validation"]], block["measured"][block["validation"]]

    def rmse(predict):
        return float(np.sqrt(np.mean((predict(x_val) - y_val) ** 2)))

    start = time.perf_counter()
    params, parameters = {}, None
    if family == "Moyenne (baseline)":
        level = float(np.mean(y_train))
        predict = lambda x: np.full(len(x), level)  # noqa: E731
        parameters = 1
    elif family == "Linéaire (moindres carrés)":
        model = _Linear().fit(x_train, y_train)
        predict, parameters = model.predict, int(len(model.coef))
    elif family == "MLP":
        best = None
        for hidden in SPECS[prepared["unit"]]["mlp_hidden"]:
            candidate = ms.entrainer_mlp(x_train, y_train, x_val, y_val, cachees=hidden, graine=seed % (2**32))
            score = rmse(candidate)
            if best is None or score < best[0]:
                best = (score, hidden, candidate)
        _, hidden, predict = best
        params, parameters = {"cachees": hidden}, predict.parametres
    else:
        best = None
        for candidate_params, model in _grid(family, x_train.shape[1], seed % (2**32)):
            model.fit(x_train, y_train)
            score = rmse(model.predict)
            if best is None or score < best[0]:
                best = (score, candidate_params, model)
        _, params, model = best
        predict = model.predict
    return {"predict": predict, "params": params, "parameters": parameters,
            "validation_rmse": rmse(predict), "fit_seconds": time.perf_counter() - start,
            "features": feature_key}


def candidate_plan(unit: str) -> list[tuple[str, str, str]]:
    """(label, family, feature set) for every compared model of a unit."""
    families = ["Moyenne (baseline)", "Linéaire (moindres carrés)", "Ridge", "PLS",
                "Random Forest", "Extra Trees", "HistGradientBoosting", "MLP"]
    if unit == "nox":
        families.insert(3, "ElasticNet")
        return [(f, f, "statique") for f in families]
    if unit == "sru":
        return [(f, f, "retards") for f in families] + [("MLP statique", "MLP", "statique")]
    plan = [(f if f == "Moyenne (baseline)" else f"{f} · NMA", f, "nma") for f in families]
    plan[0] = ("Moyenne (baseline)", "Moyenne (baseline)", "nma")
    return plan + [("Ridge · NARX", "Ridge", "narx"), ("PLS · NARX", "PLS", "narx"),
                   ("HistGradientBoosting · NARX", "HistGradientBoosting", "narx"),
                   ("MLP · NARX", "MLP", "narx")]


# --------------------------------------------------------------------------- supervision
def max_cusum(z, k: float = CUSUM_K) -> float:
    high = low = best = 0.0
    for value in z:
        if np.isfinite(value):
            high = max(0.0, high + value - k)
            low = max(0.0, low - value - k)
            best = max(best, high, low)
    return best


def longest_flat_run(values) -> int:
    best = run = 1
    previous = np.nan
    for value in values:
        run = run + 1 if np.isfinite(value) and value == previous else 1
        best = max(best, run)
        previous = value
    return best


def calibrate_supervisor(analyser_val, soft_val) -> dict:
    """Thresholds learned on the healthy validation block only."""
    residual = analyser_val - soft_val
    residual = residual[np.isfinite(residual)]
    mu = float(np.median(residual))
    sigma = float(max(1.4826 * np.median(np.abs(residual - mu)), 0.5 * np.std(residual), 1e-9))
    z = np.clip((analyser_val - soft_val - mu) / sigma, -3, 3)
    return {"mu": mu, "sigma": sigma, "h": float(max(CUSUM_H_MIN, CUSUM_MARGIN * max_cusum(z))),
            "freeze_window": int(longest_flat_run(analyser_val) + 5)}


def first_alarm(analyser, soft, calibration):
    """First index at which the analyser is declared faulty (missing value excluded)."""
    z = np.clip((analyser - soft - calibration["mu"]) / calibration["sigma"], -3, 3)
    candidates = []
    divergent = ms.cusum(z, CUSUM_K, calibration["h"])
    if divergent is not None:
        candidates.append((divergent, "divergence (CUSUM)"))
    window, run, previous = calibration["freeze_window"], 1, np.nan
    for i, value in enumerate(analyser):
        run = run + 1 if np.isfinite(value) and value == previous else 1
        previous = value
        if run >= window:
            candidates.append((i, "valeur gelée"))
            break
    return min(candidates) if candidates else (None, None)


def fault_campaign(analyser, soft, truth, calibration, ts_min: float) -> dict:
    """Healthy replay, then four injected analyser faults on the control block."""
    n = len(analyser)
    start = n // 3
    nominal_alarm, nominal_reason = first_alarm(analyser, soft, calibration)
    bias = 5.0 * calibration["sigma"]
    scenarios = []
    for key in N_STEPS_FAULT:
        faulty = analyser.copy()
        if key == "maintenance":
            faulty[start:] = np.nan
        elif key == "bias":
            faulty[start:] += bias
        elif key == "drift":
            faulty[start:] += np.linspace(0.0, 2.0 * bias, n - start)
        else:
            held = faulty[:start][np.isfinite(faulty[:start])]
            faulty[start:] = held[-1]
        if key == "maintenance":
            alarm, reason = start, "analyseur absent"
        else:
            alarm, reason = first_alarm(faulty, soft, calibration)
        false_alarm = nominal_alarm is not None and nominal_alarm < start
        detected = bool(alarm is not None and alarm >= start and not false_alarm)
        published = ms.superviser(faulty, soft, alarm)["valeur"]
        scored = np.isfinite(faulty[start:])
        scenarios.append({
            "key": key, "detected": detected, "reason": reason,
            "false_alarm_before_fault": bool(false_alarm),
            "delay_minutes": float((alarm - start) * ts_min) if detected else None,
            "rmse_analyser": float(np.sqrt(np.mean((faulty[start:][scored] - truth[start:][scored]) ** 2)))
            if scored.any() else None,
            "rmse_published": float(np.sqrt(np.nanmean((published[start:] - truth[start:]) ** 2))),
        })
    return {"samples": int(n), "fault_start": int(start), "bias_size": float(bias),
            "nominal_alarm_index": None if nominal_alarm is None else int(nominal_alarm),
            "nominal_alarm_reason": nominal_reason, "calibration": calibration,
            "detected": int(sum(s["detected"] for s in scenarios)), "scenarios": scenarios}


# --------------------------------------------------------------------------- diagnostics
def step_test(prepared, target, predict, feature_key):
    """Steady-state step on the simulator and on the model (open loop, nominal conditions)."""
    unit, process, data = prepared["unit"], prepared["process"], prepared["data"]
    base = prepared["data"].X.mask(prepared["data"].X == ms.TAG_INVALIDE).iloc[:prepared["train_end"]].median()
    u = np.tile(base.to_numpy(float), (200, 1))
    columns = list(data.X.columns)
    if unit == "nox":
        u[100:] *= 1.10
        label = "+10 % sur les 18 débits de combustible"
    elif unit == "sru":
        u[100:, columns.index("AIR_MEA")] *= 1.03
        label = "+3 % sur AIR_MEA"
    else:
        u[100:, [columns.index("u6_T_pied"), columns.index("u7_T_pied")]] += 2.0
        label = "+2 °C sur la température de pied"
    output = process.reponse(u)[:, list(data.y_vrai.columns).index(target)]
    frame = pd.DataFrame(u, columns=columns)
    if unit == "c4":
        frame = frame.drop(columns=["u6_T_pied", "u7_T_pied"]).assign(
            u67_T_pied=frame[["u6_T_pied", "u7_T_pied"]].mean(axis=1))
    lags = {c: sorted({int(name.rsplit("(k-", 1)[1][:-1])
                       for name in prepared["features"][feature_key].columns if name.startswith(c + "(k-")})
            for c in frame.columns}
    regressors = ms.construire_regresseurs(frame, {c: v for c, v in lags.items() if v})
    regressors = regressors[list(prepared["features"][feature_key].columns)]
    estimate = predict(regressors.iloc[[99, 199]].to_numpy(float))
    real, model = float(output[199] - output[99]), float(estimate[1] - estimate[0])
    return {"label": label, "process_change": real, "model_change": model,
            "same_sign": bool(np.sign(real) == np.sign(model))}


def data_quality(prepared) -> dict:
    raw = pd.concat([prepared["data"].X, prepared["data"].y_mesure], axis=1)
    cleaned = pd.concat([clean_frame(prepared["data"].X, prepared["train_end"]),
                         prepared["y"]], axis=1)
    return {"samples": int(len(raw)), "columns": int(raw.shape[1]),
            "invalid_tags": int((raw == ms.TAG_INVALIDE).sum().sum()),
            "missing_raw": int(raw.isna().sum().sum()),
            "missing_after_cleaning": int(cleaned.isna().sum().sum())}


def run_target(prepared, target, seed, detail: bool) -> dict:
    unit = prepared["unit"]
    spec = SPECS[unit]
    block = prepared["targets"][target]
    control = block["control"]
    truth = block["truth"][control]
    ids = control.tolist()

    fitted, failed, predictions = {}, {}, {}
    for label, family, feature_key in candidate_plan(unit):
        try:
            model = fit_candidate(family, prepared, target, feature_key, seed)
            predictions[label] = model["predict"](prepared["features"][feature_key].to_numpy(float)[control])
            fitted[label] = model
        except Exception as error:  # reported, never silently dropped
            failed[label] = f"{type(error).__name__}: {error}"

    def add_reference(label, values_all):
        validation = block["validation"]
        residual = values_all[validation] - block["measured"][validation]
        fitted[label] = {"validation_rmse": float(np.sqrt(np.nanmean(residual ** 2))), "params": {},
                         "parameters": 0, "fit_seconds": 0.0, "features": None}
        predictions[label] = values_all[control]

    if unit == "nox":
        x_all = prepared["x"].to_numpy(float)
        expert = np.where(np.isfinite(x_all).all(axis=1),
                          prepared["process"].modele_heuristique(np.nan_to_num(x_all)), np.nan)
        add_reference("Formule d'experts", expert)
    if unit == "c4":
        published = prepared["y"][target].ffill().to_numpy(float)
        add_reference("Analyseur seul (retardé)", published)

    comparison = compare_regression_predictions(truth, predictions, ids, spec["unit"])
    selectable = [m for m in fitted if m not in NOT_SELECTABLE]
    selected = min(selectable, key=lambda m: fitted[m]["validation_rmse"])
    if unit == "c4":  # the monitoring model must not read the analyser
        independent = [m for m in selectable if fitted[m]["features"] == "nma"]
        monitor = min(independent, key=lambda m: fitted[m]["validation_rmse"])
    else:
        monitor = selected

    models = {}
    for label, values in comparison["models"].items():
        models[label] = {
            "RMSE": values["RMSE"], "MAE": values["MAE"], "R": values["R"], "R2": values["R2"],
            "bias": values["bias_prediction_minus_truth"],
            "validation_rmse": fitted[label]["validation_rmse"],
            "params": fitted[label]["params"], "parameters": fitted[label]["parameters"],
            "fit_seconds": fitted[label]["fit_seconds"],
            "kind": "reference" if label in NOT_SELECTABLE or label == spec["reference"] else "ours",
        }
        if unit == "sru":
            keep = np.isfinite(predictions[label])
            models[label]["peak_recall"] = ms.rappel_pics(truth[keep], predictions[label][keep])

    # Supervision of the analyser with the independent model.
    frame = prepared["features"][fitted[monitor]["features"]].to_numpy(float)
    validation = block["validation"]
    soft_val = fitted[monitor]["predict"](frame[validation])
    calibration = calibrate_supervisor(block["measured"][validation], soft_val)
    soft = fitted[monitor]["predict"](frame[control])
    faults = fault_campaign(block["measured"][control], soft, truth, calibration,
                            prepared["data"].Ts_min)

    result = {
        "selected": selected, "monitor": monitor, "reference": spec["reference"],
        "models": models, "failed_models": failed, "n_control": comparison["n_common"],
        "n_train": int(len(block["train"])), "n_validation": int(len(validation)),
        "sample_ids_sha256": comparison["sample_ids_sha256"], "faults": faults,
    }
    if not detail:
        return result

    best = fitted[selected]
    frame_best = prepared["features"][best["features"]].to_numpy(float)
    estimate = predictions[selected]
    half_width = float(np.quantile(
        np.abs(best["predict"](frame_best[validation]) - block["measured"][validation]), NOMINAL_COVERAGE))
    measured = block["measured"][control]
    inside_truth = np.abs(truth - estimate) <= half_width
    finite = np.isfinite(measured)
    x_train = frame_best[block["train"]]
    low, high = np.quantile(x_train, 0.005, axis=0), np.quantile(x_train, 0.995, axis=0)
    outside = ((frame_best[control] < low) | (frame_best[control] > high)).any(axis=1)
    residual = truth - estimate
    result["detail"] = {
        "time_hours": np.round(control * prepared["data"].Ts_min / 60.0, 3).tolist(),
        "truth": _series(truth), "estimate": _series(estimate), "analyser": _series(measured),
        "fallback": _series(soft),
        "residual": _series(residual),
        "residual_lag1": ms.autocorrelation(residual, 1),
        "interval": {"half_width": half_width, "nominal": NOMINAL_COVERAGE,
                     "coverage_truth": float(np.mean(inside_truth)),
                     "coverage_analyser": float(np.mean(np.abs(measured - estimate)[finite] <= half_width))},
        "out_of_domain_share": float(np.mean(outside)),
        "step_test": step_test(prepared, target, fitted[monitor]["predict"], fitted[monitor]["features"]),
    }
    return result


def _series(values):
    return [None if not np.isfinite(v) else round(float(v), 5) for v in values]


def run_unit(unit: str, seed: int, detail: bool = False) -> dict:
    """One unit, one seed: all models, selection on validation, control scores."""
    start = time.perf_counter()
    prepared = prepare(unit, int(seed))
    spec = SPECS[unit]
    result = {
        "unit": unit, "seed": int(seed), "simulated": True, "title": spec["title"],
        "physical_unit": spec["unit"], "Ts_min": prepared["data"].Ts_min,
        "samples": int(len(prepared["x"])), "inputs": list(prepared["x"].columns),
        "split": {"train_end": prepared["train_end"], "validation_end": prepared["val_end"]},
        "targets": {name: run_target(prepared, name, int(seed), detail) for name in spec["targets"]},
    }
    if detail:
        result["quality"] = data_quality(prepared)
        rows = np.arange(prepared["val_end"], len(prepared["x"]))
        result["inputs_control"] = {
            "time_hours": np.round(rows * prepared["data"].Ts_min / 60.0, 3).tolist(),
            "series": {name: _series(prepared["x"][name].to_numpy(float)[rows]) for name in prepared["x"].columns},
        }
    result["runtime_seconds"] = time.perf_counter() - start
    return result
