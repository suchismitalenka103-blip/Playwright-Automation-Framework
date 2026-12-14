"""Smoke-test entry point for the inbound process mapping workflow."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = PROJECT_ROOT / "tests"
for import_path in (str(PROJECT_ROOT), str(TESTS_DIR)):
    if import_path not in sys.path:
        sys.path.insert(0, import_path)

import pytest
from playwright.async_api import Page

from config.settings import Settings
from process_mapping import run_inbound_process_workflow

pytestmark = [pytest.mark.smoke, pytest.mark.asyncio]


@pytest.mark.scenario_name("Inbound process mapping smoke test")
@pytest.mark.screenshot_name("Inbound process mapping smoke test")
async def test_inbound_process_mapping_smoke(settings: Settings, page: Page) -> None:
    await run_inbound_process_workflow(settings, page)


if __name__ == "__main__":
    from main import main

    raise SystemExit(main([str(Path(__file__)), "-s", *sys.argv[1:]]))
