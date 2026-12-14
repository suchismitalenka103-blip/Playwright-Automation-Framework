"""Create uniquely named log files for test runs."""

import os
import tempfile
from datetime import datetime
from pathlib import Path

def create_run_log(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    descriptor, name = tempfile.mkstemp(
        prefix=f"automation_{timestamp}_", suffix=".log", dir=str(directory)
    )
    os.close(descriptor)
    return Path(name)
