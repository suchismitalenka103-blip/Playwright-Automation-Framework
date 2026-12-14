"""Selectors observed in the process General Settings UI."""

CONFIGURATION_NAVIGATION = "button.list_item_btn:has(.icon-configuration):visible"
CONFIGURATION_NAVIGATION_ALL = "button.list_item_btn:has(.icon-configuration)"
GENERAL_SETTINGS_TAB = 'button[role="tab"]'
GENERAL_SETTINGS_TAB_NAME = "General Settings"
EDIT_BUTTON = "button:has(.icon-edit):visible"
PAGE_LOADER = ".page-loader .loader_holder"
PROCESS_AUTO_JOIN = 'input[formcontrolname="Global_AutoAOPsJoin"]'
PROCESS_MANUAL_LEAVE = 'input[formcontrolname="Global_AllowManualAOPsLeave"]'
PROCESS_AUTO_JOIN_TOGGLE = "Process Auto Join"
PROCESS_MANUAL_LEAVE_TOGGLE = "Process Manual Leave"
SAVE_BUTTON_NAME = "Save"
SAVE_SUCCESS_TOAST = "Process properties configured"
