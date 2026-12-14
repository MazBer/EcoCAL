#!/usr/bin/env python3
"""Fit the summer ozone response model and write its static JSON API output."""

import argparse
import csv
import json
import math
from datetime import date
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "veri" / "model_gunluk.csv"
DEFAULT_OUTPUT = ROOT / "data" / "ozone_climate_projection.json"
DISTRICTS = ["Başakşehir", "Esenyurt", "Fatih", "Sarıyer"]
EXCLUDED_DISTRICTS = ["Kartal"]
FEATURE_NAMES = [
    "t_max",
    "t_max_squared",
    "gunes_ort",
    "nem_ort",
    "ruzgar_ort",
    "yagis_top",
    "no2_ort",
    "season_sin",
    "season_cos",
    "year_trend",
]
REQUIRED_FIELDS = [
    "t_max",
    "gunes_ort",
    "nem_ort",
    "ruzgar_ort",
    "yagis_top",
    "no2_ort",
    "ozon_8s_max",
]
THRESHOLD = 100.0
SEED = 20261214
BOOTSTRAP_REPLICATES = 600
POSTERIOR_DRAWS = 10_000


def read_summer_data(path):
    rows = []
    with path.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            year = int(row["yil"])
            month = int(row["ay"])
            if year > 2025 or month not in (6, 7, 8) or row["ilce"] not in DISTRICTS:
                continue
            try:
                values = {key: float(row[key]) for key in REQUIRED_FIELDS}
            except (KeyError, TypeError, ValueError):
                continue
            if not all(math.isfinite(value) for value in values.values()):
                continue
            rows.append(
                {
                    **values,
                    "district": row["ilce"],
                    "date": row["tarih"],
                    "year": year,
                    "day_of_year": int(row["yilin_gunu"]),
                }
            )

    if not rows:
        raise ValueError(f"No complete summer records found in {path}")

    date_districts = {}
    for row in rows:
        date_districts.setdefault(row["date"], set()).add(row["district"])
    complete_dates = {
        date for date, districts in date_districts.items() if set(DISTRICTS) <= districts
    }
    rows = [row for row in rows if row["date"] in complete_dates]
    if not rows:
        raise ValueError("No summer dates have complete coverage across all model districts")

    years = sorted({row["year"] for row in rows})
    for year in years:
        year_dates = {row["date"] for row in rows if row["year"] == year}
        if not year_dates:
            raise ValueError(f"No complete summer dates remain for {year}")
    return rows, years


def raw_features(rows, districts=DISTRICTS):
    district_columns = districts[1:]
    features = []
    for row in rows:
        doy_angle = 2 * math.pi * row["day_of_year"] / 365.25
        values = [
            row["t_max"],
            row["t_max"] ** 2,
            row["gunes_ort"],
            row["nem_ort"],
            row["ruzgar_ort"],
            row["yagis_top"],
            row["no2_ort"],
            math.sin(doy_angle),
            math.cos(doy_angle),
            row["year"],
        ]
        values.extend(float(row["district"] == district) for district in district_columns)
        features.append(values)
    return np.asarray(features, dtype=float)


def fit_model(rows):
    raw = raw_features(rows)
    means = raw.mean(axis=0)
    scales = raw.std(axis=0)
    scales[scales < 1e-10] = 1.0
    x = np.column_stack((np.ones(len(rows)), (raw - means) / scales))

    target = np.asarray([row["ozon_8s_max"] for row in rows], dtype=float)
    target_mean = float(target.mean())
    target_scale = float(target.std())
    if target_scale < 1e-10:
        raise ValueError("Ozone target has no variation")
    y = (target - target_mean) / target_scale

    # Conjugate Gaussian / inverse-gamma Bayesian regression with weakly
    # informative priors on standardized slopes and a broad intercept prior.
    prior_precision = np.diag(np.r_[1e-6, np.full(x.shape[1] - 1, 0.25)])
    precision = x.T @ x + prior_precision
    covariance = np.linalg.inv(precision)
    posterior_mean = covariance @ (x.T @ y)
    alpha = 2.0 + len(rows) / 2
    beta = 1.0 + 0.5 * (y @ y - posterior_mean @ precision @ posterior_mean)
    beta = max(float(beta), 1e-12)
    return {
        "means": means,
        "scales": scales,
        "target_mean": target_mean,
        "target_scale": target_scale,
        "posterior_mean": posterior_mean,
        "posterior_covariance": covariance,
        "posterior_alpha": alpha,
        "posterior_beta": beta,
        "raw": raw,
        "district_columns": DISTRICTS[1:],
    }


def draw_posterior(model, rng, count=1):
    sigma_squared = model["posterior_beta"] / rng.gamma(
        model["posterior_alpha"], 1.0, size=count
    )
    chol = np.linalg.cholesky(model["posterior_covariance"])
    noise = rng.normal(size=(count, len(model["posterior_mean"])))
    coefficients = model["posterior_mean"] + (
        noise @ chol.T
    ) * np.sqrt(sigma_squared)[:, None]
    return coefficients, np.sqrt(sigma_squared) * model["target_scale"]


