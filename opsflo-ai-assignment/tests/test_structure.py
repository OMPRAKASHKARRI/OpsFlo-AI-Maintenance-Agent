from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("package", [
    "app", "app/core", "app/database", "app/shared",
    "app/task1_maintenance_agent", "app/task5_tool_calling",
])
def test_package_has_init(package):
    assert (ROOT / package / "__init__.py").is_file()


def test_secrets_are_ignored():
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in lines


def test_env_example_has_no_key():
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    assert "GROQ_API_KEY=" in lines
