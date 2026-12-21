"""Описательная статистика выгрузки SpyBase без сетевых обращений."""
from collections import Counter


def distribution(rows, field):
    """Частоты по непустому полю с устойчивым порядком при равенстве."""
    counts = Counter(row[field] for row in rows if row.get(field))
    return dict(sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])))
