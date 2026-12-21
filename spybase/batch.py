"""python -m spybase.batch data/demo_ads.json --batch sample-1 --db example.db"""

import argparse
from contextlib import closing

from . import collector, db


def main() -> None:
    parser = argparse.ArgumentParser(description="Загрузка именованной партии SpyBase")
    parser.add_argument("path")
    parser.add_argument("--db", required=True)
    parser.add_argument("--batch", required=True)
    parser.add_argument("--source", default="demo")
    args = parser.parse_args()
    with closing(db.connect(args.db)) as con:
        report = collector.collect_batch(con, collector.load_json(args.path), args.batch, args.source)
        print(report if report is not None else "Партия уже учтена. Счётчики сохранены.")


if __name__ == "__main__":
    main()
