"""기능 ID 검사 — notes/FEATURE_MAP.md와 테스트가 어긋나는 곳을 찾는다.

test_2_ids.py(catalog) · test_3_ids.py(reservations)가 함께 쓴다.
"""

import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP = APP / "notes" / "FEATURE_MAP.md"
ID = re.compile(r"F-[A-Z]+-\d{3}")
ENTRY = re.compile(r"([A-Z]+\d*) → ([\w.]+)")


def rows(text):
    """머리글 첫 칸이 「기능 ID」인 표의 행: [(ID, 기능, 코드, 테스트, 검증 기준 번호)]."""
    found, inside = [], False
    for line in text.splitlines():
        if not line.startswith("|"):
            inside = False
            continue
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if cells[0] == "기능 ID":
            inside = True
        elif inside and not set(cells[0]) <= set("-: "):
            found.append(tuple(cells))
    return found


def test_comments(path):
    """{"클래스.테스트 이름": 바로 위 「# 기능:」 주석의 기능 이름(없으면 None)}."""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    found = {}
    for cls in (node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)):
        for func in cls.body:
            if isinstance(func, ast.FunctionDef) and func.name.startswith("test_"):
                first = min([func.lineno, *(d.lineno for d in func.decorator_list)])
                match = re.match(r"\s*#\s*기능:\s*(.+?)\s*$", lines[first - 2])
                found[f"{cls.name}.{func.name}"] = match.group(1) if match else None
    return found


def problems(app_name, text=None):
    """어긋나는 곳의 목록(없으면 빈 목록). ID 형식 · 중복은 모든 행, 테스트는 app_name 앱의 것만 본다."""
    table = rows(MAP.read_text(encoding="utf-8") if text is None else text)
    if not table:
        return ["매핑 표에 행이 없다(머리글 첫 칸은 「기능 ID」)"]

    errors, seen, listed = [], set(), set()
    for row in table:
        if len(row) != 5:
            errors.append(f"{row[0]}: 칸이 5개가 아니다({len(row)}개)")
            continue
        feature_id, feature, _, tests, numbers = row
        if not ID.fullmatch(feature_id):
            errors.append(f"{feature_id}: ID 형식이 F-영문대문자-세 자리 숫자가 아니다")
        if feature_id in seen:
            errors.append(f"{feature_id}: ID가 중복된다")
        seen.add(feature_id)

        for entry in filter(None, (part.strip().strip("`") for part in tests.split(" · "))):
            match = ENTRY.fullmatch(entry)
            if not match:
                errors.append(f"{feature_id}: 테스트 칸은 「번호 → 라벨」 꼴이어야 한다: {entry}")
                continue
            number, label = match.groups()
            if not label.startswith(f"{app_name}.tests."):
                if not label.startswith(("catalog.tests.", "reservations.tests.")):
                    errors.append(f"{feature_id}: 테스트 라벨의 앱을 알 수 없다: {label}")
                continue
            listed.add(label)
            if number not in re.findall(r"[A-Z]+\d+|[A-Z]{2,}", numbers):
                errors.append(f"{feature_id}: 번호 {number}가 검증 기준 번호 칸에 없다")
            parts = label.split(".")
            path = APP.joinpath(*parts[:3]).with_suffix(".py")
            name = ".".join(parts[3:])
            comments = test_comments(path) if path.exists() else {}
            if name not in comments:
                errors.append(f"{feature_id}: 테스트가 없다: {label}")
                continue
            if not parts[-1].startswith(f"test_{number.lower()}_"):
                errors.append(f"{feature_id}: 번호 {number}와 테스트 이름이 다르다: {parts[-1]}")
            if comments[name] != feature:
                errors.append(f"{feature_id}: 테스트 주석과 기능 이름이 다르다 — 주석 「{comments[name]}」, 매핑 「{feature}」")

    for path in sorted((APP / app_name / "tests").glob("test_*.py")):
        if path.stem.endswith(("_features", "_problem")):
            for name in test_comments(path):
                label = f"{app_name}.tests.{path.stem}.{name}"
                if label not in listed:
                    errors.append(f"매핑에 없는 테스트: {label}")
    return errors
