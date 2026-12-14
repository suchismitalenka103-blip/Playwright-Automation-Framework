"""Configure and verify Call channel Media Trunk mappings."""

from playwright.async_api import Locator, Page, Response, expect

from locators import call_locators, common_locators, media_trunk_locators as loc
from pages.base_page import BasePage
from pages.call_config_page import CallConfigPage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def is_trunk_save_response(response: Response) -> bool:
    return response.request.method in {"POST", "PUT", "PATCH"} and (
        "AOPsStatFetch" not in (response.request.post_data or "")
    )


def is_trunk_fetch_response(response: Response) -> bool:
    return response.request.method == "GET" and "/e/aopsmediatrunk" in response.url


class MediaTrunkPage(BasePage):
    def __init__(self, page: Page, timeout_ms: int = 30_000) -> None:
        super().__init__(page)
        self.timeout_ms = timeout_ms

    @property
    def rows(self) -> Locator:
        return self.page.locator(loc.TRUNK_ROWS)

    async def open(self) -> Response:
        media_server = self.page.locator(call_locators.MEDIA_SERVER)
        if not await media_server.is_visible():
            await CallConfigPage(
                self.page, timeout_ms=self.timeout_ms
            ).open_call_configuration()
        tab = self.page.locator(loc.MEDIA_TRUNK_TAB).filter(
            has_text=loc.MEDIA_TRUNK_TAB_NAME
        )
        await expect(tab).to_be_visible(timeout=self.timeout_ms)
        async with self.page.expect_response(
            is_trunk_fetch_response, timeout=self.timeout_ms
        ) as fetched:
            await tab.click()
        response = await fetched.value
        await expect(self.page.locator(loc.PAGE_LOADER)).to_be_hidden(
            timeout=self.timeout_ms
        )
        await expect(
            self.rows.first.locator(loc.TRUNK_DROPDOWN)
        ).to_be_visible(timeout=self.timeout_ms)
        return response

    async def saved_mappings(self, response: Response) -> list[tuple[str, str]]:
        payload = await response.json()
        if (
            response.status == 500
            and isinstance(payload, dict)
            and payload.get("EvCode") == "EntityNotFound"
            and payload.get("EntityName") == "AOPsMediaTrunk"
        ):
            return []
        if not response.ok:
            error = (
                payload.get("EvCode", "unknown error")
                if isinstance(payload, dict)
                else "invalid response"
            )
            raise RuntimeError(
                f"Media Trunk fetch failed with HTTP {response.status}: "
                f"{error}"
            )
        entities = payload.get("Entities") if isinstance(payload, dict) else None
        if not isinstance(entities, list):
            raise RuntimeError("Media Trunk fetch returned an invalid entity list")

        mappings = []
        for entity in entities:
            trunk = entity.get("XTrunk") if isinstance(entity, dict) else None
            name = trunk.get("Name") if isinstance(trunk, dict) else None
            if not isinstance(name, str):
                raise RuntimeError("Media Trunk fetch returned an entity without a trunk name")
            mappings.append((name, str(entity.get("Priority", ""))))
        return mappings

    async def mapping_values(self) -> list[tuple[str, str]]:
        values = []
        for row in await self.rows.all():
            trunk = " ".join(
                (await row.locator(loc.TRUNK_DROPDOWN).inner_text()).split()
            )
            priority = await row.locator(loc.PRIORITY).input_value()
            values.append((trunk, priority))
        return values

    async def configure(self, data) -> None:
        async with log_operation(
            logger, "Media Trunk mapping configured", self.page
        ):
            response = await self.open()
            desired_trunk = data.MEDIA_TRUNK_NAME
            desired_priority = data.MEDIA_TRUNK_PRIORITY
            current = await self.saved_mappings(response)
            matching = [
                index
                for index, (trunk, _) in enumerate(current)
                if trunk == desired_trunk
            ]
            if len(matching) > 1:
                raise RuntimeError(
                    f"Multiple Media Trunk rows already map {desired_trunk!r}"
                )

            if matching and current[matching[0]][1] == desired_priority:
                pass
            else:
                await self.page.locator(loc.EDIT_BUTTON).click()
                if matching:
                    row = self.rows.nth(matching[0])
                    priority = row.locator(loc.PRIORITY)
                    await expect(priority).to_be_enabled(timeout=self.timeout_ms)
                    await priority.fill(desired_priority)
                else:
                    row = None
                    ui_values = await self.mapping_values()
                    for index, candidate in enumerate(await self.rows.all()):
                        trunk, priority_value = ui_values[index]
                        if (
                            trunk in {"", loc.TRUNK_PLACEHOLDER}
                            and not priority_value
                        ):
                            row = candidate
                            break
                    if row is None:
                        last_row = self.rows.last
                        add_row = last_row.locator(loc.ADD_ROW_BUTTON)
                        await expect(add_row).to_be_enabled(timeout=self.timeout_ms)
                        await add_row.click()
                        row = self.rows.last

                    dropdown = row.locator(loc.TRUNK_DROPDOWN)
                    await expect(dropdown).to_be_enabled(timeout=self.timeout_ms)
                    await dropdown.click()
                    option = self.page.get_by_role(
                        common_locators.OPTION_ROLE,
                        name=desired_trunk,
                        exact=True,
                    )
                    await expect(option).to_be_visible(timeout=self.timeout_ms)
                    await option.click()
                    await expect(dropdown).to_contain_text(
                        desired_trunk, timeout=self.timeout_ms
                    )
                    await row.locator(loc.PRIORITY).fill(desired_priority)

                submit = self.page.get_by_role(
                    common_locators.BUTTON_ROLE,
                    name=loc.SUBMIT_BUTTON_NAME,
                    exact=True,
                )
                await expect(submit).to_be_enabled(timeout=self.timeout_ms)
                async with self.page.expect_response(
                    is_trunk_save_response, timeout=self.timeout_ms
                ) as saved:
                    await submit.click()
                    await expect(
                        self.page.get_by_text(loc.SUCCESS_TOAST, exact=True)
                    ).to_be_visible(timeout=self.timeout_ms)
                response = await saved.value
                if not response.ok:
                    raise RuntimeError(
                        f"Media Trunk mapping save failed with HTTP {response.status}"
                    )

        await self.verify(data)

    async def verify(self, data) -> None:
        async with log_operation(
            logger, "Media Trunk mapping verified", self.page
        ):
            response = await self.open()
            mappings = await self.saved_mappings(response)
            if (data.MEDIA_TRUNK_NAME, data.MEDIA_TRUNK_PRIORITY) not in mappings:
                raise AssertionError(
                    f"Media Trunk mapping "
                    f"{data.MEDIA_TRUNK_NAME!r} with priority "
                    f"{data.MEDIA_TRUNK_PRIORITY!r} was not found after reopening"
                )
