"""Common asynchronous Playwright interactions."""

from pathlib import Path
from typing import Optional, Union

from playwright.async_api import Locator, Page


class BasePage:
    def __init__(self, page: Page) -> None:
        self.page = page

    async def click(self, locator: Locator) -> None:
        await locator.click()

    async def fill(self, locator: Locator, value: str) -> None:
        await locator.fill(value)

    async def select_option(self, locator: Locator, value: str) -> None:
        await locator.select_option(value=value)

    async def select(self, locator: Locator, value: str) -> None:
        await self.select_option(locator, value)

    async def get_text(self, locator: Locator) -> str:
        return await locator.inner_text()

    async def is_visible(self, locator: Locator) -> bool:
        return await locator.is_visible()

    async def wait_for_element(
        self, locator: Locator, timeout_ms: Optional[float] = None
    ) -> None:
        await locator.wait_for(state="visible", timeout=timeout_ms)

    async def check(self, locator: Locator) -> None:
        await locator.check()

    async def uncheck(self, locator: Locator) -> None:
        await locator.uncheck()

    async def screenshot(self, path: Union[str, Path]) -> None:
        await self.page.screenshot(path=str(path), full_page=True)
