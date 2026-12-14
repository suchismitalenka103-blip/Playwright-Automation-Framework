"""Admin view of the process list."""

from playwright.async_api import expect

from locators import navigation_locators, process_locators as loc
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


class ProcessListPage(BasePage):
    def __init__(self, page, timeout_ms: int = 30000) -> None:
        super().__init__(page)
        self.timeout_ms = timeout_ms

    async def verify_process_listed(self, name: str) -> None:
        async with log_operation(
            logger, "Process visible in admin process list", self.page
        ):
            tab = self.page.locator(loc.NAVIGATION)
            await expect(tab).to_be_visible(timeout=self.timeout_ms)
            await tab.click()
            search = self.page.locator(loc.LIST_SEARCH)
            await expect(search).to_be_visible(timeout=self.timeout_ms)
            await search.fill(name)
            await search.press("Enter")
            row = self.page.locator(loc.LIST_ROWS).filter(
                has=self.page.get_by_text(name, exact=True)
            ).first
            await expect(row).to_be_visible(timeout=self.timeout_ms)
            await row.click()
            await self.page.wait_for_url(
                navigation_locators.PROCESS_DASHBOARD_URL, timeout=self.timeout_ms
            )
