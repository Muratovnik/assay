import argparse
import hashlib
import json
import re
import sys
from contextlib import closing
from http.client import HTTPException, HTTPSConnection
from itertools import pairwise
from pathlib import Path
from time import monotonic

FONT_SHA256 = "5f495d20ce53e69676b89c1aaca9e41cd68ac12ef28c388aebfe43002c5aeec4"
MAX_BYTES = 6 * 1024 * 1024
WINDOW = 160
STRONG = 1292


def fetch_font():
    deadline = monotonic() + 30
    with closing(HTTPSConnection("slopsans.context.dev", timeout=10)) as connection:
        connection.request("GET", "/SlopSans.ttf")
        with connection.getresponse() as response:
            if response.status != 200:
                raise ValueError(f"Font request failed (HTTP {response.status})")
            data = bytearray()
            while len(data) <= MAX_BYTES:
                block = response.read1(min(65536, MAX_BYTES + 1 - len(data)))
                if monotonic() > deadline:
                    raise TimeoutError("Font download timed out")
                if not block:
                    return bytes(data)
                data.extend(block)
            raise ValueError("Font exceeds size limit")


def verified_font(path):
    if path is None:
        data = fetch_font()
    else:
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    if hashlib.sha256(data).hexdigest() != FONT_SHA256:
        raise ValueError("Slop Sans font SHA-256 mismatch")
    return data


def shape(hb, font, text, **features):
    buffer = hb.Buffer()
    buffer.add_codepoints(list(map(ord, text)))
    buffer.direction = "ltr"
    buffer.script = "Latn"
    buffer.language = "en"
    hb.shape(font, buffer, features)
    return buffer


def clusters(buffer):
    glyphs = {}
    for info in buffer.glyph_infos:
        glyphs.setdefault(info.cluster, []).append(info.codepoint)
    return glyphs


def phrase_ranges(hb, font, line):
    plain = clusters(shape(hb, font, line, calt=0, ss03=0))
    marked = clusters(shape(hb, font, line, calt=1, ss03=0))
    start = end = None
    for offset, stop in pairwise([*marked, len(line)]):
        if marked[offset] == plain.get(offset):
            continue
        if start is not None and line[end:offset].strip():
            yield start, end
            start = None
        if start is None:
            start = offset
        end = stop
    if start is not None:
        yield start, end


def score(hb, font, words):
    if len(words) < 45:
        return {"signal": "unavailable", "reason": "too_few_words"}
    text = re.sub("[0-9]+", "0", " ".join(words).replace("’", "'"))
    text = re.sub(r"[^a-zA-Z0 ,.'?!:;-]", " ", text)
    tokens = text.split()
    if len(tokens) < 40:
        return {"signal": "unavailable", "reason": "too_few_normalized_words"}
    normalized = " ".join(tokens)
    if len(normalized) > 8000:
        return {"signal": "unavailable", "reason": "normalized_text_too_long"}

    def width(ss03):
        run = shape(hb, font, f" {normalized} ", calt=0, kern=0, ss03=ss03)
        return sum(position.x_advance for position in run.glyph_positions)

    delta = width(1) - width(0)
    if delta == 0:
        return {"signal": "unavailable", "reason": "zero_delta", "delta": 0}
    return {"signal": "strong" if delta >= STRONG else "not_strong", "delta": delta}


def check(hb, data, text, words):
    font = hb.Font(hb.Face(data))
    font.scale = (2048, 2048)
    phrases = [
        {"line": number, "start": start + 1, "end": end, "phrase": line[start:end]}
        for number, line in enumerate(text.splitlines(), 1) if line.strip()
        for start, end in phrase_ranges(hb, font, line)
    ]

    def window(start):
        sample = words[start:start + WINDOW]
        return {"first_word": start + 1, "last_word": start + len(sample),
                **score(hb, font, sample)}

    editor = window(0)
    extra = []
    count = 0
    start = 0
    while start + WINDOW < len(words):
        start = min(start + WINDOW // 2, len(words) - WINDOW)
        result = window(start)
        count += 1
        if result["signal"] != "not_strong":
            extra.append(result)
    return {"words": len(words), "phrases": phrases, "editor": editor,
            "extra_window_count": count, "extra_windows": extra}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Review English prose with Slop Sans.")
    parser.add_argument("input", help="UTF-8 file or - for stdin")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--font", type=Path, help="Local Slop Sans TTF")
    source.add_argument("--fetch-font", action="store_true",
                        help="Download only the font from slopsans.context.dev into memory")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
        text = raw.decode("utf-8-sig")
        words = re.findall(r"[^\s\ufeff]+", text)
        if not words:
            raise ValueError("Empty input")
        if not re.search("[A-Za-z]", text):
            raise ValueError("Expected English prose with ASCII letters")
        import uharfbuzz as hb
        if hb.__version__ != "0.57.0":
            raise ImportError
        data = verified_font(args.font)
        try:
            report = check(hb, data, text, words)
        except hb.HarfBuzzError as error:
            raise ValueError("HarfBuzz shaping failed") from error
    except ImportError:
        print(json.dumps({"error": "Requires uharfbuzz==0.57.0"}))
        return 2
    except (OSError, ValueError, HTTPException) as error:
        print(json.dumps({"error": str(error)}))
        return 2
    print(json.dumps(report))
    return int(bool(report["phrases"]) or report["editor"]["signal"] == "strong"
               or any(window["signal"] == "strong" for window in report["extra_windows"]))


if __name__ == "__main__":
    sys.exit(main())
