"""URL patterns used to verify Atomos navigation."""

import re

DASHBOARD_URL = "**/atomos/dashboard"
PROCESS_DASHBOARD_URL = "**/Process/View/**/Dashboard"
LOGIN_URL = re.compile(r".*/(?:atomos/)?login(?:\?.*)?$")
SCHEMA_WIDGET_PATH = "/realm/widget/process/"
SCHEMA_DESIGN_PATH = "/schema-design"
