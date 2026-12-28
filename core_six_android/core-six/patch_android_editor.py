#!/usr/bin/env python3
"""Apply the CoreSix phone-editor patch to the official Godot 4.7.2 source.

The patch is deliberately limited to the custom Android editor build. It does
not modify desktop editor behavior or any project that already exists on a
device. The project guide and starter scene are embedded as a generated header
so a new project does not need a separate download.
"""

import argparse
import re
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_VERSION = (4, 7, 2)


def replace_once(path: Path, old: str, new: str) -> None:
    """Replace one exact source location, with an idempotent rerun check."""
    text = path.read_text(encoding="utf-8")
    if new in text:
        # A replacement can contain the old text (for example, an #else
        # branch), and a similar block can already exist in another activity.
        # Only report success when no unpatched occurrence remains outside the
        # complete replacement blocks.
        remainder = text.replace(new, "")
        if old not in remainder:
            print(f"Already patched: {path}")
            return
    count = text.count(old)
    if count != 1:
        raise SystemExit(
            f"Expected one patch location in {path}, found {count}; "
            "the Godot source does not match the expected 4.7.2 layout"
        )
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"Patched: {path}")


def check_version(root: Path) -> None:
    version_file = root / "version.py"
    text = version_file.read_text(encoding="utf-8")
    values = []
    for name in ("major", "minor", "patch"):
        match = re.search(rf"^{name}\s*=\s*(\d+)\s*$", text, re.MULTILINE)
        if not match:
            raise SystemExit(f"Could not read {name} from {version_file}")
        values.append(int(match.group(1)))
    if tuple(values) != EXPECTED_VERSION:
        raise SystemExit(
            f"Expected Godot {'.'.join(map(str, EXPECTED_VERSION))}, "
            f"found {'.'.join(map(str, values))} in {version_file}"
        )


def raw_string(name: str, delimiter: str, value: str) -> str:
    if (
        len(delimiter) > 16
        or any(char in delimiter for char in " ()\\\t\n\r\f\v")
        or any(ord(char) < 0x21 or ord(char) > 0x7E for char in delimiter)
    ):
        raise SystemExit(f"Invalid raw string delimiter for {name}")
    if f'){delimiter}"' in value:
        raise SystemExit(f"Raw string delimiter occurs in {name}")
    return f'static const char {name}[] = R"{delimiter}({value}){delimiter}";\n'


def write_project_files_header(root: Path) -> None:
    """Embed the ready-to-use TXT and starter files in the editor binary."""
    guide = (REPOSITORY_ROOT / "GUIA_LINGUAGENS.txt").read_text(encoding="utf-8")
    main_script = (REPOSITORY_ROOT / "core_six_android/core-six/templates/main.gd").read_text(
        encoding="utf-8"
    )
    main_scene = (REPOSITORY_ROOT / "core_six_android/core-six/templates/main.tscn").read_text(
        encoding="utf-8"
    )
    header = """#pragma once

#include "core/io/file_access.h"
#include "core/string/ustring.h"

namespace CoreSixProjectFiles {

"""
    header += raw_string("PROJECT_GUIDE", "CORE_SIX_GUIDE", guide)
    header += "\n"
    header += raw_string("MAIN_SCRIPT", "CORE_SIX_SCRIPT", main_script)
    header += "\n"
    header += raw_string("MAIN_SCENE", "CORE_SIX_SCENE", main_scene)
    header += """
// Existing user files are never replaced. This is used for the guide and the
// optional starter scene in the Android quick-project flow.
inline bool write_if_missing(const String &p_path, const char *p_contents) {
	if (FileAccess::exists(p_path)) {
		return true;
	}
	Error err = OK;
	Ref<FileAccess> file = FileAccess::open(p_path, FileAccess::WRITE, &err);
	if (err != OK || file.is_null()) {
		return false;
	}
	const bool stored = file->store_string(String::utf8(p_contents));
	const Error write_error = file->get_error();
	file->close();
	return stored && write_error == OK;
}

} // namespace CoreSixProjectFiles
"""
    target = root / "editor/project_manager/core_six_project_files.h"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.read_text(encoding="utf-8") != header:
        target.write_text(header, encoding="utf-8")
        print(f"Generated embedded project files: {target}")
    else:
        print(f"Already generated: {target}")


