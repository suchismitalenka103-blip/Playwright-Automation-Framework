"""Login page operations for the Atomos identity provider."""
from playwright.async_api import expect

from config.settings import Credentials
from locators import common_locators, login_locators
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


class LoginPage(BasePage):
    async def open(self, base_url: str) -> None:
        async with log_operation(logger, "Login page opened", self.page):
            await self.page.goto(f"{base_url}/login", wait_until="load")
            await self.wait_for_element(self.page.locator(login_locators.LOGIN_ID))

    async def login(self, credentials: Credentials) -> None:
        async with log_operation(logger, "Login submitted", self.page):
            login_id = self.page.locator(login_locators.LOGIN_ID)
            password = self.page.locator(login_locators.PASSWORD)
            await expect(login_id).to_be_visible(timeout=30000)
            await expect(login_id).to_be_enabled(timeout=30000)
            await expect(password).to_be_visible(timeout=30000)
            await expect(password).to_be_enabled(timeout=30000)
            await self.fill(login_id, credentials.username)
            await self.fill(password, credentials.password)
            login_button = self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=login_locators.LOGIN_BUTTON_NAME,
                exact=True,
            )
            await expect(login_button).to_be_visible(timeout=30000)
            await expect(login_button).to_be_enabled(timeout=30000)
            await self.click(login_button)
