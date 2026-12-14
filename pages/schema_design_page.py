"""Create and verify the customer schema in the Schema Design widget."""
import time

from playwright.async_api import FrameLocator, Page, expect

from config.schema_data import SchemaAttribute
from locators import common_locators, schema_locators as loc
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)
ATTRIBUTE_COUNT = 32


class SchemaDesignPage(BasePage):
    def __init__(self, page: Page, timeout_ms: int = 30000) -> None:
        super().__init__(page)
        self.timeout_ms = timeout_ms

    @property
    def schema(self) -> FrameLocator:
        return self.page.frame_locator(loc.FRAME)

    async def open(self) -> None:
        navigation = self.page.locator(loc.SCHEMA_DESIGN_NAVIGATION).filter(
            has_text=loc.SCHEMA_DESIGN
        )
        await expect(navigation).to_have_count(1, timeout=self.timeout_ms)
        await expect(navigation).to_be_visible(timeout=self.timeout_ms)
        await navigation.click()
        ready = self.schema.locator(f'{loc.BASE_ATTRIBUTE_SIZE_32}, {loc.CODE}').first
        await expect(ready).to_be_attached(timeout=self.timeout_ms)

    async def reopen_after_save(self) -> None:
        basic_info = self.page.locator(loc.BASIC_INFO_NAVIGATION).filter(
            has_text=loc.BASIC_INFO
        )
        await expect(basic_info).to_have_count(1, timeout=self.timeout_ms)
        await expect(basic_info).to_be_visible(timeout=self.timeout_ms)
        await basic_info.click()
        await self.open()

    async def ensure_32_rows(self) -> None:
        size32 = self.schema.locator(loc.BASE_ATTRIBUTE_SIZE_32)
        if await size32.count():
            if not await size32.is_checked():
                await size32.check()
            await self.save()
        await expect(self.schema.locator(loc.CODE)).to_have_count(
            ATTRIBUTE_COUNT, timeout=self.timeout_ms
        )

    async def save(self, wait_for_success_toast: bool = False) -> None:
        submit = self.schema.locator(loc.SUBMIT)
        await expect(submit).to_be_enabled(timeout=self.timeout_ms)
        await submit.click()
        if wait_for_success_toast:
            toast = self.schema.get_by_text(
                loc.SCHEMA_SAVE_SUCCESS_TOAST, exact=True
            )
            await expect(toast).to_be_visible(timeout=self.timeout_ms)
            await expect(toast).to_be_hidden(timeout=self.timeout_ms)

    async def dismiss_extension_prompt(self) -> None:
        ignore_button = self.schema.locator(loc.IGNORE_EXTENSION)
        await expect(ignore_button).to_be_visible(timeout=self.timeout_ms)
        await ignore_button.click()
        await expect(ignore_button).to_be_hidden(timeout=self.timeout_ms)

        iframe = await self.page.locator(loc.FRAME).element_handle()
        if iframe is None:
            raise RuntimeError("Schema Design iframe was not found after dismissing the prompt")
        frame = await iframe.content_frame()
        if frame is None:
            raise RuntimeError("Schema Design iframe did not expose a content frame")
        await frame.wait_for_load_state("load", timeout=self.timeout_ms)
        await expect(self.schema.locator(loc.CODE)).to_have_count(
            ATTRIBUTE_COUNT, timeout=self.timeout_ms
        )

    async def configure(self, attributes: tuple[SchemaAttribute, ...]) -> None:
        if len(attributes) != ATTRIBUTE_COUNT:
            raise ValueError(f"Schema Design requires exactly {ATTRIBUTE_COUNT} attributes")

        async with log_operation(logger, "Customer schema configured", self.page):
            await self.open()
            await self.ensure_32_rows()
            await self.dismiss_extension_prompt()
            rows = self.schema.locator(loc.ROWS)
            await expect(rows).to_have_count(ATTRIBUTE_COUNT, timeout=self.timeout_ms)

            for index, attribute in enumerate(attributes):
                row = rows.nth(index)
                datatype = row.locator(loc.DATATYPE_CONTROL)
                await datatype.click()
                option = self.schema.get_by_role(
                    common_locators.OPTION_ROLE,
                    name=attribute.datatype,
                    exact=True,
                )
                time.sleep(2)
                await expect(option).to_be_visible(timeout=self.timeout_ms)
                await option.click()
                await expect(row.locator(loc.DATATYPE_VALUE)).to_have_text(
                    attribute.datatype, timeout=self.timeout_ms
                )

                code = row.locator(loc.CODE)
                name = row.locator(loc.NAME)
                await code.fill(attribute.code)
                await expect(code).to_have_value(attribute.code, timeout=self.timeout_ms)
                await name.fill(attribute.name)
                await expect(name).to_have_value(attribute.name, timeout=self.timeout_ms)

                for selector in (loc.DISPLAYABLE, loc.ALLOW_NULL, loc.EDITABLE):
                    checkbox = row.locator(selector)
                    if not await checkbox.is_checked():
                        await checkbox.check()
                for selector in (loc.UNIQUE_PROCESS, loc.IS_KEY, loc.IS_ENCRYPTABLE):
                    checkbox = row.locator(selector)
                    if await checkbox.is_checked():
                        await checkbox.uncheck()

            await self.save(wait_for_success_toast=True)
            await self.reopen_after_save()

    async def verify(self, attributes: tuple[SchemaAttribute, ...]) -> None:
        if len(attributes) != ATTRIBUTE_COUNT:
            raise ValueError(f"Schema Design requires exactly {ATTRIBUTE_COUNT} attributes")

        async with log_operation(logger, "Customer schema verified", self.page):
            rows = self.schema.locator(loc.ROWS)
            await expect(rows).to_have_count(ATTRIBUTE_COUNT, timeout=self.timeout_ms)

            for index, attribute in enumerate(attributes):
                row = rows.nth(index)
                await expect(row.locator(loc.CODE)).to_have_value(
                    attribute.code, timeout=self.timeout_ms
                )
                await expect(row.locator(loc.NAME)).to_have_value(
                    attribute.name, timeout=self.timeout_ms
                )
                await expect(row.locator(loc.DATATYPE_VALUE)).to_have_text(
                    attribute.datatype, timeout=self.timeout_ms
                )
                for selector in (loc.DISPLAYABLE, loc.ALLOW_NULL, loc.EDITABLE):
                    await expect(row.locator(selector)).to_be_checked(
                        timeout=self.timeout_ms
                    )
                for selector in (loc.UNIQUE_PROCESS, loc.IS_KEY, loc.IS_ENCRYPTABLE):
                    await expect(row.locator(selector)).not_to_be_checked(
                        timeout=self.timeout_ms
                    )