def design_matrix(model, rows, temperature_delta=0.0):
    raw = raw_features(rows)
    raw[:, 0] += temperature_delta
    raw[:, 1] = raw[:, 0] ** 2
    return np.column_stack((np.ones(len(rows)), (raw - model["means"]) / model["scales"]))


def temperature_effect(model, coefficients):
    temp_index = 1
    temp_sq_index = 2
    mean_temperature = model["means"][0]
    return model["target_scale"] * (
        coefficients[..., temp_index] / model["scales"][0]
        + 2
        * mean_temperature
        * coefficients[..., temp_sq_index]
        / model["scales"][1]
    )


def normal_cdf(value):
    """Vectorized, accurate enough standard-normal CDF without SciPy."""
    x = np.asarray(value, dtype=float)
    absolute = np.abs(x)
    t = 1.0 / (1.0 + 0.2316419 * absolute)
    density = 0.3989422804014327 * np.exp(-0.5 * absolute * absolute)
    tail = density * t * (
        0.319381530
        + t
        * (
            -0.356563782
            + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))
        )
    )
    return np.where(x >= 0, 1.0 - tail, tail)


def exceedance_days_per_summer(rows, probabilities, years):
    dates = sorted({row["date"] for row in rows})
    date_index = {date: index for index, date in enumerate(dates)}
    by_date_sum = np.zeros(len(dates))
    by_date_count = np.zeros(len(dates))
    for row_index, row in enumerate(rows):
        index = date_index[row["date"]]
        by_date_sum[index] += probabilities[row_index]
        by_date_count[index] += 1
    daily_probability = by_date_sum / by_date_count
    date_years = np.asarray([int(date[:4]) for date in dates])
    yearly_days = [
        float(daily_probability[date_years == year].sum()) for year in years
    ]
    return float(np.mean(yearly_days))


def percentile_interval(values):
    low, high = np.percentile(values, [2.5, 97.5])
    return [round(float(low), 3), round(float(high), 3)]


def expected_exceedances(model, rows, years, coefficients, sigma, temperature_delta):
    x = design_matrix(model, rows, temperature_delta)
    predictions = model["target_mean"] + model["target_scale"] * (x @ coefficients)
    probability = 1.0 - normal_cdf((THRESHOLD - predictions) / sigma)
    return exceedance_days_per_summer(rows, probability, years), predictions


def leave_one_summer_out_rmse(rows, years):
    errors = []
    for held_out_year in years:
        training = [row for row in rows if row["year"] != held_out_year]
        testing = [row for row in rows if row["year"] == held_out_year]
        model = fit_model(training)
        x = design_matrix(model, testing)
        prediction = model["target_mean"] + model["target_scale"] * (
            x @ model["posterior_mean"]
        )
        observed = np.asarray([row["ozon_8s_max"] for row in testing])
        errors.extend((observed - prediction).tolist())
    return float(np.sqrt(np.mean(np.square(errors))))


