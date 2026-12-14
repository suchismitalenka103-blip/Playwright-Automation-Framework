"""Offline checks for process lookup and team mapping safeguards."""

import re
import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call as mock_call
from urllib.parse import quote

import pytest
from playwright.async_api import async_playwright

from config.schema_data import SCHEMA_ATTRIBUTES
from locators import process_locators, team_locators, test_locators
from pages.process_page import ProcessPage, is_process_search, process_code
from pages.team_page import TeamPage
import utils.logger as logger_module


def test_customer_schema_has_32_unique_attributes() -> None:
    assert len(SCHEMA_ATTRIBUTES) == 32
    assert len({attribute.code for attribute in SCHEMA_ATTRIBUTES}) == 32
    assert {attribute.datatype for attribute in SCHEMA_ATTRIBUTES} == {
        "Integer",
        "Double",
        "Boolean",
        "String",
        "Date",
        "Time",
        "DateTime",
    }


def response(url: str, data: dict | None = None, status: int = 200) -> MagicMock:
    result = MagicMock()
    result.url = url
    result.request.method = "GET"
    result.ok = status == 200
    result.status = status
    result.json = AsyncMock(return_value=data)
    return result


def test_process_code_format() -> None:
    assert re.fullmatch(r"RIAP_\d{8}_\d{6}", process_code("RIAP"))