def patch_editor_settings(root: Path) -> None:
    settings = root / "editor/settings/editor_settings.cpp"
    replace_once(
        settings,
        """float EditorSettings::get_auto_display_scale() {
#ifdef LINUXBSD_ENABLED""",
        """float EditorSettings::get_auto_display_scale() {
#ifdef ANDROID_ENABLED
	// Density buckets can produce extreme editor scales on phones. Keep the
	// automatic scale at the normal 100% size or smaller so controls do not
	// grow beyond the landscape workspace.
	const float screen_scale = DisplayServer::get_singleton()->screen_get_scale(DisplayServerEnums::SCREEN_OF_MAIN_WINDOW);
	return CLAMP(screen_scale, 0.5f, 1.0f);
#endif
#ifdef LINUXBSD_ENABLED""",
    )
    replace_once(
        settings,
        '\tEDITOR_SETTING_BASIC(Variant::INT, PROPERTY_HINT_ENUM, "interface/touchscreen/touch_actions_panel", 1, touch_actions_panel_hints)',
        """#ifdef ANDROID_ENABLED
	// The embedded modifier panel consumes valuable horizontal space on a
	// phone. It remains available as Floating Panel in Editor Settings.
	EDITOR_SETTING_BASIC(Variant::INT, PROPERTY_HINT_ENUM, "interface/touchscreen/touch_actions_panel", 0, touch_actions_panel_hints)
#else
	EDITOR_SETTING_BASIC(Variant::INT, PROPERTY_HINT_ENUM, "interface/touchscreen/touch_actions_panel", 1, touch_actions_panel_hints)
#endif""",
    )


def patch_editor_scale(root: Path) -> None:
    """Bound saved and preset scales as well as the automatic scale."""
    scale = root / "editor/themes/editor_scale.cpp"
    replace_once(
        scale,
        '#include "editor_scale.h"\n',
        '''#include "editor_scale.h"

#ifdef ANDROID_ENABLED
#include "servers/display/display_server.h"
#endif
''',
    )
    replace_once(
        scale,
        """void EditorScale::set_scale(float p_scale) {
\t_scale = p_scale;
}""",
        """void EditorScale::set_scale(float p_scale) {
#ifdef ANDROID_ENABLED
\t// Phone builds use the normal 100% editor scale or smaller. Also account
\t// for the usable area so a saved large scale cannot push the workspace
\t// beyond the bottom of a landscape screen.
\tfloat maximum_scale = 1.0f;
\tDisplayServer *display_server = DisplayServer::get_singleton();
\tif (display_server) {
\t\tRect2i safe_area = display_server->get_display_safe_area();
\t\tif (safe_area.size.x <= 0 || safe_area.size.y <= 0) {
\t\t\tsafe_area = display_server->screen_get_usable_rect();
\t\t}
\t\tif (safe_area.size.x > 0 && safe_area.size.y > 0) {
\t\t\tmaximum_scale = MIN(maximum_scale, MIN(safe_area.size.x / 1024.0f, safe_area.size.y / 600.0f));
\t\t}
\t}
\tmaximum_scale = MAX(maximum_scale, 0.5f);
\t_scale = CLAMP(p_scale, 0.5f, maximum_scale);
#else
\t_scale = p_scale;
#endif
}""",
    )


def patch_editor_renderer(root: Path) -> None:
    """Avoid the Android Vulkan swapchain UI stretching in the editor only."""
    main = root / "main/main.cpp"
    replace_once(
        main,
        """\t// always convert to lower case for consistency in the code
\trendering_driver = rendering_driver.to_lower();""",
        """#ifdef ANDROID_ENABLED
\tif ((editor && !cmdline_tool) || project_manager) {
\t\t// Vulkan swapchain resizing can stretch the Android editor UI in
\t\t// landscape. Use Compatibility for the editor itself; exported games
\t\t// continue to use their own project renderer.
\t\trendering_method = "gl_compatibility";
\t\trendering_driver = "opengl3";
\t\trendering_method_source = OS::RenderingSource::RENDERING_SOURCE_FALLBACK;
\t\trendering_driver_source = OS::RenderingSource::RENDERING_SOURCE_FALLBACK;
\t}
#endif

\t// always convert to lower case for consistency in the code
\trendering_driver = rendering_driver.to_lower();""",
    )


