#!/usr/bin/env bash
# Build the pinned PocketPy GDExtension for Android arm64 from source.
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "usage: $0 OUTPUT_DIRECTORY" >&2
  exit 2
fi

OUT="$1"
NDK="${ANDROID_NDK_ROOT:-${ANDROID_NDK_HOME:-}}"
if [ -z "$NDK" ] || [ ! -f "$NDK/build/cmake/android.toolchain.cmake" ]; then
  echo "Set ANDROID_NDK_ROOT to an installed Android NDK" >&2
  exit 1
fi

POCKETPY_COMMIT="f3b6cdc2a06e9ea9f78bd89aeafbdbe864256759"
GODOT_CPP_COMMIT="b0e3b1e4b78a606f48d162898afb5eeda533d2a9"
POCKETPY_SUBMODULE_COMMIT="c036e638cdee5f837c5b4b8a4beb76f726ae59b4"
SOURCE_DIR="$OUT/pocketpy-source"
LIBRARY_NAME="libgodot-pocketpy.android.template_release.arm64.so"

mkdir -p "$OUT/libs" "$OUT/licenses"
if [ ! -d "$SOURCE_DIR/.git" ]; then
  git clone --no-checkout https://github.com/spelltide-games/godot-pocketpy.git "$SOURCE_DIR"
fi
git -C "$SOURCE_DIR" checkout --detach "$POCKETPY_COMMIT"
git -C "$SOURCE_DIR" submodule update --init --recursive

test "$(git -C "$SOURCE_DIR" rev-parse HEAD)" = "$POCKETPY_COMMIT"
test "$(git -C "$SOURCE_DIR/godot-cpp" rev-parse HEAD)" = "$GODOT_CPP_COMMIT"
test "$(git -C "$SOURCE_DIR/pocketpy" rev-parse HEAD)" = "$POCKETPY_SUBMODULE_COMMIT"

# godot-cpp defaults to hidden visibility. Keep the GDExtension entry point
# explicitly visible even when a different CMake/toolchain combination is used.
python3 - "$SOURCE_DIR/src/register_types.cpp" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
original = "GDExtensionBool GDE_EXPORT godot_pocketpy_library_init"
exported = 'GDExtensionBool __attribute__((visibility("default"), used)) godot_pocketpy_library_init'
if original in text:
    text = text.replace(original, exported, 1)
elif exported not in text:
    raise SystemExit("Could not locate the PocketPy GDExtension entry point")
path.write_text(text, encoding="utf-8")
PY

(
  cd "$SOURCE_DIR"
  export ANDROID_NDK_HOME="$NDK"
  export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-2}"
  # A clean configure is intentional: this is a disposable CI/source payload.
  rm -rf "$SOURCE_DIR/build"
  export CXXFLAGS="${CXXFLAGS:-} -fvisibility=default"
  python3 -m stubgen
  python3 build.py --config Release --platform android
)

LIBRARY="$SOURCE_DIR/demo/addons/godot-pocketpy/bin/android/$LIBRARY_NAME"
test -s "$LIBRARY"
cp "$LIBRARY" "$OUT/libs/$LIBRARY_NAME"
cp "$SOURCE_DIR/LICENSE" "$OUT/licenses/pocketpy-MIT.txt"
sha256sum "$OUT/libs/$LIBRARY_NAME" > "$OUT/pocketpy-library.sha256"
echo "Built and staged PocketPy from $POCKETPY_COMMIT"
