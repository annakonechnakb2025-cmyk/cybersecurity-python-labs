import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from labs.lab05.analysis import build_summary, clean_data, group_summary
from labs.lab05.parsing import parse_page
from shared.student import VARIANT_NUMBER

THRESHOLD = 400


def load_data(input_dir):
    # Читає дві сторінки у визначеному порядку
    records = []

    for filename in ("page_1.html", "page_2.html"):
        path = input_dir / filename

        try:
            html = path.read_text(encoding="utf-8")
        except UnicodeError as error:
            raise ValueError(f"{path}: invalid UTF-8") from error

        records.extend(parse_page(html, path.name))

    return pd.DataFrame(records)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Cultural events analyzer")

    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)

    args = parser.parse_args(argv)

    if type(VARIANT_NUMBER) is not int or VARIANT_NUMBER != 13:
        print("Error: invalid variant number", file=sys.stderr)
        return 1

    try:
        output_dir = args.output_dir

        if output_dir.exists() and (
            not output_dir.is_dir() or any(output_dir.iterdir())
        ):
            raise ValueError(f"{output_dir}: output must be a new or empty directory")

        raw = load_data(args.input_dir)

        clean, rejected, quality = clean_data(raw)

        groups = group_summary(clean, THRESHOLD)

        summary = build_summary(clean, quality, VARIANT_NUMBER, THRESHOLD)

        json_text = json.dumps(
            summary,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )

    except (OSError, ValueError) as error:
        print(f"Error: {args.input_dir}: {error}", file=sys.stderr)
        return 1

    try:
        output_dir.mkdir(parents=True, exist_ok=True)

        clean.to_csv(
            output_dir / "clean.csv",
            index=False,
            encoding="utf-8",
            date_format="%Y-%m-%d",
        )

        rejected.to_csv(
            output_dir / "rejected.csv",
            index=False,
            encoding="utf-8",
        )

        groups.to_csv(
            output_dir / "group_summary.csv",
            index=False,
            encoding="utf-8",
        )

        (output_dir / "summary.json").write_text(
            json_text + "\n",
            encoding="utf-8",
        )

    except (OSError, ValueError) as error:
        print(
            f"Error: incomplete results in {output_dir}: {error}",
            file=sys.stderr,
        )
        return 1

    print(f"Success: results saved to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
