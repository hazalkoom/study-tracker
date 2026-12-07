"""Architectural guardrails for refactored Cultivar modules."""
import ast
import pathlib

_MODULAR_PYTHON_GLOBS = (
    "cultivar/storage.py",
    "cultivar/services/*.py",
    "cultivar/routes/*.py",
)

_PURE_PYTHON_GLOBS = (
    "cultivar/storage.py",
    "cultivar/services/*.py",
)


def _iter_files(globs):
    root = pathlib.Path(__file__).resolve().parent.parent
    files = []
    for pattern in globs:
        files.extend(sorted(root.glob(pattern)))
    return files


def test_modular_functions_stay_under_50_lines():
    violations = []
    for path in _iter_files(_MODULAR_PYTHON_GLOBS):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                length = (node.end_lineno or node.lineno) - node.lineno + 1
                if length > 50:
                    violations.append(f"{path.name}:{node.name} ({length}L)")
    assert not violations, f"Functions exceeding 50 lines: {violations}"


def test_services_and_storage_never_import_flask():
    violations = []
    for path in _iter_files(_PURE_PYTHON_GLOBS):
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(a.name.startswith("flask") for a in node.names):
                violations.append(path.name)
            elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("flask"):
                violations.append(path.name)
    assert not violations, f"Pure-Python modules imported Flask: {violations}"
