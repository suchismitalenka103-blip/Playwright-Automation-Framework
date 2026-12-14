"""Map a process to an existing team and verify it."""

from playwright.async_api import Locator, Page, expect

from locators import common_locators, team_locators as loc
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


class TeamPage(BasePage):
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        super().__init__(page)
        self.timeout_ms = timeout_ms

    async def wait_for_unique_row(self, row: Locator) -> None:
        await expect(row).to_have_count(1, timeout=self.timeout_ms)
        await expect(row).to_be_visible(timeout=self.timeout_ms)

    async def press_enter_until_visible(
        self, search: Locator, row: Locator, attempts: int = 3
    ) -> None:
        wait_ms = self.timeout_ms / attempts
        for attempt in range(1, attempts + 1):
            await search.press("Enter")
            try:
                await expect(row).to_be_visible(timeout=wait_ms)
                return
            except AssertionError:
                if attempt == attempts:
                    raise
                logger.info("Result not found after Enter; pressing Enter again")

    async def wait_for_team_list_ready(self) -> None:
        await expect(self.page.locator(loc.PAGE_LOADER)).to_be_hidden(
            timeout=self.timeout_ms
        )
        await expect(self.page.locator(loc.PAGINATION)).to_be_visible(
            timeout=self.timeout_ms
        )
        await expect(self.page.locator(loc.LIST_SEARCH)).to_be_visible(
            timeout=self.timeout_ms
        )

    async def open_team(self, name: str) -> None:
        await self.page.locator(loc.NAVIGATION).click()
        await expect(self.page.locator(loc.PAGE_LOADER)).to_be_hidden(
            timeout=self.timeout_ms
        )
        teams = self.page.get_by_text(loc.TEAMS, exact=True)
        await expect(teams).to_be_visible(timeout=self.timeout_ms)
        await teams.scroll_into_view_if_needed()
        await teams.click()
        await self.wait_for_team_list_ready()
        search = self.page.locator(loc.LIST_SEARCH)
        await search.fill(name)
        await search.press("Enter")
        await self.wait_for_team_list_ready()
        row = self.page.locator(loc.TEAM_ROWS).filter(
            has=self.page.get_by_text(name, exact=True)
        )
        await self.wait_for_unique_row(row)
        await row.click()
        await expect(self.page.locator(loc.EDIT)).to_be_visible(timeout=self.timeout_ms)
        await expect(self.process_section()).to_be_visible(timeout=self.timeout_ms)

    def process_section(self) -> Locator:
        title = self.page.locator(loc.SECTION_TITLE).get_by_text(loc.PROCESSES, exact=True)
        return self.page.locator(loc.PROCESS_SECTION).filter(has=title)

    async def map_process(self, team: str, process: str) -> None:
        async with log_operation(logger, "Team process mapping", self.page):
            await self.open_team(team)
            section = self.process_section()
            await expect(section).to_be_visible(timeout=self.timeout_ms)
            await self.page.locator(loc.EDIT).click()
            section = self.process_section()
            add = section.locator(loc.ADD)
            await expect(add).to_be_visible(timeout=self.timeout_ms)
            await add.scroll_into_view_if_needed()
            await add.click()
            dialog = self.page.locator(loc.DIALOG)
            await expect(dialog).to_be_visible(timeout=self.timeout_ms)
            search = dialog.locator(loc.DIALOG_SEARCH)
            await expect(search).to_be_visible(timeout=self.timeout_ms)
            await search.fill(process)
            row = dialog.locator(loc.DIALOG_ROWS).filter(
                has=self.page.get_by_text(process, exact=True)
            ).first
            await self.press_enter_until_visible(search, row)
            selected = row.locator(loc.SELECTED)
            if not await selected.is_visible():
                await row.click()
            await expect(selected).to_be_visible(timeout=self.timeout_ms)
            await dialog.get_by_role(
                common_locators.BUTTON_ROLE, name=loc.SUBMIT, exact=True
            ).click()
            await expect(dialog).to_be_hidden(timeout=self.timeout_ms)
            submit = self.page.get_by_role(
                common_locators.BUTTON_ROLE, name=loc.SUBMIT, exact=True
            )
            await expect(submit).to_be_visible(timeout=self.timeout_ms)
            await submit.scroll_into_view_if_needed()
            await submit.click()
            await expect(self.page.locator(loc.LIST_SEARCH)).to_be_visible(timeout=self.timeout_ms)

    async def verify_mapping(self, team: str, process: str) -> None:
        async with log_operation(logger, "Team process mapping verified", self.page):
            await self.open_team(team)
            section = self.process_section()
            search = section.locator(loc.SECTION_SEARCH)
            await search.fill(process)
            await search.press("Enter")
            await expect(section.get_by_text(process, exact=True)).to_be_visible(
                timeout=self.timeout_ms
            )
