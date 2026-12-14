"""Failure screenshot filenames and storage."""

import re
from datetime import datetime
from pathlib import Path

from playwright.async_api import Page


async def capture_failure(page: Page, name: str, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_")[:120] or "failure"
    timestamp = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
    stem = f"{safe_name}_{timestamp}"
    path = directory / f"{stem}.png"
    suffix = 1
    while True:
        try:
            with path.open("xb"):
                pass
            break
        except FileExistsError:
            path = directory / f"{stem}_{suffix}.png"
            suffix += 1
    try:
        await page.screenshot(path=str(path), full_page=True)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path
