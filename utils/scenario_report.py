"""Write per-test attempt outcomes and live scenario summaries to JSON."""

import json
import os
import tempfile
import traceback
from datetime import datetime
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("scenario reporting")
    group.addoption("--scenario-report-path", default=None, help="JSON test report path")
    group.addoption(
        "--scenario-report-phase",
        choices=("initial", "retry"),
        default="initial",
        help="Legacy scenario report phase",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.pluginmanager.register(ScenarioReporter(config), "atomos-scenario-reporter")


class ScenarioReporter:
    def __init__(self, config: pytest.Config) -> None:
        self.config = config
        supplied_path = config.getoption("scenario_report_path")
        self.path = Path(supplied_path) if supplied_path else None
        self.cases: dict[str, dict] = {}
        self.collection_errors: list[dict[str, str]] = []

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        for item in session.items:
            marker = item.get_closest_marker("scenario_name")
            self.cases[item.nodeid] = {
                "name": marker.args[0] if marker else item.nodeid,
                "nodeid": item.nodeid,
                "live": item.get_closest_marker("live") is not None,
                "attempts": {},
            }

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        case = self.cases.get(report.nodeid)
        if case is None:
            return

        attempt_number = int(getattr(report, "rerun", 0))
        attempts = case["attempts"]
        attempt = attempts.setdefault(
            attempt_number,
            {
                "attempt": attempt_number + 1,
                "status": "running",
                "duration_seconds": 0.0,
                "failures": [],
            },
        )
        attempt["duration_seconds"] = round(
            attempt["duration_seconds"] + report.duration, 3
        )

        if report.outcome in ("failed", "rerun"):
            attempt["status"] = "failed"
            exception = getattr(report, "longreprtext", None) or str(report.longrepr)
            exc_type = "TestFailure"
            message = exception
            if report.longrepr is not None and hasattr(report.longrepr, "reprcrash"):
                message = report.longrepr.reprcrash.message
                if ": " in message:
                    possible_type, message = message.split(": ", 1)
                    if possible_type.endswith(("Error", "Exception", "Failure")):
                        exc_type = possible_type
            failure = {
                "phase": report.when,
                "type": exc_type,
                "message": message,
                "traceback": exception,
            }
            if failure not in attempt["failures"]:
                attempt["failures"].append(failure)
        elif report.skipped and attempt["status"] != "failed":
            attempt["status"] = "skipped"
        elif report.when == "call" and report.passed and attempt["status"] != "failed":
            attempt["status"] = "passed"

    def pytest_collectreport(self, report: pytest.CollectReport) -> None:
        if report.failed:
            self.collection_errors.append(
                {"nodeid": report.nodeid, "message": str(report.longrepr)}
            )

    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        if self.path is None:
            directory = PROJECT_ROOT / "reports"
            directory.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
            fd, filename = tempfile.mkstemp(
                prefix=f"automation_{timestamp}_", suffix=".json", dir=str(directory)
            )
            os.close(fd)
            self.path = Path(filename)

        cases = []
        for case in self.cases.values():
            attempts = [
                case["attempts"][number]
                for number in sorted(case["attempts"])
            ]
            case["attempts"] = attempts
            case["final_status"] = (
                attempts[-1]["status"] if attempts else "not_run"
            )
            case["retried"] = len(attempts) > 1
            cases.append(case)

        report_data = {
            "suite": "atomos_test_cases",
            "exit_code": int(exitstatus),
            "total_cases": len(cases),
            "passed": sum(case["final_status"] == "passed" for case in cases),
            "failed": sum(case["final_status"] == "failed" for case in cases),
            "skipped": sum(case["final_status"] == "skipped" for case in cases),
            "not_run": sum(case["final_status"] == "not_run" for case in cases),
            "retried": sum(case["retried"] for case in cases),
            "retry_passed": sum(
                case["retried"] and case["final_status"] == "passed"
                for case in cases
            ),
            "retry_failed": sum(
                case["retried"] and case["final_status"] == "failed"
                for case in cases
            ),
            "retry_failure_reasons": [
                {
                    "name": case["name"],
                    "nodeid": case["nodeid"],
                    "attempt": attempt["attempt"],
                    **failure,
                }
                for case in cases
                for attempt in case["attempts"]
                if attempt["attempt"] > 1 and attempt["status"] == "failed"
                for failure in attempt["failures"]
            ],
            "collection_errors": self.collection_errors,
            "cases": cases,
        }

        scenarios = [case for case in cases if case["live"]]
        report_data["total_scenarios"] = len(scenarios)
        for status in ("passed", "failed", "skipped", "not_run"):
            report_data[f"final_{status}"] = sum(
                case["final_status"] == status for case in scenarios
            )
            report_data[f"initially_{status}"] = sum(
                case["attempts"] and case["attempts"][0]["status"] == status
                for case in scenarios
            )
        report_data["total_retried"] = sum(case["retried"] for case in scenarios)
        report_data["retry_passed_scenarios"] = sum(
            case["retried"] and case["final_status"] == "passed"
            for case in scenarios
        )
        report_data["retry_failed_scenarios"] = sum(
            case["retried"] and case["final_status"] == "failed"
            for case in scenarios
        )
        report_data["scenarios"] = [
            {
                "name": case["name"],
                "nodeid": case["nodeid"],
                "initial": self._scenario_result(case["attempts"], 0),
                "retry": self._scenario_result(case["attempts"], 1),
            }
            for case in scenarios
        ]

        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as stream:
            json.dump(report_data, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        terminal = self.config.pluginmanager.get_plugin("terminalreporter")
        if terminal:
            terminal.write_line(f"Scenario report: {self.path}")

    @staticmethod
    def _scenario_result(attempts: list[dict], index: int) -> dict | None:
        if len(attempts) <= index:
            return None
        attempt = attempts[index]
        return {
            "phase": "retry" if index else "initial",
            "status": attempt["status"],
            "error": attempt["failures"][0] if attempt["failures"] else None,
            "duration_seconds": attempt["duration_seconds"],
        }
