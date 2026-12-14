import re
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest
from playwright.async_api import async_playwright

from config import call_mapping_test_data
from pages.call_mapping_page import CallMappingPage

CALL_MAPPING_HTML = """
<style>
  ng-select { display: block; min-height: 24px; }
  .hidden { display: none; }
  .slider { display: inline-block; width: 32px; height: 20px; }
</style>
<button class="list_item_btn">Basic Info</button>
<input formcontrolname="Code">
<button>Channel Configuration</button>
<button>Call</button>
<ng-select formcontrolname="xserver">Cxhub crossx</ng-select>
<button role="tab">General</button>
<button role="tab">Mapping</button>
<button role="tab">Recording</button>
<button role="tab">Media Trunk</button>
<main class="tab-content">
  <div class="border border-light-subtle rounded-4">
    <div>CDN</div>
    <label><input name="isEnable" type="checkbox" disabled><span class="slider"></span></label>
    <label><input name="isIbEnable" type="checkbox" disabled><span class="slider"></span></label>
    <button class="platform_ac_tab_btn" disabled>Add new Cdn</button>
    <button class="edit"><span class="icon-edit"></span></button>
    <div class="cdn-container hidden">
      <div class="row_container">
        <div class="platform_ac_pane">
          <input placeholder="Enter Code">
          <ng-select class="cdn-trunk"><span class="ng-value-label"></span></ng-select>
          <ng-select class="ng-select-taggable hidden"><span class="ng-value-label"></span></ng-select>
          <button ngbtooltip="Add Address" disabled>Add Address</button>
          <div class="row_container">
            <label><input name="EnableWorkFlow" type="checkbox" disabled><span class="slider"></span></label>
            <span>Workflow *</span>
            <ng-select class="workflow"><span class="ng-value-label"></span></ng-select>
          </div>
        </div>
        <div class="section_form_acts">
          <button class="section_form_acts_btn" ngbtooltip="Submit">
            <span class="icon-save"></span>
          </button>
        </div>
      </div>
    </div>
    <div class="caller-container">
      <div>CallerId</div>
      <label><input name="isObEnable" type="checkbox" disabled><span class="slider"></span></label>
      <div class="row gx-2">
        <div class="platform_ac_pane">
          <ng-select class="caller-trunk"><span class="ng-value-label"></span></ng-select>
          <ng-select class="ng-select-taggable hidden"><span class="ng-value-label"></span></ng-select>
          <button ngbtooltip="Add Address" disabled>Add Address</button>
          <input name="Name" placeholder="Enter Code" disabled>
        </div>
        <div class="section_form_acts">
          <button class="section_form_acts_btn" ngbtooltip="Submit">
            <span class="icon-save"></span>
          </button>
        </div>
      </div>
    </div>
  </div>
</main>
<script>
  let openedDropdown = null;
  const cdnContainer = document.querySelector('.cdn-container');
  const callerContainer = document.querySelector('.caller-container');
  const editButton = document.querySelector('button.edit');
  const globalToggle = document.querySelector('input[name="isEnable"]');
  const cdnToggle = document.querySelector('input[name="isIbEnable"]');
  const callerToggle = document.querySelector('input[name="isObEnable"]');
  const addCdn = document.querySelector('.platform_ac_tab_btn');
  const stored = JSON.parse(localStorage.getItem('call-mappings') || 'null');

  if (stored) {
    document.querySelector('main').insertAdjacentHTML(
      'beforeend',
    `<button>${stored.cdnCode}</button><div>${stored.trunk}</div>` +
    `<div>${stored.address} (${stored.callerName})</div>` +
      `<div>${stored.workflow}</div>` +
      `<div>${stored.address}</div>`
    );
    globalToggle.checked = true;
    cdnToggle.checked = true;
    callerToggle.checked = true;
  }

  editButton.addEventListener('click', () => {
    editButton.classList.add('hidden');
    globalToggle.disabled = false;
  });
  globalToggle.parentElement.querySelector('.slider').addEventListener('click', event => {
    event.preventDefault();
    globalToggle.checked = !globalToggle.checked;
    cdnToggle.disabled = !globalToggle.checked;
    callerToggle.disabled = !globalToggle.checked;
    addCdn.disabled = !globalToggle.checked || !cdnToggle.checked;
  });
  cdnToggle.parentElement.querySelector('.slider').addEventListener('click', event => {
    event.preventDefault();
    cdnToggle.checked = !cdnToggle.checked;
    addCdn.disabled = !cdnToggle.checked;
  });
  callerToggle.parentElement.querySelector('.slider').addEventListener('click', event => {
    event.preventDefault();
    callerToggle.checked = !callerToggle.checked;
  });
  addCdn.addEventListener('click', () => {
    cdnContainer.classList.remove('hidden');
  });

  document.addEventListener('click', event => {
    const dropdown = event.target.closest('ng-select');
    if (dropdown) {
      openedDropdown = dropdown;
      document.querySelectorAll('[role="option"]').forEach(option => option.remove());
      const options = dropdown.classList.contains('workflow')
        ? ['workflow_test_123']
        : dropdown.classList.contains('ng-select-taggable')
          ? ['__CALL_MAPPING_ADDRESS__']
          : ['pov_1_endpoint'];
      options.forEach(name => {
        const option = document.createElement('button');
        option.setAttribute('role', 'option');
        option.textContent = name;
        document.body.append(option);
      });
    } else if (event.target.matches('[role="option"]')) {
      openedDropdown.querySelector('.ng-value-label').textContent =
        event.target.textContent;
      if (openedDropdown.classList.contains('cdn-trunk')) {
        document.querySelector('.cdn-container .ng-select-taggable')
          .classList.remove('hidden');
        document.querySelector('.cdn-container [ngbtooltip="Add Address"]')
          .disabled = false;
      }
      if (openedDropdown.classList.contains('caller-trunk')) {
        document.querySelector('.caller-container .ng-select-taggable')
          .classList.remove('hidden');
      }
      if (openedDropdown.classList.contains('ng-select-taggable')) {
        openedDropdown.parentElement.querySelector(
          '[ngbtooltip="Add Address"]'
        ).disabled = false;
        const name = openedDropdown.parentElement.querySelector('input[name="Name"]');
        if (name) name.disabled = false;
      }
      if (openedDropdown.classList.contains('workflow')) {
        document.querySelector('input[name="EnableWorkFlow"]').disabled = false;
      }
      event.target.remove();
    }
  });

  document.querySelector('input[name="EnableWorkFlow"]')
    .parentElement.querySelector('.slider')
    .addEventListener('click', event => {
      event.preventDefault();
      const toggle = document.querySelector('input[name="EnableWorkFlow"]');
      toggle.checked = !toggle.checked;
    });

  document.querySelector('.cdn-container [ngbtooltip="Add Address"]')
    .addEventListener('click', event => event.target.disabled = true);
  document.querySelector('.caller-container [ngbtooltip="Add Address"]')
    .addEventListener('click', event => event.target.disabled = true);

  document.querySelector('.cdn-container .section_form_acts_btn')
    .addEventListener('click', async () => {
      const cdnCode = document.querySelector('.cdn-container input[placeholder="Enter Code"]').value;
      const trunk = document.querySelector('.cdn-trunk .ng-value-label').textContent;
      const address = document.querySelector('.cdn-container .ng-select-taggable .ng-value-label').textContent;
      const workflow = document.querySelector('.workflow .ng-value-label').textContent;
      await fetch('/gravity-api/v1/e/aopscdn', {method: 'POST'});
      localStorage.setItem('call-mappings', JSON.stringify({
        cdnCode, trunk, address, workflow
      }));
      cdnContainer.classList.add('hidden');
      editButton.classList.remove('hidden');
    });

  document.querySelector('.caller-container .section_form_acts_btn')
    .addEventListener('click', async () => {
      const name = document.querySelector('.caller-container input[name="Name"]').value;
      const address = document.querySelector('.caller-container .ng-select-taggable .ng-value-label').textContent;
      const trunk = document.querySelector('.caller-trunk .ng-value-label').textContent;
      await fetch('/gravity-api/v1/e/aopscallerid', {method: 'POST'});
      const stored = JSON.parse(localStorage.getItem('call-mappings'));
      localStorage.setItem('call-mappings', JSON.stringify({
        ...stored, callerName: name, address, trunk
      }));
      editButton.classList.remove('hidden');
    });
</script>
"""


