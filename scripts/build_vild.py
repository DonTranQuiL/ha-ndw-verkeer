"""Build the bundled VILD location table from an NDW VILD release zip.

Usage: python scripts/build_vild.py VILD6.14.A.zip \
    custom_components/ndw_verkeer/data/vild_points.json.gz [version]

Output: gzipped JSON {"version", "source", "points": {LOC_NR: [lat, lon,
road, name, description]}}. Pure stdlib. Run once per VILD release (NDW
publishes about twice a year at https://opendata.ndw.nu/).
"""

import gzip
import json
import struct
import sys
import zipfile


def read_dbf(data):
    n, hl, rl = struct.unpack("<xxxxIHH", data[:12])
    fields, o = [], 32
    while data[o] != 0x0D:
        fields.append((data[o : o + 11].split(b"\0")[0].decode(), data[o + 16]))
        o += 32
    for i in range(n):
        r = data[hl + i * rl : hl + (i + 1) * rl]
        if r[0] == 0x2A:
            continue
        p, d = 1, {}
        for name, ln in fields:
            d[name] = r[p : p + ln].decode("latin1").strip()
            p += ln
        yield d


def read_point_shp(data):
    pos = 100
    while pos < len(data):
        _, clen = struct.unpack(">ii", data[pos : pos + 8])
        pos += 8
        st = struct.unpack("<i", data[pos : pos + 4])[0]
        if st == 1:
            x, y = struct.unpack("<dd", data[pos + 4 : pos + 20])
            yield x, y
        else:
            yield None
        pos += clen * 2


def main(zip_path, out_path, version="VILD 6.14.A"):
    z = zipfile.ZipFile(zip_path)
    table = next(
        n for n in z.namelist() if n.upper().startswith("VILD") and n.endswith(".dbf")
    )
    full = {d["LOC_NR"]: d for d in read_dbf(z.read(table))}
    ids = [d["LOC_NR"] for d in read_dbf(z.read("WGS84/vild_point.dbf"))]
    pts = list(read_point_shp(z.read("WGS84/vild_point.shp")))
    assert len(ids) == len(pts), (len(ids), len(pts))
    out = {}
    for lid, p in zip(ids, pts):
        if p is None:
            continue
        f = full.get(lid, {})
        out[lid] = [
            round(p[1], 6),
            round(p[0], 6),
            f.get("ROADNUMBER", ""),
            f.get("ROADNAME") or f.get("FIRST_NAME", ""),
            f.get("LOC_DES", ""),
        ]
    payload = {
        "version": version,
        "source": "https://opendata.ndw.nu/ (NDW VILD location table)",
        "points": out,
    }
    with gzip.GzipFile(out_path, "wb", mtime=0) as handle:
        handle.write(json.dumps(payload, separators=(",", ":")).encode())
    print(len(out), "points ->", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:4])