@pytest.mark.asyncio
async def test_process_page_waits_for_slow_navigation() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            page.set_default_timeout(8_000)
            await page.set_content(
                '<button><span class="icon-process-outline"></span></button>'
                '<script>document.querySelector("button").onclick = () => '
                'setTimeout(() => { document.body.insertAdjacentHTML("beforeend", '
                '\' <input formcontrolname="searchText"> \'); }, 5500);</script>'
            )
            await ProcessPage(page).open()
            assert await page.locator(process_locators.LIST_SEARCH).is_visible()
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_team_search_waits_for_unique_result_after_slow_loading() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.set_content(
                f'<div class="{test_locators.RESULT[1:]}">{test_locators.PROCESS_TEXT}</div>'
                f'<div class="{test_locators.RESULT[1:]}">{test_locators.PROCESS_TEXT}</div>'
                f'<script>setTimeout(() => document.querySelector("{test_locators.RESULT}").remove(), 5500);</script>'
            )
            row = page.locator(test_locators.RESULT)
            await TeamPage(page, timeout_ms=8_000).wait_for_unique_row(row)
            assert await row.count() == 1
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_team_list_waits_for_loader_then_pagination() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.set_content(
                f'<div class="page-loader"><div class="loader_holder"></div></div>'
                f'<input formcontrolname="searchText">'
                '<script>setTimeout(() => {'
                'document.querySelector(".page-loader").remove();'
                'document.body.insertAdjacentHTML("beforeend", '
                '"<div class=\\"grid_footer\\"><div class=\\"rad_grid_pagination\\">'
                '1 - 1 / 1</div></div>");'
                '}, 700);</script>'
            )

            await TeamPage(page, timeout_ms=3_000).wait_for_team_list_ready()

            assert await page.locator(team_locators.PAGINATION).is_visible()
            assert not await page.locator(team_locators.PAGE_LOADER).is_visible()
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_team_search_rejects_duplicate_results() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.set_content(
                f'<div class="{test_locators.RESULT[1:]}">{test_locators.PROCESS_TEXT}</div>'
                * 2
            )
            with pytest.raises(AssertionError, match="count"):
                await TeamPage(page, timeout_ms=200).wait_for_unique_row(
                    page.locator(test_locators.RESULT)
                )
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_live_scenario_uses_generated_name_for_creation_and_mapping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import config

    scenario = runpy.run_path(str(Path(__file__).with_name("process_mapping.py")))
    workflow = scenario["test_inbound_process_team_mapping"]
    test_data = SimpleNamespace(
        PROCESS_CODE_PREFIX="RIAP",
        PROCESS_TIME_ZONE="Asia/Kolkata",
        INBOUND_PROCESS_TYPE="Inbound",
        AUTOMATION_TEAM_NAME="Team",
    )
    monkeypatch.setattr(config, "test_data", test_data, raising=False)
    activity_settings = SimpleNamespace(configure=AsyncMock())
    activity_settings_factory = MagicMock(return_value=activity_settings)
    media_trunk = SimpleNamespace(configure=AsyncMock())
    media_trunk_factory = MagicMock(return_value=media_trunk)
    recording = SimpleNamespace(configure=AsyncMock())
    recording_factory = MagicMock(return_value=recording)
    process_workflow = SimpleNamespace(configure=AsyncMock())
    process_workflow.configure.return_value = "created_workflow"
    process_workflow_factory = MagicMock(return_value=process_workflow)
    call_mapping = SimpleNamespace(configure=AsyncMock())
    call_mapping_factory = MagicMock(return_value=call_mapping)
    login = SimpleNamespace(open=AsyncMock(), login=AsyncMock())
    dashboard = SimpleNamespace(verify_logged_in=AsyncMock(), logout=AsyncMock())
    process = SimpleNamespace(ensure_process=AsyncMock())
    team = SimpleNamespace(map_process=AsyncMock(), verify_mapping=AsyncMock())
    team_factory = MagicMock(return_value=team)
    process_list = SimpleNamespace(verify_process_listed=AsyncMock())
    list_factory = MagicMock(return_value=process_list)
    call = SimpleNamespace(configure=AsyncMock(), verify=AsyncMock())
    call_factory = MagicMock(return_value=call)
    schema = SimpleNamespace(configure=AsyncMock(), verify=AsyncMock())
    schema_factory = MagicMock(return_value=schema)
    process_settings = SimpleNamespace(configure_auto_join_and_manual_leave=AsyncMock())
    process_settings_factory = MagicMock(return_value=process_settings)
    disposition = SimpleNamespace(configure=AsyncMock())
    disposition_factory = MagicMock(return_value=disposition)
    skill = SimpleNamespace(configure=AsyncMock())
    skill_factory = MagicMock(return_value=skill)
    workflow_order = MagicMock()
    workflow_order.attach_mock(call.configure, "call_configure")
    workflow_order.attach_mock(activity_settings.configure, "activity_configure")
    workflow_order.attach_mock(disposition.configure, "disposition_configure")
    workflow_order.attach_mock(skill.configure, "skill_configure")
    workflow_order.attach_mock(media_trunk.configure, "media_trunk_configure")
    workflow_order.attach_mock(recording.configure, "recording_configure")
    workflow_order.attach_mock(
        process_workflow.configure, "process_workflow_configure"
    )
    workflow_order.attach_mock(
        call_mapping.configure, "call_mapping_configure"
    )
    workflow.__globals__.update(
        LoginPage=lambda page: login,
        DashboardPage=lambda page: dashboard,
        ProcessPage=lambda page: process,
        ActivitySettingsPage=activity_settings_factory,
        MediaTrunkPage=media_trunk_factory,
        RecordingSettingsPage=recording_factory,
        WorkflowPage=process_workflow_factory,
        CallMappingPage=call_mapping_factory,
        TeamPage=team_factory,
        ProcessListPage=list_factory,
        CallConfigPage=call_factory,
        SchemaDesignPage=schema_factory,
        ProcessSettingsPage=process_settings_factory,
        DispositionPage=disposition_factory,
        SkillPage=skill_factory,
    )
    settings = SimpleNamespace(
        base_url="https://example.test",
        root=SimpleNamespace(username="root"),
        admin=SimpleNamespace(username="admin"),
        timeout_ms=12345,
    )
    page = MagicMock()
    await workflow(settings, page)

    team_factory.assert_called_once_with(page, timeout_ms=12345)
    list_factory.assert_called_once_with(page, timeout_ms=12345)
    dashboard.logout.assert_awaited_once_with("root")
    assert login.login.await_args_list[-1].args[0].username == "admin"
    generated_name = process.ensure_process.await_args.args[0]
    assert re.fullmatch(r"RIAP_\d{8}_\d{6}", generated_name)
    assert process.ensure_process.await_args.args[1] == generated_name
    process_list.verify_process_listed.assert_awaited_once_with(generated_name)
    call_factory.assert_called_once_with(page, timeout_ms=12345)
    call.configure.assert_awaited_once_with(test_data)
    call.verify.assert_awaited_once_with(test_data)
    media_trunk_factory.assert_called_once_with(page, timeout_ms=12345)
    media_trunk.configure.assert_awaited_once_with(test_data)
    recording_factory.assert_called_once_with(page, timeout_ms=12345)
    recording.configure.assert_awaited_once_with(test_data)
    process_workflow_factory.assert_called_once_with(page, timeout_ms=12345)
    from config import workflow_test_data

    process_workflow.configure.assert_awaited_once_with(workflow_test_data)
    from config import call_mapping_test_data

    call_mapping_factory.assert_called_once_with(page, timeout_ms=12345)
    call_mapping.configure.assert_awaited_once_with(
        call_mapping_test_data, "created_workflow"
    )
    from config.schema_data import SCHEMA_ATTRIBUTES

    schema_factory.assert_called_once_with(page, timeout_ms=12345)
    schema.configure.assert_awaited_once_with(SCHEMA_ATTRIBUTES)
    schema.verify.assert_awaited_once_with(SCHEMA_ATTRIBUTES)
    process_settings_factory.assert_called_once_with(page, timeout_ms=12345)
    process_settings.configure_auto_join_and_manual_leave.assert_awaited_once()
    from config import disposition_test_data

    disposition_factory.assert_called_once_with(page, timeout_ms=12345)
    disposition.configure.assert_awaited_once_with(disposition_test_data.DISPOSITIONS)
    from config import skill_test_data

    skill_factory.assert_called_once_with(page, timeout_ms=12345)
    skill.configure.assert_awaited_once_with(skill_test_data)
    assert workflow_order.mock_calls.index(
        mock_call.call_configure(test_data)
    ) < workflow_order.mock_calls.index(
        mock_call.disposition_configure(disposition_test_data.DISPOSITIONS)
    )
    assert workflow_order.mock_calls.index(
        mock_call.disposition_configure(disposition_test_data.DISPOSITIONS)
    ) < workflow_order.mock_calls.index(
        mock_call.skill_configure(skill_test_data)
    )
    activity_settings_factory.assert_called_once_with(page, timeout_ms=12345)
    activity_settings.configure.assert_awaited_once_with(test_data)
    assert workflow_order.mock_calls.index(
        mock_call.activity_configure(test_data)
    ) < workflow_order.mock_calls.index(mock_call.media_trunk_configure(test_data))
    assert workflow_order.mock_calls.index(
        mock_call.media_trunk_configure(test_data)
    ) < workflow_order.mock_calls.index(mock_call.recording_configure(test_data))
    assert workflow_order.mock_calls.index(
        mock_call.recording_configure(test_data)
    ) < workflow_order.mock_calls.index(
        mock_call.process_workflow_configure(workflow_test_data)
    )
    assert workflow_order.mock_calls.index(
        mock_call.process_workflow_configure(workflow_test_data)
    ) < workflow_order.mock_calls.index(
        mock_call.call_mapping_configure(
            call_mapping_test_data, "created_workflow"
        )
    )
    team.map_process.assert_awaited_once_with("Team", generated_name)
    team.verify_mapping.assert_awaited_once_with("Team", generated_name)


