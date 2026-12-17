"""Локальная проверка исходников без импорта приложения."""
import ast
import re
from pathlib import Path

files = sorted(Path("spybase").glob("*.py")) + sorted(Path("tests").glob("*.py"))
files += [Path("static_review.py"), Path("check_demo.py"), Path("role_checks.py")]
for path in files:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            raise ValueError(f"{path}:{node.lineno} требуется анализ вызова")
print(f"Разбор AST: {len(files)} файлов Python. Прямых вызовов eval или exec нет.")
js = Path("web/app.js").read_text(encoding="utf-8")
html = Path("web/index.html").read_text(encoding="utf-8")
ids = re.findall(r'id="([\w-]+)"', html)
refs = set(re.findall(r'\$\("#([\w-]+)"\)', js))
if len(ids) != len(set(ids)) or refs.difference(ids):
    raise ValueError(f"Проверить идентификаторы: {refs.difference(ids)}")
if re.search(r"\.innerHTML\s*=", js):
    raise ValueError("Проверить вывод HTML")
print(f"Проверено ссылок на элементы: {len(refs)}. Дублей id и присваиваний innerHTML нет.")
