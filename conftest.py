"""Async Playwright fixtures for Atomos tests."""

import inspect
from pathlib import Path
from typing import AsyncIterator

import allure
import pytest
import pytest_asyncio
from playwright.async_api import Browser, BrowserContext, Error, Page, async_playwright

from config.settings import Settings
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utils.allure_reporting import prepare_allure_results
from utils.logger import get_logger
from utils.run_log import create_run_log
from utils.screenshot import capture_failure

PROJECT_ROOT = Path(__file__).resolve().parent
LOGGER = get_logger("atomos")
pytest_plugins = ("utils.scenario_report",)


def pytest_sessionstart(session: pytest.Session) -> None:
    config = session.config
    allure_directory = config.getoption("allure_report_dir")
    if allure_directory:
        prepare_allure_results(
            Path(allure_directory),
            PROJECT_ROOT / "allure-report" / "history",
        )
    if config.getoption("log_file") or config.getini("log_file"):
        return
    log_path = create_run_log(PROJECT_ROOT / "logs")
    logging_plugin = config.pluginmanager.get_plugin("logging-plugin")
    if logging_plugin is None:
        raise RuntimeError("pytest logging plugin is required to write the run log")
    logging_plugin.set_log_path(log_path)
    LOGGER.info("Run log: %s", log_path)


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--run-live", action="store_true", help="Run tests against the configured Atomos instance"
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    skip_live = pytest.mark.skip(reason="pass --run-live to run against Atomos")
    smoke = pytest.mark.smoke
    for item in items:
        item.add_marker(smoke)
        scenario = item.get_closest_marker("scenario_name")
        if scenario and scenario.args:
            setattr(item.obj, "__allure_display_name__", str(scenario.args[0]))
        if inspect.iscoroutinefunction(getattr(item, "obj", None)) and not item.get_closest_marker(
            "screenshot_name"
        ):
            module_logger = getattr(item.module, "logger", None)
            logger_name = getattr(module_logger, "name", item.module.__name__)
            item.add_marker(
                pytest.mark.screenshot_name(f"{logger_name}.{item.name}")
            )
        if "live" in item.keywords and not config.getoption("--run-live"):
            item.add_marker(skip_live)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"report_{report.when}", report)


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings.from_environment()


@pytest_asyncio.fixture
async def browser(settings: Settings) -> AsyncIterator[Browser]:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=settings.headless, args=["--start-maximized"]
        )
        try:
            yield browser
        finally:
            await browser.close()


@pytest_asyncio.fixture
async def context(browser: Browser, settings: Settings) -> AsyncIterator[BrowserContext]:
    context = await browser.new_context(no_viewport=True)
    context.set_default_timeout(settings.timeout_ms)
    context.set_default_navigation_timeout(settings.timeout_ms)
    try:
        yield context
    finally:
        await context.close()


@pytest_asyncio.fixture
async def page(context: BrowserContext, request: pytest.FixtureRequest) -> AsyncIterator[Page]:
    page = await context.new_page()
    try:
        yield page
    finally:
        reports = (
            getattr(request.node, "report_setup", None),
            getattr(request.node, "report_call", None),
        )
        if any(report is not None and report.failed for report in reports):
            try:
                marker = request.node.get_closest_marker("screenshot_name")
                name = marker.args[0] if marker else request.node.name
                path = await capture_failure(page, name, PROJECT_ROOT / "screenshots")
                allure.attach.file(
                    str(path),
                    name="Failure screenshot",
                    attachment_type=allure.attachment_type.PNG,
                )
                LOGGER.error("test=%s operation=screenshot result=saved path=%s", request.node.name, path)
            except (Error, OSError):
                LOGGER.exception("test=%s operation=screenshot result=failed", request.node.name)
        await page.close()


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page)


@pytest.fixture
def dashboard_page(page: Page) -> DashboardPage:
    return DashboardPage(page)