def patch_editor_version(root: Path) -> None:
    """Make the CoreSix v6 APK newer than earlier custom editor builds."""
    gradle = root / "platform/android/java/editor/build.gradle"
    replace_once(
        gradle,
        "    return (libraryVersionCode * editorBuildNumberOffset) + getEditorBuildNumber()\n",
        """    // The v3 APK uses the stock Godot 4.7.2 version code. Keep CoreSix
    // releases monotonic so Android can install v6 as an update.
    return (libraryVersionCode * editorBuildNumberOffset) + getEditorBuildNumber() + 6
""",
    )


def patch_orientation(root: Path) -> None:
    manifest = root / "platform/android/java/editor/src/main/AndroidManifest.xml"
    replace_once(
        manifest,
        """            android:launchMode="singleInstancePerTask"
            android:screenOrientation="user">""",
        """            android:launchMode="singleInstancePerTask"
            android:screenOrientation="userLandscape">""",
    )
    activity = root / "platform/android/java/editor/src/main/java/org/godotengine/editor/BaseGodotEditor.kt"
    replace_once(
        activity,
        "\t\t\trequestedOrientation = ActivityInfo.SCREEN_ORIENTATION_USER\n",
        "\t\t\trequestedOrientation = ActivityInfo.SCREEN_ORIENTATION_USER_LANDSCAPE\n\t\t\tchangingOrientationAllowed = false\n",
    )


def patch_diagnostic_console(root: Path) -> None:
    """Attach diagnostics and keep editor inset state consistent from startup."""
    activity = root / "platform/android/java/editor/src/main/java/org/godotengine/editor/BaseGodotEditor.kt"
    replace_once(
        activity,
        "\t\tif (editorWindowInfo == EDITOR_MAIN_INFO || editorWindowInfo == RUN_GAME_INFO) {\n"
        "\t\t\tenableEdgeToEdge()\n"
        "\t\t}\n",
        "\t\tif (editorWindowInfo == RUN_GAME_INFO) {\n"
        "\t\t\tenableEdgeToEdge()\n"
        "\t\t}\n",
    )
    replace_once(
        activity,
        "\tprivate var activeWorkspace: String? = null\n",
        "\tprivate var activeWorkspace: String? = null\n\n"
        "\t// The terminal is editor-only and owns its recorder independently of panel visibility.\n"
        "\tprivate var diagnosticConsole: DiagnosticConsole? = null\n",
    )
    replace_once(
        activity,
        "\t\tsuper.onCreate(savedInstanceState)\n",
        "\t\tsuper.onCreate(savedInstanceState)\n\n"
        "\t\tif (editorWindowInfo == EDITOR_MAIN_INFO) {\n"
        "\t\t\t// Keep Godot's inset state consistent from the first layout.\n"
        "\t\t\t// The AndroidX call above is only for game activities; the editor\n"
        "\t\t\t// uses safe-area padding to avoid stale SurfaceView buffers.\n"
        "\t\t\tgodot?.enableEdgeToEdge(false, true)\n"
        "\t\t}\n\n"
        "\t\tif (editorWindowInfo == EDITOR_MAIN_INFO) {\n"
        "\t\t\tdiagnosticConsole = DiagnosticConsole(this)\n"
        "\t\t\tdiagnosticConsole?.start()\n"
        "\t\t}\n",
    )
    replace_once(
        activity,
        "\t\t\t\tenableEdgeToEdge(isInEdgeToEdgeMode(), true)\n",
        "\t\t\t\tenableEdgeToEdge(if (editorWindowInfo == EDITOR_MAIN_INFO) false else isInEdgeToEdgeMode(), true)\n",
    )
    replace_once(
        activity,
        "\t\tgradleBuildProvider.buildEnvDisconnect()\n",
        "\t\tdiagnosticConsole?.close()\n"
        "\t\tdiagnosticConsole = null\n"
        "\t\tgradleBuildProvider.buildEnvDisconnect()\n",
    )


