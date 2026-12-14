"""Configure and verify Call CDN and CallerId mappings."""

import re
from datetime import datetime, timedelta, timezone

from playwright.async_api import Page, expect

from locators import call_mapping_locators as loc, common_locators
from pages.call_config_page import CallConfigPage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def is_cdn_save_response(response) -> bool:
    return response.request.method in {"POST", "PUT", "PATCH"} and (
        "/e/aopscdn" in response.url.lower()
    )


def is_caller_id_save_response(response) -> bool:
    return response.request.method in {"POST", "PUT", "PATCH"} and (
        "/e/aopscallerid" in response.url.lower()
    )


def mapping_timestamp() -> str:
    india = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(india).strftime("%Y%m%d_%H%M%S_%f")


class CallMappingPage:
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        self.page = page
        self.timeout_ms = timeout_ms

    async def open(self) -> None:
        await CallConfigPage(
            self.page, timeout_ms=self.timeout_ms
        ).open_call_configuration()
        mapping_tab = self.page.locator(loc.MAPPING_TAB).filter(
            has_text=loc.MAPPING_TAB_NAME
        )
        await expect(mapping_tab).to_be_visible(timeout=self.timeout_ms)
        await mapping_tab.click()
        await expect(self.page.locator(loc.PAGE_LOADER)).to_be_hidden(
            timeout=self.timeout_ms
        )
        await expect(
            self.page.get_by_text(loc.CDN_HEADER, exact=True)
        ).to_be_visible(timeout=self.timeout_ms)
        await expect(
            self.page.locator(loc.EDIT_BUTTON).first
        ).to_be_visible(timeout=self.timeout_ms)

    async def _edit(self) -> None:
        edit = self.page.locator(loc.EDIT_BUTTON)
        if await edit.is_visible():
            await edit.first.click()
            await expect(edit).to_be_hidden(timeout=self.timeout_ms)

    async def _enable(self, selector: str) -> None:
        checkbox = self.page.locator(selector)
        await expect(checkbox).to_be_attached(timeout=self.timeout_ms)
        if not await checkbox.is_checked():
            await checkbox.locator(loc.TOGGLE_SLIDER).click()
            await expect(checkbox).to_be_checked(timeout=self.timeout_ms)

    async def _select(self, dropdown, value: str) -> None:
        await expect(dropdown).to_be_enabled(timeout=self.timeout_ms)
        await dropdown.click()
        option = self.page.get_by_role(
            common_locators.OPTION_ROLE, name=value, exact=True
        )
        await expect(option).to_be_visible(timeout=self.timeout_ms)
        await option.click()
        await expect(dropdown).to_contain_text(
            value, timeout=self.timeout_ms
        )

    async def _choose_address(self, panel, address: str):
        address_dropdown = panel.locator(
            f"{loc.ADDRESS_DROPDOWN}:visible"
        ).first
        await self._select(address_dropdown, address)
        return address_dropdown

    async def _add_address(self, panel) -> None:
        add_address = panel.locator(
            f"{loc.ADD_ADDRESS_BUTTON}:visible"
        ).first
        await expect(add_address).to_be_enabled(timeout=self.timeout_ms)
        await add_address.click()

    async def _submit(
        self, container, response_matcher
    ) -> None:
        submit = container.locator(f"{loc.SUBMIT_BUTTON}:visible").first
        await expect(submit).to_be_enabled(timeout=self.timeout_ms)
        async with self.page.expect_response(
            response_matcher, timeout=self.timeout_ms
        ) as saved:
            await submit.click()
        response = await saved.value
        if not response.ok:
            raise RuntimeError(
                f"Call mapping save failed with HTTP {response.status}"
            )

    async def configure(self, data, workflow_name: str) -> None:
        timestamp = mapping_timestamp()
        cdn_code = f"{data.CDN_CODE_PREFIX}_{timestamp}"
        caller_id_name = f"{data.CALLER_ID_NAME_PREFIX}_{timestamp}"

        async with log_operation(
            logger, "Call CDN and CallerId mappings configured", self.page
        ):
            await self.open()
            await self._edit()
            await self._enable(loc.GLOBAL_ENABLE)
            await self._enable(loc.CDN_ENABLE)
            await self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=re.compile(r"Add new Cdn", re.IGNORECASE),
            ).click()

            workflow_toggle = self.page.locator(loc.CDN_WORKFLOW_TOGGLE)
            cdn_panel = self.page.locator(
                'div.platform_ac_pane:has(input[name="EnableWorkFlow"])'
            )
            cdn_container = cdn_panel.locator("xpath=..")
            await cdn_panel.locator(
                f"{loc.CDN_CODE}:visible"
            ).first.fill(cdn_code)

            cdn_trunk = cdn_panel.locator(loc.TRUNK_DROPDOWN).first
            await self._select(cdn_trunk, data.TRUNK_NAME)
            await self._choose_address(cdn_panel, data.ADDRESS)
            await self._add_address(cdn_panel)

            workflow_dropdown = cdn_panel.locator(
                loc.CDN_WORKFLOW_FIELD
            )
            await self._select(workflow_dropdown, workflow_name)
            await self._enable(loc.CDN_WORKFLOW_TOGGLE)
            await self._submit(
                cdn_container,
                is_cdn_save_response,
            )

            await self._edit()
            await self._enable(loc.GLOBAL_ENABLE)
            await self._enable(loc.CALLER_ID_ENABLE)

            caller_trunk = self.page.locator(
                f".tab-content {loc.TRUNK_DROPDOWN}:visible"
            ).first
            await self._select(caller_trunk, data.TRUNK_NAME)
            caller_address_row = self.page.locator(
                f".tab-content .row.gx-2:has({loc.CALLER_ID_NAME})"
            ).last
            await expect(caller_address_row).to_be_visible(
                timeout=self.timeout_ms
            )
            await self._choose_address(caller_address_row, data.ADDRESS)
            caller_name = caller_address_row.locator(loc.CALLER_ID_NAME)
            await expect(caller_name).to_be_enabled(
                timeout=self.timeout_ms
            )
            await caller_name.fill(caller_id_name)
            await self._add_address(caller_address_row)
            caller_container = self.page.locator(
                ".tab-content .border.border-light-subtle.rounded-4"
            ).last
            await self._submit(
                caller_container,
                is_caller_id_save_response,
            )

        await self.verify(data, cdn_code, caller_id_name, workflow_name)

    async def verify(
        self, data, cdn_code: str, caller_id_name: str, workflow_name: str
    ) -> None:
        async with log_operation(
            logger, "Call CDN and CallerId mappings verified", self.page
        ):
            await self.open()
            await self.page.reload()
            await self.page.wait_for_url("**/Call", timeout=self.timeout_ms)
            mapping_tab = self.page.locator(loc.MAPPING_TAB).filter(
                has_text=loc.MAPPING_TAB_NAME
            )
            await expect(mapping_tab).to_be_visible(timeout=self.timeout_ms)
            await mapping_tab.click()
            await expect(self.page.locator(loc.PAGE_LOADER)).to_be_hidden(
                timeout=self.timeout_ms
            )
            cdn_card = self.page.get_by_role(
                common_locators.BUTTON_ROLE,
                name=re.compile(re.escape(cdn_code)),
            )
            await expect(cdn_card).to_be_visible(timeout=self.timeout_ms)
            await cdn_card.click()
            for value in (cdn_code, data.TRUNK_NAME):
                await expect(
                    self.page.get_by_text(value, exact=True).first
                ).to_be_visible(timeout=self.timeout_ms)
            await expect(
                self.page.get_by_text(workflow_name, exact=True)
            ).to_be_visible(timeout=self.timeout_ms)
            caller_mapping = re.compile(
                rf"{re.escape(data.ADDRESS)}\s*\({re.escape(caller_id_name)}\)"
            )
            await expect(
                self.page.get_by_text(caller_mapping).first
            ).to_be_visible(timeout=self.timeout_ms)
