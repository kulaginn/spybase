"""Граничные случаи для правил классификации и сравнения объявлений."""

from datetime import datetime, timezone

from spybase import analytics, classifier


def test_minimum_score_is_inclusive():
    assert classifier.classify("Rabatt") == ("other", 0.0)
    assert classifier.classify("Black Friday") == ("ecom", 1.0)


def test_fourth_repeat_does_not_increase_score():
    assert classifier.scores("shop shop shop") == {"ecom": 3}
    assert classifier.scores("shop shop shop shop") == {"ecom": 3}


def test_mixed_categories_use_share_of_total():
    # 2 балла за Black Friday и 2,5 за bitcoin.
    assert classifier.classify("Black Friday bitcoin") == ("invest", 0.56)


def test_equal_instants_with_different_offsets():
    assert analytics.days_active("2026-12-01T22:00:00Z", "2026-12-02T01:00:00+03:00") == 1


def test_full_day_boundary():
    start = "2026-12-01T12:00:00Z"
    assert analytics.days_active(start, "2026-12-02T11:59:59Z") == 1
    assert analytics.days_active(start, "2026-12-02T12:00:00Z") == 2


def test_three_day_activity_boundary():
    now = datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
    assert analytics.is_active("2026-12-14T12:00:01Z", now)
    assert not analytics.is_active("2026-12-14T12:00:00Z", now)


def test_jaccard_ignores_duplicates_and_order():
    a, b = "bitcoin trading trading", "market trading bitcoin"
    assert analytics.jaccard(a, b) == analytics.jaccard(b, a) == 2 / 3


def test_no_features_no_group():
    assert analytics.group_key("100 200", "") == ""
    assert analytics.jaccard("", "") == 0.0


def test_black_friday_is_case_insensitive():
    for phrase in ("BLACK FRIDAY", "black friday", "Black Friday"):
        assert classifier.scores(phrase) == {"ecom": 2}
        assert classifier.classify(phrase) == ("ecom", 1.0)
