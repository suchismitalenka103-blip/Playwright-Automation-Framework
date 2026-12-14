"""Configure and verify Call channel recording settings."""

from playwright.async_api import Page, Response, expect

from locators import common_locators, recording_locators as loc
from pages.call_config_page import CallConfigPage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def is_recording_save_response(response: Response) -> bool:
    return (
        response.request.method == "PUT"
        and "/gravity-api/v1/e/aops/" in response.url
        and response.url.endswith("/aopsproperties")
    )


def is_properties_fetch_response(response: Response) -> bool:
    return (
        response.request.method == "GET"
        and "/gravity-api/v1/e/aops/" in response.url
        and "/aopsproperties" in response.url
    )


class RecordingSettingsPage:
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        self.page = page
        self.timeout_ms = timeout_ms

    async def open(self) -> None:
        tab = self.page.locator(loc.RECORDING_TAB).filter(
            has_text=loc.RECORDING_TAB_NAME
        )
        if not await tab.is_visible():
            async with self.page.expect_response(
                is_properties_fetch_response, timeout=self.timeout_ms
            ) as properties:
                await CallConfigPage(
                    self.page, timeout_ms=self.timeout_ms
                ).open_call_configuration()
            response = await properties.value
            if not response.ok:
                raise RuntimeError(
                    f"Recording settings fetch failed with HTTP {response.status}"
                )
            tab = self.page.locator(loc.RECORDING_TAB).filter(
                has_text=loc.RECORDING_TAB_NAME
            )
        await expect(tab).to_be_visible(timeout=self.timeout_ms)
        await tab.click()
        await expect(self.page.locator(loc.MODE)).to_be_visible(
            timeout=self.timeout_ms
        )

    async def select(self, selector: str, option_name: str) -> None:
        dropdown = self.page.locator(selector)
        await expect(dropdown).to_be_enabled(timeout=self.timeout_ms)
        await dropdown.click()
        option = self.page.get_by_role(
            common_locators.OPTION_ROLE, name=option_name, exact=True
        )
        await expect(option).to_be_visible(timeout=self.timeout_ms)
        await option.click()
        await expect(dropdown).to_contain_text(
            option_name, timeout=self.timeout_ms
        )

    async def values(self) -> tuple[str, str, str, bool]:
        mode = " ".join(
            (await self.page.locator(loc.MODE).inner_text()).split()
        )
        duration = await self.page.locator(loc.BEEP_DURATION).input_value()
        media_type = " ".join(
            (await self.page.locator(loc.MEDIA_TYPE).inner_text()).split()
        )
        post_recording = await self.page.locator(
            loc.POST_RECORDING_ENABLED
        ).is_checked()
        return mode, duration, media_type, post_recording

    async def configure(self, data) -> None:
        async with log_operation(
            logger, "Call recording settings configured", self.page
        ):
            await self.open()
            edit = self.page.locator(loc.EDIT_BUTTON)
            await expect(edit).to_be_visible(timeout=self.timeout_ms)
            await edit.first.click()

            await self.select(loc.MODE, data.RECORDING_MODE)
            duration = self.page.locator(loc.BEEP_DURATION)
            await expect(duration).to_be_editable(timeout=self.timeout_ms)
            await duration.fill(data.RECORDING_BEEP_DURATION)
            await self.select(loc.MEDIA_TYPE, data.RECORDING_MEDIA_TYPE)

            post_recording = self.page.locator(loc.POST_RECORDING_ENABLED)
            if not await post_recording.is_checked():
                await self.page.get_by_text(
                    loc.POST_RECORDING_LABEL, exact=True
                ).click()
            await expect(post_recording).to_be_checked(
                timeout=self.timeout_ms
            )

            submit = self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=loc.SUBMIT_BUTTON,
                exact=True,
            )
            await expect(submit).to_be_enabled(timeout=self.timeout_ms)
            async with self.page.expect_response(
                is_recording_save_response, timeout=self.timeout_ms
            ) as saved:
                await submit.click()
            response = await saved.value
            if not response.ok:
                raise RuntimeError(
                    f"Recording settings save failed with HTTP {response.status}"
                )

        await self.verify(data)

    async def verify(self, data) -> None:
        async with log_operation(
            logger, "Call recording settings verified", self.page
        ):
            await self.open()
            await expect(
                self.page.locator(loc.MODE).locator(loc.SELECTED_VALUE)
            ).to_have_text(data.RECORDING_MODE, timeout=self.timeout_ms)
            await expect(
                self.page.locator(loc.BEEP_DURATION)
            ).to_have_value(data.RECORDING_BEEP_DURATION, timeout=self.timeout_ms)
            await expect(
                self.page.locator(loc.MEDIA_TYPE).locator(loc.SELECTED_VALUE)
            ).to_have_text(data.RECORDING_MEDIA_TYPE, timeout=self.timeout_ms)
            await expect(
                self.page.locator(loc.POST_RECORDING_ENABLED)
            ).to_be_checked(timeout=self.timeout_ms)
            expected = (
                data.RECORDING_MODE,
                data.RECORDING_BEEP_DURATION,
                data.RECORDING_MEDIA_TYPE,
                data.RECORDING_POST_ENABLED,
            )
            actual = await self.values()
            if actual != expected:
                raise AssertionError(
                    f"Call recording settings mismatch: expected {expected!r}, "
                    f"got {actual!r}"
                )
