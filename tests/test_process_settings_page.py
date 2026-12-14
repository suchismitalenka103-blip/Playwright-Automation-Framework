"""Offline tests for process General Settings navigation."""

import pytest
from playwright.async_api import Page, expect

from config import test_data
from locators import common_locators, process_settings_locators as loc, schema_locators
from pages.activity_settings_page import ActivitySettingsPage
from pages.process_settings_page import ProcessSettingsPage
from pages.schema_design_page import SchemaDesignPage


@pytest.mark.asyncio
async def test_configuration_navigation_ignores_hidden_duplicate(page: Page) -> None:
    await page.set_content(
        '<div class="page-loader"><div class="loader_holder"></div></div>'
        '<button class="list_item_btn"><span class="icon-configuration"></span>'
        "Configuration</button>"
        '<div style="display:none"><button class="list_item_btn">'
        '<span class="icon-configuration"></span>Configuration</button></div>'
        '<button role="tab"><span aria-hidden="true"></span> General Settings</button>'
        '<label>Process Auto Join<input type="checkbox" '
        'formcontrolname="Global_AutoAOPsJoin"></label>'
        '<label>Process Manual Leave<input type="checkbox" '
        'formcontrolname="Global_AllowManualAOPsLeave"></label>'
        '<script>document.querySelector(".list_item_btn").onclick = () => {'
        'history.pushState({}, "", "/process/Configuration");'
        'setTimeout(() => document.querySelector(".page-loader").remove(), 100);'
        "};</script>"
    )

    navigation = page.locator(loc.CONFIGURATION_NAVIGATION)
    assert await page.locator(
        loc.CONFIGURATION_NAVIGATION_ALL
    ).count() == 2
    assert await navigation.count() == 1

    await ProcessSettingsPage(page, timeout_ms=2_000).open_general_settings()


@pytest.mark.asyncio
async def test_hidden_toggle_inputs_are_changed_through_visible_toggle_labels(
    page: Page,
) -> None:
    await page.set_content(
        '<label>Process Auto Join<input type="checkbox" '
        'formcontrolname="Global_AutoAOPsJoin" style="display:none"></label>'
        '<label>Process Manual Leave<input type="checkbox" '
        'formcontrolname="Global_AllowManualAOPsLeave" style="display:none"></label>'
    )
    settings = ProcessSettingsPage(page, timeout_ms=2_000)

    await settings.enable_toggle(settings.auto_join, loc.PROCESS_AUTO_JOIN_TOGGLE)
    await settings.enable_toggle(
        settings.manual_leave, loc.PROCESS_MANUAL_LEAVE_TOGGLE
    )

    assert await settings.auto_join.is_checked()
    assert await settings.manual_leave.is_checked()


@pytest.mark.asyncio
async def test_activity_settings_are_saved_and_verified_after_reopening(
    page: Page,
) -> None:
    timeout_fields = (
        ("Dispose Timeout (sec)", "DisposeTimeout"),
        ("Session Timeout (sec)", "SessionTimeout"),
        ("Preview Timeout (sec)", "PreviewTimeout"),
        ("Preview Session Timeout (sec)", "PreviewSessionTimeout"),
    )
    fields = "".join(
        f'<div class="form-floating"><input type="text" disabled '
        f'data-field="{key}"><label>{label}</label></div>'
        for label, key in timeout_fields
    )
    toggles = (
        '<label>Auto Dispose<input type="checkbox" '
        'formcontrolname="Global_DisposeIsAuto" disabled></label>'
        '<label>Auto Session Complete<input type="checkbox" '
        'formcontrolname="Global_SessionDoneIsAuto" disabled></label>'
    )
    session_limit = "".join(
        f'<input type="radio" id="agentchk{value}" name="Global_ContactSessionLimit" disabled>'
        f'<label for="agentchk{value}">{value}</label>'
        for value in range(1, 9)
    )
    privileges = "".join(
        f'<input type="checkbox" id="{key}" disabled>'
        f'<label for="{key}">{label}</label>'
        for key, label in (
            ("CanAdd", "Can Add"),
            ("CanEdit", "Can Edit"),
            ("CanDelete", "Can Delete"),
        )
    )
    content = (
        '<button class="list_item_btn"><span class="icon-configuration">'
        "</span>Configuration</button>"
        '<button type="button" role="tab">Activity</button>'
        '<div>Disposition Setting</div>'
        '<button class="edit"><span class="icon-edit"></span></button>'
        f"{fields}{toggles}{session_limit}<div>{privileges}</div>"
        '<div id="toast" hidden>Process properties configured</div>'
        '<button type="button" id="submit">Submit</button>'
        "<script>"
        "document.querySelector('.edit').onclick = () => "
        "document.querySelectorAll('input').forEach(input => input.disabled = false);"
        "document.querySelector('#submit').onclick = () => {"
        "fetch(location.href, {method: 'POST'}).then(() => {"
        "document.querySelector('#toast').hidden = false;"
        "setTimeout(() => document.querySelector('#toast').hidden = true, 500);"
        "});"
        "};"
        "</script>"
    )

    async def serve(route) -> None:
        await route.fulfill(status=200, content_type="text/html", body=content)

    await page.route("https://activity-settings.test/**", serve)
    await page.goto("https://activity-settings.test")

    await ActivitySettingsPage(page, timeout_ms=2_000).configure(test_data)

    for label, value in (
        ("Dispose Timeout (sec)", test_data.ACTIVITY_DISPOSE_TIMEOUT),
        ("Session Timeout (sec)", test_data.ACTIVITY_SESSION_TIMEOUT),
        ("Preview Timeout (sec)", test_data.ACTIVITY_PREVIEW_TIMEOUT),
        (
            "Preview Session Timeout (sec)",
            test_data.ACTIVITY_PREVIEW_SESSION_TIMEOUT,
        ),
    ):
        field = page.locator(".form-floating").filter(
            has=page.get_by_text(label, exact=True)
        ).locator("input")
        await expect(field).to_have_value(value)
    await expect(page.locator("#agentchk4")).to_be_checked()
    for selector in ("#CanAdd", "#CanEdit", "#CanDelete"):
        await expect(page.locator(selector)).to_be_checked()


