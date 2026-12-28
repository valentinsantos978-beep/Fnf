package org.godotengine.editor;

import android.content.Context;
import android.util.Log;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;

import org.godotengine.godot.Godot;
import org.godotengine.godot.GodotLib;
import org.godotengine.godot.plugin.GodotPlugin;

/** Registers the native language runtimes bundled in the custom Android editor. */
public final class CoreSixPlugin extends GodotPlugin {
    private static final String[] DESCRIPTORS = {
            "lua.gdextension",
            "python.gdextension",
    };
    private static final String[] LIBRARIES = {
            "libluagdextension.android.template_debug.arm64.so",
            "libluagdextension.android.template_release.arm64.so",
            "libgodot-pocketpy.android.template_release.arm64.so",
    };

    public CoreSixPlugin(Godot godot) {
        super(godot);
    }

    @Override
    public String getPluginName() {
        return "CoreSix";
    }

    private void createPocketPyIndexDirectory() {
        // PocketPy's editor plugin writes this index automatically. The runtime
        // is loaded by the editor APK, so the optional addon may not have been
        // unpacked into the current project yet. Create only its directory;
        // never replace addon files or touch Project Manager/game activities.
        Godot godot = getGodot();
        if (godot == null || !godot.isEditorHint() || godot.isProjectManagerHint()) {
            return;
        }
        String resourceDirectory = GodotLib.getProjectResourceDir();
        if (resourceDirectory == null || resourceDirectory.isEmpty()) {
            return;
        }
        File projectDirectory = new File(resourceDirectory);
        if (!projectDirectory.isAbsolute()) {
            Log.w(getPluginName(), "Ignoring non-absolute Godot project path: " + resourceDirectory);
            return;
        }
        File indexDirectory = new File(projectDirectory, "addons/godot-pocketpy/typings/godot");
        if (!indexDirectory.isDirectory() && !indexDirectory.mkdirs()) {
            throw new IllegalStateException("Could not create PocketPy index directory " + indexDirectory);
        }
        Log.i(getPluginName(), "Ready for PocketPy index: " + indexDirectory);
    }

    @Override
    public Set<String> getPluginGDExtensionLibrariesPaths() {
        Context context = getContext();
        if (context == null) {
            throw new IllegalStateException("CoreSix requires an Android context");
        }

        // GDExtension loading happens after ProjectSettings is ready and before
        // the editor creates its own plugins. Create the index directory at this
        // deterministic point, before PocketPy's deferred index rebuild runs.
        createPocketPyIndexDirectory();

        File directory = new File(context.getFilesDir(), "core_six");
        if (!directory.isDirectory() && !directory.mkdirs()) {
            throw new IllegalStateException("Could not create " + directory);
        }

        // dlopen needs a filesystem path, not an AAssetManager stream. Extract
        // the libraries once per app data directory and use absolute paths in
        // the generated descriptors as well.
        for (String library : LIBRARIES) {
            copyAsset(context, "core_six/libs/" + library, new File(directory, library));
        }

        Set<String> paths = new HashSet<>();
        for (String descriptor : DESCRIPTORS) {
            File target = new File(directory, descriptor);
            String contents = readAsset(context, "core_six/" + descriptor);
            for (String library : LIBRARIES) {
                String absoluteLibrary = new File(directory, library).getAbsolutePath().replace('\\', '/');
                contents = contents.replace("\"" + library + "\"", "\"" + absoluteLibrary + "\"");
            }
            writeText(target, contents);
            // filesDir is Godot's user:// directory on Android. ConfigFile can
            // read this path in both editor and template builds, independently
            // of the current project. The library entries above stay absolute
            // because dlopen cannot use an asset stream.
            paths.add("user://core_six/" + descriptor);
        }
        return paths;
    }

    private static String readAsset(Context context, String assetPath) {
        try (InputStream input = context.getAssets().open(assetPath)) {
            ByteArrayOutputStream output = new ByteArrayOutputStream();
            byte[] buffer = new byte[16 * 1024];
            int count;
            while ((count = input.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
            return new String(output.toByteArray(), StandardCharsets.UTF_8);
        } catch (IOException error) {
            throw new IllegalStateException("Could not read " + assetPath, error);
        }
    }

    private static void writeText(File target, String contents) {
        try (OutputStream output = new FileOutputStream(target, false)) {
            output.write(contents.getBytes(StandardCharsets.UTF_8));
        } catch (IOException error) {
            throw new IllegalStateException("Could not write " + target, error);
        }
    }

    private static void copyAsset(Context context, String assetPath, File target) {
        if (assetMatches(context, assetPath, target)) {
            return;
        }

        // Replace through a sibling temporary file. In particular, do not
        // truncate a library that may already be mapped by another activity.
        File temporary = new File(target.getParentFile(), target.getName() + ".tmp");
        try (InputStream input = context.getAssets().open(assetPath);
                OutputStream output = new FileOutputStream(temporary, false)) {
            byte[] buffer = new byte[16 * 1024];
            int count;
            while ((count = input.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
        } catch (IOException error) {
            throw new IllegalStateException("Could not extract " + assetPath, error);
        }
        if (!temporary.renameTo(target)) {
            temporary.delete();
            throw new IllegalStateException("Could not replace " + target);
        }
    }

    private static boolean assetMatches(Context context, String assetPath, File target) {
        if (!target.isFile()) {
            return false;
        }
        try (InputStream asset = context.getAssets().open(assetPath);
                InputStream file = new FileInputStream(target)) {
            byte[] assetBuffer = new byte[16 * 1024];
            byte[] fileBuffer = new byte[16 * 1024];
            while (true) {
                int assetCount = readChunk(asset, assetBuffer);
                int fileCount = readChunk(file, fileBuffer);
                if (assetCount != fileCount) {
                    return false;
                }
                for (int i = 0; i < assetCount; i++) {
                    if (assetBuffer[i] != fileBuffer[i]) {
                        return false;
                    }
                }
                if (assetCount == 0) {
                    return true;
                }
            }
        } catch (IOException error) {
            return false;
        }
    }

    private static int readChunk(InputStream input, byte[] buffer) throws IOException {
        int total = 0;
        while (total < buffer.length) {
            int count = input.read(buffer, total, buffer.length - total);
            if (count == -1) {
                break;
            }
            total += count;
        }
        return total;
    }
}
