"""webcrush: minify every HTML, CSS and JS file in a folder with one command."""
"""Developed abd Copyright 2026 by : Mohd Anwar Jamal Faiz"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import minify_html
import rcssmin
import rjsmin

__version__ = "0.1.0"

HTML_EXT = {".html", ".htm"}
CSS_EXT = {".css"}
JS_EXT = {".js", ".mjs", ".cjs"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}


@dataclass
class Stats:
    files: int = 0
    before: int = 0
    after: int = 0
    failed: list[str] = field(default_factory=list)


def _npx() -> str | None:
    # Full path, so Windows finds npx.cmd (a bare "npx" fails with WinError 2).
    return shutil.which("npx")


def _has_node() -> bool:
    return _npx() is not None


OBFUSCATOR_OPTS = [
    "--compact", "true",
    "--string-array", "true",
    "--string-array-encoding", "base64",
    "--control-flow-flattening", "true",
    "--control-flow-flattening-threshold", "0.5",
    "--dead-code-injection", "false",
    # Keep global names, so HTML onclick="..." handlers and other files still work.
    "--rename-globals", "false",
]


def obfuscate_js(code: str) -> str | None:
    """Obfuscate JS with javascript-obfuscator (needs Node.js).
    Returns None if it can't run, so the caller can fall back."""
    npx = _npx()
    if not npx:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "in.js"), Path(tmp, "out.js")
        src.write_text(code, encoding="utf-8")
        try:
            result = subprocess.run(
                [npx, "--yes", "javascript-obfuscator", str(src),
                 "--output", str(dst), *OBFUSCATOR_OPTS],
                capture_output=True, text=True, encoding="utf-8",
            )
        except OSError:
            return None
        if result.returncode != 0 or not dst.exists():
            return None
        return dst.read_text(encoding="utf-8")


def minify_js(code: str, path: Path, mangle: bool, obfuscate: bool = False) -> str:
    """Minify JS. With Node available, use terser to also rename local
    variables and functions, which makes the code much harder to reuse.
    With obfuscate=True, run javascript-obfuscator instead."""
    if obfuscate:
        out = obfuscate_js(code)
        if out:
            return out
    if mangle and _has_node():
        args = [_npx(), "--yes", "terser", "--compress", "--mangle",
                "--comments", "false"]
        # ES modules have their own scope, so top-level names can be renamed too.
        # Plain scripts keep top-level names, since other files may use them.
        args += ["--module"] if path.suffix == ".mjs" else ["--ecma", "2020"]
        try:
            result = subprocess.run(args, input=code, capture_output=True,
                                    text=True, encoding="utf-8")
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout
        except OSError:
            pass  # Node/npx couldn't be started
        # Fall through to the pure-Python minifier if terser can't parse it.
    return rjsmin.jsmin(code)


def minify_css(code: str) -> str:
    return rcssmin.cssmin(code)


_INLINE_SCRIPT = re.compile(
    r"(<script\b(?![^>]*\bsrc=)(?![^>]*\btype=[\"']?(?!text/javascript|module|application/javascript)[^>]*)[^>]*>)(.*?)(</script>)",
    re.IGNORECASE | re.DOTALL,
)


def minify_html_doc(code: str, mangle: bool = True, obfuscate: bool = False) -> str:
    # Run inline <script> blocks through the JS minifier first, so they get
    # the same comment stripping and variable renaming as .js files.
    def _js(m: re.Match) -> str:
        body = m.group(2)
        if not body.strip():
            return m.group(0)
        is_module = "module" in m.group(1).lower()
        fake = Path("inline.mjs" if is_module else "inline.js")
        return m.group(1) + minify_js(body, fake, mangle, obfuscate).strip() + m.group(3)

    code = _INLINE_SCRIPT.sub(_js, code)
    return minify_html.minify(
        code,
        minify_css=True,
        minify_js=True,
        remove_processing_instructions=True,
    )


