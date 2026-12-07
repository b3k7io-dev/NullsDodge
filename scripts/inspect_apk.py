#!/usr/bin/env python3
"""Inspect an APK: list DEX files, packages, .so libraries by ABI."""

import argparse
import json
import os
import re
import zipfile


KNOWN_PACKAGES = [
    "com.supercell",
    "com.magics.brawl",
    "com.magics",
    "com.unity3d",
    "com.google",
    "com.android",
]


def inspect(apk_path: str) -> dict:
    result = {
        "apk": os.path.basename(apk_path),
        "size_bytes": os.path.getsize(apk_path),
        "dex_files": [],
        "so_files": {},
        "packages": [],
        "entry_count": 0,
    }

    with zipfile.ZipFile(apk_path) as z:
        names = z.namelist()
        result["entry_count"] = len(names)

        # DEX files
        for n in names:
            if re.match(r"classes\d*\.dex", os.path.basename(n)):
                info = z.getinfo(n)
                result["dex_files"].append({"name": n, "size": info.file_size})

        # .so files grouped by ABI
        for n in names:
            if n.endswith(".so"):
                parts = n.split("/")
                abi = parts[-2] if len(parts) >= 2 else "unknown"
                info = z.getinfo(n)
                result["so_files"].setdefault(abi, []).append(
                    {"name": os.path.basename(n), "path": n, "size": info.file_size}
                )

        # Try to detect packages from manifest/smali if present via names only
        # (full package detection requires apktool; here we scan DEX names)
        found_pkgs = set()
        for n in names:
            for kp in KNOWN_PACKAGES:
                if kp.replace(".", "/") in n:
                    found_pkgs.add(kp)
        result["packages"] = sorted(found_pkgs)

    return result


def main():
    parser = argparse.ArgumentParser(description="Inspect APK structure")
    parser.add_argument("apk", help="Path to APK file")
    parser.add_argument("--out", help="Output JSON path", default=None)
    args = parser.parse_args()

    data = inspect(args.apk)
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()
