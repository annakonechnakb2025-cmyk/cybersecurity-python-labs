from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

GROUPS = ["group-1", "group-2", "group-3", "group-4"]


def parse_date(value):
    # Перевіряє календарну дату та точний формат
    try:
        result = date.fromisoformat(value)
    except ValueError:
        return None

    return result if result.isoformat() == value else None


def clean_data(raw):
    # Очищає записи та обчислює показники якості
    data = raw.copy()

    for column in ["record_id", "group", "x", "y"]:
        data[column] = data[column].str.strip()

    dates = data["observed_at"].map(parse_date)
    missing_y = data["y"].isin(["", "—"])

    x = pd.to_numeric(data["x"].str.replace(",", "."), errors="coerce")
    y = pd.to_numeric(data["y"].str.replace(",", "."), errors="coerce")

    reason = pd.Series("", index=data.index)

    checks = [
        (data["record_id"].eq(""), "Missing record_id"),
        (dates.isna(), "Invalid observed_at"),
        (~data["group"].isin(GROUPS), "Invalid group"),
        (~np.isfinite(x) | (x < 0), "Invalid x"),
        (~missing_y & (~np.isfinite(y) | (y < 0)), "Invalid y"),
    ]

    for mask, message in checks:
        reason.loc[reason.eq("") & mask] = message

    rejected = raw.loc[reason.ne("")].copy()
    rejected["reason"] = reason.loc[rejected.index]

    valid = data.loc[reason.eq("")].copy()
    valid["observed_at"] = dates.loc[valid.index]
    valid["x"] = x.loc[valid.index]
    valid["y"] = y.loc[valid.index]

    clean = valid.drop_duplicates(subset="record_id", keep="first").copy()

    quality = {
        "raw_count": len(raw),
        "rejected_count": len(rejected),
        "duplicate_count": len(valid) - len(clean),
        "clean_count": len(clean),
        "missing_y_count": int(clean["y"].isna().sum()),
    }

    if len(raw) != len(rejected) + quality["duplicate_count"] + len(clean):
        raise ValueError("Invalid quality counts")

    if clean.empty:
        raise ValueError("No valid records after cleaning")

    return clean, rejected, quality


def group_summary(clean, threshold):
    # Створює статистику для кожної групи
    data = clean.copy()

    data["above"] = data["y"].notna() & (data["y"] >= threshold)

    summary = data.groupby("group", sort=True).agg(
        rows=("y", "size"),
        known_y=("y", "count"),
        mean_y=("y", "mean"),
        median_y=("y", "median"),
        above_count=("above", "sum"),
    )

    summary["missing_y"] = summary["rows"] - summary["known_y"]

    columns = [
        "group",
        "rows",
        "known_y",
        "missing_y",
        "mean_y",
        "median_y",
        "above_count",
    ]

    return summary.reset_index()[columns]


def numpy_summary(clean):
    # Обчислює середнє та стандартне відхилення
    values = clean.loc[clean["y"].notna(), "y"].to_numpy(dtype=float)

    if values.size == 0:
        return {"mean_y": None, "std_y": None}

    if not np.isfinite(values).all():
        raise ValueError("Non-finite y values")

    mean_y = float(np.mean(values))
    std_y = float(np.std(values, ddof=0))

    if not np.isfinite(mean_y) or not np.isfinite(std_y):
        raise ValueError("Invalid NumPy result")

    return {
        "mean_y": mean_y,
        "std_y": std_y,
    }


def correlation(data):
    # Обчислює кореляцію Пірсона для повних пар
    pairs = data.loc[data["x"].notna() & data["y"].notna(), ["x", "y"]]

    count = len(pairs)

    if count < 3:
        return {
            "pairs": count,
            "r": None,
            "status": "insufficient_data",
        }

    if pairs["x"].nunique() == 1 or pairs["y"].nunique() == 1:
        return {
            "pairs": count,
            "r": None,
            "status": "constant_input",
        }

    result = pearsonr(
        pairs["x"].to_numpy(),
        pairs["y"].to_numpy(),
    )

    r = float(result.statistic)

    if not np.isfinite(r):
        raise ValueError("Invalid Pearson correlation result")

    return {
        "pairs": count,
        "r": r,
        "status": "ok",
    }


def build_summary(clean, quality, variant, threshold):
    # Формує підсумковий звіт
    return {
        "variant": variant,
        "threshold": threshold,
        "quality": quality,
        "numpy_summary": numpy_summary(clean),
        "correlation": {
            "overall": correlation(clean),
            "by_group": {
                name: correlation(group)
                for name, group in clean.groupby("group", sort=True)
            },
        },
    }
