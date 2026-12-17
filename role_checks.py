"""Выборочная проверка двух модулей без pytest. Запуск из каталога SpyBase."""
import ast
import runpy
from pathlib import Path

from spybase import classifier, errors


def examples(name: str, func: str) -> list:
    raw = Path("tests", name).read_text(encoding="utf-8")
    raw = raw.replace('"x" * 101', repr("x" * 101)).replace('"a" * 40', repr("a" * 40))
    tree = ast.parse(raw)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == func)
    decorator = node.decorator_list[0]
    assert isinstance(decorator, ast.Call)
    return ast.literal_eval(decorator.args[1])


for text, domain, expected in examples("test_classifier.py", "test_classify"):
    code, score = classifier.classify(text, domain)
    assert code == expected and 0 < score <= 1
    print("Классификация:", text[:20], code)
for text in ("", "mi gato bailando en la cocina", "Learn the alphabet with us"):
    assert classifier.classify(text)[0] == "other"
print("Три нейтральных примера: other")
analytics = runpy.run_path("tests/test_analytics.py")
for name in ("test_days_active", "test_is_active", "test_same_offer_different_bonus_same_group", "test_jaccard"):
    analytics[name]()
    print(name, "OK")
base = dict(q="", country="", niche="", min_days=0, sort="last_seen", limit=20, offset=0)
niches = {"ecom", "nutra", "invest", "gambling", "other"}
errors.validate_search(**base, niches=niches)
for kw, err in examples("test_errors.py", "test_invalid_params"):
    try:
        errors.validate_search(**{**base, **kw}, niches=niches)
    except errors.ApiError as ex:
        assert ex.code == err and ex.status == 400
        print("Проверка поиска:", list(kw)[0], err)
    else:
        raise AssertionError(kw)
for login in examples("test_errors.py", "test_bad_login"):
    try:
        errors.validate_login(login)
    except errors.ApiError as ex:
        assert ex.status == 401 and ex.code == "E-201"
    else:
        raise AssertionError("Принято некорректное имя")
assert errors.validate_login("  demo_user ") == "demo_user"
print("Отклонены 5 некорректных имён. Корректное имя принято.")
