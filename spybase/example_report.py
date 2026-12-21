"""python -m spybase.example_report data/ad_examples.json"""
import argparse
import json
from pathlib import Path

from . import insights


def main():
    parser = argparse.ArgumentParser(description="Сводка по примерам рекламы")
    parser.add_argument("file", type=Path)
    parser.add_argument("--country")
    args = parser.parse_args()
    try:
        rows = json.loads(args.file.read_text(encoding="utf-8-sig"))
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError("Ожидается список карточек")
        insights.validate(rows)
        selected = insights.select_country(rows, args.country)
        if args.country and not selected:
            raise ValueError("Нет данных по указанной стране")
        print(json.dumps(insights.report(selected), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
