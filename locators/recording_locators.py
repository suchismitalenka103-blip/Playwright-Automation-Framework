"""Selectors for Call channel recording settings."""

RECORDING_TAB = 'button[role="tab"]'
RECORDING_TAB_NAME = "Recording"
EDIT_BUTTON = "button.chtact_item_btn:has(span.icon-edit):visible"
MODE = 'ng-select[formcontrolname="XT_RecordingMode"]'
MODE_OPTION = "Always"
BEEP_DURATION = 'div.form-floating:has-text("Beep Duration(sec)") input[numbersonly]'
MEDIA_TYPE = 'ng-select[formcontrolname="XT_RecordingMediaType"]'
MEDIA_TYPE_OPTION = "OPUS"
SELECTED_VALUE = ".ng-value-label"
POST_RECORDING_ENABLED = 'input[formcontrolname="XT_PostSessRecEnabled"]'
POST_RECORDING_LABEL = "Post Recording Enable"
SUBMIT_BUTTON = "Submit"
