#!/usr/bin/env bash
# Download pinned Android runtime packages and stage only files needed by the editor APK.
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "usage: $0 OUTPUT_DIRECTORY" >&2
  exit 2
fi

OUT="$1"
DOWNLOADS="$OUT/downloads"
EXTRACTED="$OUT/extracted"
LIBS="$OUT/libs"
LICENSES="$OUT/licenses"
mkdir -p "$DOWNLOADS" "$EXTRACTED" "$LIBS" "$LICENSES"

copy_unique() {
  local pattern="$1"
  local destination="$2"
  local matches
  mapfile -t matches < <(find "$EXTRACTED" -type f -name "$pattern" -print)
  if [ "${#matches[@]}" -ne 1 ]; then
    echo "Expected exactly one $pattern, found ${#matches[@]}: ${matches[*]:-}" >&2
    return 1
  fi
  cp "${matches[0]}" "$LIBS/$destination"
  echo "staged $destination"
}

fetch_license() {
  local repository="$1"
  local source_path="$2"
  local destination="$3"
  gh api "repos/$repository/contents/$source_path" --jq '.content' | base64 -d > "$LICENSES/$destination"
}

# Storage redirects can occasionally drop a connection. Retry the immutable
# download instead of leaving a partial ZIP to be unpacked.
for attempt in 1 2 3; do
  rm -f "$DOWNLOADS/lua-gdextension.zip"
  if gh release download 0.8.2 --repo gilzoide/lua-gdextension \
    --pattern lua-gdextension.zip --dir "$DOWNLOADS" && \
    unzip -t "$DOWNLOADS/lua-gdextension.zip" > /dev/null; then
    break
  fi
  if [ "$attempt" -eq 3 ]; then
    echo "Could not download a valid Lua payload after $attempt attempts" >&2
    exit 1
  fi
  sleep 5
done
echo "51f012dd8f53b2c8e44c6910a5d675614e3151f85f61055d24a9dce9eb0f2443  $DOWNLOADS/lua-gdextension.zip" | sha256sum -c -
unzip -q "$DOWNLOADS/lua-gdextension.zip" -d "$EXTRACTED/lua"
copy_unique 'libluagdextension.android.template_debug.arm64.so' \
  'libluagdextension.android.template_debug.arm64.so'
copy_unique 'libluagdextension.android.template_release.arm64.so' \
  'libluagdextension.android.template_release.arm64.so'

# The Actions build compiles PocketPy from source with build_pocketpy.sh and
# stages the library before calling this script. Keep the immutable artifact as
# a local fallback; its digest is pinned because Actions artifacts can expire.
if [ ! -s "$LIBS/libgodot-pocketpy.android.template_release.arm64.so" ]; then
  for attempt in 1 2 3; do
    rm -f "$DOWNLOADS/godot-pocketpy.zip"
    if gh api repos/spelltide-games/godot-pocketpy/actions/artifacts/11265043209/zip \
      > "$DOWNLOADS/godot-pocketpy.zip" && \
      unzip -t "$DOWNLOADS/godot-pocketpy.zip" > /dev/null; then
      break
    fi
    if [ "$attempt" -eq 3 ]; then
      echo "Could not download a valid PocketPy artifact after $attempt attempts" >&2
      exit 1
    fi
    sleep 5
  done
  echo "10d301e3da32e9b109e1b7c8e3c38464c7e6ab912b5e3402da2eecd6b077953f  $DOWNLOADS/godot-pocketpy.zip" | sha256sum -c -
  unzip -q "$DOWNLOADS/godot-pocketpy.zip" -d "$EXTRACTED/pocketpy"
  copy_unique 'libgodot-pocketpy.android.template_release.arm64.so' \
    'libgodot-pocketpy.android.template_release.arm64.so'
else
  echo "Using source-built PocketPy library"
fi

# Libram is intentionally not downloaded: v0.1.0 targets Godot 4.8+, while
# this editor is built from Godot 4.7.2. MiniJavaScript remains a didactic
# Simple Langs dialect and does not need a native JavaScript runtime.

fetch_license gilzoide/lua-gdextension LICENSE lua-MIT.txt
fetch_license spelltide-games/godot-pocketpy LICENSE pocketpy-MIT.txt

cat > "$OUT/SOURCES.txt" <<'EOF'
CoreSix Android runtime sources (pinned for Godot 4.7.2):
- gilzoide/lua-gdextension 0.8.2, MIT, release lua-gdextension.zip
- spelltide-games/godot-pocketpy f3b6cdc2a06e9ea9f78bd89aeafbdbe864256759, MIT;
  the Actions build compiles this commit and its pinned submodules. The local
  fallback is Actions artifact 11265043209, SHA-256
  10d301e3da32e9b109e1b7c8e3c38464c7e6ab912b5e3402da2eecd6b077953f.
All native libraries target Android arm64-v8a. See licenses/ for notices.
JavaScript/TypeScript native runtime is not included (Libram requires Godot 4.8+).
EOF

find "$LIBS" -maxdepth 1 -type f -name '*.so' -print | sort
