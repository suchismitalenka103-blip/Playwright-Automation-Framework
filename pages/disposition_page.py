"""Create and verify Call dispositions for a process."""

import re
from typing import TypeAlias
from urllib.parse import urlparse

from playwright.async_api import Page, expect

from locators import common_locators, disposition_locators as loc
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


Disposition: TypeAlias = tuple[str, str, str]


class DispositionPage:
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        self.page = page
        self.timeout_ms = timeout_ms

    async def open(self) -> None:
        if urlparse(self.page.url).path.rstrip("/").endswith("/Disposition"):
            await expect(
                self.page.get_by_text(loc.DISPOSITION_LIST_TITLE, exact=True)
            ).to_be_visible(timeout=self.timeout_ms)
            return

        navigation = self.page.locator(loc.DISPOSITION_CONFIGURATION_NAV)
        await expect(navigation).to_be_visible(timeout=self.timeout_ms)
        await navigation.click()

        disposition_list = self.page.locator(loc.DISPOSITION_LIST_NAV)
        await expect(disposition_list).to_be_visible(timeout=self.timeout_ms)
        await disposition_list.click()
        await self.page.wait_for_url("**/Disposition", timeout=self.timeout_ms)
        await expect(
            self.page.get_by_text(loc.DISPOSITION_LIST_TITLE, exact=True)
        ).to_be_visible(timeout=self.timeout_ms)

    async def _add(self, disposition: Disposition) -> None:
        code_value, name_value, category_value = disposition
        if await self._exists(disposition):
            return

        add_new = self.page.locator(loc.ADD_NEW_BUTTON)
        await expect(add_new).to_be_visible(timeout=self.timeout_ms)
        await add_new.click()
        await self.page.wait_for_url("**/Disposition/Add", timeout=self.timeout_ms)

        code = self.page.locator(loc.CODE)
        name = self.page.locator(loc.NAME)
        await code.fill(code_value)
        await name.fill(name_value)

        category = self.page.locator(loc.CATEGORY)
        await category.click()
        option = self.page.get_by_role(
            common_locators.OPTION_ROLE,
            name=category_value,
            exact=True,
        )
        await expect(option).to_be_visible(timeout=self.timeout_ms)
        await option.click()
        await expect(category).to_contain_text(
            category_value, timeout=self.timeout_ms
        )

        call_channel = self.page.locator(loc.CALL_CHANNEL)
        await expect(call_channel).to_be_attached(timeout=self.timeout_ms)

        default = self.page.locator(loc.SET_AS_DEFAULT)
        if not await default.is_checked():
            await self.page.get_by_text(
                loc.SET_AS_DEFAULT_LABEL, exact=True
            ).click()
        await expect(default).to_be_checked(timeout=self.timeout_ms)

        if not await call_channel.is_checked():
            await self.page.locator(loc.CALL_CHANNEL_LABEL).click()
        await expect(call_channel).to_be_checked(timeout=self.timeout_ms)

        submit = self.page.get_by_role(
            common_locators.BUTTON_ROLE, name=loc.SUBMIT_BUTTON, exact=True
        )
        await expect(submit).to_be_enabled(timeout=self.timeout_ms)
        await submit.click()
        await expect(
            self.page.get_by_text(
                loc.SUCCESS_TOAST.format(name_value), exact=True
            )
        ).to_be_visible(timeout=self.timeout_ms)
        await self.page.wait_for_url(
            re.compile(r".*/Disposition(?:\?.*)?$"),
            timeout=self.timeout_ms,
        )
        await self.verify(disposition)

    async def _exists(self, disposition: Disposition) -> bool:
        _, name_value, _ = disposition
        search = self.page.get_by_placeholder(loc.SEARCH_PLACEHOLDER)
        await search.fill(name_value)
        await search.press("Enter")

        row = self.page.locator(loc.DISPOSITION_ROWS).filter(
            has=self.page.get_by_text(name_value, exact=True)
        ).first
        return await row.is_visible()

    async def verify(self, disposition: Disposition) -> None:
        code_value, name_value, category_value = disposition
        search = self.page.get_by_placeholder(loc.SEARCH_PLACEHOLDER)
        await search.fill(name_value)
        await search.press("Enter")

        row = self.page.locator(loc.DISPOSITION_ROWS).filter(
            has=self.page.get_by_text(name_value, exact=True)
        ).first
        await expect(row).to_be_visible(timeout=self.timeout_ms)
        await expect(row).to_contain_text(
            code_value, timeout=self.timeout_ms
        )
        await expect(row).to_contain_text(
            category_value, timeout=self.timeout_ms
        )

    async def configure(self, dispositions: tuple[Disposition, ...]) -> None:
        if not dispositions:
            raise ValueError("At least one disposition is required")

        async with log_operation(
            logger, "Call dispositions configured and verified", self.page
        ):
            await self.open()
            for disposition in dispositions:
                await self._add(disposition)
