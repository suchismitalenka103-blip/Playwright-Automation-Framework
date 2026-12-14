import re

import pytest
from playwright.async_api import async_playwright

from config import workflow_test_data
from pages.workflow_page import WorkflowPage

WORKFLOW_HTML = """
<style>
  ng-select { display: block; min-height: 24px; }
  .icon-telephone { display: inline-block; width: 12px; height: 12px; }
</style>
<button class="list_item_btn">Work Flow</button>
<main id="app"></main>
<script>
  const initialQuery = new URLSearchParams(location.search);
  const app = document.querySelector('#app');
  document.querySelector('.list_item_btn').addEventListener('click', () => {
    history.pushState({}, '', '/atomos/dashboard/Process/View/1/Workflow');
    showList();
  });
  function showList() {
    app.innerHTML = `
      <input placeholder="Search by name">
      <button id="add">Add New</button>
      <table><tbody></tbody></table>
    `;
    const saved = JSON.parse(localStorage.getItem('workflow') || 'null');
    if (saved) {
      document.querySelector('tbody').innerHTML = `
        <tr>
          <td>${saved.code}</td><td>${saved.name}</td>
          <td><span class="icon-telephone"></span></td><td>CrossX_IVR</td>
        </tr>
      `;
    }
    document.querySelector('#add').addEventListener('click', showForm);
  }
  function showForm() {
    history.pushState({}, '', '/atomos/dashboard/Process/View/1/Workflow/Add');
    app.innerHTML = `
      <input placeholder="Enter Code" formcontrolname="Code">
      <input placeholder="Enter Code" formcontrolname="Name">
      <ng-select formcontrolname="Channel"><span></span></ng-select>
      <button id="generate">Generate</button>
      <button id="save" hidden>Save</button>
      <button id="submit" disabled>Submit</button>
    `;
    const channel = document.querySelector('ng-select');
    channel.addEventListener('click', () => {
      if (!document.querySelector('[role="option"]')) {
        const option = document.createElement('button');
        option.setAttribute('role', 'option');
        option.textContent = 'Call';
        document.body.append(option);
        option.addEventListener('click', () => {
          channel.querySelector('span').textContent = 'Call';
          option.remove();
        });
      }
    });
    document.querySelector('#generate').addEventListener('click', () => {
      const iframe = document.createElement('iframe');
      iframe.title = 'Workflow';
      iframe.srcdoc = `
        <div>Start of the workflow</div>
        <button class="d-none" disabled>Save</button>
      `;
      app.append(iframe);
      document.querySelector('#save').hidden = false;
    });
    let saveClicks = 0;
    document.querySelector('#save').addEventListener('click', () => {
      saveClicks += 1;
      window.lastSaveClicks = saveClicks;
      localStorage.setItem('saveClicks', String(saveClicks));
      if (
        initialQuery.has('save-retry')
        && saveClicks === 1
      ) return;
      if (initialQuery.has('save-final')) {
        const code = document.querySelector('[formcontrolname="Code"]').value;
        const name = document.querySelector('[formcontrolname="Name"]').value;
        history.pushState({}, '', '/atomos/dashboard/Process/View/1/Workflow');
        localStorage.setItem('workflow', JSON.stringify({code, name}));
        showList();
        return;
      }
      setTimeout(() => {
        app.querySelector('iframe').remove();
        document.querySelector('#save').remove();
        document.querySelector('#submit').disabled = false;
      }, 100);
    });
    document.querySelector('#submit').addEventListener('click', () => {
      const code = document.querySelector('[formcontrolname="Code"]').value;
      const name = document.querySelector('[formcontrolname="Name"]').value;
      history.pushState({}, '', '/atomos/dashboard/Process/View/1/Workflow');
      localStorage.setItem('workflow', JSON.stringify({code, name}));
      showList();
      app.insertAdjacentHTML(
        'beforeend', `<div>Workflow (${name}) added successfully</div>`
      );
    });
  }
  if (location.pathname.endsWith('/Workflow')) showList();
</script>
"""


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("query", "expected_save_clicks"),
    [("", 1), ("?save-final=1", 1), ("?save-retry=1", 2)],
)
async def test_creates_and_revisits_call_workflow(
    query: str, expected_save_clicks: int
) -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.route(
                "https://workflow.test/**",
                lambda route: route.fulfill(
                    status=200, content_type="text/html", body=WORKFLOW_HTML
                ),
            )
            page.set_default_timeout(2_000)
            await page.goto(
                f"https://workflow.test/atomos/dashboard/Process/View/1/Dashboard{query}"
            )

            workflow = WorkflowPage(page, timeout_ms=2_000)
            created_name = await workflow.configure(workflow_test_data)

            assert re.fullmatch(r"workflow_\d{8}_\d{6}_\d{6}", created_name)
            row = page.locator("tbody tr").filter(
                has=page.get_by_text(created_name, exact=True)
            )
            assert await row.count() == 1
            assert await page.evaluate(
                "Number(localStorage.getItem('saveClicks'))"
            ) == expected_save_clicks
        finally:
            await browser.close()
