"""Integration checks for the end-of-run pytest retry runner."""

import json
import re
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_runner(test_file: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; from pathlib import Path; from main import main; "
                "sys.exit(main(sys.argv[2:], log_directory=Path(sys.argv[1]), "
                "report_directory=Path(sys.argv[1]) / 'reports'))"
            ),
            str(test_file.parent / "runner-logs"),
            "-c",
            str(PROJECT_ROOT / "pytest.ini"),
            str(test_file),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_failed_case_retries_immediately_before_next_test(tmp_path: Path) -> None:
    events = tmp_path / "events.txt"
    test_file = tmp_path / "test_sample.py"
    test_file.write_text(
        f"""import logging
from pathlib import Path
events = Path({str(events)!r})

def record(name):
    with events.open("a") as stream:
        stream.write(name + "\\n")

def test_flaky():
    record("flaky")
    logging.getLogger("retry-example").info("flaky attempt")
    assert events.read_text().count("flaky") >= 2

def test_passes():
    record("passes")
""",
        encoding="utf-8",
    )

    result = run_runner(test_file)

    assert result.returncode == 0, result.stdout + result.stderr
    assert events.read_text().splitlines() == ["flaky", "flaky", "passes"]
    assert "RERUN" in result.stdout
    log_path = Path(result.stdout.splitlines()[0].removeprefix("Run log: "))
    assert re.fullmatch(r"automation_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}-\d{6}_.+\.log", log_path.name)
    assert log_path.read_text(encoding="utf-8").count("flaky attempt") == 2


def test_separate_runner_invocations_get_different_logs(tmp_path: Path) -> None:
    test_file = tmp_path / "test_sample.py"
    test_file.write_text("def test_passes():\n    pass\n", encoding="utf-8")

    first = run_runner(test_file)
    second = run_runner(test_file)

    assert first.returncode == second.returncode == 0
    first_log = Path(first.stdout.splitlines()[0].removeprefix("Run log: "))
    second_log = Path(second.stdout.splitlines()[0].removeprefix("Run log: "))
    assert first_log != second_log
    assert first_log.is_file() and second_log.is_file()


def test_persistent_failure_returns_failure_after_one_retry(tmp_path: Path) -> None:
    events = tmp_path / "events.txt"
    test_file = tmp_path / "test_sample.py"
    test_file.write_text(
        f"""from pathlib import Path

def test_fails():
    with Path({str(events)!r}).open("a") as stream:
        stream.write("attempt\\n")
    assert False
""",
        encoding="utf-8",
    )

    result = run_runner(test_file)

    assert result.returncode == 1, result.stdout + result.stderr
    assert events.read_text().splitlines() == ["attempt", "attempt"]
    report_path = Path(result.stdout.splitlines()[1].removeprefix("Scenario report: "))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["total_cases"] == 1
    assert report["failed"] == 1
    assert report["retried"] == report["retry_failed"] == 1
    assert report["retry_failure_reasons"][0]["message"] == "assert False"


def test_log_format_matches_requested_layout(tmp_path: Path) -> None:
    test_file = tmp_path / "test_logging.py"
    log_file = tmp_path / "automation.log"
    test_file.write_text(
        'import logging\n\ndef test_logging():\n'
        '    logging.getLogger("pages.whatsapp").info("Workflow: Success")\n',
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-c",
            str(PROJECT_ROOT / "pytest.ini"),
            "-o",
            f"log_file={log_file}",
            "--alluredir",
            str(tmp_path / "allure-results"),
            "--clean-alluredir",
            str(test_file),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    expected = (
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3} "
        r"\| INFO     \| pages\.whatsapp\s+\| ~Workflow: Success"
    )
    assert re.search(expected, log_file.read_text(encoding="utf-8"))


def test_scenario_report_includes_initial_retry_and_skipped(tmp_path: Path) -> None:
    events = tmp_path / "events.txt"
    test_file = tmp_path / "test_scenarios.py"
    test_file.write_text(
        f"""import pytest
from pathlib import Path
events = Path({str(events)!r})

@pytest.mark.live
@pytest.mark.scenario_name("Recovered scenario")
def test_recovered():
    if not events.exists():
        events.write_text("first")
        raise ValueError("initial failure")

@pytest.mark.live
def test_persistent():
    raise AssertionError("still failing")

@pytest.mark.live
@pytest.mark.skip(reason="not available")
def test_skipped():
    pass

def test_non_live():
    pass
""",
        encoding="utf-8",
    )

    result = run_runner(test_file)
    assert result.returncode == 1, result.stdout + result.stderr
    report_path = Path(result.stdout.splitlines()[1].removeprefix("Scenario report: "))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["suite"] == "atomos_test_cases"
    assert report["total_cases"] == 4
    assert report["passed"] == 2
    assert report["failed"] == 1
    assert report["skipped"] == 1
    assert report["total_scenarios"] == 3
    assert report["initially_failed"] == 2
    assert report["initially_skipped"] == 1
    assert report["total_retried"] == 2
    assert report["retry_passed"] == report["retry_failed"] == 1
    assert len(report["retry_failure_reasons"]) == 1
    assert report["retry_failure_reasons"][0]["message"] == "still failing"
    assert report["final_passed"] == report["final_failed"] == report["final_skipped"] == 1
    recovered = next(s for s in report["scenarios"] if s["name"] == "Recovered scenario")
    assert recovered["initial"]["error"]["type"] == "ValueError"
    assert recovered["initial"]["error"]["message"] == "initial failure"
    assert "test_recovered" in recovered["initial"]["error"]["traceback"]
    assert recovered["initial"]["duration_seconds"] >= 0
    assert recovered["retry"]["status"] == "passed"
    skipped = next(s for s in report["scenarios"] if "test_skipped" in s["nodeid"])
    assert skipped["retry"] is None
