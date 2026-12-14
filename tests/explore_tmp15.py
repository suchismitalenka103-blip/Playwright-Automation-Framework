import pytest
from locators import schema_locators
from pages.login_page import LoginPage
from pages.process_list_page import ProcessListPage

OUT = r"C:\Users\Suchismita-VIS\.copilot\session-state\38b2b535-88c8-43a1-b0d5-f084441ac35a\files"


@pytest.mark.asyncio
async def test_explore(settings, page):
    login = LoginPage(page)
    await login.open(settings.base_url)
    await login.login(settings.admin)
    await ProcessListPage(page, timeout_ms=settings.timeout_ms).verify_process_listed("RIAP_20261207_160119")
    await page.get_by_text(schema_locators.SCHEMA_DESIGN, exact=True).click()
    await page.wait_for_timeout(4000)
    await page.screenshot(path=OUT + r"\sd0.png")
    print(
        "TEXT",
        (await page.locator(schema_locators.BODY).inner_text())[:1500].replace(
            "\n", " | "
        ),
    )
    print("TOGGLES", await page.locator(schema_locators.CHECKBOXES).count())
