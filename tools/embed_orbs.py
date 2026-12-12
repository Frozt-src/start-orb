"""Writes the built-in orb sheets into the mod's source as base64 text.

Usage: python -I tools/embed_orbs.py

A Windhawk mod is one source file, so the default orb travels inside it; the other sheets are
downloaded on first use from the Frozt-src/start-orb repository at the commit named by
kOrbDownloadFolder in the source (the sheets there must equal assets/orbs). This replaces everything
between the ==BuiltInOrbs== marker lines in mod/start-orb.wh.cpp with the table of ORBS. Run it after changing a sheet or the list, then build. To add an orb: add it here and
add its id to the "orb" setting's $options in the source's header.
"""
import base64
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "mod" / "start-orb.wh.cpp"
SHEETS = ROOT / "assets" / "orbs"
#        id          sheet                            frames  ms per frame
# Obsidian is the 60-frame stone the mod's StartStoneIdle and ContourFrame are written for.
ORBS = [("obsidian", "orb-obsidian-stone-strip-80.png", 60,   30),
        ("green",    "orb-green-strip-80.png",         13,    60),
        ("wisp",     "orb-white-strip-80-tight.png",   75,    40),
        # Every 9th of the 828 source frames in startorb\transparent_appl\<sphere|glow_only>\frames
        ("ember",     "orb-appl-sphere-strip-80.png",    92,    60),
        ("emberglow", "orb-appl-glow_only-strip-80.png", 92,    60),
        # Orbz batch (2026-11-24) from startorb\transparent_orbz; blue particles and midnight blob keep every 2nd frame
        ("bluejelly",        "orb-blue-jelly-loop-strip-80.png",   127,  30),   # loop closed by morphing the jelly's outline from its end into its start
        ("blueparticles",    "orb-blue-particles-loop-strip-80.png", 113,  60),   # loops closed by tools/loop_orb.py
        ("cyanribbon",       "orb-cyan-ribbon-loop-strip-80.png",   88,  30),
        ("glasswave",        "orb-glass-wave-strip-80.png",        174,  33),
        ("iridescentbubble", "orb-iridescent-bubble-strip-80.png",  42,  70),
        ("midnightblob",     "orb-midnight-blob-loop-strip-80.png", 97, 140),
        ("peachwaves",       "orb-peach-waves-strip-80.png",        28,  40),
        ("roseswirl",        "orb-rose-swirl-strip-80.png",         28,  50),
        ("smokering",        "orb-smoke-ring-strip-80.png",         90,  30),
        ("violetstreaks",    "orb-violet-streaks-strip-80.png",    107,  40),
        ("whitestrands",     "orb-white-strands-strip-80.png",     110,  60)]
BEGIN = "// ==BuiltInOrbs=="
END = "// ==/BuiltInOrbs=="
WIDTH = 120          # base64 characters per source line
EMBEDDED = {"obsidian"}   # carried inside the mod; every other sheet is downloaded on first use


def fnv1a(data: bytes) -> int:
    value = 2166136261
    for byte in data:
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return value


def main() -> None:
    text = SOURCE.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    start, end = text.find(BEGIN), text.find(END)
    if start < 0 or end < start:
        sys.exit(f"marker lines not found in {SOURCE}")
    start = text.index(newline, start) + len(newline)          # keep the whole BEGIN line

    lines = ["namespace {", ""]
    rows = []
    for name, file, frames, ms in ORBS:
        data = (SHEETS / file).read_bytes()
        if name not in EMBEDDED:
            # Downloaded on first use from kOrbDownloadFolder (in the source); the mod checks size and hash.
            rows.append(f'    {{L"{name}", {frames}, {ms}, nullptr, L"{file}", {len(data)}, 0x{fnv1a(data):08x}u}},')
            print(f"{name}: {file}, downloaded, {len(data):,} bytes")
            continue
        encoded = base64.b64encode(data).decode("ascii")
        # A pointer, not a char array: Windhawk's 32-bit clang constant-evaluates an array initializer
        # one element at a time and ran out of memory once the sheets passed ~18 MB of text (2026-11-26).
        lines.append(f"const char* const kOrbSheet_{name} =")
        lines += [f'    "{encoded[i:i + WIDTH]}"' for i in range(0, len(encoded), WIDTH)]
        lines[-1] += ";"
        lines.append("")
        rows.append(f'    {{L"{name}", {frames}, {ms}, kOrbSheet_{name}, nullptr, 0, 0}},')
        print(f"{name}: {file}, embedded, {len(encoded):,} characters")
    lines.append("const BuiltInOrb kBuiltInOrbs[] = {")
    lines += rows
    lines += ["};", "", "}  // namespace", ""]

    SOURCE.write_bytes((text[:start] + newline.join(lines) + text[end:]).encode("utf-8"))
    print(f"wrote {SOURCE}")


if __name__ == "__main__":
    main()
