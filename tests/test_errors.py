"""Тесты обработки исключительных ситуаций (Саргсян Л.)."""

import pytest

from spybase.errors import ApiError, validate_login, validate_search

NICHES = {"gambling", "invest", "ecom", "nutra", "other"}
OK = {"q": "", "country": "", "niche": "", "min_days": 0, "sort": "last_seen", "limit": 20, "offset": 0}


def test_valid_params_pass():
    validate_search(**OK, niches=NICHES)


@pytest.mark.parametrize("kw, code", [
    ({"q": "x" * 101}, "E-101"),
    ({"country": "US"}, "E-102"),
    ({"niche": "cars"}, "E-103"),
    ({"min_days": -1}, "E-104"),
    ({"min_days": 400}, "E-104"),
    ({"sort": "random"}, "E-105"),
    ({"limit": 0}, "E-106"),
    ({"limit": 1000}, "E-106"),
    ({"offset": -5}, "E-106"),
])
def test_invalid_params(kw, code):
    with pytest.raises(ApiError) as e:
        validate_search(**{**OK, **kw}, niches=NICHES)
    assert e.value.code == code and e.value.status == 400


@pytest.mark.parametrize("login", ["", "ab", "<script>", "a" * 40, "drop table;"])
def test_bad_login(login):
    with pytest.raises(ApiError) as e:
        validate_login(login)
    assert e.value.code == "E-201" and e.value.status == 401


def test_good_login():
    assert validate_login("  demo_user ") == "demo_user"
