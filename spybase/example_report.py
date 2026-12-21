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
    rows = json.loads(args.file.read_text(encoding="utf-8-sig"))
    print(json.dumps(insights.report(insights.select_country(rows, args.country)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
