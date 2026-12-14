"""Selectors for Call channel Media Trunk mappings."""

MEDIA_TRUNK_TAB = 'button[role="tab"]'
MEDIA_TRUNK_TAB_NAME = "Media Trunk"
TRUNK_ARRAY = '[formarrayname="TrunkArray"]'
TRUNK_ROWS = f"{TRUNK_ARRAY} > .row"
TRUNK_DROPDOWN = 'ng-select[formcontrolname="XTrunk"]'
TRUNK_PLACEHOLDER = "Trunk"
PRIORITY = 'input[formcontrolname="Priority"]'
EDIT_BUTTON = "button:has(.icon-edit):visible"
ADD_ROW_BUTTON = 'button[ngbtooltip="Add"]'
SUBMIT_BUTTON_NAME = "Submit"
SUCCESS_TOAST = "TrunkMapping added successfully"
PAGE_LOADER = ".page-loader .loader_holder"
