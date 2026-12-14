"""Selectors and labels for process Disposition configuration."""

DISPOSITION_CONFIGURATION_NAV = (
    "button.list_item_btn:has-text('Disposition Configuration'):visible"
)
DISPOSITION_LIST_NAV = (
    "button.list_item_btn:has-text('Dispostion List'):visible"
)
DISPOSITION_LIST_TITLE = "Disposition List"
ADD_NEW_BUTTON = "button.chtact_item_btn:has-text('Add New')"
CODE = 'input[formcontrolname="Code"]'
NAME = 'input[formcontrolname="Name"]'
CATEGORY = 'ng-select[formcontrolname="Category"]'
SET_AS_DEFAULT = 'input[formcontrolname="IsDefault"]'
SET_AS_DEFAULT_LABEL = "Set As Default"
CALL_CHANNEL = "input#Call"
CALL_CHANNEL_LABEL = 'label[for="Call"]'
SUBMIT_BUTTON = "Submit"
SUCCESS_TOAST = "Disposition {} added successfully"
SEARCH_PLACEHOLDER = "Search by name"
DISPOSITION_ROWS = "tbody tr"