def patch_surface_refresh(root: Path) -> None:
    """Refresh the editor SurfaceView after Android orientation/activity changes.

    Android can retain a stale buffer transform/size when the editor activity
    changes orientation. Letting SurfaceView publish a new size and then return
    to MATCH_PARENT makes it request a correctly sized surface again. This is
    editor-only; exported games and their renderers are not changed.
    """
    activity = next(
        (root / "platform/android/java/editor/src/main/java").rglob("BaseGodotEditor.kt")
    )
    replace_once(
        activity,
        "\tprivate var diagnosticConsole: DiagnosticConsole? = null\n",
        "\tprivate var diagnosticConsole: DiagnosticConsole? = null\n"
        "\tprivate var surfaceRefreshGeneration = 0\n",
    )
    replace_once(
        activity,
        "\tprivate fun updateWindowAppearance() {\n",
        """\tprivate fun scheduleEditorSurfaceRefresh(delayMs: Long) {
\t\t// Only editor and Project Manager use EDITOR_MAIN_INFO. Game activities
\t\t// must keep their own surface and renderer behavior.
\t\tif (getEditorWindowInfo() != EDITOR_MAIN_INFO) {
\t\t\treturn
\t\t}
\t\tval view = godot?.renderView?.view ?: return
\t\tsurfaceRefreshGeneration += 1
\t\tval generation = surfaceRefreshGeneration
\t\tview.postDelayed(Runnable {
\t\t\tif (generation != surfaceRefreshGeneration || !view.isAttachedToWindow) {
\t\t\t\treturn@Runnable
\t\t\t}
\t\t\tval width = view.width
\t\t\tval height = view.height
\t\t\tif (width <= 0 || height <= 2) {
\t\t\t\tLog.w(TAG, "CoreSix surface refresh skipped: ${width}x${height}")
\t\t\t\treturn@Runnable
\t\t\t}
\t\t\tLog.i(TAG, "CoreSix surface refresh before: ${width}x${height}; config=${resources.configuration.orientation}; display=${resources.displayMetrics.widthPixels}x${resources.displayMetrics.heightPixels}")
\t\t\t// A two-pixel temporary size forces Android to recreate the surface
\t\t\t// buffer. Restore MATCH_PARENT afterwards instead of leaving a fixed size.
\t\t\tview.holder.setFixedSize(width, height - 2)
\t\t\tview.postDelayed(Runnable {
\t\t\t\tif (generation != surfaceRefreshGeneration || !view.isAttachedToWindow) {
\t\t\t\t\treturn@Runnable
\t\t\t\t}
\t\t\t\tview.holder.setSizeFromLayout()
\t\t\t\tLog.i(TAG, "CoreSix surface refresh restored: view=${view.width}x${view.height}; config=${resources.configuration.orientation}")
\t\t\t}, 250)
\t\t}, delayMs)
\t}

\tprivate fun updateWindowAppearance() {
""",
    )
    replace_once(
        activity,
        "\t\tsuper.onConfigurationChanged(newConfig)\n",
        "\t\tsuper.onConfigurationChanged(newConfig)\n"
        "\t\tscheduleEditorSurfaceRefresh(300)\n",
    )
    replace_once(
        activity,
        "\t\t\tupdateWindowAppearance()\n",
        "\t\t\tupdateWindowAppearance()\n"
        "\t\t\tscheduleEditorSurfaceRefresh(300)\n",
    )
    replace_once(
        activity,
        "\t\tsuper.onResume()\n\t\tupdateWindowAppearance()\n",
        "\t\tsuper.onResume()\n"
        "\t\tupdateWindowAppearance()\n"
        "\t\tscheduleEditorSurfaceRefresh(300)\n",
    )
    replace_once(
        activity,
        "\t\tdiagnosticConsole?.close()\n",
        "\t\tsurfaceRefreshGeneration += 1\n"
        "\t\tdiagnosticConsole?.close()\n",
    )


def patch_surface_diagnostics(root: Path) -> None:
    """Log the sizes delivered to the Compatibility renderer without changing it."""
    renderer = next(
        path
        for path in (root / "platform/android/java/lib/src/main/java").rglob("GodotRenderer.java")
        if path.parent.name == "gl"
    )
    replace_once(
        renderer,
        "\tpublic void onSurfaceChanged(GL10 gl, int width, int height) {\n"
        "\t\tGodotLib.resize(null, width, height);\n",
        "\tpublic void onSurfaceChanged(GL10 gl, int width, int height) {\n"
        "\t\t// Diagnostic only: do not alter the renderer or its resize behavior.\n"
        "\t\tLog.i(TAG, \"CoreSix surfaceChanged: \" + width + \"x\" + height);\n"
        "\t\tGodotLib.resize(null, width, height);\n",
    )


