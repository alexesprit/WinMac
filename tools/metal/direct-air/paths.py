"""Private artifact paths for the copied Astra emitters."""
import os
from pathlib import Path

output = Path(os.environ.get("DIRECT_AIR_OUTPUT", "target/direct-air-offline/output")).resolve()
graphs = output
