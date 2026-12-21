import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from gpx import GpxError, read_gpx, track_stats, write_gpx
from gpx.gpx import main


GPX = """<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">
  <wpt lat="1.0" lon="2.0"><ele>3.0</ele><name>w</name></wpt>
  <trk><name>t</name><trkseg>
    <trkpt lat="0.0" lon="0.0"><ele>0.0</ele></trkpt>
    <trkpt lat="0.0" lon="0.01"><ele>5.0</ele></trkpt>
  </trkseg></trk>
</gpx>
"""


class TestGpx(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_roundtrip(self):
        path = os.path.join(self.dir, "t.gpx")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(GPX)
        g = read_gpx(path)
        self.assertEqual(len(g["waypoints"]), 1)
        self.assertEqual(g["waypoints"][0]["name"], "w")
        self.assertEqual(len(g["tracks"]), 1)
        self.assertEqual(len(g["tracks"][0]["segments"][0]), 2)
        st = track_stats(g)
        self.assertEqual(st["points"], 2)
        self.assertGreater(st["distance_m"], 0)
        self.assertEqual(st["elevation_gain_m"], 5.0)
        out = os.path.join(self.dir, "out.gpx")
        write_gpx(g, out)
        g2 = read_gpx(out)
        self.assertEqual(len(g2["tracks"]), 1)
        self.assertEqual(len(g2["waypoints"]), 1)

    def test_errors(self):
        with self.assertRaises(GpxError):
            read_gpx(os.path.join(self.dir, "missing.gpx"))
        with self.assertRaises(GpxError):
            read_gpx(os.path.join(self.dir, "bad.gpx"))
        with open(os.path.join(self.dir, "bad.gpx"), "w", encoding="utf-8") as fh:
            fh.write("<not xml")
        with self.assertRaises(GpxError):
            read_gpx(os.path.join(self.dir, "bad.gpx"))

    def test_cli(self):
        path = os.path.join(self.dir, "t.gpx")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(GPX)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = main(["info", path, "--json"])
        self.assertEqual(rc, 0)
        import json
        data = json.loads(out.getvalue())
        self.assertEqual(data["points"], 2)
        out2 = os.path.join(self.dir, "out.gpx")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = main(["convert", path, "-o", out2])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.isfile(out2))


if __name__ == "__main__":
    unittest.main()
