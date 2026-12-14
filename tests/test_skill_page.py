import re

import pytest
from playwright.async_api import async_playwright

from config import skill_test_data
from pages.skill_page import SkillPage

SKILL_HTML = """
<style>ng-select { display: block; min-height: 24px; width: 160px; }</style>
<button class="list_item_btn">Skill</button>
<main id="app"></main>
<script>
  const app = document.querySelector('#app');
  let savedCode = '';
  let savedAgent = '';

  function showList() {
    app.innerHTML = `
      <input placeholder="Search skill">
      <button class="chtact_item_btn">Add New</button>
      <table><tbody><tr><td><button class="skill-row">${savedCode}</button></td></tr></tbody></table>
    `;
    app.querySelector('input').addEventListener('keydown', event => {
      if (event.key === 'Enter') {
        app.querySelector('tbody').innerHTML =
          savedCode.includes(event.target.value)
            ? `<tr><td><button class="skill-row">${savedCode}</button></td></tr>`
            : '';
      }
    });
    app.querySelector('.chtact_item_btn').addEventListener('click', showForm);
    app.querySelector('tbody').addEventListener('click', () => {
      app.innerHTML = `<h1>${savedCode}</h1><ul><li>${savedAgent}</li></ul>`;
    });
  }

  function showForm() {
    app.innerHTML = `
      <input formcontrolname="Code">
      <input formcontrolname="Name">
      <button type="button" class="channel"><ng-select formcontrolname="Channel"></ng-select></button>
      <button type="button" class="unrelated-add" ngbtooltip="Add">Unrelated Add</button>
      <section id="agents">
        <h2>Agents</h2>
        <button type="button" class="add-agent" ngbtooltip="Add">+</button>
      </section>
      <button type="button" class="submit-skill">Submit</button>
    `;
    app.querySelector('.channel').addEventListener('click', () => {
      const option = document.createElement('button');
      option.setAttribute('role', 'option');
      option.textContent = 'Call';
      option.onclick = () => {
        app.querySelector('ng-select').textContent = 'Call';
        option.remove();
      };
      document.body.append(option);
    });
    app.querySelector('.add-agent').addEventListener('click', showAgentDialog);
    app.querySelector('.submit-skill').addEventListener('click', () => {
      savedCode = app.querySelector('[formcontrolname="Code"]').value;
      showList();
      app.insertAdjacentHTML('beforeend', '<div>Skill added successfully</div>');
    });
  }

  function showAgentDialog() {
    const dialog = document.createElement('div');
    dialog.setAttribute('role', 'dialog');
    dialog.className = 'modal-dialog';
    dialog.innerHTML = `
      <input placeholder="Search by Login ID">
      <table><tbody></tbody></table>
      <button type="button" class="submit-agent">Submit</button>
    `;
    dialog.querySelector('input').addEventListener('keydown', event => {
      if (event.key === 'Enter' && event.target.value === 'cxhubagent@11') {
        dialog.querySelector('tbody').innerHTML =
          '<tr><td><input type="checkbox"></td><td>cxhubagent@11</td></tr>';
      }
    });
    dialog.querySelector('.submit-agent').addEventListener('click', () => {
      if (dialog.querySelector('input[type="checkbox"]').checked) {
        savedAgent = 'Cxhubagent@11';
      }
      dialog.remove();
    });
    document.body.append(dialog);
  }

  document.querySelector('.list_item_btn').addEventListener('click', showList);
</script>
"""


@pytest.mark.asyncio
async def test_creates_call_skill_and_verifies_assigned_agent() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            page.set_default_timeout(2_000)
            await page.set_content(SKILL_HTML)

            code = await SkillPage(page, timeout_ms=2_000).configure(
                skill_test_data
            )

            assert re.fullmatch(r"call_skill_\d{8}_\d{6}", code)
            assert await page.get_by_text(
                re.compile(
                    rf"^{re.escape(skill_test_data.AGENT_LOGIN_ID)}$",
                    re.IGNORECASE,
                )
            ).is_visible()
        finally:
            await browser.close()