@pytest.mark.asyncio
async def test_schema_navigation_chooses_sidebar_when_breadcrumb_has_same_text(
    page: Page,
) -> None:
    await page.set_content(
        '<button onclick="this.dataset.clicked=\'yes\'">'
        '<span class="name text-truncate">Schema Design</span></button>'
        '<span>Schema Design</span>'
        '<iframe title="Schema Design" srcdoc="'
        '<input name=&quot;Code&quot;>'
        '"></iframe>'
    )

    await SchemaDesignPage(page, timeout_ms=2_000).open()

    assert await page.locator("button").get_attribute("data-clicked") == "yes"


@pytest.mark.asyncio
async def test_schema_save_waits_for_toast_before_reopening_via_basic_info(
    page: Page,
) -> None:
    await page.set_content(
        '<button onclick="this.dataset.clicked=\'yes\'">'
        '<span class="name text-truncate">Basic Info</span></button>'
        '<button onclick="this.dataset.clicked=\'yes\'">'
        '<span class="name text-truncate">Schema Design</span></button>'
        '<iframe title="Schema Design" srcdoc="'
        '<input name=&quot;Code&quot;>'
        '<div id=&quot;toast&quot; hidden>Process schema created successfully</div>'
        '<button type=&quot;submit&quot; onclick=&quot;'
        'document.querySelector(\'#toast\').hidden=false;'
        'setTimeout(() =&gt; document.querySelector(\'#toast\').hidden=true, 100)'
        '&quot;>Save</button>'
        '"></iframe>'
    )
    schema = SchemaDesignPage(page, timeout_ms=2_000)

    await schema.save(wait_for_success_toast=True)
    await schema.reopen_after_save()

    assert await page.frame_locator(schema_locators.FRAME).locator("#toast").is_hidden()
    assert await page.locator(schema_locators.BASIC_INFO_NAVIGATION).filter(
        has_text=schema_locators.BASIC_INFO
    ).get_attribute("data-clicked") == "yes"
    assert await page.locator(schema_locators.SCHEMA_DESIGN_NAVIGATION).filter(
        has_text=schema_locators.SCHEMA_DESIGN
    ).get_attribute("data-clicked") == "yes"


@pytest.mark.asyncio
async def test_schema_initial_setup_save_does_not_require_success_toast(
    page: Page,
) -> None:
    await page.set_content(
        '<iframe title="Schema Design" srcdoc="'
        '<button type=&quot;submit&quot;>Save</button>'
        '"></iframe>'
    )

    await SchemaDesignPage(page, timeout_ms=2_000).save()


@pytest.mark.asyncio
async def test_schema_ignore_prompt_is_clicked_and_dismissed(page: Page) -> None:
    code_inputs = "<input name=&quot;Code&quot;>" * 32
    srcdoc = (
        '<button id=&quot;notshow-extension&quot; '
        'onclick=&quot;this.remove()&quot;>Ignore</button>'
        f"{code_inputs}"
    )
    await page.set_content(
        f'<iframe title="Schema Design" srcdoc="{srcdoc}"></iframe>'
    )
    schema = SchemaDesignPage(page, timeout_ms=2_000)

    await schema.dismiss_extension_prompt()

    frame = page.frame_locator(schema_locators.FRAME)
    await expect(
        frame.locator(schema_locators.IGNORE_EXTENSION)
    ).to_be_hidden()
    await expect(frame.locator(schema_locators.CODE)).to_have_count(32)
