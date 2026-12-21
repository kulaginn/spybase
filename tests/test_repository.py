"""Тесты поиска и избранного (Рязанцев Д.)."""

from spybase import repository as r


def test_search_filters(filled):
    res = r.search(filled, r.AdFilter(country="PL"))
    assert res["total"] > 0
    assert all(a["country"] == "PL" for a in res["items"])


def test_search_text_and_niche(filled):
    res = r.search(filled, r.AdFilter(niche="gambling", limit=100))
    assert res["total"] > 0 and all(a["niche_code"] == "gambling" for a in res["items"])
    assert r.search(filled, r.AdFilter(q="kasyno"))["total"] > 0


def test_search_is_injection_safe(filled):
    res = r.search(filled, r.AdFilter(q="' OR 1=1 --"))
    assert res["total"] == 0
    assert filled.execute("SELECT count(*) FROM ads").fetchone()[0] > 0


def test_sort_and_paging(filled):
    a = r.search(filled, r.AdFilter(sort="days_active", limit=5))
    days = [x["days_active"] for x in a["items"]]
    assert days == sorted(days, reverse=True)
    b = r.search(filled, r.AdFilter(sort="days_active", limit=5, offset=5))
    assert {x["id"] for x in a["items"]}.isdisjoint({x["id"] for x in b["items"]})


def test_card_and_favorites(filled):
    ad_id = r.search(filled, r.AdFilter(limit=1))["items"][0]["id"]
    card = r.get_ad(filled, ad_id)
    assert card and "similar" in card
    assert r.get_ad(filled, 10**9) is None
    assert r.add_favorite(filled, "demo_user", ad_id) is True
    assert r.add_favorite(filled, "demo_user", ad_id) is False      # повторное добавление
    assert [a["id"] for a in r.favorites(filled, "demo_user")] == [ad_id]
    assert r.remove_favorite(filled, "demo_user", ad_id) is True
    assert r.favorites(filled, "demo_user") == []


def test_duration_filter_matches_cards(filled):
    items = r.search(filled, r.AdFilter(limit=100))["items"]
    for days in (0, 1, 2, 5, 15, 365):
        result = r.search(filled, r.AdFilter(min_days=days, limit=100))
        expected = [ad for ad in items if ad["days_active"] >= days]
        assert result["total"] == len(expected)
        assert result["items"] == expected


def test_read_favorites_does_not_lock_database(filled):
    assert r.favorites(filled, "reader") == []
    assert not filled.in_transaction


def test_literal_search(filled):
    filled.execute("UPDATE ads SET caption='Save 50%!_today' WHERE id=1")
    for fragment in ("50%!_", "!_today", "%!_today"):
        result = r.search(filled, r.AdFilter(q=fragment))
        assert result["total"] == 1 and result["items"][0]["id"] == 1
    assert not r.search(filled, r.AdFilter(q="Sav_ 50"))["total"]


def test_delete_without_account(filled):
    assert not r.remove_favorite(filled, "absent", 1)
    assert not filled.execute("SELECT id FROM users WHERE login='absent'").fetchone()


def test_observations_and_cards(filled):
    report = r.stats(filled)
    assert report["ads"] == 38
    assert report["observations"] == 84
    assert sum(report["by_country"].values()) == sum(report["by_niche"].values()) == report["ads"]


def test_country_pages_are_stable(filled):
    filled.execute("UPDATE ads SET last_seen='2026-12-01T00:00:00+00:00' WHERE country='PL'")
    first = r.search(filled, r.AdFilter(country="PL", limit=2))
    second = r.search(filled, r.AdFilter(country="PL", limit=2, offset=2))
    ids = [row["id"] for row in first["items"] + second["items"]]
    assert first["total"] == second["total"] == 4
    assert ids == sorted(set(ids)) and len(ids) == 4
