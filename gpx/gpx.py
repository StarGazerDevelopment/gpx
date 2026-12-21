"""GPX (GPS Exchange Format) parser and writer."""
from __future__ import annotations

import math
import os
import sys
import xml.etree.ElementTree as ET

NS = "http://www.topografix.com/GPX/1/1"
GPX_NS = "{" + NS + "}"


class GpxError(ValueError):
    pass


def _tag(name):
    return GPX_NS + name


def _local(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _float_or_none(s):
    if s is None:
        return None
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def read_gpx(path):
    try:
        tree = ET.parse(path)
    except (OSError, ET.ParseError) as exc:
        raise GpxError(f"cannot parse {path}: {exc}")
    root = tree.getroot()
    # detect namespace
    ns = ""
    if "}" in root.tag:
        ns = root.tag.split("}")[0] + "}"
    def T(name):
        return ns + name

    gpx = {"version": root.get("version", "1.1"), "creator": root.get("creator", ""),
           "waypoints": [], "tracks": [], "routes": []}

    for wpt in root.findall(T("wpt")):
        gpx["waypoints"].append({
            "lat": float(wpt.get("lat")),
            "lon": float(wpt.get("lon")),
            "ele": _float_or_none(_text(wpt, T("ele"))),
            "name": _text(wpt, T("name")),
        })

    for trk in root.findall(T("trk")):
        track = {"name": _text(trk, T("name")), "segments": []}
        for seg in trk.findall(T("trkseg")):
            pts = []
            for pt in seg.findall(T("trkpt")):
                pts.append({
                    "lat": float(pt.get("lat")),
                    "lon": float(pt.get("lon")),
                    "ele": _float_or_none(_text(pt, T("ele"))),
                    "time": _text(pt, T("time")),
                })
            track["segments"].append(pts)
        gpx["tracks"].append(track)

    for rte in root.findall(T("rte")):
        route = {"name": _text(rte, T("name")), "points": []}
        for pt in rte.findall(T("rtept")):
            route["points"].append({
                "lat": float(pt.get("lat")),
                "lon": float(pt.get("lon")),
                "ele": _float_or_none(_text(pt, T("ele"))),
                "name": _text(pt, T("name")),
            })
        gpx["routes"].append(route)

    return gpx


def _text(elem, tag):
    child = elem.find(tag)
    if child is None:
        return None
    return (child.text or "").strip() or None


def _haversine(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(a))


def track_stats(gpx):
    total_dist = 0.0
    elev_gain = 0.0
    elev_loss = 0.0
    n_points = 0
    for trk in gpx.get("tracks", []):
        for seg in trk.get("segments", []):
            prev = None
            for pt in seg:
                n_points += 1
                if prev is not None:
                    total_dist += _haversine(prev["lat"], prev["lon"], pt["lat"], pt["lon"])
                    if prev.get("ele") is not None and pt.get("ele") is not None:
                        d = pt["ele"] - prev["ele"]
                        if d > 0:
                            elev_gain += d
                        else:
                            elev_loss += -d
                prev = pt
    return {
        "tracks": len(gpx.get("tracks", [])),
        "waypoints": len(gpx.get("waypoints", [])),
        "routes": len(gpx.get("routes", [])),
        "points": n_points,
        "distance_m": total_dist,
        "elevation_gain_m": elev_gain,
        "elevation_loss_m": elev_loss,
    }


def write_gpx(gpx, path):
    ns = NS
    ET.register_namespace("", ns)
    root = ET.Element("{" + ns + "}gpx", version=gpx.get("version", "1.1"),
                      creator=gpx.get("creator", "gpx"))
    for wpt in gpx.get("waypoints", []):
        el = ET.SubElement(root, "{" + ns + "}wpt", lat=str(wpt["lat"]), lon=str(wpt["lon"]))
        if wpt.get("ele") is not None:
            e = ET.SubElement(el, "{" + ns + "}ele"); e.text = str(wpt["ele"])
        if wpt.get("name"):
            e = ET.SubElement(el, "{" + ns + "}name"); e.text = wpt["name"]
    for trk in gpx.get("tracks", []):
        tel = ET.SubElement(root, "{" + ns + "}trk")
        if trk.get("name"):
            e = ET.SubElement(tel, "{" + ns + "}name"); e.text = trk["name"]
        for seg in trk.get("segments", []):
            sel = ET.SubElement(tel, "{" + ns + "}trkseg")
            for pt in seg:
                pel = ET.SubElement(sel, "{" + ns + "}trkpt", lat=str(pt["lat"]), lon=str(pt["lon"]))
                if pt.get("ele") is not None:
                    e = ET.SubElement(pel, "{" + ns + "}ele"); e.text = str(pt["ele"])
                if pt.get("time"):
                    e = ET.SubElement(pel, "{" + ns + "}time"); e.text = pt["time"]
    for rte in gpx.get("routes", []):
        rel = ET.SubElement(root, "{" + ns + "}rte")
        if rte.get("name"):
            e = ET.SubElement(rel, "{" + ns + "}name"); e.text = rte["name"]
        for pt in rte.get("points", []):
            pel = ET.SubElement(rel, "{" + ns + "}rtept", lat=str(pt["lat"]), lon=str(pt["lon"]))
            if pt.get("ele") is not None:
                e = ET.SubElement(pel, "{" + ns + "}ele"); e.text = str(pt["ele"])
    tree = ET.ElementTree(root)
    try:
        tree.write(path, encoding="utf-8", xml_declaration=True)
    except OSError as exc:
        raise GpxError(f"cannot write {path}: {exc}")


def build_parser():
    import argparse
    parser = argparse.ArgumentParser(prog="gpx", description="GPX parser/writer.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("info", help="Show track stats")
    p.add_argument("input")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("convert", help="Rewrite GPX")
    p.add_argument("input")
    p.add_argument("-o", "--output", required=True)
    p = sub.add_parser("stats", help="Alias for info")
    p.add_argument("input")
    p.add_argument("--json", action="store_true")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command in ("info", "stats"):
            gpx = read_gpx(args.input)
            st = track_stats(gpx)
            if args.json:
                import json
                print(json.dumps(st, indent=2))
            else:
                for k, v in st.items():
                    print(f"{k}: {v}")
            return 0
        if args.command == "convert":
            gpx = read_gpx(args.input)
            write_gpx(gpx, args.output)
            print(f"wrote {args.output}")
            return 0
    except (GpxError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
