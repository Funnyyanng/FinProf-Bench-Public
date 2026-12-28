"""Offline research package entry point. Start verification from the directory containing this file."""

from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here / "v8" if (here / "v8").is_dir() else here))
    from verify8 import main

    main()
