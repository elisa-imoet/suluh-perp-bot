#!/usr/bin/env python3
"""Grader entrypoint: copy PREDICTED.json to /output/PREDICTED.json."""
import pathlib, shutil
src = pathlib.Path(__file__).parent / "PREDICTED.json"
dst = pathlib.Path("/output/PREDICTED.json")
dst.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(src, dst)
print("copied", src, "->", dst)
