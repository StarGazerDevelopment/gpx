"""Zero-dependency GPX parser/writer (stdlib only)."""
from .gpx import (  # noqa: F401
    GpxError,
    read_gpx,
    track_stats,
    write_gpx,
)

__version__ = "1.0.0"
