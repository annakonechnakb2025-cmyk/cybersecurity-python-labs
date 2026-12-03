import numpy as np
import pandas as pd
import pytest

from labs.lab05.analysis import (
    build_summary,
    clean_data,
    correlation,
    group_summary,
    numpy_summary,
)
from labs.lab05.parsing import parse_page


def make_record(record_id, x, y):
    return {
        "source_file": "page_1.html",
        "card_index": 1,
        "record_id": record_id,
        "observed_at": "2026-10-19",
        "group": "group-1",
        "x": x,
        "y": y,
    }


def test_parse_page():
    html = """
    <article class="measurement" data-id="outside"></article>
    <main id="measurements">
      <article class="measurement" data-id="demo">
        <time datetime="2026-10-19">Дата</time>
        <span class="group">group-1</span>
        <span class="x">0</span>
        <span class="y"> 12,5 </span>
      </article>
    </main>
    """

    records = parse_page(html, "page_1.html")

    assert records == [make_record("demo", "0", "12,5")]


def test_clean_data():
    raw = pd.DataFrame(
        [
            make_record("A", "0", "12,5"),
            make_record("B", "2", "—"),
            make_record("C", "3", "abc"),
        ]
    )

    clean, rejected, quality = clean_data(raw)

    assert clean["record_id"].tolist() == ["A", "B"]
    assert clean.iloc[0]["x"] == 0
    assert clean.iloc[0]["y"] == pytest.approx(12.5)
    assert pd.isna(clean.iloc[1]["y"])

    assert rejected.iloc[0]["record_id"] == "C"
    assert rejected.iloc[0]["reason"] == "Invalid y"

    assert quality["rejected_count"] == 1
    assert quality["missing_y_count"] == 1


def test_duplicates():
    raw = pd.DataFrame(
        [
            make_record("A", "1", "abc"),
            make_record("A", "2", "20"),
            make_record("A", "3", "30"),
        ]
    )

    clean, rejected, quality = clean_data(raw)

    assert len(clean) == 1
    assert clean.iloc[0]["y"] == 20
    assert len(rejected) == 1
    assert quality["duplicate_count"] == 1


def test_control_example():
    raw = pd.DataFrame(
        [
            make_record("A", "1", "10"),
            make_record("B", "2", ""),
            make_record("C", "3", "30"),
        ]
    )

    clean, _, quality = clean_data(raw)

    groups = group_summary(clean, 30)
    row = groups.iloc[0]

    assert row["rows"] == 3
    assert row["known_y"] == 2
    assert row["missing_y"] == 1
    assert row["mean_y"] == pytest.approx(20)
    assert row["median_y"] == pytest.approx(20)
    assert row["above_count"] == 1

    summary = build_summary(clean, quality, 13, 30)

    assert summary["numpy_summary"]["mean_y"] == pytest.approx(20)
    assert summary["numpy_summary"]["std_y"] == pytest.approx(10)

    expected = {
        "pairs": 2,
        "r": None,
        "status": "insufficient_data",
    }

    assert summary["correlation"]["overall"] == expected
    assert summary["correlation"]["by_group"]["group-1"] == expected


def test_negative_correlation():
    data = pd.DataFrame(
        {
            "x": [1, 2, 3],
            "y": [3, 2, 1],
        }
    )

    result = correlation(data)

    assert result["pairs"] == 3
    assert result["r"] == pytest.approx(-1)
    assert result["status"] == "ok"


def test_constant_input():
    data = pd.DataFrame(
        {
            "x": [100, 100, 100],
            "y": [10, 20, 30],
        }
    )

    assert correlation(data) == {
        "pairs": 3,
        "r": None,
        "status": "constant_input",
    }


def test_all_y_missing():
    raw = pd.DataFrame(
        [
            make_record("A", "0", "—"),
        ]
    )

    clean, _, quality = clean_data(raw)

    summary = build_summary(clean, quality, 13, 400)

    assert summary["numpy_summary"] == {
        "mean_y": None,
        "std_y": None,
    }

    assert summary["correlation"]["overall"]["status"] == "insufficient_data"

    group = group_summary(clean, 400).iloc[0]

    assert group["known_y"] == 0
    assert group["above_count"] == 0
    assert pd.isna(group["mean_y"])
    assert pd.isna(group["median_y"])


def test_numpy_example():
    values = np.array([2.0, 4.0, 6.0, 8.0])

    result = numpy_summary(pd.DataFrame({"y": values}))

    assert result["mean_y"] == pytest.approx(5.0)
    assert result["std_y"] == pytest.approx(2.23606797749979)
