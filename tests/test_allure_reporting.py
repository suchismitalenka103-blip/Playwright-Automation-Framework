import json
from pathlib import Path

from utils.allure_reporting import prepare_allure_results


def test_prepares_environment_and_carries_forward_history(
    tmp_path: Path,
) -> None:
    results = tmp_path / "allure-results"
    previous_history = tmp_path / "allure-report" / "history"
    previous_history.mkdir(parents=True)
    (previous_history / "history-trend.json").write_text("[]", encoding="utf-8")

    prepare_allure_results(results, previous_history)

    assert (results / "history" / "history-trend.json").read_text(
        encoding="utf-8"
    ) == "[]"
    environment = (results / "environment.properties").read_text(
        encoding="utf-8"
    )
    assert "Application=Radius Atomos" in environment
    assert "Browser=Chromium" in environment
    assert "Python=" in environment
    assert "Operating system=" in environment

    categories = json.loads(
        (results / "categories.json").read_text(encoding="utf-8")
    )
    assert [category["name"] for category in categories] == [
        "Assertion failures",
        "Automation errors",
    ]

    executor = json.loads(
        (results / "executor.json").read_text(encoding="utf-8")
    )
    assert executor["name"] == "Local pytest"
    assert executor["type"] == "local"
    assert executor["buildName"].startswith("Local run ")
    assert executor["reportName"] == "Radius Atomos Automation"


def test_missing_previous_history_is_allowed(tmp_path: Path) -> None:
    results = tmp_path / "allure-results"

    prepare_allure_results(results, tmp_path / "missing-history")

    assert (results / "environment.properties").is_file()
    assert not (results / "history").exists()
