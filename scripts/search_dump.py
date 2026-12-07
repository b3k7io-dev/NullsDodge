#!/usr/bin/env python3
"""Search unpacked smali/sources/strings for keywords and produce a report."""

import argparse
import json
import os
import re


def search(root: str, keywords: list[str], max_hits: int = 5000) -> dict:
    hits = []
    total_files = 0
    exts = {".smali", ".java", ".kt", ".txt", ".xml", ".json", ".so"}
    kw_patterns = [re.compile(re.escape(k), re.IGNORECASE) for k in keywords]

    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            if ext not in exts and ext != "":
                # allow .so strings files etc.
                pass
            fpath = os.path.join(dirpath, fn)
            try:
                # binary-safe read for .so, text for others
                if ext == ".so":
                    with open(fpath, "rb") as f:
                        data = f.read()
                    text = data.decode("utf-8", errors="ignore")
                else:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read()
            except Exception:
                continue
            total_files += 1
            for i, line in enumerate(text.splitlines(), 1):
                for pat in kw_patterns:
                    if pat.search(line):
                        hits.append({
                            "file": os.path.relpath(fpath, root),
                            "line": i,
                            "keyword": pat.pattern,
                            "snippet": line.strip()[:200],
                        })
                        if len(hits) >= max_hits:
                            break
                if len(hits) >= max_hits:
                    break
            if len(hits) >= max_hits:
                break
        if len(hits) >= max_hits:
            break

    return {
        "root": root,
        "keywords": keywords,
        "files_scanned": total_files,
        "hit_count": len(hits),
        "hits": hits,
        "truncated": len(hits) >= max_hits,
    }


def main():
    parser = argparse.ArgumentParser(description="Search dump for keywords")
    parser.add_argument("--root", required=True, help="Root directory to search")
    parser.add_argument("--keywords", required=True, help="Comma-separated keywords")
    parser.add_argument("--out", required=True, help="Output JSON path")
    parser.add_argument("--max-hits", type=int, default=5000)
    args = parser.parse_args()

    kws = [k.strip() for k in args.keywords.split(",") if k.strip()]
    result = search(args.root, kws, args.max_hits)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"Scanned {result['files_scanned']} files, found {result['hit_count']} hits")


if __name__ == "__main__":
    main()
