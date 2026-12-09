"""Cut real situations out of downloaded NDW feeds into small test fixtures.

Usage: python scripts/make_test_fixtures.py <feed.xml.gz> <out.xml.gz> <id-prefix>...

The XML header (messageContainer + payload) and the selected <sit:situation>
elements are copied byte for byte, so the fixtures are real NDW data.
"""

import gzip
import re
import sys


def main(src: str, out: str, prefixes: list[str]) -> None:
    with gzip.open(src) as handle:
        raw = handle.read()
    first = raw.index(b"<sit:situation ")
    header = raw[:first]
    tail = b"</mc:payload></mc:messageContainer>"
    parts = []
    for prefix in prefixes:
        match = re.search(rb'<sit:situation id="' + re.escape(prefix.encode()), raw)
        if not match:
            raise SystemExit(f"not found: {prefix}")
        end = raw.index(b"</sit:situation>", match.start()) + len(b"</sit:situation>")
        parts.append(raw[match.start() : end])
    with gzip.GzipFile(out, "wb", mtime=0) as handle:
        handle.write(header + b"".join(parts) + tail)
    print(out, len(parts), "situations")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
