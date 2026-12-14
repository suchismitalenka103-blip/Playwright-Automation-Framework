"""Create a Call skill, assign an agent, and verify the saved skill."""

import re
from datetime import datetime

from playwright.async_api import Page, expect

from locators import common_locators, skill_locators as loc
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def skill_code(prefix: str) -> str:
    return f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


class SkillPage:
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        self.page = page
        self.timeout_ms = timeout_ms

    async def open(self) -> None:
        navigation = self.page.locator(loc.SKILL_NAVIGATION).filter(
            has_text=re.compile(r"^\s*Skill\s*$")
        )
        await expect(navigation).to_be_visible(timeout=self.timeout_ms)
        await navigation.click()
        await expect(
            self.page.locator(loc.ADD_NEW_BUTTON)
        ).to_be_visible(timeout=self.timeout_ms)

    async def _assign_agent(self, login_id: str) -> None:
        agents_section = self.page.get_by_text(
            loc.AGENTS_HEADER, exact=True
        ).locator(
            'xpath=ancestor::*[self::div or self::section]'
            '[.//button[@ngbtooltip="Add"]][1]'
        )
        add_agent = agents_section.locator(loc.ADD_AGENT_BUTTON)
        await expect(add_agent).to_be_visible(timeout=self.timeout_ms)
        await expect(add_agent).to_be_enabled(timeout=self.timeout_ms)
        await add_agent.click()
        dialog = self.page.locator(loc.DIALOG).last
        await expect(dialog).to_be_visible(timeout=self.timeout_ms)

        search = dialog.locator(loc.AGENT_SEARCH)
        await expect(search).to_be_visible(timeout=self.timeout_ms)
        await search.fill(login_id)
        await search.press("Enter")

        login_text = self.page.get_by_text(
            re.compile(rf"^\s*{re.escape(login_id)}\s*$", re.IGNORECASE)
        )
        row = dialog.locator(loc.AGENT_ROWS).filter(
            has=login_text
        ).first
        await expect(row).to_be_visible(timeout=self.timeout_ms)
        checkbox = row.locator('input[type="checkbox"]')
        if await checkbox.count():
            if not await checkbox.is_checked():
                await checkbox.check()
        else:
            await row.click()

        dialog_submit = dialog.get_by_role(
            common_locators.BUTTON_ROLE,
            name=loc.SUBMIT_BUTTON,
            exact=True,
        )
        await expect(dialog_submit).to_be_enabled(timeout=self.timeout_ms)
        await dialog_submit.click()
        await expect(dialog).to_be_hidden(timeout=self.timeout_ms)

    async def configure(self, data) -> str:
        code = skill_code(data.SKILL_CODE_PREFIX)
        async with log_operation(
            logger, "Call skill configured and agent assigned", self.page
        ):
            await self.open()
            await self.page.locator(loc.ADD_NEW_BUTTON).click()

            await self.page.locator(loc.CODE).fill(code)
            name = self.page.locator(loc.NAME)
            if await name.count():
                await name.fill(code)

            channel = self.page.locator(loc.CHANNEL)
            if await channel.count():
                await channel.first.click()
                option = self.page.get_by_role(
                    common_locators.OPTION_ROLE,
                    name=data.SKILL_CHANNEL,
                    exact=True,
                )
                await expect(option).to_be_visible(timeout=self.timeout_ms)
                await option.click()
                await expect(channel.first).to_contain_text(
                    data.SKILL_CHANNEL, timeout=self.timeout_ms
                )
            else:
                call_channel = self.page.locator(loc.CALL_CHANNEL)
                await expect(call_channel).to_be_attached(
                    timeout=self.timeout_ms
                )
                if not await call_channel.is_checked():
                    await self.page.get_by_text(
                        data.SKILL_CHANNEL, exact=True
                    ).click()
                await expect(call_channel).to_be_checked(
                    timeout=self.timeout_ms
                )

            await self._assign_agent(data.AGENT_LOGIN_ID)
            submit = self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=loc.SUBMIT_BUTTON,
                exact=True,
            ).last
            await expect(submit).to_be_enabled(timeout=self.timeout_ms)
            await submit.click()
            await expect(
                self.page.get_by_text(loc.SUCCESS_TOAST, exact=True)
            ).to_be_visible(timeout=self.timeout_ms)

            await self.open()
            search = self.page.locator(loc.SEARCH_INPUT).first
            if await search.count():
                await search.fill(code)
                await search.press("Enter")
            row = self.page.locator(loc.SKILL_ROWS).filter(
                has=self.page.get_by_text(code, exact=True)
            ).first
            await expect(row).to_be_visible(timeout=self.timeout_ms)
            await row.click()
            await expect(
                self.page.get_by_text(
                    re.compile(
                        rf"^\s*{re.escape(data.AGENT_LOGIN_ID)}\s*$",
                        re.IGNORECASE,
                    )
                )
            ).to_be_visible(timeout=self.timeout_ms)

        return code
