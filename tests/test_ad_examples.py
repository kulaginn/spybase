import json
import re
from pathlib import Path


def test_public_example_contract():
    rows = json.loads(Path("data/ad_examples.json").read_text(encoding="utf-8"))
    assert rows
    for row in rows:
        assert set(row) == {"brand", "country", "description_ru", "cta", "domain"}
        assert re.fullmatch("[A-Z]{2}", row["country"])
        assert re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", row["domain"])
        for value in row.values():
            assert value.strip()
            assert not any(token in value.lower() for token in ("@", "://", "utm_", "ttclid=", "gclid="))
