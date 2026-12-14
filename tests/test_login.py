"""Root logout and Admin login scenarios."""

from typing import AsyncIterator, Optional

import pytest
import pytest_asyncio
from playwright.async_api import Browser, BrowserContext, Error, Page, async_playwright

from config.settings import Settings
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utils.logger import get_logger, log_operation
from utils.screenshot import capture_failure

from conftest import PROJECT_ROOT

logger = get_logger(__name__)
pytestmark = [pytest.mark.live, pytest.mark.asyncio(loop_scope="module")]


class LoginSession:
    def __init__(self, browser: Browser, settings: Settings) -> None:
        self.browser = browser
        self.settings = settings
        self.context: Optional[BrowserContext] = None

    async def get_context(self) -> BrowserContext:
        if self.context is None:
            self.context = await self.browser.new_context(no_viewport=True)
            self.context.set_default_timeout(self.settings.timeout_ms)
            self.context.set_default_navigation_timeout(self.settings.timeout_ms)
        return self.context

    async def close(self) -> None:
        if self.context is not None:
            context, self.context = self.context, None
            await context.close()


@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def login_session(settings: Settings) -> AsyncIterator[LoginSession]:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=settings.headless, args=["--start-maximized"]
        )
        session = LoginSession(browser, settings)
        try:
            yield session
        finally:
            try:
                await session.close()
            finally:
                await browser.close()


@pytest_asyncio.fixture(loop_scope="module")
async def login_workflow_page(
    login_session: LoginSession, request: pytest.FixtureRequest
) -> AsyncIterator[Page]:
    try:
        context = await login_session.get_context()
        page = await context.new_page()
    except Exception:
        await login_session.close()
        raise
    try:
        yield page
    finally:
        reports = (
            getattr(request.node, "report_setup", None),
            getattr(request.node, "report_call", None),
        )
        failed = any(report is not None and report.failed for report in reports)
        try:
            if failed:
                marker = request.node.get_closest_marker("screenshot_name")
                name = marker.args[0] if marker else request.node.name
                try:
                    path = await capture_failure(page, name, PROJECT_ROOT / "screenshots")
                    logger.error("operation=screenshot result=saved path=%s", path)
                except (Error, OSError):
                    logger.exception("operation=screenshot result=failed")
        finally:
            try:
                await page.close()
            except Exception:
                await login_session.close()
                raise
            if failed:
                await login_session.close()


@pytest.mark.scenario_name("Root login and logout")
@pytest.mark.screenshot_name("Root user login and logout")
async def test_root_login_and_logout(settings: Settings, login_workflow_page: Page) -> None:
    login_page = LoginPage(login_workflow_page)
    dashboard_page = DashboardPage(login_workflow_page)
    async with log_operation(logger, "Root user login", login_workflow_page):
        await login_page.open(settings.base_url)
        await login_page.login(settings.root)
        await dashboard_page.verify_logged_in(settings.root.username)
    await dashboard_page.logout(settings.root.username)


@pytest.mark.scenario_name("Admin login")
@pytest.mark.screenshot_name("Admin user login")
async def test_admin_login(settings: Settings, login_workflow_page: Page) -> None:
    login_page = LoginPage(login_workflow_page)
    dashboard_page = DashboardPage(login_workflow_page)
    async with log_operation(logger, "Admin user login", login_workflow_page):
        await login_page.open(settings.base_url)
        await login_page.login(settings.admin)
        await dashboard_page.verify_logged_in(settings.admin.username)
