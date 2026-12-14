"""Run pytest with an immediate retry for each failing test."""

import subprocess
import sys
from pathlib import Path
from typing import Optional

from utils.run_log import create_run_log


PROJECT_ROOT = Path(__file__).resolve().parent
MAX_RETRIES = 1


def main(
    pytest_args: Optional[list[str]] = None, *, log_directory: Optional[Path] = None,
    report_directory: Optional[Path] = None,
    allure_directory: Optional[Path] = None,
) -> int:
    args = list(sys.argv[1:] if pytest_args is None else pytest_args)
    log_path = create_run_log(log_directory if log_directory is not None else PROJECT_ROOT / "logs")
    print(f"Run log: {log_path}", flush=True)
    report_directory = report_directory if report_directory is not None else PROJECT_ROOT / "reports"
    report_path = report_directory / f"{log_path.stem}.json"
    print(f"Scenario report: {report_path}", flush=True)
    allure_directory = (
        allure_directory
        if allure_directory is not None
        else PROJECT_ROOT / "allure-results" / log_path.stem
    )
    print(f"Allure results: {allure_directory}", flush=True)

    command = [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "utils.scenario_report",
        *args,
        "--alluredir",
        str(allure_directory),
        "--clean-alluredir",
        "--reruns",
        str(MAX_RETRIES),
        "-o",
        f"log_file={log_path}",
        "--scenario-report-path",
        str(report_path),
    ]
    return subprocess.run(command, cwd=PROJECT_ROOT, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())