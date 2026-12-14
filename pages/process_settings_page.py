"""Process General Settings configuration and persistence verification."""

from playwright.async_api import Page, Response, expect

from locators import process_settings_locators as loc, common_locators
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def is_settings_save_response(response: Response) -> bool:
    return response.request.method in {"POST", "PUT", "PATCH"} and (
        "AOPsStatFetch" not in (response.request.post_data or "")
    )


class ProcessSettingsPage(BasePage):
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        super().__init__(page)
        self.timeout_ms = timeout_ms

    @property
    def auto_join(self):
        return self.page.locator(loc.PROCESS_AUTO_JOIN)

    @property
    def manual_leave(self):
        return self.page.locator(loc.PROCESS_MANUAL_LEAVE)

    @property
    def general_settings_tab(self):
        return self.page.locator(loc.GENERAL_SETTINGS_TAB).filter(
            has_text=loc.GENERAL_SETTINGS_TAB_NAME
        )

    async def open_general_settings(self) -> None:
        navigation = self.page.locator(loc.CONFIGURATION_NAVIGATION)
        await expect(navigation).to_have_count(1, timeout=self.timeout_ms)
        await expect(navigation).to_be_visible(timeout=self.timeout_ms)
        await navigation.click()
        await self.wait_for_loader_to_disappear()

        tab = self.general_settings_tab
        await expect(tab).to_have_count(1, timeout=self.timeout_ms)
        await expect(tab).to_be_visible(timeout=self.timeout_ms)
        await tab.click()
        await self.wait_for_loader_to_disappear()
        await expect(
            self.page.get_by_text(loc.PROCESS_AUTO_JOIN_TOGGLE, exact=True)
        ).to_be_visible(timeout=self.timeout_ms)
        await expect(self.auto_join).to_be_attached(timeout=self.timeout_ms)
        # await expect(self.manual_leave).to_be_attached(timeout=self.timeout_ms)

    async def wait_for_loader_to_disappear(self) -> None:
        await expect(self.page.locator(loc.PAGE_LOADER)).to_be_hidden(
            timeout=self.timeout_ms
        )

    async def enable_toggle(self, toggle, label: str) -> None:
        await expect(toggle).to_be_attached(timeout=self.timeout_ms)
        if not await toggle.is_checked():
            visible_toggle = self.page.get_by_text(label, exact=True)
            await expect(visible_toggle).to_be_visible(timeout=self.timeout_ms)
            await visible_toggle.click()
        await expect(toggle).to_be_checked(timeout=self.timeout_ms)

    async def configure_auto_join_and_manual_leave(self) -> None:
        async with log_operation(
            logger, "Process auto-join and manual-leave configured", self.page
        ):
            await self.open_general_settings()
            edit = self.page.locator(loc.EDIT_BUTTON)
            await expect(edit).to_have_count(1, timeout=self.timeout_ms)
            await expect(edit).to_be_visible(timeout=self.timeout_ms)
            await expect(self.auto_join).to_be_disabled(timeout=self.timeout_ms)
            await edit.click()
            await expect(self.auto_join).to_be_enabled(timeout=self.timeout_ms)

            await self.enable_toggle(self.auto_join, loc.PROCESS_AUTO_JOIN_TOGGLE)
            await expect(self.manual_leave).to_be_enabled(timeout=self.timeout_ms)
            await self.enable_toggle(
                self.manual_leave, loc.PROCESS_MANUAL_LEAVE_TOGGLE
            )

            save = self.page.get_by_role(
                common_locators.BUTTON_ROLE, name=loc.SAVE_BUTTON_NAME, exact=True
            )
            await expect(save).to_be_enabled(timeout=self.timeout_ms)
            async with self.page.expect_response(
                is_settings_save_response, timeout=self.timeout_ms
            ) as saved:
                await save.click()
                await expect(
                    self.page.get_by_text(loc.SAVE_SUCCESS_TOAST, exact=True)
                ).to_be_visible(timeout=self.timeout_ms)
            response = await saved.value
            if not response.ok:
                raise RuntimeError(
                    f"Process General Settings save failed with HTTP {response.status}"
                )

        await self.verify_auto_join_and_manual_leave()

    async def verify_auto_join_and_manual_leave(self) -> None:
        async with log_operation(
            logger, "Process auto-join and manual-leave verified", self.page
        ):
            await self.open_general_settings()
            tab = self.general_settings_tab
            await expect(tab).to_have_count(1, timeout=self.timeout_ms)
            await expect(tab).to_be_visible(timeout=self.timeout_ms)
            await tab.click()
            await self.wait_for_loader_to_disappear()
            await expect(
                self.page.get_by_text(loc.PROCESS_AUTO_JOIN_TOGGLE, exact=True)
            ).to_be_visible(timeout=self.timeout_ms)
            await expect(
                self.page.get_by_text(loc.PROCESS_MANUAL_LEAVE_TOGGLE, exact=True)
            ).to_be_visible(timeout=self.timeout_ms)
            await expect(self.auto_join).to_be_attached(timeout=self.timeout_ms)
            await expect(self.auto_join).to_be_checked(timeout=self.timeout_ms)
            await expect(self.manual_leave).to_be_checked(timeout=self.timeout_ms)
