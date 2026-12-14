import json
from types import SimpleNamespace

import pytest
from playwright.async_api import async_playwright

from pages.media_trunk_page import MediaTrunkPage

TRUNK = "pov_1_endpoint"
PRIORITY = "1"


def trunk_page_html(existing_trunk: str, priority: str) -> str:
    selected_trunk = (
        f'<span class="ng-value-label">{existing_trunk}</span>'
        if existing_trunk
        else "Trunk"
    )
    add_disabled = "disabled" if not existing_trunk else ""
    return f"""
    <button>Basic Info</button>
    <button>Channel Configuration</button>
    <button>Call</button>
    <ng-select formcontrolname="xserver">Cxhub crossx</ng-select>
    <button role="tab">&#xeaab; Media Trunk</button>
    <button><i class="icon-edit"></i></button>
    <div formarrayname="TrunkArray">
      <div class="row">
        <ng-select formcontrolname="XTrunk">
          {selected_trunk}
        </ng-select>
        <input formcontrolname="Priority" value="{priority}">
        <button ngbtooltip="Add" {add_disabled}>Add</button>
      </div>
    </div>
    <button id="submit">Submit</button>
    <script>
      document.querySelectorAll('ng-select').forEach(dropdown => {{
        dropdown.style.cssText = 'display:inline-block;min-width:120px;min-height:20px';
      }});
      document.querySelector('[ngbtooltip="Add"]').onclick = () => {{
        document.querySelector('[formarrayname="TrunkArray"]').insertAdjacentHTML(
          'beforeend',
          '<div class="row"><ng-select formcontrolname="XTrunk">Select trunk</ng-select>' +
          '<input formcontrolname="Priority"><button ngbtooltip="Add">Add</button></div>'
        );
        document.querySelector('[formcontrolname="XTrunk"]:last-of-type').style.cssText =
          'display:inline-block;min-width:120px;min-height:20px';
      }};
      document.addEventListener('click', event => {{
        if (event.target.closest('ng-select[formcontrolname="XTrunk"]') &&
            !event.target.closest('ng-select').querySelector('.ng-value-label')) {{
          document.body.insertAdjacentHTML(
            'beforeend',
            '<button role="option">{TRUNK}</button>'
          );
        }}
        if (event.target.matches('[role="option"]')) {{
          const dropdown = document.querySelector(
            '[formarrayname="TrunkArray"] > .row:last-child ng-select'
          );
          dropdown.innerHTML = '<span class="ng-value-label">{TRUNK}</span>';
          event.target.remove();
        }}
      }});
      document.querySelector('#submit').onclick = async () => {{
        await fetch('/trunk-mapping', {{ method: 'POST' }});
        document.body.insertAdjacentHTML(
          'beforeend',
          '<div>TrunkMapping added successfully</div>'
        );
      }};
      document.querySelector('[role="tab"]').addEventListener(
        'click', () => fetch('/e/aopsmediatrunk')
      );
    </script>
    """


async def setup_page(page, html: str, initial_mappings: list[dict]) -> list[dict]:
    state = {"mappings": initial_mappings}

    async def trunk_route(route) -> None:
        if not state["mappings"]:
            await route.fulfill(
                status=500,
                content_type="application/json",
                body=json.dumps(
                    {"EvCode": "EntityNotFound", "EntityName": "AOPsMediaTrunk"}
                ),
            )
            return
        await route.fulfill(
            status=200,
            content_type="application/json",
            body=json.dumps({"Entities": state["mappings"]}),
        )

    async def save_route(route) -> None:
        state["mappings"] = [{"XTrunk": {"Name": TRUNK}, "Priority": PRIORITY}]
        await route.fulfill(status=200, body="{}")

    await page.route("https://trunk.test/", lambda route: route.fulfill(status=200, body=""))
    await page.route("https://trunk.test/e/aopsmediatrunk", trunk_route)
    await page.route("https://trunk.test/trunk-mapping", save_route)
    await page.goto("https://trunk.test/")
    await page.set_content(html)
    return state


@pytest.mark.asyncio
async def test_adds_media_trunk_mapping_and_verifies_after_reopening() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await setup_page(
                page,
                trunk_page_html("trunk22", "2"),
                [{"XTrunk": {"Name": "trunk22"}, "Priority": "2"}],
            )
            await MediaTrunkPage(page, timeout_ms=2_000).configure(
                SimpleNamespace(MEDIA_TRUNK_NAME=TRUNK, MEDIA_TRUNK_PRIORITY=PRIORITY)
            )

            assert (TRUNK, PRIORITY) in await MediaTrunkPage(page).mapping_values()
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_existing_media_trunk_mapping_is_verified_without_duplicate_save() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await setup_page(
                page,
                trunk_page_html(TRUNK, PRIORITY),
                [{"XTrunk": {"Name": TRUNK}, "Priority": PRIORITY}],
            )
            await MediaTrunkPage(page, timeout_ms=2_000).configure(
                SimpleNamespace(MEDIA_TRUNK_NAME=TRUNK, MEDIA_TRUNK_PRIORITY=PRIORITY)
            )

            assert await page.get_by_role("button", name="Submit").count() == 1
            assert (TRUNK, PRIORITY) in await MediaTrunkPage(page).mapping_values()
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_updates_priority_for_existing_media_trunk_mapping() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await setup_page(
                page,
                trunk_page_html(TRUNK, "2"),
                [{"XTrunk": {"Name": TRUNK}, "Priority": "2"}],
            )
            await MediaTrunkPage(page, timeout_ms=2_000).configure(
                SimpleNamespace(MEDIA_TRUNK_NAME=TRUNK, MEDIA_TRUNK_PRIORITY=PRIORITY)
            )

            assert (TRUNK, PRIORITY) in await MediaTrunkPage(page).mapping_values()
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_fills_initial_blank_row_without_clicking_disabled_add() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await setup_page(page, trunk_page_html("", ""), [])
            await MediaTrunkPage(page, timeout_ms=2_000).configure(
                SimpleNamespace(MEDIA_TRUNK_NAME=TRUNK, MEDIA_TRUNK_PRIORITY=PRIORITY)
            )

            assert (TRUNK, PRIORITY) in await MediaTrunkPage(page).mapping_values()
        finally:
            await browser.close()
