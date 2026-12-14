# RADIUS Atomos automation

This project contains async Playwright automation and Root/Admin login smoke
tests. A separately invoked live scenario creates or reuses an inbound process,
maps it to an existing team, configures and verifies its Call channel, then
adds or verifies the `pov_1_endpoint` Media Trunk mapping at priority 1, creates
and verifies 32 customer attributes in Schema Design, and configures General
and Activity settings. It also sets Call recording to Always with a 20-second
beep, OPUS media type, and Post Recording enabled, then creates and verifies a
timestamped Call Workflow. Its code/name prefix and channel are in
`config/workflow_test_data.py`; its UI selectors are in
`locators/workflow_locators.py`. It then creates a CDN and CallerId mapping
with the configured trunk/address and links the CDN to that Workflow.

## Setup

Install the requirements and Chromium:

```powershell
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Fill in the URL and credentials in `config/test_data.py`. This local file is
ignored by Git; do not commit it or share your credentials. If the file is
missing, copy `config/test_data.example.py` to `config/test_data.py` first.
Optional `ATOMOS_HEADLESS` and `ATOMOS_TIMEOUT_MS` settings are also in the file.
The default UI timeout is 120 seconds to accommodate slow Atomos responses.
Process search, team-list loader/pagination readiness, and exact search results
use this timeout; ambiguous results still cause the scenario to fail.

Environment variables take precedence over values in the local file. To use
them instead, set the following in the terminal or PyCharm run configuration:

```powershell
$env:ATOMOS_URL = "https://cxhub.in.qamajor.radius-ois.ai/atomos"
$env:ATOMOS_ROOT_USER = "<root login>"
$env:ATOMOS_ROOT_PASSWORD = "<root password>"
$env:ATOMOS_ADMIN_USER = "<admin login>"
$env:ATOMOS_ADMIN_PASSWORD = "<admin password>"
```

Run the non-mutating login checks with `python -m pytest --run-live`.
Chromium is headed by default; set `ATOMOS_HEADLESS` to `true` for a headless run.
Failure screenshots are written to `screenshots`; they may contain application
data and should be handled accordingly. Live tests are skipped unless
`--run-live` is supplied.
Screenshot names include the operation and timestamp, for example
`Root_user_login_2026_12_04_12_10_51.png`. Use the `screenshot_name` pytest
marker to name screenshots for other tests; otherwise the test name is used.

To retry a failed test immediately before pytest moves to the next test, use
`python main.py --run-live`. Each test is retried once, with its fixtures set up
again; a persistent failure is recorded and the remaining tests continue.
The runner returns a failure exit code if any test still fails after its retry.
Additional pytest arguments can be passed to `main.py` as usual. The same
one-retry setting is in `pytest.ini`, so direct pytest runs and IDE test
launches also retry a failed test once before continuing.

Each run creates a JSON report in `reports` with per-test counts
for passed, failed, skipped, and retried cases. Each case lists the result,
duration, and failure details for each attempt; `retry_failure_reasons` gives
the phase, exception type, message, and traceback for failures on retry.
Live scenarios are also summarized separately. Mark a test with
`@pytest.mark.scenario_name("Display name")` to provide a readable name. The
report can contain sensitive application data from failure messages and
tracebacks; handle it accordingly.

Pytest also writes Allure result files for direct pytest and PyCharm runs to
`allure-results`. `main.py` uses a separate timestamped subdirectory there for
each run, so retries and nested test runs do not overwrite another run's files.
Scenario names are used as Allure test titles, and failure screenshots are
attached to the corresponding test. Allure's Environment panel is populated
with the application, browser, operating system, and Python version. When the
previous HTML report is available at `allure-report`, its history is carried
into the next test run so the Trend panel can show run-to-run results. Generate
each new report before starting the next run. Assertion failures and automation
errors are defined in Allure's Categories metadata; the Categories widget only
lists categories when a matching failure occurs. Executor metadata identifies
the current run as a local pytest run. For direct pytest/PyCharm runs:

```powershell
allure generate allure-results --clean -o allure-report
allure open allure-report
```

For `main.py`, use the timestamped path printed as `Allure results`:

```powershell
allure generate "<printed Allure results path>" --clean -o allure-report
allure open allure-report
```

The generated Allure files may contain screenshots and application data; do
not commit or share them without checking their contents.

Root login and logout and Admin login are separate scenarios. They reuse the
same browser context on the initial run when Root logout succeeds. If the
Root scenario fails, Admin starts with a fresh context; either scenario can
also run independently during a retry.

Test outcomes are shown in the console; application logs are shown in the
console and saved in a new timestamped file under `logs` for each run. A
`main.py` run and its retry rounds share the same file. Logs include a
timestamp, level, logger name, and message. Logs
may contain application data and should be handled accordingly. Retries apply
to all failed tests, so tests that create or modify data must be safe to run
again.

The state-changing inbound scenario is intentionally excluded from normal test
discovery. Run it explicitly with:

```powershell
python -m pytest tests\process_mapping.py --run-live
```

It uses the process and team values in `config/test_data.py` and sets both the
process name and code to `RIAP_YYYYMMDD_HHMMSS` in India time (using the
configured code prefix). It verifies the mapping by reopening the team.
If the generated process name already exists, it is reused only when its code,
type and time zone match; ambiguous or incomplete search results fail safely.
The code has one-second precision, so runs started in the same second can reuse
the same process.
The mapping workflow opens User Management, scrolls to Teams, waits for the team
search and details, and selects the generated process from the edit dialog
before submitting both the dialog and the team page.
The workflow does not check the team-mapping API before editing or saving. If
the team page has failed to load existing mappings, saving could overwrite
them; check the team afterward. An already selected process in the dialog is
not clicked again. Use pytest directly rather than the automatic retry runner
for this state-changing scenario. The page methods accept the process type as
a parameter for a future blended scenario.

After Call configuration is verified, the workflow opens Schema Design in its
iframe, sets Base Attribute Size to 32, fills the customer attributes defined in
`config/schema_data.py`, enables Displayable, Allow NULL, and Editable for each,
and verifies the saved schema after reloading the page. It then opens the
process's Configuration > General Settings, enables Process Auto Join, confirms
Process Manual Leave is enabled, enables it, saves, reloads the settings, and
verifies both saved values. It then configures and reopens Configuration >
Activity to verify the dispose/session timeouts, automatic completion options,
contact session limit, and Contact Address privileges from `config/test_data.py`.

Page operations use `utils.logger.get_logger(__name__)` and `log_operation`
to record success or failure. Failures are re-raised so pytest can capture a
screenshot and the runner can retry the failed test. Messages should omit the
leading `~`, which the configured log format adds automatically.

## Playwright MCP in GitHub Copilot for PyCharm

Open Copilot Chat in Agent mode, select the tools icon, and choose **Add MCP
Tools**. Merge the `servers.playwright` entry from `mcp.playwright.json` into
the `mcp.json` opened by the IDE, preserving any existing servers. Enable the
server in the tools list. Node.js 20 or newer and `npx.cmd` on PATH are required;
`npx` downloads the Playwright MCP package when needed. The isolated browser
profile does not reuse the user's normal browser session.
