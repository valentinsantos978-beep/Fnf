package org.godotengine.editor;

import android.content.Context;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.HashSet;
import java.util.Set;

import org.godotengine.godot.Godot;
import org.godotengine.godot.plugin.GodotPlugin;

/** Registers the native language runtimes bundled in the custom Android editor. */
public final class CoreSixPlugin extends GodotPlugin {
    private static final String[] DESCRIPTORS = {
            "lua.gdextension",
            "python.gdextension",
            "javascript.gdextension",
    };
    private static final String[] LIBRARIES = {
            "libluagdextension.android.template_debug.arm64.so",
            "libluagdextension.android.template_release.arm64.so",
            "libgodot-pocketpy.android.template_release.arm64.so",
            "liblibram.android.arm64.so",
    };

    public CoreSixPlugin(Godot godot) {
        super(godot);
    }

    @Override
    public String getPluginName() {
        return "CoreSix";
    }

    @Override
    public Set<String> getPluginGDExtensionLibrariesPaths() {
        Context context = getContext();
        if (context == null) {
            throw new IllegalStateException("CoreSix requires an Android context");
        }

        File directory = new File(context.getFilesDir(), "core_six");
        if (!directory.isDirectory() && !directory.mkdirs()) {
            throw new IllegalStateException("Could not create " + directory);
        }

        // The Android editor uses filesystem FileAccess for project resources.
        // Extract bundled assets so ConfigFile and dlopen can use absolute paths.
        for (String library : LIBRARIES) {
            copyAsset(context, "core_six/libs/" + library, new File(directory, library));
        }

        Set<String> paths = new HashSet<>();
        for (String descriptor : DESCRIPTORS) {
            File target = new File(directory, descriptor);
            copyAsset(context, "core_six/" + descriptor, target);
            paths.add(target.getAbsolutePath());
        }
        return paths;
    }

    private static void copyAsset(Context context, String assetPath, File target) {
        try (InputStream input = context.getAssets().open(assetPath);
                OutputStream output = new FileOutputStream(target, false)) {
            byte[] buffer = new byte[16 * 1024];
            int count;
            while ((count = input.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
        } catch (IOException error) {
            throw new IllegalStateException("Could not extract " + assetPath, error);
        }
    }
}
