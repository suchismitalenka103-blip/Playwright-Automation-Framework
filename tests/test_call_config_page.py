import pytest
from playwright.async_api import async_playwright

from pages.call_config_page import CallConfigPage

CALL_CONFIG_NAVIGATION_HTML = """
<style>ng-select { display: block; min-height: 24px; }</style>
<button class="list_item_btn" aria-label="Dashboard">Dashboard</button>
<button class="list_item_btn" aria-label=" Basic Info">
  <span aria-hidden="true"></span> Basic Info
</button>
<span hidden>Basic Info</span>
<main id="content"></main>
<script>
  const content = document.querySelector('#content');
  document.querySelector('[aria-label=" Basic Info"]').addEventListener(
    'click', () => {
      content.innerHTML = '<input formcontrolname="Code">';
    }
  );
  document.body.addEventListener('click', event => {
    if (event.target.closest('.channel')) {
      content.innerHTML = '<button class="list_item_btn call">Call</button>';
    } else if (event.target.closest('.call')) {
      content.innerHTML = '<ng-select formcontrolname="xserver"></ng-select>';
    }
  });
</script>
<button class="list_item_btn channel">Channel Configuration</button>
"""


@pytest.mark.asyncio
async def test_opens_basic_info_before_call_configuration() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            page.set_default_timeout(2_000)
            await page.route(
                "https://call-config.test/**",
                lambda route: route.fulfill(
                    status=200,
                    content_type="text/html",
                    body=CALL_CONFIG_NAVIGATION_HTML,
                ),
            )
            await page.goto("https://call-config.test/")

            await CallConfigPage(page, timeout_ms=2_000).open_call_configuration()

            assert await page.locator(
                'ng-select[formcontrolname="xserver"]'
            ).is_visible()
        finally:
            await browser.close()
