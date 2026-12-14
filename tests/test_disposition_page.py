import pytest
from playwright.async_api import async_playwright

from config.disposition_test_data import DISPOSITIONS
from pages.disposition_page import DispositionPage

DISPOSITION_HTML = """
<style>ng-select { display: block; min-height: 24px; }</style>
<button class="list_item_btn">Disposition Configuration</button>
<div id="submenu" hidden>
  <button class="list_item_btn">Dispostion List</button>
</div>
<main id="app"></main>
<script>
  const app = document.querySelector('#app');
  const records = [];
  window.dispositions = records;
  document.querySelector('.list_item_btn').addEventListener('click', () => {
    document.querySelector('#submenu').hidden = false;
  });
  document.querySelector('#submenu button').addEventListener('click', () => {
    history.pushState({}, '', '/Disposition');
    showList();
  });
  function showList() {
    app.innerHTML = `
      <h1>Disposition List</h1>
      <input placeholder="Search by name">
      <button id="add" class="chtact_item_btn">Add New</button>
      <table><tbody></tbody></table>
    `;
    const search = app.querySelector('input');
    function renderRows() {
      app.querySelector('tbody').innerHTML = records
        .filter(row => row.name.toLowerCase().includes(search.value.toLowerCase()))
        .map(row => `<tr><td>${row.name}</td><td>${row.code}</td>
          <td>${row.category}</td><td>${row.channel}</td></tr>`)
        .join('');
    }
    search.addEventListener('keydown', event => {
      if (event.key === 'Enter') renderRows();
    });
    renderRows();
    app.querySelector('#add').addEventListener('click', showForm);
  }
  function showForm() {
    history.pushState({}, '', '/Disposition/Add');
    app.innerHTML = `
      <form>
        <input formcontrolname="Code">
        <input formcontrolname="Name">
        <ng-select formcontrolname="Category"><span></span></ng-select>
        <label><input type="checkbox" formcontrolname="IsDefault">
          <span>Set As Default</span></label>
        <input type="checkbox" id="Call"><label for="Call">Call</label>
        <button type="submit">Submit</button>
      </form>
    `;
    const category = app.querySelector('ng-select');
    category.addEventListener('click', () => {
      document.querySelectorAll('[role="option"]').forEach(option => option.remove());
      ['Abandon', 'Error', 'Failed', 'Success'].forEach(value => {
        const option = document.createElement('button');
        option.setAttribute('role', 'option');
        option.textContent = value;
        option.addEventListener('click', event => {
          event.stopPropagation();
          category.querySelector('span').textContent = value;
          option.remove();
        });
        document.body.append(option);
      });
    });
    app.querySelector('form').addEventListener('submit', event => {
      event.preventDefault();
      const form = event.target;
      records.push({
        code: form.querySelector('[formcontrolname="Code"]').value,
        name: form.querySelector('[formcontrolname="Name"]').value,
        category: category.textContent,
        isDefault: form.querySelector('[formcontrolname="IsDefault"]').checked,
        channel: form.querySelector('#Call').checked ? 'Call' : ''
      });
      history.pushState({}, '', '/Disposition');
      showList();
      app.insertAdjacentHTML('beforeend',
        `<div>Disposition ${records[records.length - 1].name} added successfully</div>`);
    });
  }
</script>
"""


@pytest.mark.asyncio
async def test_creates_and_verifies_call_dispositions() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            page.set_default_timeout(2_000)
            await page.route(
                "https://disposition.test/**",
                lambda route: route.fulfill(
                    status=200, content_type="text/html", body=DISPOSITION_HTML
                ),
            )
            await page.goto(
                "https://disposition.test/dashboard/Process/View/1/Call"
            )

            await DispositionPage(page, timeout_ms=2_000).configure(DISPOSITIONS)
            await DispositionPage(page, timeout_ms=2_000).configure(DISPOSITIONS)

            await page.get_by_placeholder("Search by name").fill("")
            await page.get_by_placeholder("Search by name").press("Enter")
            rows = await page.locator("tbody tr").all_text_contents()
            assert len(rows) == len(DISPOSITIONS)
            saved = await page.evaluate(
                "() => window.dispositions"
            )
            assert [
                (row["code"], row["name"], row["category"])
                for row in saved
            ] == list(DISPOSITIONS)
            assert all(row["isDefault"] for row in saved)
            assert all(row["channel"] == "Call" for row in saved)
        finally:
            await browser.close()
