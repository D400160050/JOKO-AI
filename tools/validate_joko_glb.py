#!/usr/bin/env python3
"""Validate delivered JOKO-CHAN glTF binary assets without third-party packages.

This checks the GLB container and the minimum structure needed by the Android
integration. It does not judge visual quality, rig deformation, animation
quality, licensing, or on-device performance.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

MAGIC = b"glTF"
JSON_CHUNK = 0x4E4F534A
BIN_CHUNK = 0x004E4942
MAIN_CLIPS = {"idle", "blink", "speak", "listen", "wake_reaction"}
ROBOT_CLIPS = {"robot_idle", "robot_happy", "robot_sleep"}


class ValidationError(Exception):
    pass


def read_glb(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < 20:
        raise ValidationError("file is too short to be a GLB")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    if magic != MAGIC:
        raise ValidationError("missing glTF binary magic")
    if version != 2:
        raise ValidationError(f"expected GLB version 2, got {version}")
    if declared_length != len(data):
        raise ValidationError(
            f"header length {declared_length} does not match file size {len(data)}"
        )

    offset = 12
    json_doc = None
    saw_bin = False
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValidationError("truncated chunk header")
        chunk_length, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        end = offset + chunk_length
        if end > len(data):
            raise ValidationError("chunk extends beyond end of file")
        chunk = data[offset:end]
        offset = end
        if chunk_type == JSON_CHUNK:
            if json_doc is not None:
                raise ValidationError("multiple JSON chunks")
            try:
                json_doc = json.loads(chunk.rstrip(b" \\t\\r\\n\\0").decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValidationError(f"invalid JSON chunk: {exc}") from exc
        elif chunk_type == BIN_CHUNK:
            saw_bin = True

    if json_doc is None:
        raise ValidationError("missing JSON chunk")
    buffers = json_doc.get("buffers", [])
    if any("uri" in buffer for buffer in buffers):
        raise ValidationError("external buffer URI found; deliver self-contained GLB")
    if buffers and not saw_bin:
        raise ValidationError("buffer declared but BIN chunk is missing")
    return json_doc


def validate_asset(path: Path, required_clips: set[str], require_skin: bool) -> list[str]:
    doc = read_glb(path)
    problems = []
    if not doc.get("meshes"):
        problems.append("no meshes found")
    if not doc.get("materials"):
        problems.append("no materials found")
    if require_skin and not doc.get("skins"):
        problems.append("main character has no skin/armature")
    names = {item.get("name") for item in doc.get("animations", []) if item.get("name")}
    missing = sorted(required_clips - names)
    if missing:
        problems.append("missing animation clips: " + ", ".join(missing))
    if problems:
        raise ValidationError("; ".join(problems))
    return sorted(names)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--character", required=True, type=Path)
    parser.add_argument("--robot-cat", type=Path)
    args = parser.parse_args()
    try:
        clips = validate_asset(args.character, MAIN_CLIPS, require_skin=True)
        print(f"PASS character: {args.character} ({len(clips)} clips)")
        if args.robot_cat:
            robot_clips = validate_asset(args.robot_cat, ROBOT_CLIPS, require_skin=False)
            print(f"PASS robot-cat: {args.robot_cat} ({len(robot_clips)} clips)")
    except (OSError, ValidationError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("NOTE: structural validation only; visual review and Poco F7 testing remain required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
