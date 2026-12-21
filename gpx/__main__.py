"""Entry point for ``python -m gpx``."""
import sys

from .gpx import main

if __name__ == "__main__":
    sys.exit(main() or 0)
