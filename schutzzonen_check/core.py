# -*- coding: utf-8 -*-
"""
Schutzzonen-Check – Kernlogik in reinem Python (ohne QGIS testbar).

Eingaben:
    zones  : Liste von dict  {"fid", "name", "polygons"}
             polygons = [ [outer_ring, hole_ring, ...], ... ]  (Multipolygon)
             ring     = [(x, y), (x, y), ...]
    lines  : Liste von dict  {"fid", "obj_id", "parts"}
             parts    = [ [(x, y), ...], ... ]                 (Multilinie)
    points : Liste von dict  {"fid", "obj_id", "points"}
             points   = [(x, y), ...]                          (Multipunkt)

Regel: Der Rand einer Zone zählt als "innerhalb".
Alle Längen sind planar in den Einheiten des Koordinatensystems (Meter bei UTM).
"""

import math

EPS = 1e-9


# ---------------------------------------------------------------------------
# Geometrie-Hilfsfunktionen
# ---------------------------------------------------------------------------

def _close_ring(ring):
    pts = [(float(p[0]), float(p[1])) for p in ring]
    if len(pts) > 1 and (pts[0][0] != pts[-1][0] or pts[0][1] != pts[-1][1]):
        pts.append(pts[0])
    return pts


def _bbox(coords):
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    return (min(xs), min(ys), max(xs), max(ys))


def _bbox_overlap(a, b):
    return not (a[2] < b[0] - EPS or b[2] < a[0] - EPS or
                a[3] < b[1] - EPS or b[3] < a[1] - EPS)


def _point_on_segment(px, py, ax, ay, bx, by):
    cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    seg_len = math.hypot(bx - ax, by - ay)
    if seg_len < EPS:
        return math.hypot(px - ax, py - ay) < 1e-7
    if abs(cross) / seg_len > 1e-7:
        return False
    return (min(ax, bx) - 1e-7 <= px <= max(ax, bx) + 1e-7 and
            min(ay, by) - 1e-7 <= py <= max(ay, by) + 1e-7)


def _ring_position(px, py, ring):
    """1 = innen, 0 = auf dem Rand, -1 = außen (Ray-Casting)."""
    inside = False
    n = len(ring)
    for i in range(n - 1):
        ax, ay = ring[i]
        bx, by = ring[i + 1]
        if _point_on_segment(px, py, ax, ay, bx, by):
            return 0
        if (ay > py) != (by > py):
            x_cross = ax + (py - ay) * (bx - ax) / (by - ay)
            if px < x_cross:
                inside = not inside
    return 1 if inside else -1


def point_in_polygon(px, py, polygon):
    """polygon = [outer, hole, ...]; Rand zählt als innerhalb."""
    pos = _ring_position(px, py, polygon[0])
    if pos == -1:
        return False
    if pos == 0:
        return True
    for hole in polygon[1:]:
        hpos = _ring_position(px, py, hole)
        if hpos == 1:
            return False
    return True


def point_in_multipolygon(px, py, polygons):
    for poly in polygons:
        if point_in_polygon(px, py, poly):
            return True
    return False


def _segment_params(ax, ay, bx, by, cx, cy, dx, dy):
    """Parameter t (0..1) auf Strecke AB, an denen AB die Strecke CD trifft."""
    rx, ry = bx - ax, by - ay
    sx, sy = dx - cx, dy - cy
    denom = rx * sy - ry * sx
    qpx, qpy = cx - ax, cy - ay
    rr = rx * rx + ry * ry
    if rr < EPS:
        return []
    if abs(denom) < EPS:
        # parallel – nur bei kollinearer Lage relevant
        if abs(qpx * ry - qpy * rx) > 1e-7 * math.sqrt(rr):
            return []
        result = []
        for (px, py) in ((cx, cy), (dx, dy)):
            t = ((px - ax) * rx + (py - ay) * ry) / rr
            if -EPS <= t <= 1 + EPS:
                result.append(min(1.0, max(0.0, t)))
        return result
    t = (qpx * sy - qpy * sx) / denom
    u = (qpx * ry - qpy * rx) / denom
    if -EPS <= t <= 1 + EPS and -EPS <= u <= 1 + EPS:
        return [min(1.0, max(0.0, t))]
    return []


def polyline_length(coords):
    total = 0.0
    for i in range(len(coords) - 1):
        total += math.hypot(coords[i + 1][0] - coords[i][0],
                            coords[i + 1][1] - coords[i][1])
    return total


def clip_polyline(coords, zone):
    """Schneidet eine Linie mit einer Zone (vorbereitet mit prepare_zone).
    Rückgabe: Liste der Teilstücke innerhalb der Zone."""
    parts = []
    current = []
    for i in range(len(coords) - 1):
        ax, ay = coords[i]
        bx, by = coords[i + 1]
        seg_box = (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by))
        ts = [0.0, 1.0]
        if _bbox_overlap(seg_box, zone["bbox"]):
            for (cx, cy, dx, dy) in zone["edges"]:
                ebox = (min(cx, dx), min(cy, dy), max(cx, dx), max(cy, dy))
                if _bbox_overlap(seg_box, ebox):
                    ts.extend(_segment_params(ax, ay, bx, by, cx, cy, dx, dy))
        else:
            # Strecke liegt komplett außerhalb der Zonen-Box
            if current:
                parts.append(current)
                current = []
            continue
        ts = sorted(set(round(t, 12) for t in ts))
        for j in range(len(ts) - 1):
            t0, t1 = ts[j], ts[j + 1]
            if t1 - t0 < 1e-12:
                continue
            tm = (t0 + t1) / 2.0
            mx, my = ax + tm * (bx - ax), ay + tm * (by - ay)
            p0 = (ax + t0 * (bx - ax), ay + t0 * (by - ay))
            p1 = (ax + t1 * (bx - ax), ay + t1 * (by - ay))
            if point_in_multipolygon(mx, my, zone["polygons"]):
                if not current:
                    current = [p0, p1]
                elif math.hypot(current[-1][0] - p0[0], current[-1][1] - p0[1]) < 1e-7:
                    current.append(p1)
                else:
                    parts.append(current)
                    current = [p0, p1]
            else:
                if current:
                    parts.append(current)
                    current = []
    if current:
        parts.append(current)
    return [_simplify_collinear(p) for p in parts if polyline_length(p) > 1e-9]


