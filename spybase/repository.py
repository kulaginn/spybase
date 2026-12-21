"""Поиск и выборки по базе (Рязанцев Д., FR-01 «Поиск с фильтрами», карточка, избранное)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from . import analytics


@dataclass
class AdFilter:
    q: str = ""
    country: str = ""
    niche: str = ""
    min_days: int = 0
    sort: str = "last_seen"      # last_seen | days_active | seen_count
    limit: int = 20
    offset: int = 0


_SORT_SQL = {
    "last_seen": "a.last_seen DESC",
    "days_active": "days_active(a.first_seen, a.last_seen) DESC",
    "seen_count": "a.seen_count DESC",
}

_BASE = """
SELECT a.id, a.source_id, v.handle AS advertiser, a.country, a.caption, a.cta, a.landing_url,
       a.landing_domain, a.niche_code, n.title AS niche_title, a.niche_score, a.group_key,
       a.first_seen, a.last_seen, a.seen_count
FROM ads a
JOIN advertisers v ON v.id = a.advertiser_id
JOIN niches n ON n.code = a.niche_code
"""


def _row(r: sqlite3.Row, today: datetime | None = None) -> dict[str, Any]:
    d = dict(r)
    d["days_active"] = analytics.days_active(d["first_seen"], d["last_seen"])
    d["is_active"] = analytics.is_active(d["last_seen"], today or datetime.now(timezone.utc))
    return d


_COUNT = """
SELECT count(*) FROM ads a
JOIN advertisers v ON v.id = a.advertiser_id
JOIN niches n ON n.code = a.niche_code
"""
_FILTERS = """
WHERE (:pattern IS NULL OR a.caption LIKE :pattern ESCAPE '!'
       OR v.handle LIKE :pattern ESCAPE '!' OR a.landing_domain LIKE :pattern ESCAPE '!')
  AND (:country IS NULL OR a.country = :country)
  AND (:niche IS NULL OR a.niche_code = :niche)
  AND (:days = 0 OR days_active(a.first_seen, a.last_seen) >= :days)
"""


def search(con: sqlite3.Connection, f: AdFilter) -> dict[str, Any]:
    """Общие условия для счётчика и страницы. Порядок при равных значениях задаёт id."""
    literal = f.q.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    params = {
        "pattern": f"%{literal}%" if f.q else None,
        "country": f.country.upper() or None,
        "niche": f.niche or None,
        "days": f.min_days,
        "size": f.limit,
        "start": f.offset,
    }
    order = _SORT_SQL.get(f.sort, _SORT_SQL["last_seen"])
    total = con.execute(_COUNT + _FILTERS, params).fetchone()[0]
    query = _BASE + _FILTERS + f" ORDER BY {order}, a.id LIMIT :size OFFSET :start"
    rows = con.execute(query, params).fetchall()
    return {"total": total, "items": [_row(r) for r in rows]}


def get_ad(con: sqlite3.Connection, ad_id: int) -> dict[str, Any] | None:
    """Карточка объявления + похожие объявления той же группы."""
    r = con.execute(_BASE + " WHERE a.id = ?", (ad_id,)).fetchone()
    if not r:
        return None
    ad = _row(r)
    similar = con.execute(
        _BASE + " WHERE a.group_key = ? AND a.id != ? ORDER BY a.last_seen DESC, a.id LIMIT 10",
        (ad["group_key"], ad_id),
    ).fetchall() if ad["group_key"] else []
    ad["similar"] = [_row(s) for s in similar]
    return ad


def stats(con: sqlite3.Connection) -> dict[str, Any]:
    by_country = con.execute("SELECT country, count(*) c FROM ads GROUP BY country ORDER BY c DESC, country").fetchall()
    by_niche = con.execute(
        "SELECT niche_code, count(*) c FROM ads GROUP BY niche_code ORDER BY c DESC, niche_code"
    ).fetchall()
    counts = con.execute("SELECT COUNT(*), COALESCE(SUM(seen_count),0) FROM ads").fetchone()
    return {
        "ads": counts[0],
        "observations": counts[1],
        "advertisers": con.execute("SELECT count(*) FROM advertisers").fetchone()[0],
        "by_country": {r[0]: r[1] for r in by_country},
        "by_niche": {r[0]: r[1] for r in by_niche},
    }


def user_id(con: sqlite3.Connection, login: str) -> int:
    con.execute("INSERT OR IGNORE INTO users (login) VALUES (?)", (login,))
    return int(con.execute("SELECT id FROM users WHERE login = ?", (login,)).fetchone()[0])


def add_favorite(con: sqlite3.Connection, login: str, ad_id: int) -> bool:
    """True — добавлено, False — уже было в избранном."""
    uid = user_id(con, login)
    cur = con.execute(
        "INSERT OR IGNORE INTO favorites (user_id, ad_id, added_at) VALUES (?, ?, datetime('now'))", (uid, ad_id)
    )
    con.commit()
    return cur.rowcount == 1


def remove_favorite(con: sqlite3.Connection, login: str, ad_id: int) -> bool:
    cur = con.execute(
        "DELETE FROM favorites WHERE user_id = (SELECT id FROM users WHERE login = ?) AND ad_id = ?",
        (login, ad_id),
    )
    con.commit()
    return cur.rowcount == 1


def favorites(con: sqlite3.Connection, login: str) -> list[dict[str, Any]]:
    rows = con.execute(
        _BASE + " JOIN favorites f ON f.ad_id = a.id"
        " JOIN users u ON u.id = f.user_id WHERE u.login = ? ORDER BY f.added_at DESC, a.id", (login,)
    ).fetchall()
    return [_row(r) for r in rows]


def import_summary(con: sqlite3.Connection) -> dict[str, int]:
    """Итоги всех завершённых запусков, без имён файлов и содержимого объявлений."""
    row = con.execute(
        "SELECT COUNT(*) AS runs, COALESCE(SUM(received),0) AS received, "
        "COALESCE(SUM(new_ads),0) AS new_ads, COALESCE(SUM(updated),0) AS updated, "
        "COALESCE(SUM(rejected),0) AS rejected FROM collect_log"
    ).fetchone()
    return dict(row)
