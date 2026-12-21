"""Сборщик SpyBase (Рязанцев Д., компонент «Сбор данных»).

В учебном прототипе источник — JSON-файл с демо-объявлениями (data/demo_ads.json).
Реальный источник подключается через тот же интерфейс: любой итерируемый набор словарей.
Инвариант архитектуры: в базу попадает только платная реклама (is_ad = true).
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import analytics, classifier
from .models import CollectReport, NormalizedAd

_TRACKING = re.compile(r"^(?:utm_|(?:ttclid|fbclid|gclid)(?:=|$))", re.I)


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def clean_url(url: str) -> tuple[str, str]:
    """Убирает метки трекинга из ссылки, возвращает (чистая ссылка, домен)."""
    url = (url or "").strip()
    if not url:
        return "", ""
    parts = urlsplit(url if "://" in url else "https://" + url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("некорректная ссылка")
    query = "&".join(p for p in parts.query.split("&") if p and not _TRACKING.match(p))
    domain = (parts.hostname or "").removeprefix("www.")
    clean = f"{parts.scheme}://{parts.netloc}{parts.path}" + (f"?{query}" if query else "")
    return clean, domain


def normalize(raw: dict[str, Any]) -> NormalizedAd:
    """Приводит сырое объявление к единому виду. ValueError — объявление отбрасывается."""
    if raw.get("is_ad") is not True:
        raise ValueError("не реклама (органический ролик)")
    identifier = raw.get("id")
    if isinstance(identifier, bool) or not isinstance(identifier, (int, str)):
        raise ValueError("неверный идентификатор")
    source_id = str(identifier).strip()
    advertiser = str(raw.get("advertiser") or "").strip().lstrip("@").lower()
    country = str(raw.get("country") or "").strip().upper()
    if not source_id:
        raise ValueError("нет идентификатора")
    if not advertiser:
        raise ValueError("нет рекламодателя")
    if not re.fullmatch(r"[A-Z]{2}", country):
        raise ValueError(f"неверный код страны: {country!r}")
    caption = " ".join(str(raw.get("caption") or "").split())[:2000]
    landing_url, domain = clean_url(str(raw.get("landing") or ""))
    stamp = str(raw.get("seen_at") or now_iso())
    try:
        moment = datetime.fromisoformat(stamp.removesuffix("Z") + ("+00:00" if stamp.endswith("Z") else ""))
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        seen_at = moment.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError) as exc:
        raise ValueError("неверная дата наблюдения") from exc
    return NormalizedAd(
        source_id=source_id,
        advertiser=advertiser,
        country=country,
        caption=caption,
        cta=str(raw.get("cta") or "").strip()[:60],
        landing_url=landing_url,
        landing_domain=domain,
        seen_at=seen_at,
    )


def _advertiser_id(con: sqlite3.Connection, handle: str) -> int:
    con.execute("INSERT OR IGNORE INTO advertisers (handle, name) VALUES (?, ?)", (handle, handle))
    row = con.execute("SELECT id FROM advertisers WHERE handle = ?", (handle,)).fetchone()
    return int(row["id"])


def save(con: sqlite3.Connection, ad: NormalizedAd) -> bool:
    """Сохраняет объявление. True — новое, False — уже было (обновлён срок показа)."""
    old = con.execute("SELECT id FROM ads WHERE source_id = ?", (ad.source_id,)).fetchone()
    if old:
        con.execute(
            "UPDATE ads SET first_seen = min(first_seen, ?), last_seen = max(last_seen, ?), "
            "seen_count = seen_count + 1 WHERE id = ?",
            (ad.seen_at, ad.seen_at, old["id"]),
        )
        return False
    niche, score = classifier.classify(ad.caption, ad.landing_domain)
    con.execute(
        """INSERT INTO ads (source_id, advertiser_id, country, caption, cta, landing_url, landing_domain,
                            niche_code, niche_score, group_key, first_seen, last_seen)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            ad.source_id,
            _advertiser_id(con, ad.advertiser),
            ad.country,
            ad.caption,
            ad.cta,
            ad.landing_url,
            ad.landing_domain,
            niche,
            score,
            analytics.group_key(ad.caption, ad.landing_domain),
            ad.seen_at,
            ad.seen_at,
        ),
    )
    return True


def _collect(con: sqlite3.Connection, items: Iterable[dict[str, Any]], source: str = "demo") -> CollectReport:
    """Один прогон сбора: нормализация → сохранение → запись в журнал сбора."""
    rep = CollectReport(source=source)
    started = now_iso()
    for raw in items:
        rep.received += 1
        if not isinstance(raw, dict):
            rep.rejected += 1
            rep.reasons.append("ожидается объект объявления")
            continue
        try:
            ad = normalize(raw)
        except ValueError as ex:
            rep.rejected += 1
            rep.reasons.append(f"{raw.get('id', '?')}: {ex}")
            continue
        if save(con, ad):
            rep.new_ads += 1
        else:
            rep.updated += 1
    con.execute(
        "INSERT INTO collect_log (started_at, source, received, new_ads, updated, rejected) VALUES (?,?,?,?,?,?)",
        (started, source, rep.received, rep.new_ads, rep.updated, rep.rejected),
    )
    return rep


def load_json(path: str | Path) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("ожидается JSON-массив объявлений")
    return data


def collect(con: sqlite3.Connection, items: Iterable[dict[str, Any]], source: str = "demo") -> CollectReport:
    """Совместимость со сборщиками без идентификатора партии."""
    with con:
        return _collect(con, items, source)


def collect_batch(
    con: sqlite3.Connection, items: list[dict[str, Any]], batch_id: str, source: str = "demo"
) -> CollectReport | None:
    """Идентификатор уникален для источника. None означает уже обработанную партию."""
    from hashlib import sha256

    if not source.strip() or source != source.strip():
        raise ValueError("Укажите источник без пробелов по краям")
    if not batch_id.strip() or batch_id != batch_id.strip():
        raise ValueError("Укажите идентификатор партии без пробелов по краям")
    payload = json.dumps(items, sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = sha256(payload.encode()).hexdigest()
    with con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS import_batches (source TEXT NOT NULL, "
            "batch_id TEXT NOT NULL, digest TEXT NOT NULL, PRIMARY KEY(source, batch_id))"
        )
        added = con.execute(
            "INSERT INTO import_batches(source,batch_id,digest) VALUES (?,?,?) "
            "ON CONFLICT(source,batch_id) DO NOTHING", (source, batch_id, digest)
        )
        if not added.rowcount:
            row = con.execute(
                "SELECT digest FROM import_batches WHERE source=? AND batch_id=?", (source, batch_id)
            ).fetchone()
            if row[0] != digest:
                raise ValueError("Под этим номером партии уже загружены другие данные")
            return None
        return _collect(con, items, source)
