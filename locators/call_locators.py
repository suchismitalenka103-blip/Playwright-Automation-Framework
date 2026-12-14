"""Selectors for the process Call channel configuration."""

BASIC_INFO = "Basic Info"
BASIC_INFO_NAVIGATION = "button.list_item_btn:has-text('Basic Info'):visible"
CHANNEL_CONFIGURATION = "Channel Configuration"
CALL = "Call"
CHANNEL_CONFIGURATION_NAVIGATION = (
    "button.list_item_btn:has-text('Channel Configuration'):visible"
)
CALL_CONFIGURATION_NAVIGATION = (
    "button.list_item_btn:has-text('Call'):visible"
)
CALL_CHANNEL_LABEL = 'label[for="ch_Call"]'
CALL_CHANNEL_CHECKBOX = "#ch_Call"
EDIT = "button:has(.icon-edit)"
MEDIA_SERVER = 'ng-select[formcontrolname="xserver"]'
CODE = 'input[formcontrolname="Code"]'
EXTERNAL_REGEX = 'input[formcontrolname="XT_ExternalAddressRegx"]'
INTERNAL_REGEX = 'input[formcontrolname="XT_InternalAddressRegx"]'
ALLOW_DIAL_BACK = 'input[formcontrolname="XT_IB_AllowDialBack"]'
ALLOW_DIAL_BACK_LABEL = "Allow Dial Back"
SECTION = ".row_container"
CALLER_ID_TREATMENT = "Caller Id Treatment"
DIAL_PLAN = "Dial Plan"
ENTRY_NAME = 'input[formcontrolname="Name"]'
ENTRY_PATTERN = 'input[formcontrolname="Pattern"]'
ENTRY_PREFIX = 'input[formcontrolname="Prefix"]'
CALL_FUNCTIONS = 'ng-select[formcontrolname="Functions"]'
MAX_ATTEMPT_COUNT = 'input[formcontrolname*="attempt" i]'
DIAL_TIMEOUT = 'ng-select[formcontrolname="XT_DialTimeout"]'
ADD = "Add"
SUBMIT = "Submit"
SAVE = "Save"
