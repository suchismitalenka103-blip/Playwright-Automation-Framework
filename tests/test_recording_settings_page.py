from types import SimpleNamespace

import pytest
from playwright.async_api import async_playwright

from pages.recording_settings_page import RecordingSettingsPage

RECORDING_HTML = """
<button role="tab">&#xea9f; Recording</button>
<button class="chtact_item_btn"><span class="imoon icon-edit"></span></button>
<form>
  <ng-select formcontrolname="XT_RecordingMode"><span class="ng-value-label"></span></ng-select>
  <div class="form-floating">
    <input id="duration" numbersonly disabled>
    <label for="duration">Beep Duration(sec)</label>
  </div>
  <ng-select formcontrolname="XT_RecordingMediaType"><span class="ng-value-label"></span></ng-select>
  <label class="form_switch">
    <input type="checkbox" formcontrolname="XT_PostSessRecEnabled" disabled>
    <span class="name">Post Recording Enable</span>
  </label>
  <button type="button" disabled>Submit</button>
</form>
<script>
  let openedDropdown;
  document.querySelectorAll('ng-select').forEach(dropdown => {
    dropdown.style.cssText = 'display:inline-block;min-width:120px;min-height:20px';
  });
  document.querySelector('.chtact_item_btn').addEventListener('click', () => {
    document.querySelectorAll('input').forEach(input => input.disabled = false);
    document.querySelector('button[type="button"]').disabled = false;
  });
  document.addEventListener('click', event => {
    const dropdown = event.target.closest('ng-select');
    if (dropdown) {
      openedDropdown = dropdown;
      const optionNames = dropdown.getAttribute('formcontrolname') ===
        'XT_RecordingMode' ? ['Always', 'OnDemand', 'Never'] : ['OPUS', 'OGG', 'MP3', 'WAV'];
      document.querySelectorAll('[role="option"]').forEach(option => option.remove());
      optionNames.forEach(name => {
        const option = document.createElement('button');
        option.setAttribute('role', 'option');
        option.textContent = name;
        document.body.append(option);
      });
    }
    if (event.target.matches('[role="option"]')) {
      openedDropdown.querySelector('.ng-value-label').textContent = event.target.textContent;
      event.target.remove();
    }
  });
  document.querySelector('button[type="button"]').addEventListener('click', () => {
    fetch('/gravity-api/v1/e/aops/1/aopsproperties', { method: 'PUT' });
  });
</script>
"""


@pytest.mark.asyncio
async def test_configures_and_verifies_recording_settings() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.route(
                "https://recording.test/",
                lambda route: route.fulfill(status=200, body=""),
            )
            await page.route(
                "https://recording.test/gravity-api/v1/e/aops/1/aopsproperties",
                lambda route: route.fulfill(status=200, body="{}"),
            )
            await page.goto("https://recording.test/")
            await page.set_content(RECORDING_HTML)
            data = SimpleNamespace(
                RECORDING_MODE="Always",
                RECORDING_BEEP_DURATION="20",
                RECORDING_MEDIA_TYPE="OPUS",
                RECORDING_POST_ENABLED=True,
            )

            await RecordingSettingsPage(page, timeout_ms=2_000).configure(data)

            assert await RecordingSettingsPage(page).values() == (
                "Always",
                "20",
                "OPUS",
                True,
            )
        finally:
            await browser.close()