def process_file(src: Path, dst: Path, mangle: bool,
                 obfuscate: bool = False) -> tuple[int, int]:
    text = src.read_text(encoding="utf-8")
    ext = src.suffix.lower()
    if ext in HTML_EXT:
        out = minify_html_doc(text, mangle, obfuscate)
    elif ext in CSS_EXT:
        out = minify_css(text)
    else:
        out = minify_js(text, src, mangle, obfuscate)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8")
    return len(text.encode()), len(out.encode())


def _is_target(p: Path) -> bool:
    name = p.name.lower()
    if ".min." in name:  # already minified, leave as is
        return False
    return p.suffix.lower() in HTML_EXT | CSS_EXT | JS_EXT


def run(folder: Path, out: Path | None, in_place: bool, mangle: bool,
        quiet: bool = False, obfuscate: bool = False) -> Stats:
    folder = folder.resolve()
    if not folder.is_dir():
        raise SystemExit(f"error: '{folder}' is not a folder")

    if in_place:
        dest_root = folder
    else:
        dest_root = (out or folder.with_name(folder.name + "_min")).resolve()
        if dest_root == folder or folder in dest_root.parents:
            raise SystemExit("error: output folder must be outside the input folder")
        if dest_root.exists():
            shutil.rmtree(dest_root)
        # Copy everything (images, fonts, etc.), then overwrite code files.
        shutil.copytree(folder, dest_root,
                        ignore=shutil.ignore_patterns(*SKIP_DIRS))

    if obfuscate and not _has_node():
        print("note: --obfuscate needs Node.js (https://nodejs.org). "
              "Falling back to normal minification.", file=sys.stderr)
    elif mangle and not _has_node() and not quiet:
        print("note: Node.js not found, JS will be minified without "
              "renaming variables. Install Node.js for stronger output.")

    stats = Stats()
    for src in sorted(folder.rglob("*")):
        if not src.is_file() or any(part in SKIP_DIRS for part in src.relative_to(folder).parts):
            continue
        if not _is_target(src):
            continue
        rel = src.relative_to(folder)
        dst = dest_root / rel
        try:
            before, after = process_file(src, dst, mangle, obfuscate)
        except Exception as exc:  # keep going, report at the end
            stats.failed.append(f"{rel}: {exc}")
            continue
        stats.files += 1
        stats.before += before
        stats.after += after
        if not quiet:
            change = round((after - before) * 100 / before) if before else 0
            print(f"  {rel}  {before:,} -> {after:,} bytes  ({change:+d}%)")

    if not quiet:
        change = (round((stats.after - stats.before) * 100 / stats.before)
                  if stats.before else 0)
        print(f"\nProcessed {stats.files} files: {stats.before:,} -> "
              f"{stats.after:,} bytes ({change:+d}%).")
        print(f"Output: {dest_root}")
        for f in stats.failed:
            print(f"  skipped {f}", file=sys.stderr)
    return stats


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="webcrush.py",
        description="Minify all HTML, CSS and JS files in a folder.",
    )
    p.add_argument("folder", type=Path, help="folder with your website files")
    p.add_argument("-o", "--out", type=Path,
                   help="output folder (default: <folder>_min next to it)")
    p.add_argument("--in-place", action="store_true",
                   help="overwrite the original files (no backup!)")
    p.add_argument("--no-mangle", action="store_true",
                   help="don't rename JS variables (skip terser)")
    p.add_argument("--obfuscate", action="store_true",
                   help="also obfuscate JS (string encoding, scrambled control "
                        "flow). Needs Node.js. Output is bigger and a bit slower")
    p.add_argument("-q", "--quiet", action="store_true")
    p.add_argument("-V", "--version", action="version",
                   version=f"%(prog)s {__version__}")
    a = p.parse_args(argv)
    stats = run(a.folder, a.out, a.in_place, not a.no_mangle, a.quiet,
                a.obfuscate)
    return 1 if stats.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
