import json, os, urllib.request

def get_json(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SlimGround"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None

yarn_data = get_json("https://meta.fabricmc.net/v2/versions/yarn/1.21.11")
loader_data = get_json("https://meta.fabricmc.net/v2/versions/loader")
fapi_data = get_json("https://api.modrinth.com/v2/project/fabric-api/version?game_versions=%5B%221.21.11%22%5D&loaders=%5B%22fabric%22%5D")
yarn = yarn_data[0]["version"] if yarn_data else "1.21.11+build.1"
loader = next((x["version"] for x in loader_data if x.get("stable")), "0.16.10") if loader_data else "0.16.10"
fapi = fapi_data[0]["version_number"] if fapi_data else "0.119.4+1.21.11"

FILES = {}
FILES["gradle.properties"] = f"""org.gradle.jvmargs=-Xmx2G
minecraft_version=1.21.11
yarn_mappings={yarn}
loader_version={loader}
fabric_version={fapi}
mod_version=1.0.0
maven_group=com.slimground
archives_base_name=slimground
"""
FILES["settings.gradle"] = r'''pluginManagement {
    repositories {
        maven { name = 'Fabric'; url = 'https://maven.fabricmc.net/' }
        mavenCentral()
        gradlePluginPortal()
    }
}
'''
FILES["build.gradle"] = r'''plugins {
    id 'fabric-loom' version '1.+'
    id 'maven-publish'
}
version = project.mod_version
group = project.maven_group
base { archivesName = project.archives_base_name }
repositories { mavenCentral() }
dependencies {
    minecraft "com.mojang:minecraft:${project.minecraft_version}"
    mappings "net.fabricmc:yarn:${project.yarn_mappings}:v2"
    modImplementation "net.fabricmc:fabric-loader:${project.loader_version}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:${project.fabric_version}"
}
processResources {
    inputs.property "version", project.version
    filesMatching("fabric.mod.json") { expand "version": project.version }
}
java {
    sourceCompatibility = JavaVersion.VERSION_21
    targetCompatibility = JavaVersion.VERSION_21
}
tasks.withType(JavaCompile).configureEach {
    it.options.encoding = "UTF-8"
    it.options.release = 21
}
'''
FILES["src/main/resources/fabric.mod.json"] = r'''{
  "schemaVersion": 1,
  "id": "slimground",
  "version": "${version}",
  "name": "SlimGround",
  "description": "SlimGround client",
  "authors": ["SlimGround"],
  "environment": "client",
  "entrypoints": { "client": ["com.slimground.SlimGround"] },
  "mixins": ["slimground.mixins.json"],
  "depends": {
    "fabricloader": ">=0.16.0",
    "minecraft": "~1.21.11",
    "java": ">=21",
    "fabric-api": "*"
  }
}
'''
FILES["src/main/resources/slimground.mixins.json"] = r'''{
  "required": true,
  "package": "com.slimground.mixin",
  "compatibilityLevel": "JAVA_21",
  "client": ["ChatScreenMixin", "TitleScreenMixin"],
  "injectors": { "defaultRequire": 0 }
}
'''
FILES["src/main/java/com/slimground/SlimGround.java"] = r'''package com.slimground;
import com.slimground.command.ChatCommandManager;
import com.slimground.config.ConfigManager;
import com.slimground.hud.HudManager;
import com.slimground.module.Module;
import com.slimground.module.ModuleManager;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;
import java.util.HashSet; import java.util.Set;
public class SlimGround implements ClientModInitializer {
    public static MinecraftClient mc;
    private static KeyBinding openGui;
    private static final Set<Integer> pressed = new HashSet<>();
    @Override public void onInitializeClient() {
        mc = MinecraftClient.getInstance();
        ConfigManager.init(); ModuleManager.init(); ChatCommandManager.init(); HudManager.init(); ConfigManager.load();
        openGui = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.slimground.gui", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_RIGHT_SHIFT, "category.slimground"));
        ClientTickEvents.END_CLIENT_TICK.register(c -> {
            while (openGui.wasPressed()) c.setScreen(new com.slimground.gui.ClickGuiScreen());
            ModuleManager.onTick();
            if (c.getWindow() != null && c.currentScreen == null) {
                long h = c.getWindow().getHandle();
                for (Module m : ModuleManager.getModules()) {
                    int k = m.getKeyBind(); if (k < 0) continue;
                    boolean down = GLFW.glfwGetKey(h, k) == GLFW.GLFW_PRESS;
                    if (down && !pressed.contains(k)) { m.toggle(); pressed.add(k); }
                    else if (!down) pressed.remove(k);
                }
            }
        });
        HudRenderCallback.EVENT.register((ctx, tick) -> {
            if (ModuleManager.optimized == null || ModuleManager.optimized.canRenderHud()) {
                HudManager.render(ctx);
                ModuleManager.renderHud(ctx);
            }
        });
    }
}
'''
FILES["src/main/java/com/slimground/module/Category.java"] = r'''package com.slimground.module;
public enum Category {
    COMBAT("Combat"), MOVEMENT("Movement"), RENDER("Render"), PVE("PVE"), MISC("Misc");
    public final String name;
    Category(String name) { this.name = name; }
}
'''
FILES["src/main/java/com/slimground/module/setting/Setting.java"] = r'''package com.slimground.module.setting;
public abstract class Setting<T> {
    private final String name; private T value; private final T def;
    public Setting(String name, T def) { this.name = name; this.value = def; this.def = def; }
    public String getName() { return name; }
    public T getValue() { return value; }
    public void setValue(T v) { this.value = v; }
    public void reset() { this.value = def; }
}
'''
FILES["src/main/java/com/slimground/module/setting/BooleanSetting.java"] = r'''package com.slimground.module.setting;
public class BooleanSetting extends Setting<Boolean> {
    public BooleanSetting(String n, boolean d) { super(n, d); }
}
'''
FILES["src/main/java/com/slimground/module/setting/NumberSetting.java"] = r'''package com.slimground.module.setting;
public class NumberSetting extends Setting<Double> {
    public final double min, max;
    public NumberSetting(String n, double d, double min, double max) { super(n, d); this.min = min; this.max = max; }
}
'''
FILES["src/main/java/com/slimground/module/setting/ModeSetting.java"] = r'''package com.slimground.module.setting;
import java.util.Arrays; import java.util.List;
public class ModeSetting extends Setting<String> {
    public final List<String> modes;
    public ModeSetting(String n, String d, String... m) { super(n, d); this.modes = Arrays.asList(m); }
    public void next() { int i = modes.indexOf(getValue()); setValue(modes.get((i + 1) % modes.size())); }
}
'''
FILES["src/main/java/com/slimground/module/Module.java"] = r'''package com.slimground.module;
import com.slimground.module.setting.Setting;
import net.minecraft.client.gui.DrawContext;
import java.util.ArrayList; import java.util.List;
public abstract class Module {
    private final String name, desc; private final Category cat;
    private boolean enabled; private int keyBind = -1;
    private final List<Setting<?>> settings = new ArrayList<>();
    public Module(String n, String d, Category c) { name = n; desc = d; cat = c; }
    protected <T extends Setting<?>> T add(T s) { settings.add(s); return s; }
    public void toggle() { setEnabled(!enabled); }
    public void setEnabled(boolean v) { if (enabled == v) return; enabled = v; if (v) onEnable(); else onDisable(); }
    public void onEnable() {} public void onDisable() {} public void onTick() {}
    public void renderHud(DrawContext ctx) {}
    public String getName() { return name; } public String getDescription() { return desc; }
    public Category getCategory() { return cat; } public boolean isEnabled() { return enabled; }
    public int getKeyBind() { return keyBind; } public void setKeyBind(int k) { keyBind = k; }
    public List<Setting<?>> getSettings() { return settings; }
}
'''
FILES["src/main/java/com/slimground/config/ConfigManager.java"] = r'''package com.slimground.config;
import com.google.gson.*; import com.slimground.module.Module;
import com.slimground.module.ModuleManager; import com.slimground.module.setting.*;
import net.fabricmc.loader.api.FabricLoader;
import java.nio.file.*; import java.util.*;
public class ConfigManager {
    private static final Path DIR = FabricLoader.getInstance().getConfigDir().resolve("slimground");
    private static final Path CONFIGS = DIR.resolve("configs");
    public static void init() { try { Files.createDirectories(CONFIGS); } catch (Exception e) {} }
    public static void load() { load("active"); }
    public static void save() { save("active"); }
    public static void save(String name) {
        try {
            Files.createDirectories(CONFIGS);
            JsonObject root = new JsonObject(); JsonObject mods = new JsonObject();
            for (Module m : ModuleManager.getModules()) {
                JsonObject mo = new JsonObject(); mo.addProperty("enabled", m.isEnabled()); mo.addProperty("keybind", m.getKeyBind());
                JsonObject so = new JsonObject();
                for (Setting<?> s : m.getSettings()) {
                    if (s instanceof BooleanSetting b) so.addProperty(s.getName(), b.getValue());
                    else if (s instanceof NumberSetting n) so.addProperty(s.getName(), n.getValue());
                    else if (s instanceof ModeSetting ms) so.addProperty(s.getName(), ms.getValue());
                }
                mo.add("settings", so); mods.add(m.getName(), mo);
            }
            root.add("modules", mods);
            Files.writeString(CONFIGS.resolve(name + ".json"), new GsonBuilder().setPrettyPrinting().create().toJson(root));
        } catch (Exception e) {}
    }
    public static void load(String name) {
        try {
            Path f = CONFIGS.resolve(name + ".json"); if (!Files.exists(f)) return;
            JsonObject root = JsonParser.parseString(Files.readString(f)).getAsJsonObject();
            JsonObject mods = root.getAsJsonObject("modules");
            for (Module m : ModuleManager.getModules()) {
                if (!mods.has(m.getName())) continue;
                JsonObject mo = mods.getAsJsonObject(m.getName());
                if (mo.has("enabled")) m.setEnabled(mo.get("enabled").getAsBoolean());
                if (mo.has("keybind")) m.setKeyBind(mo.get("keybind").getAsInt());
                if (mo.has("settings")) {
                    JsonObject so = mo.getAsJsonObject("settings");
                    for (Setting<?> s : m.getSettings()) {
                        if (!so.has(s.getName())) continue;
                        JsonElement el = so.get(s.getName());
                        if (s instanceof BooleanSetting b) b.setValue(el.getAsBoolean());
                        else if (s instanceof NumberSetting n) n.setValue(el.getAsDouble());
                        else if (s instanceof ModeSetting ms) ms.setValue(el.getAsString());
                    }
                }
            }
        } catch (Exception e) {}
    }
    public static void delete(String name) { try { Files.deleteIfExists(CONFIGS.resolve(name + ".json")); } catch (Exception e) {} }
    public static List<String> list() {
        List<String> out = new ArrayList<>();
        try { if (Files.exists(CONFIGS)) try (DirectoryStream<Path> ds = Files.newDirectoryStream(CONFIGS, "*.json")) {
            for (Path p : ds) out.add(p.getFileName().toString().replace(".json", ""));
        } } catch (Exception e) {}
        return out;
    }
}
'''
FILES["src/main/java/com/slimground/command/ChatCommandManager.java"] = r'''package com.slimground.command;
import com.slimground.config.ConfigManager;
import com.slimground.module.Module;
import com.slimground.module.ModuleManager;
import org.lwjgl.glfw.GLFW;
public class ChatCommandManager {
    public static void init() {}
    public static boolean handle(String msg) {
        if (msg == null || !msg.startsWith(".")) return false;
        String[] a = msg.substring(1).trim().split("\\s+");
        if (a.length == 0) return false;
        switch (a[0].toLowerCase()) {
            case "bind" -> { if (a.length >= 3) { Module m = ModuleManager.getByName(a[1]); if (m != null) { int k = parseKey(a[2]); if (k >= 0) { m.setKeyBind(k); ConfigManager.save(); } } } return true; }
            case "unbind" -> { if (a.length >= 2) { Module m = ModuleManager.getByName(a[1]); if (m != null) { m.setKeyBind(-1); ConfigManager.save(); } } return true; }
            case "toggle" -> { if (a.length >= 2) { Module m = ModuleManager.getByName(a[1]); if (m != null) m.toggle(); } return true; }
            case "config" -> { if (a.length >= 3) { String act = a[1].toLowerCase(); String name = a[2]; if (act.equals("save")) ConfigManager.save(name); else if (act.equals("load")) ConfigManager.load(name); else if (act.equals("delete")) ConfigManager.delete(name); } return true; }
        }
        return false;
    }
    private static int parseKey(String s) {
        s = s.toUpperCase();
        if (s.length() == 1) {
            char c = s.charAt(0);
            if (c >= 'A' && c <= 'Z') return GLFW.GLFW_KEY_A + (c - 'A');
            if (c >= '0' && c <= '9') return GLFW.GLFW_KEY_0 + (c - '0');
        }
        return switch (s) {
            case "TAB" -> GLFW.GLFW_KEY_TAB;
            case "SPACE" -> GLFW.GLFW_KEY_SPACE;
            case "LSHIFT" -> GLFW.GLFW_KEY_LEFT_SHIFT;
            case "RSHIFT" -> GLFW.GLFW_KEY_RIGHT_SHIFT;
            default -> -1;
        };
    }
}
'''
FILES["src/main/java/com/slimground/util/RenderUtil.java"] = r'''package com.slimground.util;
import com.slimground.SlimGround;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.util.math.Vec3d;
public class RenderUtil {
    public static int[] worldToScreen(Vec3d pos) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null || mc.player == null || mc.getWindow() == null) return null;
        Vec3d look = mc.player.getRotationVec(1f);
        Vec3d rel = pos.subtract(new Vec3d(mc.player.getX(), mc.player.getEyeY(), mc.player.getZ()));
        Vec3d right = new Vec3d(-look.z, 0, look.x);
        if (right.lengthSquared() < 1e-4) right = new Vec3d(1, 0, 0);
        right = right.normalize();
        Vec3d up = right.crossProduct(look).normalize();
        double cz = rel.dotProduct(look);
        if (cz <= 0.05) return null;
        double cx = rel.dotProduct(right), cy = rel.dotProduct(up);
        double fov = mc.options.getFov().getValue();
        double f = 1.0 / Math.tan(Math.toRadians(fov) / 2.0);
        int sw = mc.getWindow().getScaledWidth(), sh = mc.getWindow().getScaledHeight();
        double aspect = (double) sw / Math.max(1, sh);
        double nx = (cx / cz) * f / aspect;
        double ny = (cy / cz) * f;
        return new int[]{(int)((nx * 0.5 + 0.5) * sw), (int)((0.5 - ny * 0.5) * sh)};
    }
    public static int lerpColor(int a, int b, float t) {
        int ar=(a>>16)&255, ag=(a>>8)&255, ab=a&255, br=(b>>16)&255, bg=(b>>8)&255, bb=b&255;
        int r=(int)(ar+(br-ar)*t), g=(int)(ag+(bg-ag)*t), bl=(int)(ab+(bb-ab)*t);
        return (r<<16)|(g<<8)|bl;
    }
    public static void drawGradientText(DrawContext ctx, String text, int x, int y, int c1, int c2) {
        MinecraftClient mc = SlimGround.mc; long now = System.currentTimeMillis();
        float t = (now % 4000L) / 4000f;
        for (int i = 0; i < text.length(); i++) {
            float f = (i / (float) Math.max(1, text.length() - 1) + t) % 1f;
            String ch = String.valueOf(text.charAt(i));
            ctx.drawText(mc.textRenderer, ch, x, y, 0xFF000000 | lerpColor(c1, c2, f), false);
            x += mc.textRenderer.getWidth(ch);
        }
    }
}
'''
FILES["src/main/java/com/slimground/gui/Theme.java"] = r'''package com.slimground.gui;
public enum Theme {
    DARK("Тёмная", 0xCC0A0A0F, 0xFF121218, 0xFF1E1E28, 0xFFAA66FF, 0xFFFFFFFF, 0xFFAAAAAA),
    SOULS("Души", 0xCC08121A, 0xFF0E1A22, 0xFF1A2E38, 0xFF4FD1C5, 0xFFE6FFFF, 0xFF7FA7A7),
    GHOSTS("Призраки", 0xCC101018, 0xFF16161F, 0xFF222233, 0xFFB3A0FF, 0xFFF0F0FF, 0xFF9999AA),
    DIAMOND("Ромб", 0xCC0F0F0A, 0xFF1A1A10, 0xFF2A2A18, 0xFFFFD166, 0xFFFFFBE6, 0xFFA8A88A);
    public final String display;
    public final int bg, panel, line, accent, text, sub;
    Theme(String display, int bg, int panel, int line, int accent, int text, int sub) {
        this.display = display; this.bg = bg; this.panel = panel; this.line = line; this.accent = accent; this.text = text; this.sub = sub;
    }
    public static Theme current = DARK;
    public static void next() { current = values()[(current.ordinal() + 1) % values().length]; }
}
'''
FILES["src/main/java/com/slimground/gui/GarlandRenderer.java"] = r'''package com.slimground.gui;
import com.slimground.util.RenderUtil;
import net.minecraft.client.gui.DrawContext;
public class GarlandRenderer {
    private static final int COUNT = 24;
    private static final float[] PHASE = new float[COUNT];
    static { for (int i = 0; i < COUNT; i++) PHASE[i] = (float)(Math.random() * Math.PI * 2); }
    public static void render(DrawContext ctx, int width) {
        long now = System.currentTimeMillis(); float time = (now % 6000L) / 6000f;
        float step = (float) width / (COUNT + 1);
        for (int i = 0; i < COUNT; i++) {
            float x = step * (i + 1);
            float sway = (float)Math.sin(time * Math.PI * 2 + PHASE[i]) * 3.0f;
            float sag = (float)Math.sin((i / (float)COUNT) * Math.PI) * 8.0f;
            float y = 8 + sag;
            if (i < COUNT - 1) {
                float nx = step * (i + 2);
                ctx.fill((int)x, (int)y, (int)nx, (int)y + 1, 0x88FFFFFF);
            }
            float blink = (float)(0.5 + 0.5 * Math.sin(time * Math.PI * 4 + PHASE[i] * 2));
            int color = RenderUtil.lerpColor(0xAA66FF, 0x4FD1C5, blink);
            int alpha = (int)(140 + 100 * blink);
            int lamp = (alpha << 24) | color;
            int lx = (int)(x + sway), ly = (int)(y + 3);
            ctx.fill(lx - 4, ly - 4, lx + 4, ly + 4, ((alpha / 3) << 24) | color);
            ctx.fill(lx - 2, ly - 2, lx + 2, ly + 2, lamp);
        }
    }
}
'''
FILES["src/main/java/com/slimground/gui/CustomMainMenuScreen.java"] = r'''package com.slimground.gui;
import com.slimground.SlimGround;
import com.slimground.util.RenderUtil;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.multiplayer.MultiplayerScreen;
import net.minecraft.client.gui.screen.option.OptionsScreen;
import net.minecraft.client.gui.screen.world.SelectWorldScreen;
import net.minecraft.text.Text;
import java.util.ArrayList; import java.util.List;
public class CustomMainMenuScreen extends Screen {
    private static final int ACCENT = 0xFFAA66FF, PANEL = 0xCC16161F, TEXT = 0xFFFFFFFF, SUB = 0xFFAAAAAA;
    private record Btn(int x, int y, int w, int h, String label, Runnable action) {}
    private final List<Btn> btns = new ArrayList<>();
    public CustomMainMenuScreen() { super(Text.literal("SlimGround")); }
    @Override public void render(DrawContext ctx, int mx, int my, float delta) {
        int w = this.width, h = this.height;
        ctx.fillGradient(0, 0, w, h, 0xFF07070D, 0xFF1A1030);
        GarlandRenderer.render(ctx, w);
        int logo = 64, lx = w / 2 - 32, ly = 44;
        ctx.fill(lx, ly, lx + logo, ly + logo, 0xFF1A0F2E);
        ctx.fill(lx + 12, ly + 12, lx + logo - 12, ly + logo - 12, ACCENT);
        RenderUtil.drawGradientText(ctx, SlimGround.NAME, w / 2 - 34, ly + logo + 10, 0xFFAA66FF, 0xFF4FD1C5);
        btns.clear();
        int bw = 170, bh = 24, cx = w / 2 - bw / 2, by = h / 2 - 10;
        btns.add(new Btn(cx, by, bw, bh, "Одиночная игра", () -> this.client.setScreen(new SelectWorldScreen(this))));
        btns.add(new Btn(cx, by + 30, bw, bh, "Мультиплеер", () -> this.client.setScreen(new MultiplayerScreen(this))));
        btns.add(new Btn(cx, by + 60, bw, bh, "Настройки", () -> this.client.setScreen(new OptionsScreen(this, this.client.options))));
        for (Btn b : btns) drawButton(ctx, b, mx, my);
        int sq = 26, sx = w / 2 - sq - 6, sy = h - 42;
        drawSquare(ctx, sx, sy, sq, "CFG", mx, my);
        drawSquare(ctx, sx + sq + 12, sy, sq, "ACC", mx, my);
        ctx.drawText(this.textRenderer, "Тема: " + Theme.current.display + " (F6)", 8, h - 16, Theme.current.accent, false);
        super.render(ctx, mx, my, delta);
    }
    private void drawButton(DrawContext ctx, Btn b, int mx, int my) {
        boolean hover = mx >= b.x && mx <= b.x + b.w && my >= b.y && my <= b.y + b.h;
        ctx.fill(b.x, b.y, b.x + b.w, b.y + b.h, hover ? 0xFF2A1A4A : PANEL);
        ctx.drawText(this.textRenderer, b.label, b.x + b.w / 2 - this.textRenderer.getWidth(b.label) / 2, b.y + 8, hover ? ACCENT : TEXT, false);
    }
    private void drawSquare(DrawContext ctx, int x, int y, int size, String label, int mx, int my) {
        boolean hover = mx >= x && mx <= x + size && my >= y && my <= y + size;
        ctx.fill(x, y, x + size, y + size, hover ? 0xFF2A1A4A : PANEL);
        ctx.drawText(this.textRenderer, label, x + size / 2 - this.textRenderer.getWidth(label) / 2, y + 9, hover ? ACCENT : SUB, false);
    }
    @Override public boolean mouseClicked(double mx, double my, int button) {
        for (Btn b : btns) if (mx >= b.x && mx <= b.x + b.w && my >= b.y && my <= b.y + b.h) { b.action.run(); return true; }
        int sq = 26, sx = this.width / 2 - sq - 6, sy = this.height - 42;
        if (mx >= sx && mx <= sx + sq && my >= sy && my <= sy + sq) { this.client.setScreen(new ClickGuiScreen()); return true; }
        if (mx >= sx + sq + 12 && mx <= sx + 2 * sq + 12 && my >= sy && my <= sy + sq) { this.client.setScreen(new AccountsScreen()); return true; }
        return super.mouseClicked(mx, my, button);
    }
    @Override public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode == 295) { Theme.next(); return true; }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }
}
'''
