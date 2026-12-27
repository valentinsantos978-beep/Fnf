package org.godotengine.editor;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

import org.godotengine.godot.Godot;
import org.godotengine.godot.plugin.GodotPlugin;

/** Registers the native language runtimes bundled in the custom Android editor. */
public final class CoreSixPlugin extends GodotPlugin {
    public CoreSixPlugin(Godot godot) {
        super(godot);
    }

    @Override
    public String getPluginName() {
        return "CoreSix";
    }

    @Override
    public Set<String> getPluginGDExtensionLibrariesPaths() {
        return new HashSet<>(Arrays.asList(
                "core_six/lua.gdextension",
                "core_six/python.gdextension",
                "core_six/javascript.gdextension"));
    }
}