@pytest.mark.asyncio
async def test_adds_cdn_and_caller_id_and_verifies_after_reload() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            page.set_default_timeout(2_000)
            await page.route(
                "https://callmapping.test/**",
                lambda route: route.fulfill(
                    status=200,
                    content_type="text/html",
                    body=CALL_MAPPING_HTML.replace(
                        "__CALL_MAPPING_ADDRESS__", call_mapping_test_data.ADDRESS
                    ),
                ),
            )
            await page.route(
                "https://callmapping.test/gravity-api/v1/e/aopscdn",
                lambda route: route.fulfill(status=200, body="{}"),
            )
            await page.route(
                "https://callmapping.test/gravity-api/v1/e/aopscallerid",
                lambda route: route.fulfill(status=200, body="{}"),
            )
            await page.goto("https://callmapping.test/Call")

            data = SimpleNamespace(
                TRUNK_NAME=call_mapping_test_data.TRUNK_NAME,
                ADDRESS=call_mapping_test_data.ADDRESS,
                CDN_CODE_PREFIX=call_mapping_test_data.CDN_CODE_PREFIX,
                CALLER_ID_NAME_PREFIX=call_mapping_test_data.CALLER_ID_NAME_PREFIX,
            )
            await CallMappingPage(page, timeout_ms=2_000).configure(
                data, "workflow_test_123"
            )

            body = await page.locator("body").inner_text()
            assert re.search(r"CDN_\d{8}_\d{6}_\d{6}", body)
            assert re.search(r"callerid_\d{8}_\d{6}_\d{6}", body)
            assert body.count(data.ADDRESS) >= 2
        finally:
            await browser.close()
