"""Create and verify a process Workflow."""

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError, expect

from locators import common_locators, workflow_locators as loc
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def workflow_code(prefix: str) -> str:
    india = timezone(timedelta(hours=5, minutes=30))
    return f"{prefix}_{datetime.now(india):%Y%m%d_%H%M%S_%f}"


class WorkflowPage:
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        self.page = page
        self.timeout_ms = timeout_ms

    async def open(self) -> None:
        path = urlparse(self.page.url).path.rstrip("/")
        if path.endswith("/Workflow"):
            return

        nav = self.page.locator(loc.WORKFLOW_NAV).filter(
            has_text=loc.WORKFLOW_NAV_NAME
        )
        await expect(nav).to_be_visible(timeout=self.timeout_ms)
        await nav.click()
        await self.page.wait_for_url("**/Workflow", timeout=self.timeout_ms)

    async def _wait_for_save_transition(self, timeout_ms: int) -> None:
        await self.page.wait_for_function(
            """(submitText) => {
                const path = location.pathname.replace(/\\/$/, "");
                if (path.endsWith("/Workflow")) return true;
                const submit = Array.from(
                    document.querySelectorAll("button")
                ).find(button => button.innerText.trim() === submitText);
                return Boolean(
                    submit
                    && !submit.disabled
                    && submit.getClientRects().length > 0
                );
            }""",
            arg=loc.SUBMIT_BUTTON,
            timeout=timeout_ms,
        )

    async def configure(self, data) -> str:
        if data.WORKFLOW_CHANNEL != "Call":
            raise ValueError(
                f"Only the Call Workflow channel is supported, got "
                f"{data.WORKFLOW_CHANNEL!r}"
            )
        code = workflow_code(data.WORKFLOW_CODE_PREFIX)
        name = code

        async with log_operation(logger, "Process Workflow configured", self.page):
            await self.open()
            await self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=loc.ADD_NEW_BUTTON,
            ).click()

            await self.page.locator(loc.CODE).fill(code)
            await self.page.locator(loc.NAME).fill(name)

            channel = self.page.locator(loc.CHANNEL)
            await channel.click()
            option = self.page.get_by_role(
                loc.OPTION_ROLE, name=data.WORKFLOW_CHANNEL, exact=True
            )
            await expect(option).to_be_visible(timeout=self.timeout_ms)
            await option.click()
            await expect(channel).to_contain_text(
                data.WORKFLOW_CHANNEL, timeout=self.timeout_ms
            )

            await self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=loc.GENERATE_BUTTON,
                exact=True,
            ).click()
            editor = self.page.frame_locator(loc.EDITOR_IFRAME)
            await expect(
                editor.get_by_text(loc.EDITOR_READY_TEXT, exact=True)
            ).to_be_visible(timeout=self.timeout_ms)
            save = self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=loc.SAVE_BUTTON,
                exact=True,
            )
            await expect(save).to_be_visible(timeout=self.timeout_ms)
            await expect(save).to_be_enabled(timeout=self.timeout_ms)
            await save.scroll_into_view_if_needed()
            await save.click()

            submit = self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=loc.SUBMIT_BUTTON,
                exact=True,
            )
            try:
                await self._wait_for_save_transition(
                    min(self.timeout_ms, 5_000)
                )
            except PlaywrightTimeoutError:
                path = urlparse(self.page.url).path.rstrip("/")
                if (
                    not path.endswith("/Workflow/Add")
                    or not await save.is_visible()
                    or not await save.is_enabled()
                    or (
                        await submit.is_visible()
                        and await submit.is_enabled()
                    )
                ):
                    raise
                logger.warning(
                    "Workflow Save did not transition the editor; retrying once"
                )
                await save.click()
                await self._wait_for_save_transition(self.timeout_ms)

            if await submit.is_visible():
                await expect(submit).to_be_enabled(timeout=self.timeout_ms)
                await submit.click()

            await self.page.wait_for_url(
                re.compile(r".*/Workflow(?:\?.*)?$"),
                timeout=self.timeout_ms,
            )

        await self.verify(name, code, data.WORKFLOW_CHANNEL)
        return name

    async def verify(self, name: str, code: str, channel: str) -> None:
        if channel != "Call":
            raise ValueError(
                f"Only the Call Workflow channel can be verified, got "
                f"{channel!r}"
            )
        async with log_operation(logger, "Process Workflow verified", self.page):
            path = urlparse(self.page.url).path.rstrip("/")
            if path.endswith("/Workflow"):
                await self.page.reload()
                await self.page.wait_for_url(
                    "**/Workflow", timeout=self.timeout_ms
                )
                await expect(
                    self.page.get_by_role(
                        common_locators.BUTTON_ROLE,
                        name=loc.ADD_NEW_BUTTON,
                    )
                ).to_be_visible(timeout=self.timeout_ms)
            else:
                await self.open()

            search = self.page.get_by_placeholder(loc.SEARCH_PLACEHOLDER)
            if await search.is_visible():
                await search.fill(name)
                await search.press("Enter")

            row = self.page.locator(loc.WORKFLOW_ROWS).filter(
                has=self.page.get_by_text(name, exact=True)
            ).first
            await expect(row).to_be_visible(timeout=self.timeout_ms)
            await expect(row).to_contain_text(code, timeout=self.timeout_ms)
            await expect(
                row.locator(loc.CALL_CHANNEL_ICON)
            ).to_be_visible(timeout=self.timeout_ms)