def test_search_response_matches_name_and_process_type() -> None:
    filters = quote('{"bynamelike":["Test Process"],"byaopstype":["Process"]}')
    result = response(f"https://example.test/v1/e/aops?filters={filters}")
    assert is_process_search(result, "Test Process")
    assert not is_process_search(result, "Other")
    result.request.method = "POST"
    assert not is_process_search(result, "Test Process")


@pytest.mark.asyncio
async def test_open_team_waits_for_navigation_search_and_team_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    page = MagicMock()
    navigation = page.locator.return_value
    navigation.click = AsyncMock()
    search = navigation
    search.fill = AsyncMock()
    search.press = AsyncMock()
    teams = page.get_by_text.return_value
    teams.scroll_into_view_if_needed = AsyncMock()
    teams.click = AsyncMock()
    row = navigation.filter.return_value
    row.click = AsyncMock()
    team_page = TeamPage(page)
    section = MagicMock()
    team_page.process_section = MagicMock(return_value=section)
    checks = MagicMock()
    checks.to_be_visible = AsyncMock()
    checks.to_be_hidden = AsyncMock()
    checks.to_have_count = AsyncMock()
    expect = MagicMock(return_value=checks)
    monkeypatch.setattr("pages.team_page.expect", expect)

    await team_page.open_team("Automation_team")

    teams.scroll_into_view_if_needed.assert_awaited_once()
    teams.click.assert_awaited_once()
    search.fill.assert_awaited_once_with("Automation_team")
    search.press.assert_awaited_once_with("Enter")
    checks.to_have_count.assert_awaited_once_with(1, timeout=30_000)
    expect.assert_any_call(page.locator(team_locators.PAGE_LOADER))
    expect.assert_any_call(page.locator(team_locators.PAGINATION))
    row.click.assert_awaited_once()
    page.expect_response.assert_not_called()
    expect.assert_any_call(section)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"EvType": "Error", "RecordCount": 0, "AOPs": []}, "valid result"),
        ({"EvType": "OK", "RecordCount": 2, "AOPs": [{"Name": "Test"}]}, "incomplete"),
        (
            {"EvType": "OK", "RecordCount": 2, "AOPs": [{"Name": "Test"}, {"Name": "Test"}]},
            "More than one",
        ),
    ],
)
async def test_lookup_rejects_unsafe_results(data: dict, message: str) -> None:
    page = MagicMock()
    search = page.locator.return_value
    search.fill = AsyncMock()
    search.press = AsyncMock()
    pending = MagicMock()
    pending.value = response_value(response("https://example.test", data))
    page.expect_response.return_value.__aenter__ = AsyncMock(return_value=pending)
    page.expect_response.return_value.__aexit__ = AsyncMock(return_value=False)

    with pytest.raises(RuntimeError, match=message):
        await ProcessPage(page).find_process("Test")


async def response_value(value: MagicMock) -> MagicMock:
    return value


