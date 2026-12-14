"""Create or reuse a uniquely named process."""

import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from playwright.async_api import Response

from locators import common_locators, process_locators as loc
from pages.base_page import BasePage
from utils.logger import get_logger, log_operation

logger = get_logger(__name__)


def process_code(prefix: str) -> str:
    india = timezone(timedelta(hours=5, minutes=30))
    return f"{prefix}_{datetime.now(india):%Y%m%d_%H%M%S}"


def is_process_search(response: Response, name: str) -> bool:
    url = urlparse(response.url)
    if not url.path.endswith("/v1/e/aops") or response.request.method != "GET":
        return False
    filters = parse_qs(url.query).get("filters", [])
    if not filters:
        return False
    try:
        values = json.loads(filters[0])
    except (TypeError, ValueError):
        return False
    return values.get("bynamelike") == [name] and values.get("byaopstype") == ["Process"]


class ProcessPage(BasePage):
    async def open(self) -> None:
        await self.page.locator(loc.NAVIGATION).click()
        await self.page.locator(loc.LIST_SEARCH).wait_for(state="visible")

    async def find_process(self, name: str) -> dict | None:
        search = self.page.locator(loc.LIST_SEARCH)
        async with self.page.expect_response(lambda response: is_process_search(response, name)) as result:
            await search.fill(name)
            await search.press("Enter")
        response = await result.value
        if not response.ok:
            raise RuntimeError(f"Process search failed with HTTP {response.status}")
        data = await response.json()
        if data.get("EvType") != "OK" or not isinstance(data.get("RecordCount"), int):
            raise RuntimeError("Process search did not return a valid result")
        records = data.get("AOPs")
        if not isinstance(records, list) or len(records) != data["RecordCount"]:
            raise RuntimeError("Process search results are incomplete; refusing to create or map a process")
        matches = [record for record in records if record.get("Name") == name]
        if len(matches) > 1:
            raise RuntimeError(f"More than one process is named {name!r}; cannot map it safely")
        return matches[0] if matches else None

    async def ensure_process(
        self, name: str, code: str, time_zone: str, process_type: str
    ) -> str:
        async with log_operation(logger, "Process created or reused", self.page):
            await self.open()
            existing = await self.find_process(name)
            if existing is not None:
                if existing.get("TimeZone") != time_zone or existing.get("ProcessType") != process_type:
                    raise RuntimeError(f"Existing process {name!r} has a different time zone or type")
                if existing.get("Code") != code:
                    raise RuntimeError(f"Existing process {name!r} has a different code")
                logger.info("Reusing process name=%s code=%s", name, code)
                return code

            logger.info("Creating process name=%s code=%s", name, code)
            await self.page.get_by_role(
                common_locators.BUTTON_ROLE, name=loc.ADD_NEW
            ).click()
            form = self.page.locator(loc.FORM)
            await form.locator(loc.CODE).fill(code)
            await form.locator(loc.NAME).fill(name)
            await form.locator(loc.TIME_ZONE).fill(time_zone)
            await self.page.locator(loc.OPTION).filter(has_text=time_zone).click()
            await form.locator(loc.PROCESS_TYPE).click()
            await self.page.get_by_role(
                common_locators.OPTION_ROLE, name=process_type, exact=True
            ).click()
            await form.get_by_role(
                common_locators.BUTTON_ROLE, name=loc.SAVE, exact=True
            ).click()
            await self.open()
            saved = await self.find_process(name)
            if (
                saved is None
                or saved.get("Code") != code
                or saved.get("TimeZone") != time_zone
                or saved.get("ProcessType") != process_type
            ):
                raise RuntimeError(f"Process {name!r} with code {code!r} was not confirmed after save")
            return code
