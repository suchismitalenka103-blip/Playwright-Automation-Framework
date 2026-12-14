"""Verification of an authenticated dashboard session."""

from playwright.async_api import expect

from locators import login_locators, navigation_locators
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


class DashboardPage(BasePage):
    async def verify_logged_in(self, username: str) -> None:
        async with log_operation(logger, "Dashboard login verified", self.page):
            await self.page.wait_for_url(navigation_locators.DASHBOARD_URL)
            await expect(self.page.get_by_text(username, exact=True)).to_be_visible()

    async def logout(self, username: str) -> None:
        async with log_operation(logger, "User logout", self.page):
            profile = self.page.locator(login_locators.PROFILE)
            await expect(profile).to_be_visible(timeout=10000)
            await profile.click()

            logout_button = self.page.locator(login_locators.LOGOUT)
            await expect(logout_button).to_be_visible(timeout=10000)
            await logout_button.click()
            await self.page.wait_for_url(navigation_locators.LOGIN_URL)