@pytest.mark.asyncio
async def test_reuse_rejects_wrong_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        logger_module,
        "capture_failure",
        AsyncMock(return_value=Path("failure.png")),
    )
    process_page = ProcessPage(MagicMock())
    process_page.open = AsyncMock()
    process_page.find_process = AsyncMock(
        return_value={"Name": "Test", "Code": "CODE", "TimeZone": "Asia/Kolkata", "ProcessType": "Blended"}
    )
    with pytest.raises(RuntimeError, match="different time zone or type"):
        await process_page.ensure_process("Test", "RIAP", "Asia/Kolkata", "Inbound")


@pytest.mark.asyncio
async def test_reuse_rejects_wrong_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        logger_module,
        "capture_failure",
        AsyncMock(return_value=Path("failure.png")),
    )
    process_page = ProcessPage(MagicMock())
    process_page.open = AsyncMock()
    process_page.find_process = AsyncMock(
        return_value={"Name": "Test", "Code": "OTHER", "TimeZone": "Asia/Kolkata", "ProcessType": "Inbound"}
    )
    with pytest.raises(RuntimeError, match="different code"):
        await process_page.ensure_process("Test", "Test", "Asia/Kolkata", "Inbound")


@pytest.mark.asyncio
@pytest.mark.parametrize("already_selected", [False, True])
async def test_mapping_submits_dialog_and_team(
    monkeypatch: pytest.MonkeyPatch, already_selected: bool,
) -> None:
    page = MagicMock()
    team_page = TeamPage(page)
    team_page.open_team = AsyncMock()
    section = MagicMock()
    team_page.process_section = MagicMock(return_value=section)
    section.locator.return_value.click = AsyncMock()
    section.locator.return_value.scroll_into_view_if_needed = AsyncMock()
    page.locator.return_value.click = AsyncMock()
    dialog = page.locator.return_value
    dialog.locator.return_value.fill = AsyncMock()
    dialog.locator.return_value.press = AsyncMock()
    row = dialog.locator.return_value.filter.return_value.first
    row.click = AsyncMock()
    row.locator.return_value.is_visible = AsyncMock(return_value=already_selected)
    dialog_submit = dialog.get_by_role.return_value
    dialog_submit.click = AsyncMock()
    submit = page.get_by_role.return_value
    submit.scroll_into_view_if_needed = AsyncMock()
    submit.click = AsyncMock()
    checks = MagicMock()
    checks.to_be_visible = AsyncMock()
    checks.to_be_hidden = AsyncMock()
    monkeypatch.setattr("pages.team_page.expect", lambda locator: checks)

    await team_page.map_process("Team", "Process")

    section.locator.assert_called_with(team_locators.ADD)
    section.locator.return_value.scroll_into_view_if_needed.assert_awaited_once()
    dialog.locator.return_value.fill.assert_awaited_once_with("Process")
    dialog.locator.return_value.press.assert_awaited_once_with("Enter")
    assert row.click.await_count == (0 if already_selected else 1)
    dialog_submit.click.assert_awaited_once()
    submit.scroll_into_view_if_needed.assert_awaited_once()
    submit.click.assert_awaited_once()


@pytest.mark.asyncio
async def test_enter_is_repeated_until_process_row_appears() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.set_content(
                f'<input id="{test_locators.TEST_SEARCH_INPUT[1:]}"><table><tbody></tbody></table>'
                f'<script>let presses = 0; document.getElementById("{test_locators.TEST_SEARCH_INPUT[1:]}").addEventListener('
                '"keydown", e => { if (e.key === "Enter" && ++presses === 2) '
                f'document.querySelector("{test_locators.TEST_TABLE_ROWS.rsplit(" ", 1)[0]}").innerHTML = "<tr><td>{test_locators.PROCESS_TEXT}</td></tr>"; }});</script>'
            )
            row = page.locator(test_locators.TEST_TABLE_ROWS).filter(
                has=page.get_by_text(test_locators.PROCESS_TEXT, exact=True)
            )
            await TeamPage(page, timeout_ms=3_000).press_enter_until_visible(
                page.locator(test_locators.TEST_SEARCH_INPUT), row
            )
            assert await row.is_visible()
        finally:
            await browser.close()


@pytest.mark.asyncio
async def test_enter_retry_fails_when_process_row_never_appears() -> None:
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page()
            await page.set_content(
                f'<input id="{test_locators.TEST_SEARCH_INPUT[1:]}">'
                "<table><tbody></tbody></table>"
            )
            with pytest.raises(AssertionError):
                await TeamPage(page, timeout_ms=600).press_enter_until_visible(
                    page.locator(test_locators.TEST_SEARCH_INPUT),
                    page.locator(test_locators.TEST_TABLE_ROWS),
                )
        finally:
            await browser.close()
