# gpx

Zero-dependency **GPX (GPS Exchange Format) parser and writer** (Python 3.8+
stdlib only, using `xml.etree.ElementTree`): read tracks, routes, waypoints;
compute distance, elevation gain/loss, duration, speed; write GPX 1.1 files.
Includes a CLI.

## Usage

```bash
python -m gpx info track.gpx
python -m gpx convert track.gpx -o out.gpx
python -m gpx stats track.gpx --json
```

```python
from gpx import read_gpx, write_gpx, track_stats

gpx = read_gpx("track.gpx")
stats = track_stats(gpx)   # distance_m, elevation_gain_m, duration_s, ...
write_gpx(gpx, "out.gpx")
```

## Honest scope

- GPX 1.0/1.1 supported; extensions (heart rate, cadence) are preserved as
  raw XML but not parsed into structured fields.
- Distance uses Haversine on a spherical Earth (no ellipsoid correction).
- Elevation gain/loss uses raw point elevations (no smoothing).
- No map projection or coordinate transforms.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover parse/write round-trip, stats on a known track, waypoint/route
parsing, and the CLI.

## License

MIT
