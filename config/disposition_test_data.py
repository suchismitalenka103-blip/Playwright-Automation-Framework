"""Call dispositions used by the process mapping smoke test."""

DISPOSITIONS = (
    ("Answered", "Answered", "Success"),
    ("Failed", "Not Answered", "Failed"),
    ("error", "error", "Error"),
    ("abandon", "abandon", "Abandon"),
)