def build_output(input_path, output_path, bootstrap_replicates):
    rows, years = read_summer_data(input_path)
    full_model = fit_model(rows)
    rng = np.random.default_rng(SEED)
    posterior_coefficients, _ = draw_posterior(full_model, rng, POSTERIOR_DRAWS)
    posterior_k = temperature_effect(full_model, posterior_coefficients)

    year_groups = {
        year: [row for row in rows if row["year"] == year] for year in years
    }
    bootstrap_k = []
    bootstrap_baseline = []
    bootstrap_scenarios = {delta: {"ozone_change": [], "expected_days": [], "added_days": []}
                           for delta in (1, 2, 3)}

    for _ in range(bootstrap_replicates):
        sampled_years = rng.choice(years, size=len(years), replace=True)
        sample = [row for year in sampled_years for row in year_groups[int(year)]]
        model = fit_model(sample)
        coefficients, sigma = draw_posterior(model, rng)
        coefficients = coefficients[0]
        sigma = float(sigma[0])
        bootstrap_k.append(float(temperature_effect(model, coefficients)))
        baseline_days, baseline_predictions = expected_exceedances(
            model, rows, years, coefficients, sigma, 0
        )
        bootstrap_baseline.append(baseline_days)

        for delta in (1, 2, 3):
            scenario_days, scenario_predictions = expected_exceedances(
                model, rows, years, coefficients, sigma, delta
            )
            bootstrap_scenarios[delta]["expected_days"].append(scenario_days)
            bootstrap_scenarios[delta]["added_days"].append(
                scenario_days - baseline_days
            )
            bootstrap_scenarios[delta]["ozone_change"].append(
                float(np.mean(scenario_predictions - baseline_predictions))
            )

    posterior_k_interval = percentile_interval(posterior_k)
    bootstrap_k_interval = percentile_interval(bootstrap_k)
    baseline_days = float(np.median(bootstrap_baseline))

    raw_observed_by_year = []
    for year in years:
        year_rows = [row for row in rows if row["year"] == year]
        raw_observed_by_year.append(
            sum(row["ozon_8s_max"] > THRESHOLD for row in year_rows)
            / len(DISTRICTS)
        )
    observed_days = float(np.mean(raw_observed_by_year))

    scenarios = []
    for delta in (1, 2, 3):
        values = bootstrap_scenarios[delta]
        scenarios.append(
            {
                "warmingC": delta,
                "ozoneChangeUgM3": round(float(np.median(values["ozone_change"])), 3),
                "ozoneChangeBootstrap95": percentile_interval(values["ozone_change"]),
                "expectedExceedanceDaysPerSummer": round(
                    float(np.median(values["expected_days"])), 3
                ),
                "expectedExceedanceDaysBootstrap95": percentile_interval(
                    values["expected_days"]
                ),
                "additionalExceedanceDaysPerSummer": round(
                    float(np.median(values["added_days"])), 3
                ),
                "additionalExceedanceDaysBootstrap95": percentile_interval(
                    values["added_days"]
                ),
            }
        )

    output = {
        "metadata": {
            "model": "Bayesian quadratic-temperature regression; year-block bootstrap",
            "version": 1,
            "generatedAt": date.today().isoformat(),
            "source": "Open-Meteo Air Quality API, CAMS Europe model output; paired with ERA5 weather via Open-Meteo",
            "sourceType": "modelled_reanalysis_not_station_measurements",
            "period": {"startYear": years[0], "endYear": years[-1], "months": [6, 7, 8]},
            "districts": DISTRICTS,
            "excludedDistricts": EXCLUDED_DISTRICTS,
            "observationCount": len(rows),
            "summerCount": len(years),
            "bootstrapReplicates": bootstrap_replicates,
            "posteriorDraws": POSTERIOR_DRAWS,
            "outcome": "Daily maximum rolling 8-hour ozone concentration (µg/m³)",
            "temperatureVariable": "Daily maximum temperature (°C)",
            "thresholdUgM3": THRESHOLD,
            "thresholdNote": "Günlük en yüksek 8 saatlik değerler 100 µg/m³ ile karşılaştırılır. DSÖ'nün resmi kılavuzu tepe sezon göstergesi kullanır; bu nedenle bu çıktı bir aşım-günü senaryosudur, mevzuata uyum değerlendirmesi değildir.",
            "coverageNote": "Yalnızca kapsanan tüm yıllarda yaz verisi eksiksiz olan dört ilçe karşılaştırılır. Kartal'ın günlük serisi 2015 sonrasında eksik olduğu için dışarıda bırakılmıştır.",
            "uncertaintyNote": "Aralıklar Bayesyen katsayı/artık belirsizliğini ve tam yaz yıllarının yeniden örneklenmesini birleştirir. Bölgeler arası ortak model hataları ilçe aşım olasılıklarının bağımsız olmamasına yol açabilir.",
            "interpretationNote": "Sıcaklık kaydırılırken güneş ışınımı, nem, rüzgâr, yağış, azot dioksit, yıl eğilimi ve ilçe sabit tutulur. Bu koşullu bir ilişki senaryosudur; nedensel etki veya uzun vadeli iklim tahmini değildir.",
        },
        "temperatureEffect": {
            "unit": "µg/m³ ozone per 1°C",
            "estimate": round(float(np.median(posterior_k)), 3),
            "posteriorCredible95": posterior_k_interval,
            "bootstrap95": bootstrap_k_interval,
            "probabilityPositive": round(float(np.mean(posterior_k > 0)), 4),
        },
        "baseline": {
            "expectedExceedanceDaysPerSummer": round(baseline_days, 3),
            "bootstrap95": percentile_interval(bootstrap_baseline),
            "historicalModelledExceedanceDaysPerSummer": round(observed_days, 3),
        },
        "validation": {
            "method": "Leave-one-summer-year-out cross-validation",
            "ozoneRmseUgM3": round(leave_one_summer_out_rmse(rows, years), 3),
        },
        "scenarios": scenarios,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--bootstrap-replicates", type=int, default=BOOTSTRAP_REPLICATES
    )
    args = parser.parse_args()
    if args.bootstrap_replicates < 100:
        parser.error("--bootstrap-replicates must be at least 100")
    result = build_output(args.input, args.output, args.bootstrap_replicates)
    print(
        f"Created {args.output}: {result['metadata']['observationCount']} daily "
        f"records, k={result['temperatureEffect']['estimate']} µg/m³/°C"
    )


if __name__ == "__main__":
    main()
