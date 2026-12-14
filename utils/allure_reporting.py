"""Prepare Allure results with environment details and prior-run history."""

import json
import platform
import shutil
from datetime import datetime
from pathlib import Path


def prepare_allure_results(
    results_directory: Path, history_directory: Path
) -> None:
    results_directory.mkdir(parents=True, exist_ok=True)
    if history_directory.is_dir():
        shutil.copytree(
            history_directory,
            results_directory / "history",
            dirs_exist_ok=True,
        )

    properties = {
        "Application": "Radius Atomos",
        "Automation": "Playwright",
        "Browser": "Chromium",
        "Operating system": platform.platform(),
        "Python": platform.python_version(),
    }
    content = "".join(
        f"{_escape_property(key)}={_escape_property(value)}\n"
        for key, value in properties.items()
    )
    (results_directory / "environment.properties").write_text(
        content, encoding="utf-8"
    )

    categories = [
        {
            "name": "Assertion failures",
            "matchedStatuses": ["failed"],
            "messageRegex": "(?s).*AssertionError.*",
        },
        {
            "name": "Automation errors",
            "matchedStatuses": ["broken"],
        },
    ]
    (results_directory / "categories.json").write_text(
        json.dumps(categories, indent=2) + "\n", encoding="utf-8"
    )

    executor = {
        "name": "Local pytest",
        "type": "local",
        "buildName": datetime.now().astimezone().strftime(
            "Local run %Y-%m-%d %H:%M:%S %Z"
        ),
        "reportName": "Radius Atomos Automation",
    }
    (results_directory / "executor.json").write_text(
        json.dumps(executor, indent=2) + "\n", encoding="utf-8"
    )


def _escape_property(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("=", "\\=")
        .replace(":", "\\:")
    )
