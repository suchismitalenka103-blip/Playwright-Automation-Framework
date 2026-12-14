"""Explicitly invoked live scenario for process setup and Workflow creation."""

import pytest
from playwright.async_api import Page

from config import disposition_test_data
from config.schema_data import SCHEMA_ATTRIBUTES
from config.settings import Settings
from pages.activity_settings_page import ActivitySettingsPage
from pages.call_config_page import CallConfigPage
from pages.call_mapping_page import CallMappingPage
from pages.dashboard_page import DashboardPage
from pages.disposition_page import DispositionPage
from pages.login_page import LoginPage
from pages.media_trunk_page import MediaTrunkPage
from pages.process_list_page import ProcessListPage
from pages.process_page import ProcessPage, process_code
from pages.process_settings_page import ProcessSettingsPage
from pages.recording_settings_page import RecordingSettingsPage
from pages.schema_design_page import SchemaDesignPage
from pages.skill_page import SkillPage
from pages.team_page import TeamPage
from pages.workflow_page import WorkflowPage

# pytestmark = [pytest.mark.live, pytest.mark.asyncio]


@pytest.mark.scenario_name("Create inbound process, configure Call, and add Workflow")
@pytest.mark.screenshot_name("Inbound process and Workflow")
async def test_inbound_process_team_mapping(settings: Settings, page: Page) -> None:
    await run_inbound_process_workflow(settings, page)


async def run_inbound_process_workflow(settings: Settings, page: Page) -> None:
    from config import test_data

    process_name = process_code(test_data.PROCESS_CODE_PREFIX)
    login = LoginPage(page)
    await login.open(settings.base_url)
    await login.login(settings.root)
    await DashboardPage(page).verify_logged_in(settings.root.username)

    await ProcessPage(page).ensure_process(
        process_name,
        process_name,
        test_data.PROCESS_TIME_ZONE,
        test_data.INBOUND_PROCESS_TYPE,
    )
    team = TeamPage(page, timeout_ms=settings.timeout_ms)
    await team.map_process(test_data.AUTOMATION_TEAM_NAME, process_name)
    await team.verify_mapping(test_data.AUTOMATION_TEAM_NAME, process_name)

    await DashboardPage(page).logout(settings.root.username)
    await login.login(settings.admin)
    await DashboardPage(page).verify_logged_in(settings.admin.username)
    await ProcessListPage(page, timeout_ms=settings.timeout_ms).verify_process_listed(process_name)
    call = CallConfigPage(page, timeout_ms=settings.timeout_ms)
    await call.configure(test_data)
    await call.verify(test_data)
    # disposition = DispositionPage(page, timeout_ms=settings.timeout_ms)
    # await disposition.configure(disposition_test_data.DISPOSITIONS)
    schema = SchemaDesignPage(page, timeout_ms=settings.timeout_ms)
    await schema.configure(SCHEMA_ATTRIBUTES)
    await schema.verify(SCHEMA_ATTRIBUTES)
    process_settings = ProcessSettingsPage(page, timeout_ms=settings.timeout_ms)
    await process_settings.configure_auto_join_and_manual_leave()
    activity_settings = ActivitySettingsPage(page, timeout_ms=settings.timeout_ms)
    await activity_settings.configure(test_data)
    media_trunk = MediaTrunkPage(page, timeout_ms=settings.timeout_ms)
    await media_trunk.configure(test_data)
    recording = RecordingSettingsPage(page, timeout_ms=settings.timeout_ms)
    await recording.configure(test_data)
    from config import workflow_test_data

    workflow = WorkflowPage(page, timeout_ms=settings.timeout_ms)
    workflow_name = await workflow.configure(workflow_test_data)
    from config import call_mapping_test_data

    call_mapping = CallMappingPage(page, timeout_ms=settings.timeout_ms)
    await call_mapping.configure(call_mapping_test_data, workflow_name)
    disposition = DispositionPage(page, timeout_ms=settings.timeout_ms)
    await disposition.configure(disposition_test_data.DISPOSITIONS)
    from config import skill_test_data

    skill = SkillPage(page, timeout_ms=settings.timeout_ms)
    await skill.configure(skill_test_data)
