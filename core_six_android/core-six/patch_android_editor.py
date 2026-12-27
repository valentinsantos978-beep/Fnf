#!/usr/bin/env python3
"""Apply phone-friendly display fixes to Godot's Android editor source.

The upstream Android editor derives its automatic UI scale from density buckets
and uses a portrait layout on phones. Both can make docks unusable on a phone.
This script is intentionally limited to the custom editor APK build; it does not
change the Godot source in the repository or affect desktop editor behavior.
"""

import argparse
from pathlib import Path


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if new in text:
        print(f"Already patched: {path}")
        return
    count = text.count(old)
    if count != 1:
        raise SystemExit(
            f"Expected one patch location in {path}, found {count}; "
            "the Godot 4.8-stable source may have changed"
        )
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"Patched: {path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("godot_source", type=Path)
    args = parser.parse_args()
    root = args.godot_source.resolve()

    settings = root / "editor" / "settings" / "editor_settings.cpp"
    replace_once(
        settings,
        """float EditorSettings::get_auto_display_scale() {
#ifdef LINUXBSD_ENABLED""",
        """float EditorSettings::get_auto_display_scale() {
#ifdef ANDROID_ENABLED
	// Android density buckets can produce extreme automatic editor scales on
	// phones (for example 76% or 176%). Use the normal 100% editor scale so
	// docks retain enough room to be resized and remain usable.
	return 1.0f;
#endif
#ifdef LINUXBSD_ENABLED""",
    )

    manifest = root / "platform" / "android" / "java" / "editor" / "src" / "main" / "AndroidManifest.xml"
    replace_once(
        manifest,
        """            android:launchMode="singleInstancePerTask"
            android:screenOrientation="user">""",
        """            android:launchMode="singleInstancePerTask"
            android:screenOrientation="userLandscape">""",
    )

    editor_activity = root / "platform" / "android" / "java" / "editor" / "src" / "main" / "java" / "org" / "godotengine" / "editor" / "BaseGodotEditor.kt"
    replace_once(
        editor_activity,
        """\t\tif (distractionFreeModeEnabled) {
\t\t\tchangingOrientationAllowed = true
\t\t\trequestedOrientation = ActivityInfo.SCREEN_ORIENTATION_SENSOR
\t\t} else if (changingOrientationAllowed) {""",
        """\t\tif (distractionFreeModeEnabled) {
\t\t\t// Distraction-free mode must not re-enable portrait on a phone.
\t\t\tchangingOrientationAllowed = true
\t\t\trequestedOrientation = ActivityInfo.SCREEN_ORIENTATION_USER_LANDSCAPE
\t\t\tchangingOrientationAllowed = false
\t\t} else if (changingOrientationAllowed) {""",
    )

    print("Android phone layout fixes applied: 100% automatic editor scale and landscape orientation")


if __name__ == "__main__":
    main()