def patch_project_manager(root: Path) -> None:
    manager = root / "editor/project_manager/project_manager.cpp"
    replace_once(
        manager,
        "\tconst Size2 minimum_size = Size2(720, 450) * EDSCALE;",
        """\tSize2 minimum_size = Size2(720, 450) * EDSCALE;
#ifdef ANDROID_ENABLED
	// Do not ask for a minimum window larger than the usable phone screen.
	// Android ignores window min-size requests, but the root layout still uses
	// this value and can otherwise clip the Project Manager.
	const Rect2i android_screen_rect = DisplayServer::get_singleton()->screen_get_usable_rect(DisplayServerEnums::SCREEN_OF_MAIN_WINDOW);
	if (android_screen_rect.size != Vector2i()) {
		minimum_size.x = MIN(minimum_size.x, android_screen_rect.size.x);
		minimum_size.y = MIN(minimum_size.y, android_screen_rect.size.y);
	}
#endif""",
    )


def patch_project_dialog(root: Path) -> None:
    dialog = root / "editor/project_manager/project_dialog.cpp"
    replace_once(
        dialog,
        '#include "project_dialog.h"\n',
        """#include "project_dialog.h"

#ifdef ANDROID_ENABLED
#include "core_six_project_files.h"
#endif
""",
    )
    replace_once(
        dialog,
        '\t\tinitial_settings["application/config/icon"] = "res://icon.svg";',
        """\t\tinitial_settings["application/config/icon"] = "res://icon.svg";
#ifdef ANDROID_ENABLED
		initial_settings["application/run/main_scene"] = "res://main.tscn";
#endif""",
    )
    replace_once(
        dialog,
        '\t\tError err = ProjectSettings::get_singleton()->save_custom(path.path_join("project.godot"), initial_settings, Vector<String>(), false);',
        """#ifdef ANDROID_ENABLED
		// Quick projects start with a runnable GDScript scene and the ready-made
		// language guide. Existing files are deliberately left untouched.
		if (!CoreSixProjectFiles::write_if_missing(path.path_join("main.gd"), CoreSixProjectFiles::MAIN_SCRIPT) ||
				!CoreSixProjectFiles::write_if_missing(path.path_join("main.tscn"), CoreSixProjectFiles::MAIN_SCENE) ||
				!CoreSixProjectFiles::write_if_missing(path.path_join("GUIA_LINGUAGENS.txt"), CoreSixProjectFiles::PROJECT_GUIDE)) {
			_set_message(TTRC("Couldn't create the starter files in project path."), MESSAGE_ERROR);
			return;
		}
#endif

		Error err = ProjectSettings::get_singleton()->save_custom(path.path_join("project.godot"), initial_settings, Vector<String>(), false);""",
    )
    replace_once(
        dialog,
        '\tvcs_metadata_selection->select((int)EditorVCSInterface::VCSMetadata::GIT);',
        """\tvcs_metadata_selection->select((int)EditorVCSInterface::VCSMetadata::GIT);
#ifdef ANDROID_ENABLED
	// Git is optional on a phone; quick creation does not add repository
	// metadata unless the user configures it later.
	vcs_metadata_selection->select((int)EditorVCSInterface::VCSMetadata::NONE);
#endif""",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("godot_source", type=Path)
    args = parser.parse_args()
    root = args.godot_source.resolve()
    check_version(root)

    patch_editor_settings(root)
    patch_editor_scale(root)
    patch_editor_renderer(root)
    patch_editor_version(root)
    patch_orientation(root)
    patch_diagnostic_console(root)
    patch_surface_refresh(root)
    patch_surface_diagnostics(root)
    patch_project_manager(root)
    patch_project_dialog(root)
    write_project_files_header(root)

    print(
        "Godot 4.7.2 phone editor patched: Compatibility editor renderer, "
        "bounded editor scale, landscape, compact quick-project flow, and "
        "embedded language guide"
    )


if __name__ == "__main__":
    main()
