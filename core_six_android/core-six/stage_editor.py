#!/usr/bin/env python3
"""Stage bundled core-six GDExtensions in Godot's Android editor source tree."""

import argparse
import shutil
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
PLUGIN_SOURCE = REPOSITORY_ROOT / "core_six_android" / "core-six" / "CoreSixPlugin.java"
DIAGNOSTIC_SOURCES = (
    REPOSITORY_ROOT / "core_six_android" / "core-six" / "DiagnosticConsole.java",
    REPOSITORY_ROOT / "core_six_android" / "core-six" / "DiagnosticLogRecorder.java",
)
CONFIG_SOURCE = REPOSITORY_ROOT / "core_six_android" / "core-six" / "configs"
MANIFEST_ENTRY = (
    '        <meta-data\n'
    '            android:name="org.godotengine.plugin.v2.CoreSix"\n'
    '            android:value="org.godotengine.editor.CoreSixPlugin" />\n'
)
EXPECTED_LIBRARIES = {
    "libluagdextension.android.template_debug.arm64.so",
    "libluagdextension.android.template_release.arm64.so",
    "libgodot-pocketpy.android.template_release.arm64.so",
}
EXPECTED_DESCRIPTORS = {
    "lua.gdextension",
    "python.gdextension",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("godot_source", type=Path)
    parser.add_argument("payload", type=Path)
    args = parser.parse_args()
    godot_source = args.godot_source.resolve()
    payload = args.payload.resolve()

    libraries = {path.name: path for path in (payload / "libs").glob("*.so")}
    missing = EXPECTED_LIBRARIES - libraries.keys()
    if missing:
        raise SystemExit(f"Missing Android libraries: {sorted(missing)}")
    descriptors = {path.name: path for path in CONFIG_SOURCE.glob("*.gdextension")}
    missing_descriptors = EXPECTED_DESCRIPTORS - descriptors.keys()
    if missing_descriptors:
        raise SystemExit(f"Missing GDExtension descriptors: {sorted(missing_descriptors)}")

    editor = godot_source / "platform" / "android" / "java" / "editor"
    java_dir = editor / "src" / "main" / "java" / "org" / "godotengine" / "editor"
    assets_dir = editor / "src" / "main" / "assets" / "core_six"
    asset_libraries_dir = assets_dir / "libs"
    java_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)
    asset_libraries_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(PLUGIN_SOURCE, java_dir / PLUGIN_SOURCE.name)
    for source in DIAGNOSTIC_SOURCES:
        shutil.copy2(source, java_dir / source.name)

    # These directories are owned by CoreSix. Remove files left by an older
    # staging run so a removed runtime cannot survive in a rebuilt editor APK.
    for path in assets_dir.glob("*.gdextension"):
        if path.name not in EXPECTED_DESCRIPTORS:
            path.unlink()
    for path in asset_libraries_dir.glob("*.so"):
        if path.name not in EXPECTED_LIBRARIES:
            path.unlink()

    for name in EXPECTED_DESCRIPTORS:
        shutil.copy2(descriptors[name], assets_dir / name)
    for name in EXPECTED_LIBRARIES:
        shutil.copy2(libraries[name], asset_libraries_dir / name)

    licenses = payload / "licenses"
    license_names = {path.name for path in licenses.iterdir() if path.is_file()} if licenses.is_dir() else set()
    target = assets_dir / "licenses"
    if license_names:
        target.mkdir(parents=True, exist_ok=True)
        for path in target.iterdir():
            if path.is_file() and path.name not in license_names:
                path.unlink()
        for license_file in licenses.iterdir():
            if license_file.is_file():
                shutil.copy2(license_file, target / license_file.name)

    manifest = editor / "src" / "main" / "AndroidManifest.xml"
    text = manifest.read_text(encoding="utf-8")
    if "org.godotengine.plugin.v2.CoreSix" not in text:
        marker = "    </application>"
        if marker not in text:
            raise SystemExit(f"Could not find application marker in {manifest}")
        text = text.replace(marker, MANIFEST_ENTRY + marker, 1)
        manifest.write_text(text, encoding="utf-8")

    print("Staged CoreSix plugin, descriptors, arm64 libraries, and licenses")
    for name in sorted(EXPECTED_LIBRARIES):
        print(f"  {name}")


if __name__ == "__main__":
    main()
