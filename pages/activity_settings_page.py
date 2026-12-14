"""Configure and verify process Activity settings."""

from playwright.async_api import Locator, Page, Response, expect

from locators import (
    activity_settings_locators as loc,
    common_locators,
    process_settings_locators as process_loc,
)
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def is_activity_save_response(response: Response) -> bool:
    return response.request.method in {"POST", "PUT", "PATCH"} and (
        "AOPsStatFetch" not in (response.request.post_data or "")
    )


class ActivitySettingsPage(BasePage):
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        super().__init__(page)
        self.timeout_ms = timeout_ms

    def field(self, label: str) -> Locator:
        wrapper = self.page.locator(loc.FLOATING_FIELD).filter(
            has=self.page.get_by_text(label, exact=True)
        )
        return wrapper.locator("input")

    async def open_activity_settings(self) -> None:
        navigation = self.page.locator(process_loc.CONFIGURATION_NAVIGATION)
        await expect(navigation).to_be_visible(timeout=self.timeout_ms)
        await navigation.click()
        await expect(self.page.locator(process_loc.PAGE_LOADER)).to_be_hidden(
            timeout=self.timeout_ms
        )

        tab = self.page.locator(loc.ACTIVITY_TAB).filter(
            has_text=loc.ACTIVITY_TAB_NAME
        )
        await expect(tab).to_have_count(1, timeout=self.timeout_ms)
        await expect(tab).to_be_visible(timeout=self.timeout_ms)
        await tab.click()
        await expect(self.page.locator(process_loc.PAGE_LOADER)).to_be_hidden(
            timeout=self.timeout_ms
        )
        await expect(
            self.page.get_by_text(loc.DISPOSITION_SETTING, exact=True)
        ).to_be_visible(timeout=self.timeout_ms)

    async def set_checkbox(self, selector: str, label: str, checked: bool) -> None:
        checkbox = self.page.locator(selector)
        await expect(checkbox).to_be_attached(timeout=self.timeout_ms)
        if await checkbox.is_checked() != checked:
            await self.page.get_by_text(label, exact=True).click()
        if checked:
            await expect(checkbox).to_be_checked(timeout=self.timeout_ms)
        else:
            await expect(checkbox).not_to_be_checked(timeout=self.timeout_ms)

    async def configure(self, data) -> None:
        async with log_operation(
            logger, "Process Activity settings configured", self.page
        ):
            await self.open_activity_settings()
            edit = self.page.locator(loc.EDIT_BUTTON)
            await expect(edit).to_have_count(1, timeout=self.timeout_ms)
            await edit.click()

            for label, value in (
                (loc.DISPOSE_TIMEOUT_LABEL, data.ACTIVITY_DISPOSE_TIMEOUT),
                (loc.SESSION_TIMEOUT_LABEL, data.ACTIVITY_SESSION_TIMEOUT),
                (loc.PREVIEW_TIMEOUT_LABEL, data.ACTIVITY_PREVIEW_TIMEOUT),
                (
                    loc.PREVIEW_SESSION_TIMEOUT_LABEL,
                    data.ACTIVITY_PREVIEW_SESSION_TIMEOUT,
                ),
            ):
                field = self.field(label)
                await expect(field).to_be_enabled(timeout=self.timeout_ms)
                await field.fill("")
                await field.fill(value)
                await expect(field).to_have_value(value, timeout=self.timeout_ms)

            await self.set_checkbox(
                loc.AUTO_DISPOSE,
                loc.AUTO_DISPOSE_LABEL,
                data.ACTIVITY_AUTO_DISPOSE,
            )
            await self.set_checkbox(
                loc.AUTO_SESSION_COMPLETE,
                loc.AUTO_SESSION_COMPLETE_LABEL,
                data.ACTIVITY_AUTO_SESSION_COMPLETE,
            )

            session_limit = self.page.locator(
                loc.CONTACT_SESSION_LIMIT_OPTION.format(
                    data.ACTIVITY_CONTACT_SESSION_LIMIT
                )
            )
            session_limit_label = self.page.locator(
                loc.CONTACT_SESSION_LIMIT_LABEL.format(
                    data.ACTIVITY_CONTACT_SESSION_LIMIT
                )
            )
            await expect(session_limit_label).to_be_visible(timeout=self.timeout_ms)
            await session_limit_label.click()
            await expect(session_limit).to_be_checked(timeout=self.timeout_ms)

            for selector, label, checked in (
                (
                    loc.CONTACT_ADDRESS_CAN_ADD,
                    loc.CONTACT_ADDRESS_CAN_ADD_LABEL,
                    data.ACTIVITY_CONTACT_ADDRESS_CAN_ADD,
                ),
                (
                    loc.CONTACT_ADDRESS_CAN_EDIT,
                    loc.CONTACT_ADDRESS_CAN_EDIT_LABEL,
                    data.ACTIVITY_CONTACT_ADDRESS_CAN_EDIT,
                ),
                (
                    loc.CONTACT_ADDRESS_CAN_DELETE,
                    loc.CONTACT_ADDRESS_CAN_DELETE_LABEL,
                    data.ACTIVITY_CONTACT_ADDRESS_CAN_DELETE,
                ),
            ):
                await self.set_checkbox(selector, label, checked)

            submit = self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=loc.SUBMIT_BUTTON_NAME,
                exact=True,
            )
            await expect(submit).to_be_enabled(timeout=self.timeout_ms)
            async with self.page.expect_response(
                is_activity_save_response, timeout=self.timeout_ms
            ) as saved:
                await submit.click()
                await expect(
                    self.page.get_by_text(loc.SAVE_SUCCESS_TOAST, exact=True)
                ).to_be_visible(timeout=self.timeout_ms)
            response = await saved.value
            if not response.ok:
                raise RuntimeError(
                    f"Process Activity settings save failed with HTTP {response.status}"
                )

        await self.verify(data)

    async def verify(self, data) -> None:
        async with log_operation(
            logger, "Process Activity settings verified", self.page
        ):
            await self.open_activity_settings()
            for label, value in (
                (loc.DISPOSE_TIMEOUT_LABEL, data.ACTIVITY_DISPOSE_TIMEOUT),
                (loc.SESSION_TIMEOUT_LABEL, data.ACTIVITY_SESSION_TIMEOUT),
                (loc.PREVIEW_TIMEOUT_LABEL, data.ACTIVITY_PREVIEW_TIMEOUT),
                (
                    loc.PREVIEW_SESSION_TIMEOUT_LABEL,
                    data.ACTIVITY_PREVIEW_SESSION_TIMEOUT,
                ),
            ):
                await expect(self.field(label)).to_have_value(
                    value, timeout=self.timeout_ms
                )

            await self.assert_checkbox(
                loc.AUTO_DISPOSE, data.ACTIVITY_AUTO_DISPOSE
            )
            await self.assert_checkbox(
                loc.AUTO_SESSION_COMPLETE,
                data.ACTIVITY_AUTO_SESSION_COMPLETE,
            )
            await expect(
                self.page.locator(
                    loc.CONTACT_SESSION_LIMIT_OPTION.format(
                        data.ACTIVITY_CONTACT_SESSION_LIMIT
                    )
                )
            ).to_be_checked(timeout=self.timeout_ms)
            for selector, checked in (
                (
                    loc.CONTACT_ADDRESS_CAN_ADD,
                    data.ACTIVITY_CONTACT_ADDRESS_CAN_ADD,
                ),
                (
                    loc.CONTACT_ADDRESS_CAN_EDIT,
                    data.ACTIVITY_CONTACT_ADDRESS_CAN_EDIT,
                ),
                (
                    loc.CONTACT_ADDRESS_CAN_DELETE,
                    data.ACTIVITY_CONTACT_ADDRESS_CAN_DELETE,
                ),
            ):
                await self.assert_checkbox(selector, checked)

    async def assert_checkbox(self, selector: str, checked: bool) -> None:
        checkbox = self.page.locator(selector)
        if checked:
            await expect(checkbox).to_be_checked(timeout=self.timeout_ms)
        else:
            await expect(checkbox).not_to_be_checked(timeout=self.timeout_ms)
