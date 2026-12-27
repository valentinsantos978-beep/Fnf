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

# Lua 0.8.2: ScriptLanguageExtension with Android arm64 debug/release builds.
gh release download 0.8.2 --repo gilzoide/lua-gdextension \
  --pattern lua-gdextension.zip --dir "$DOWNLOADS"
unzip -q "$DOWNLOADS/lua-gdextension.zip" -d "$EXTRACTED/lua"
copy_unique 'libluagdextension.android.template_debug.arm64.so' \
  'libluagdextension.android.template_debug.arm64.so'
copy_unique 'libluagdextension.android.template_release.arm64.so' \
  'libluagdextension.android.template_release.arm64.so'

# PocketPy's last successful CI artifact, pinned to an immutable artifact ID.
# The upstream repository is archived, so this pin is intentional.
gh api repos/spelltide-games/godot-pocketpy/actions/artifacts/11265043209/zip \
  > "$DOWNLOADS/godot-pocketpy.zip"
unzip -q "$DOWNLOADS/godot-pocketpy.zip" -d "$EXTRACTED/pocketpy"
copy_unique 'libgodot-pocketpy.android.template_release.arm64.so' \
  'libgodot-pocketpy.android.template_release.arm64.so'

# Libram v0.1.0: JavaScript/TypeScript ScriptLanguageExtension, Godot 4.8+.
gh release download v0.1.0 --repo TsFreddie/godot-libram \
  --pattern libram-aarch64-linux-android.zip --dir "$DOWNLOADS"
unzip -q "$DOWNLOADS/libram-aarch64-linux-android.zip" -d "$EXTRACTED/libram"
copy_unique 'liblibram.android.arm64.so' 'liblibram.android.arm64.so'

fetch_license gilzoide/lua-gdextension LICENSE lua-MIT.txt
fetch_license spelltide-games/godot-pocketpy LICENSE pocketpy-MIT.txt
fetch_license TsFreddie/godot-libram LICENSE libram-MIT.txt
fetch_license TsFreddie/godot-libram LICENSES/v8-LICENSE libram-v8-LICENSE.txt
fetch_license TsFreddie/godot-libram LICENSES/oxc-LICENSE libram-oxc-LICENSE.txt

cat > "$OUT/SOURCES.txt" <<'EOF'
CoreSix Android runtime sources (pinned):
- gilzoide/lua-gdextension 0.8.2, MIT, release lua-gdextension.zip
- spelltide-games/godot-pocketpy, MIT, Actions artifact 11265043209 (archived upstream)
- TsFreddie/godot-libram v0.1.0, MIT, release libram-aarch64-linux-android.zip
All native libraries target Android arm64-v8a. See licenses/ for notices.
EOF

find "$LIBS" -maxdepth 1 -type f -name '*.so' -print | sort
