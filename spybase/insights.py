"""Описательная статистика выгрузки SpyBase без сетевых обращений."""
from collections import Counter


def distribution(rows, field):
    """Частоты по непустому полю с устойчивым порядком при равенстве."""
    counts = Counter(row[field] for row in rows if row.get(field))
    return dict(sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])))


def validate(rows):
    required = ("country", "brand", "domain", "cta", "description_ru")
    for number, row in enumerate(rows, 1):
        for key in required:
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Строка {number}: нет поля {key}")


def shares(rows, field):
    counts = distribution(rows, field)
    total = sum(counts.values())
    return {k: round(v * 100 / total, 2) for k, v in counts.items()}


def markets(rows):
    result = {}
    for row in rows:
        result.setdefault(row["brand"], set()).add(row["country"])
    return {k: sorted(v) for k, v in sorted(result.items())}


def international(rows):
    return {k: v for k, v in markets(rows).items() if len(v) > 1}


def button_report(rows):
    return {k: distribution([r for r in rows if r["country"] == k], "cta") for k in distribution(rows, "country")}


def shared_domains(rows):
    return {k: n for k, n in distribution(rows, "domain").items() if n > 1}


def local_variants(rows):
    counts = Counter((r["country"], r["brand"]) for r in rows)
    return [{"country": k[0], "brand": k[1], "cards": n} for k, n in sorted(counts.items()) if n > 1]


def repeats(rows):
    values = [r["count"] for r in rows]
    if any(not isinstance(n, int) or isinstance(n, bool) or n < 1 for n in values):
        raise ValueError("Нужно положительное целое число обнаружений")
    return sum(values) - len(values)


def reconcile(log):
    keys = ("new_ads", "updated", "rejected")
    return all(log[k] >= 0 for k in keys) and sum(log[k] for k in keys) == log["received"]


def select_country(rows, country):
    if not country:
        return list(rows)
    return [r for r in rows if r["country"] == country.strip().upper()]


def report(rows):
    validate(rows)
    return {
        "cards": len(rows),
        "country": distribution(rows, "country"),
        "country_pct": shares(rows, "country"),
        "brands": distribution(rows, "brand"),
        "multi_country": international(rows),
        "buttons": button_report(rows),
        "shared_domains": shared_domains(rows),
        "variants": local_variants(rows),
    }