def _simplify_collinear(coords):
    """Entfernt Zwischenpunkte, die genau auf einer Geraden liegen."""
    if len(coords) < 3:
        return coords
    out = [coords[0]]
    for i in range(1, len(coords) - 1):
        ax, ay = out[-1]
        bx, by = coords[i]
        cx, cy = coords[i + 1]
        cross = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(cross) > 1e-9:
            out.append(coords[i])
    out.append(coords[-1])
    return out


def prepare_zone(zone):
    polygons = []
    for poly in zone.get("polygons") or []:
        rings = [_close_ring(r) for r in poly if len(r) >= 3]
        if rings:
            polygons.append(rings)
    edges = []
    all_coords = []
    for poly in polygons:
        for ring in poly:
            all_coords.extend(ring)
            for i in range(len(ring) - 1):
                edges.append((ring[i][0], ring[i][1], ring[i + 1][0], ring[i + 1][1]))
    return {
        "fid": zone.get("fid"),
        "name": "" if zone.get("name") is None else str(zone.get("name")),
        "polygons": polygons,
        "edges": edges,
        "bbox": _bbox(all_coords) if all_coords else None,
    }


# ---------------------------------------------------------------------------
# Hauptfunktion
# ---------------------------------------------------------------------------

def check_zones(zones, lines=None, points=None):
    """Prüft, welche Netzobjekte in welchen Zonen liegen.

    Rückgabe dict:
        details : Liste von Treffern (je Objekt und Zonen-Objekt)
        summary : Liste je Zonenname (Reihenfolge wie in den Zonen)
        outside_lines / outside_points : Objekte ohne Treffer
        totals  : Gesamtzahlen
    """
    lines = lines or []
    points = points or []
    prepared = [prepare_zone(z) for z in zones]
    prepared = [z for z in prepared if z["bbox"] is not None]

    details = []
    hit_lines = set()
    hit_points = set()

    for line in lines:
        parts = [[(float(p[0]), float(p[1])) for p in part]
                 for part in (line.get("parts") or []) if len(part) >= 2]
        if not parts:
            continue
        total_len = sum(polyline_length(p) for p in parts)
        lbox = _bbox([c for p in parts for c in p])
        for zone in prepared:
            if not _bbox_overlap(lbox, zone["bbox"]):
                continue
            clipped = []
            for part in parts:
                clipped.extend(clip_polyline(part, zone))
            length_in = sum(polyline_length(c) for c in clipped)
            if length_in <= 1e-9:
                continue
            hit_lines.add(line.get("fid"))
            details.append({
                "kind": "line",
                "zone": zone["name"],
                "zone_fid": zone["fid"],
                "fid": line.get("fid"),
                "obj_id": line.get("obj_id"),
                "length_in": length_in,
                "length_total": total_len,
                "share_pct": (100.0 * length_in / total_len) if total_len > 0 else 0.0,
                "parts": clipped,
            })

    for pt in points:
        coords = [(float(p[0]), float(p[1])) for p in (pt.get("points") or [])]
        if not coords:
            continue
        pbox = _bbox(coords)
        for zone in prepared:
            if not _bbox_overlap(pbox, zone["bbox"]):
                continue
            inside = [c for c in coords
                      if point_in_multipolygon(c[0], c[1], zone["polygons"])]
            if not inside:
                continue
            hit_points.add(pt.get("fid"))
            details.append({
                "kind": "point",
                "zone": zone["name"],
                "zone_fid": zone["fid"],
                "fid": pt.get("fid"),
                "obj_id": pt.get("obj_id"),
                "length_in": None,
                "length_total": None,
                "share_pct": None,
                "parts": inside,
            })

    # Übersicht je Zonenname
    order = []
    stats = {}
    for zone in prepared:
        if zone["name"] not in stats:
            order.append(zone["name"])
            stats[zone["name"]] = {"lines": set(), "length": 0.0, "points": set()}
    for d in details:
        s = stats[d["zone"]]
        if d["kind"] == "line":
            s["lines"].add(d["fid"])
            s["length"] += d["length_in"]
        else:
            s["points"].add(d["fid"])
    summary = [{
        "zone": name,
        "n_lines": len(stats[name]["lines"]),
        "length": stats[name]["length"],
        "n_points": len(stats[name]["points"]),
    } for name in order]

    outside_lines = [ln.get("obj_id") for ln in lines
                     if ln.get("fid") not in hit_lines]
    outside_points = [pt.get("obj_id") for pt in points
                      if pt.get("fid") not in hit_points]

    return {
        "details": details,
        "summary": summary,
        "outside_lines": outside_lines,
        "outside_points": outside_points,
        "totals": {
            "zones": len(prepared),
            "lines": len(lines),
            "points": len(points),
            "lines_in_zones": len(hit_lines),
            "points_in_zones": len(hit_points),
            "detail_rows": len(details),
        },
    }
