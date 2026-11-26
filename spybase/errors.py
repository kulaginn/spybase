"""Обработка исключительных ситуаций (Саргсян Л., решение 6).

Единый формат ошибки API: {"error": {"code": "...", "message": "..."}} + HTTP-статус.
Каталог кодов — docs/ERRORS.md.
"""

from __future__ import annotations

import re
from typing import Any

COUNTRIES = {"AR", "PL", "IT", "DE", "GB", "PE", "GT", "EC"}
SORTS = {"last_seen", "days_active", "seen_count"}
MAX_LIMIT = 100
MAX_QUERY = 100
LOGIN_RX = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")


class ApiError(Exception):
    """Ожидаемая ошибка: код из каталога, понятное сообщение и HTTP-статус."""

    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code, self.message, self.status = code, message, status

    def body(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message}}


def validate_search(q: str, country: str, niche: str, min_days: int, sort: str, limit: int, offset: int,
                    niches: set[str]) -> None:
    """Проверка параметров поиска до обращения к базе (E-101…E-106)."""
    if len(q) > MAX_QUERY:
        raise ApiError("E-101", f"Запрос длиннее {MAX_QUERY} символов")
    if country and country.upper() not in COUNTRIES:
        raise ApiError("E-102", f"Страна {country!r} не поддерживается: {', '.join(sorted(COUNTRIES))}")
    if niche and niche not in niches:
        raise ApiError("E-103", f"Неизвестная ниша {niche!r}")
    if not 0 <= min_days <= 365:
        raise ApiError("E-104", "Срок показа должен быть от 0 до 365 дней")
    if sort not in SORTS:
        raise ApiError("E-105", f"Сортировка: {', '.join(sorted(SORTS))}")
    if not 1 <= limit <= MAX_LIMIT or offset < 0:
        raise ApiError("E-106", f"limit от 1 до {MAX_LIMIT}, offset не меньше 0")


def validate_login(login: str) -> str:
    """Логин пользователя для избранного (E-201)."""
    login = (login or "").strip()
    if not LOGIN_RX.fullmatch(login):
        raise ApiError("E-201", "Логин: 3–32 символа, латиница, цифры, точка, дефис, подчёркивание", 401)
    return login


def not_found(what: str, ident: object) -> ApiError:
    return ApiError("E-404", f"{what} {ident} не найдено", 404)
