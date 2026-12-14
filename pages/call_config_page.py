"""Configure and verify the Call channel of a process."""

import re

from playwright.async_api import Page, expect

from locators import call_locators as loc, common_locators
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)
SETTLE_MS = 4000
ADD_ATTEMPTS = 3
ADD_WAIT_MS = 5000


def is_save_response(response) -> bool:
    request = response.request
    return request.method in ("POST", "PUT", "PATCH") and "AOPsStatFetch" not in (
        request.post_data or ""
    )


class CallConfigPage(BasePage):
    def __init__(self, page: Page, timeout_ms: int = 30000) -> None:
        super().__init__(page)
        self.timeout_ms = timeout_ms

    def section(self, title: str):
        return self.page.locator(loc.SECTION).filter(has=self.page.get_by_text(title, exact=True))

    async def select_option(self, dropdown: str, option: str) -> None:
        await self.page.locator(dropdown).click()
        choice = self.page.get_by_role(
            common_locators.OPTION_ROLE, name=option, exact=True
        )
        await expect(choice).to_be_visible(timeout=self.timeout_ms)
        await choice.click()

    async def open_call_configuration(self, enable_call: bool = False) -> None:
        basic_info = self.page.get_by_role(
            common_locators.BUTTON_ROLE,
            name=re.compile(re.escape(loc.BASIC_INFO)),
        )
        await expect(basic_info).to_be_visible(timeout=self.timeout_ms)
        await basic_info.click()
        process_code = self.page.locator(loc.CODE)
        await expect(process_code).to_be_visible(timeout=self.timeout_ms)
        if enable_call:
            await self.page.locator(loc.EDIT).first.click()
            checkbox = self.page.locator(loc.CALL_CHANNEL_CHECKBOX)
            await expect(checkbox).to_be_attached(timeout=self.timeout_ms)
            if not await checkbox.is_checked():
                await self.page.locator(loc.CALL_CHANNEL_LABEL).click()
        menu = self.page.locator(loc.CHANNEL_CONFIGURATION_NAVIGATION)
        if await menu.count() == 0:
            menu = self.page.get_by_text(loc.CHANNEL_CONFIGURATION, exact=True)
        await expect(menu).to_be_visible(timeout=self.timeout_ms)
        await menu.click()
        call = self.page.get_by_role(
            common_locators.BUTTON_ROLE,
            name=re.compile(rf"{re.escape(loc.CALL)}$"),
        )
        await expect(call).to_be_visible(timeout=self.timeout_ms)
        await call.click()
        await expect(self.page.locator(loc.MEDIA_SERVER)).to_be_visible(timeout=self.timeout_ms)

    async def ensure_editable(self) -> None:
        if not await self.page.locator(loc.EXTERNAL_REGEX).is_editable():
            await self.page.locator(loc.EDIT).first.click()
            await expect(self.page.locator(loc.EXTERNAL_REGEX)).to_be_editable(
                timeout=self.timeout_ms
            )

    async def add_entry(self, title: str, values: dict, function: str | None = None) -> None:
        section = self.section(title)
        added = section.get_by_text(values["name"], exact=True)
        for attempt in range(ADD_ATTEMPTS):
            await self.ensure_editable()
            await section.locator(loc.ENTRY_NAME).fill(values["name"])
            await section.locator(loc.ENTRY_PATTERN).fill(values["pattern"])
            await section.locator(loc.ENTRY_PREFIX).fill(values["prefix"])
            if function:
                await self.select_option(loc.CALL_FUNCTIONS, function)
            await section.get_by_role(
                common_locators.BUTTON_ROLE, name=loc.ADD, exact=True
            ).click()
            try:
                await expect(added).to_be_visible(timeout=ADD_WAIT_MS)
                return
            except AssertionError:
                if attempt == ADD_ATTEMPTS - 1:
                    raise

    async def configure(self, data) -> None:
        async with log_operation(logger, "Call channel configured", self.page):
            await self.open_call_configuration(enable_call=True)
            # The page reloads its data after opening and resets the form, undoing an early Edit.
            await self.page.wait_for_timeout(SETTLE_MS)
            await self.page.locator(loc.EDIT).first.click()
            dropdown = self.page.locator(loc.MEDIA_SERVER)
            await expect(dropdown).not_to_have_class(
                re.compile("ng-select-disabled"), timeout=self.timeout_ms
            )
            await self.select_option(loc.MEDIA_SERVER, data.CALL_MEDIA_SERVER)
            await expect(dropdown).to_contain_text(data.CALL_MEDIA_SERVER, timeout=self.timeout_ms)
            await self.page.locator(loc.EXTERNAL_REGEX).fill(data.CALL_EXTERNAL_REGEX)
            await self.page.locator(loc.INTERNAL_REGEX).fill(data.CALL_INTERNAL_REGEX)
            toggle = self.page.locator(loc.ALLOW_DIAL_BACK)
            if await toggle.is_checked() != data.CALL_ALLOW_DIAL_BACK:
                await self.page.get_by_text(loc.ALLOW_DIAL_BACK_LABEL, exact=True).click()
            if data.CALL_ALLOW_DIAL_BACK:
                await expect(toggle).to_be_checked(timeout=self.timeout_ms)
            treatment = data.CALL_CALLER_ID_TREATMENT
            await self.add_entry(loc.CALLER_ID_TREATMENT, treatment, treatment["function"])
            await self.page.locator(loc.MAX_ATTEMPT_COUNT).fill(data.CALL_MAX_ATTEMPT_COUNT)
            await self.select_option(loc.DIAL_TIMEOUT, data.CALL_DIAL_TIMEOUT)
            await self.add_entry(loc.DIAL_PLAN, data.CALL_DIAL_PLAN)
            submit = self.page.get_by_role(
                common_locators.BUTTON_ROLE, name=loc.SUBMIT, exact=True
            )
            await submit.scroll_into_view_if_needed()
            await expect(submit).to_be_enabled(timeout=self.timeout_ms)
            async with self.page.expect_response(
                is_save_response, timeout=self.timeout_ms
            ) as saved:
                await submit.click()
            response = await saved.value
            assert response.ok, f"Call save failed with status {response.status}"

    async def verify(self, data) -> None:
        async with log_operation(
            logger, "Call channel configuration verified", self.page
        ):
            await self.open_call_configuration()
            page = self.page
            await expect(page.locator(loc.MEDIA_SERVER)).to_contain_text(
                data.CALL_MEDIA_SERVER, timeout=self.timeout_ms
            )
            await expect(page.locator(loc.EXTERNAL_REGEX)).to_have_value(
                data.CALL_EXTERNAL_REGEX, timeout=self.timeout_ms
            )
            await expect(page.locator(loc.INTERNAL_REGEX)).to_have_value(
                data.CALL_INTERNAL_REGEX, timeout=self.timeout_ms
            )
            checkbox = page.locator(loc.ALLOW_DIAL_BACK)
            if data.CALL_ALLOW_DIAL_BACK:
                await expect(checkbox).to_be_checked(timeout=self.timeout_ms)
            await expect(page.locator(loc.MAX_ATTEMPT_COUNT)).to_have_value(
                data.CALL_MAX_ATTEMPT_COUNT, timeout=self.timeout_ms
            )
            await expect(page.locator(loc.DIAL_TIMEOUT)).to_contain_text(
                data.CALL_DIAL_TIMEOUT, timeout=self.timeout_ms
            )
            for title, entry in (
                (loc.CALLER_ID_TREATMENT, data.CALL_CALLER_ID_TREATMENT),
                (loc.DIAL_PLAN, data.CALL_DIAL_PLAN),
            ):
                section = self.section(title)
                await section.get_by_text(entry["name"], exact=True).click()
                await expect(section.locator(loc.ENTRY_NAME)).to_have_value(
                    entry["name"], timeout=self.timeout_ms
                )
                await expect(section.locator(loc.ENTRY_PATTERN)).to_have_value(
                    entry["pattern"], timeout=self.timeout_ms
                )
                await expect(section.locator(loc.ENTRY_PREFIX)).to_have_value(
                    entry["prefix"], timeout=self.timeout_ms
                )
                if "function" in entry:
                    await expect(page.locator(loc.CALL_FUNCTIONS)).to_contain_text(
                        entry["function"], timeout=self.timeout_ms
                    )
