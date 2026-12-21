import json
import sys

import pytest

from spybase import batch


def test_batch_cli(monkeypatch, tmp_path, capsys):
    args = ["batch", "data/demo_ads.json", "--db", str(tmp_path / "run.db"), "--batch", "day", "--json"]
    monkeypatch.setattr(sys, "argv", args)
    batch.main()
    first = json.loads(capsys.readouterr().out)
    assert first["received"] == 87 and not first["skipped"]
    batch.main()
    assert json.loads(capsys.readouterr().out)["skipped"]


def test_invalid_input_does_not_create_database(tmp_path, monkeypatch):
    file = tmp_path / "broken.json"
    file.write_text("{", encoding="utf-8")
    target = tmp_path / "run.db"
    monkeypatch.setattr(sys, "argv", ["batch", str(file), "--db", str(target), "--batch", "day"])
    with pytest.raises(SystemExit) as exc:
        batch.main()
    assert exc.value.code == 2 and not target.exists()
