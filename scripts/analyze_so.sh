#!/usr/bin/env bash
set -euo pipefail

APK_PATH="${1:?Usage: analyze_so.sh <apk> <out_dir> <abi>}"
OUT_DIR="${2:?}"
ABI="${3:-arm64-v8a}"

mkdir -p "$OUT_DIR"

TMPDIR=$(mktemp -d)
trap 'rm -rf "$TMPDIR"' EXIT

echo "[*] Extracting lib/ from APK..."
unzip -q "$APK_PATH" "lib/*" -d "$TMPDIR" 2>/dev/null || true

# Determine which ABIs to process
if [ "$ABI" = "all" ]; then
  ABIS=$(ls "$TMPDIR/lib" 2>/dev/null || echo "")
else
  ABIS="$ABI"
fi

for a in $ABIS; do
  LIBDIR="$TMPDIR/lib/$a"
  if [ ! -d "$LIBDIR" ]; then
    echo "[!] No lib/$a in APK, skipping"
    continue
  fi
  echo "[*] Processing ABI: $a"
  mkdir -p "$OUT_DIR/$a"

  for so in "$LIBDIR"/*.so; do
    [ -f "$so" ] || continue
    name=$(basename "$so")
    echo "[*] Analyzing $name ($(stat -c%s "$so") bytes)"
    SODIR="$OUT_DIR/$a/$name"
    mkdir -p "$SODIR"

    # Headers & sections
    readelf -h "$so" > "$SODIR/header.txt" 2>&1 || true
    readelf -S "$so" > "$SODIR/sections.txt" 2>&1 || true

    # Dynamic info
    readelf -d "$so" > "$SODIR/dynamic.txt" 2>&1 || true
    readelf -s "$so" > "$SODIR/symbols.txt" 2>&1 || true
    nm -D "$so" > "$SODIR/dynsyms.txt" 2>&1 || true

    # Strings
    strings -n 5 "$so" > "$SODIR/strings.txt" 2>&1 || true
    # Filter interesting strings
    grep -iE "supercell|brawl|libg|cheat|mod|unlock|gem|coin|trophy|debug|admin|http|https" \
      "$SODIR/strings.txt" > "$SODIR/strings_filtered.txt" 2>/dev/null || true

    # Disassembly (limited: first 20000 lines to avoid huge output)
    if command -v llvm-objdump &>/dev/null; then
      timeout 300 llvm-objdump -d --disassemble-symbols=.text "$so" 2>/dev/null | head -n 20000 > "$SODIR/disasm.txt" || true
    elif command -v objdump &>/dev/null; then
      timeout 300 objdump -d -M intel "$so" 2>/dev/null | head -n 20000 > "$SODIR/disasm.txt" || true
    fi

    echo "[+] $name done"
  done
done

echo "[*] SO analysis complete. Results in $OUT_DIR"
