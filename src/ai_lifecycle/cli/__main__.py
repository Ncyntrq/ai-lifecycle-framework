"""CLI package entrypoint for python -m ai_lifecycle.cli."""

import sys

from ai_lifecycle.cli.main import main

if __name__ == "__main__":
    sys.exit(main())
