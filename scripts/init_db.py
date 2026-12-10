"""Create data/qa.db (or the path given) with the QA-Swarm schema."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db import DEFAULT_DB, init_db  # noqa: E402

if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    init_db(target)
    print(f"initialised {target}")
