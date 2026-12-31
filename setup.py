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
    id 'net.fabricmc.fabric-loom-remap' version '1.11-SNAPSHOT'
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
FILES["src/main/java/com/slimground/gui/ClickGuiScreen.java"] = r'''package com.slimground.gui;
import com.slimground.config.ConfigManager;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.ModuleManager;
import com.slimground.module.setting.*;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;
import java.util.List;
public class ClickGuiScreen extends Screen {
    private static final String[] TABS = {"Combat", "Movement", "Render", "PVE", "Misc", "Configs"};
    private int tab = 0, scroll = 0;
    private String search = "";
    private static final int WIN_W = 420, WIN_H = 250, TAB_W = 90;
    public ClickGuiScreen() { super(Text.literal("SlimGround")); }
    private Category cat() { return Category.values()[Math.min(tab, Category.values().length - 1)]; }
    @Override public void render(DrawContext ctx, int mx, int my, float delta) {
        Theme t = Theme.current;
        int wx = (this.width - WIN_W) / 2, wy = (this.height - WIN_H) / 2;
        ctx.fill(wx, wy, wx + WIN_W, wy + WIN_H, t.bg);
        ctx.fill(wx, wy, wx + TAB_W, wy + WIN_H, t.panel);
        ctx.fill(wx + 8, wy + 8, wx + 22, wy + 22, t.accent);
        int ty = wy + 34;
        for (int i = 0; i < TABS.length; i++) {
            boolean sel = i == tab;
            if (sel) ctx.fill(wx, ty, wx + TAB_W, ty + 20, t.line);
            ctx.drawText(this.textRenderer, TABS[i], wx + 10, ty + 6, sel ? t.accent : t.text, false);
            ty += 22;
        }
        ctx.fill(wx + TAB_W + 8, wy + 8, wx + WIN_W - 8, wy + 24, t.panel);
        ctx.drawText(this.textRenderer, search.isEmpty() ? "Поиск модулей" : search, wx + TAB_W + 14, wy + 12, t.sub, false);
        if (tab == TABS.length - 1) {
            renderConfigs(ctx, wx + TAB_W + 12, wy + 36, t);
        } else {
            List<Module> mods = ModuleManager.getByCategory(cat()).stream()
                .filter(m -> search.isEmpty() || m.getName().toLowerCase().contains(search.toLowerCase())).toList();
            int colW = (WIN_W - TAB_W - 24) / 2, sx = wx + TAB_W + 8, sy = wy + 32 - scroll;
            for (int i = 0; i < mods.size(); i++) {
                Module m = mods.get(i);
                int cx = sx + (i % 2) * (colW + 8), cy = sy + (i / 2) * 46;
                if (cy < wy + 28 || cy > wy + WIN_H - 44) continue;
                ctx.fill(cx, cy, cx + colW, cy + 40, t.panel);
                ctx.drawText(this.textRenderer, m.getName(), cx + 6, cy + 6, t.text, false);
                ctx.drawText(this.textRenderer, m.getDescription(), cx + 6, cy + 18, t.sub, false);
                int tx = cx + colW - 30, yy = cy + 8;
                ctx.fill(tx, yy, tx + 24, yy + 12, m.isEnabled() ? t.accent : t.line);
                ctx.fill(tx + (m.isEnabled() ? 12 : 0), yy, tx + (m.isEnabled() ? 24 : 12), yy + 12, t.text);
            }
        }
        super.render(ctx, mx, my, delta);
    }
    private void renderConfigs(DrawContext ctx, int x, int y, Theme t) {
        ctx.drawText(this.textRenderer, "Имя: " + ModuleManager.configName, x, y, t.text, false);
        String[] acts = {"Save", "Load", "Delete"};
        for (int i = 0; i < 3; i++) {
            int bx = x + i * 70;
            ctx.fill(bx, y + 16, bx + 64, y + 32, t.line);
            ctx.drawText(this.textRenderer, acts[i], bx + 10, y + 20, t.text, false);
        }
        int ly = y + 40;
        for (String c : ConfigManager.list()) {
            ctx.fill(x, ly, x + 200, ly + 18, t.panel);
            ctx.drawText(this.textRenderer, c, x + 6, ly + 5, t.text, false);
            ly += 20;
            if (ly > y + 170) break;
        }
    }
    @Override public boolean mouseClicked(double mx, double my, int button) {
        int wx = (this.width - WIN_W) / 2, wy = (this.height - WIN_H) / 2;
        int ty = wy + 34;
        for (int i = 0; i < TABS.length; i++) {
            if (mx >= wx && mx <= wx + TAB_W && my >= ty && my <= ty + 20) { tab = i; scroll = 0; return true; }
            ty += 22;
        }
        if (tab == TABS.length - 1) {
            int x = wx + TAB_W + 12, y = wy + 36;
            if (my >= y + 16 && my <= y + 32) for (int i = 0; i < 3; i++) {
                int bx = x + i * 70;
                if (mx >= bx && mx <= bx + 64) {
                    String n = ModuleManager.configName;
                    if (i == 0) ConfigManager.save(n);
                    else if (i == 1) ConfigManager.load(n);
                    else ConfigManager.delete(n);
                    return true;
                }
            }
            return true;
        }
        List<Module> mods = ModuleManager.getByCategory(cat()).stream()
            .filter(m -> search.isEmpty() || m.getName().toLowerCase().contains(search.toLowerCase())).toList();
        int colW = (WIN_W - TAB_W - 24) / 2, sx = wx + TAB_W + 8, sy = wy + 32 - scroll;
        for (int i = 0; i < mods.size(); i++) {
            Module m = mods.get(i);
            int cx = sx + (i % 2) * (colW + 8), cy = sy + (i / 2) * 46;
            if (mx >= cx && mx <= cx + colW && my >= cy && my <= cy + 40) {
                if (button == 0) m.toggle();
                else if (button == 1 && !m.getSettings().isEmpty()) {
                    Setting<?> s = m.getSettings().get(0);
                    if (s instanceof BooleanSetting b) b.setValue(!b.getValue());
                    else if (s instanceof ModeSetting ms) ms.next();
                    else if (s instanceof NumberSetting ns) ns.setValue(Math.min(ns.max, ns.getValue() + 1));
                }
                return true;
            }
        }
        return super.mouseClicked(mx, my, button);
    }
    @Override public boolean mouseScrolled(double mx, double my, double h, double v) { scroll = Math.max(0, scroll - (int)(v * 20)); return true; }
    @Override public boolean charTyped(char chr, int modifiers) {
        if (chr >= 32 && chr < 127) { if (tab == TABS.length - 1) ModuleManager.configName += chr; else search += chr; return true; }
        return super.charTyped(chr, modifiers);
    }
    @Override public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode == 259) { if (tab == TABS.length - 1 && !ModuleManager.configName.isEmpty()) ModuleManager.configName = ModuleManager.configName.substring(0, ModuleManager.configName.length() - 1); else if (!search.isEmpty()) search = search.substring(0, search.length() - 1); return true; }
        if (keyCode == 256) { close(); return true; }
        if (keyCode == 295) { Theme.next(); return true; }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }
}
'''
FILES["src/main/java/com/slimground/hud/HudManager.java"] = r'''package com.slimground.hud;
import com.slimground.SlimGround;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import java.util.ArrayList; import java.util.List;
public class HudManager {
    public static final List<HudElement> ELEMENTS = new ArrayList<>();
    public static boolean editing = false;
    public static void init() {
        ELEMENTS.clear();
        ELEMENTS.add(new TopHud());
        ELEMENTS.add(new Watermark());
        ELEMENTS.add(new TargetHud());
        ELEMENTS.add(new EffectHud());
    }
    public static void render(DrawContext ctx) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null || mc.getWindow() == null) return;
        for (HudElement e : ELEMENTS) if (e.enabled) e.render(ctx, mc.getWindow().getScaledWidth(), mc.getWindow().getScaledHeight());
    }
}
'''
FILES["src/main/java/com/slimground/hud/HudElement.java"] = r'''package com.slimground.hud;
import net.minecraft.client.gui.DrawContext;
public abstract class HudElement {
    public String name; public boolean enabled = true;
    public HudElement(String name) { this.name = name; }
    public abstract void render(DrawContext ctx, int sw, int sh);
}
'''
FILES["src/main/java/com/slimground/hud/TopHud.java"] = r'''package com.slimground.hud;
import com.slimground.SlimGround;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
public class TopHud extends HudElement {
    private static final int BG = 0x99000000, ACCENT = 0xFFAA66FF, TEXT = 0xFFFFFFFF, SUB = 0xFFAAAAAA;
    public TopHud() { super("TopHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc; if (mc == null || mc.player == null) return;
        int w = 260, x = sw / 2 - w / 2, y = 6;
        ctx.fill(x, y, x + w, y + 42, BG);
        ctx.fill(x + 6, y + 7, x + 32, y + 33, 0xFF1A0F2E);
        ctx.fill(x + 12, y + 13, x + 26, y + 27, ACCENT);
        RenderUtil.drawGradientText(ctx, SlimGround.NAME, x + 38, y + 8, 0xFFAA66FF, 0xFF4FD1C5);
        ctx.drawText(mc.textRenderer, mc.getSession().getUsername(), x + 38, y + 20, TEXT, false);
        int fps = mc.getCurrentFps();
        ctx.drawText(mc.textRenderer, fps + " FPS | 0 CPS | 0 ms", x + 120, y + 20, SUB, false);
        ctx.fill(x + w - 26, y + 8, x + w - 8, y + 26, 0xFF1A0F2E);
        ctx.fill(x + w - 22, y + 12, x + w - 12, y + 22, ACCENT);
    }
}
'''
FILES["src/main/java/com/slimground/hud/Watermark.java"] = r'''package com.slimground.hud;
import com.slimground.SlimGround;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
public class Watermark extends HudElement {
    public Watermark() { super("Watermark"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc; if (mc == null) return;
        ctx.fill(8, 8, 150, 24, 0x99000000);
        ctx.drawText(mc.textRenderer, SlimGround.NAME + " 1.0.0", 14, 12, 0xFFAA66FF, false);
    }
}
'''
FILES["src/main/java/com/slimground/hud/TargetHud.java"] = r'''package com.slimground.hud;
import com.slimground.SlimGround;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.entity.LivingEntity;
public class TargetHud extends HudElement {
    public static LivingEntity target;
    public TargetHud() { super("TargetHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc; if (mc == null || target == null || target.isDead()) return;
        int x = 10, y = 80, w = 130, h = 40;
        ctx.fill(x, y, x + w, y + h, 0x99000000);
        ctx.drawText(mc.textRenderer, target.getName().getString(), x + 6, y + 6, 0xFFFFFFFF, false);
        if (mc.player != null) ctx.drawText(mc.textRenderer, String.format("%.1f m", mc.player.distanceTo(target)), x + 86, y + 6, 0xFFAAAAAA, false);
        float hp = Math.max(0, target.getHealth() / target.getMaxHealth());
        ctx.fill(x + 6, y + 22, x + w - 6, y + 28, 0xFF222222);
        ctx.fill(x + 6, y + 22, x + 6 + (int)((w - 12) * hp), y + 28, 0xFFAA66FF);
    }
}
'''
FILES["src/main/java/com/slimground/hud/EffectHud.java"] = r'''package com.slimground.hud;
import com.slimground.SlimGround;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.entity.effect.StatusEffectInstance;
public class EffectHud extends HudElement {
    public EffectHud() { super("EffectHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc; if (mc == null || mc.player == null) return;
        int y = 50, x = 8, w = 140;
        for (StatusEffectInstance e : mc.player.getStatusEffects()) {
            String name = e.getEffectType().value().getName().getString();
            String time = " " + (e.getDuration() / 20) + "s";
            ctx.fill(x, y, x + w, y + 16, 0x99000000);
            ctx.drawText(mc.textRenderer, name + time, x + 6, y + 4, 0xFFFFFFFF, false);
            y += 18;
            if (y > 110) break;
        }
    }
}
'''
FILES["src/main/java/com/slimground/mixin/ChatScreenMixin.java"] = r'''package com.slimground.mixin;
import com.slimground.command.ChatCommandManager;
import net.minecraft.client.gui.screen.ChatScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(ChatScreen.class)
public class ChatScreenMixin {
    @Inject(method = "sendMessage", at = @At("HEAD"), cancellable = true, require = 0)
    private void onSend(String message, boolean addToHistory, CallbackInfo ci) {
        if (ChatCommandManager.handle(message)) ci.cancel();
    }
}
'''
FILES["src/main/java/com/slimground/mixin/TitleScreenMixin.java"] = r'''package com.slimground.mixin;
import com.slimground.gui.CustomMainMenuScreen;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.TitleScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(TitleScreen.class)
public class TitleScreenMixin {
    @Inject(method = "init", at = @At("HEAD"), cancellable = true, require = 0)
    private void onInit(CallbackInfo ci) {
        MinecraftClient.getInstance().setScreen(new CustomMainMenuScreen());
        ci.cancel();
    }
}
'''
FILES["src/main/java/com/slimground/module/ModuleManager.java"] = r'''package com.slimground.module;
import com.slimground.module.combat.*; import com.slimground.module.misc.*;
import com.slimground.module.movement.*; import com.slimground.module.pve.*;
import com.slimground.module.render.*;
import net.minecraft.client.gui.DrawContext;
import java.util.*;
public class ModuleManager {
    private static final List<Module> MODULES = new ArrayList<>();
    public static Optimized optimized;
    public static String configName = "default";
    public static void init() {
        add(new KillAura()); add(new TriggerBot()); add(new Hitbox());
        add(new Speed()); add(new MoveFix()); add(new AirStuck()); add(new Sprint()); add(new NoSlow());
        add(new NoRender()); add(new ESP()); add(new TargetESP()); add(new Trails());
        add(new TrailParticles()); add(new Trajectories()); add(new CustomSky());
        add(new KillEffect()); add(new HitBubbles()); add(new Meteors()); add(new Wither());
        add(new JumpCircle()); add(new ViewModel()); add(new SwingAnimation());
        add(new Zoom()); add(new NoHurtCam()); add(new Fullbright()); add(new Tracers()); add(new Animation());
        add(new AutoEat()); add(new AutoTotem()); add(new AutoTool()); add(new AutoRespawn()); add(new AutoFish());
        optimized = new Optimized();
        add(optimized);
        add(new Configs());
    }
    public static void add(Module m){ MODULES.add(m); }
    public static List<Module> getModules(){ return MODULES; }
    public static List<Module> getByCategory(Category c){ return MODULES.stream().filter(m -> m.getCategory()==c).toList(); }
    public static Module getByName(String n){ return MODULES.stream().filter(m -> m.getName().equalsIgnoreCase(n)).findFirst().orElse(null); }
    public static void onTick(){ for(Module m: MODULES) if(m.isEnabled()) try{ m.onTick(); }catch(Exception ignored){} }
    public static void renderHud(DrawContext ctx){ for(Module m: MODULES) if(m.isEnabled()) try{ m.renderHud(ctx); }catch(Exception ignored){} }
}
'''
FILES["src/main/java/com/slimground/module/combat/KillAura.java"] = r'''package com.slimground.module.combat;
import com.slimground.hud.TargetHud;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.Hand;
public class KillAura extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public NumberSetting range = add(new NumberSetting("Range", 3.0, 1.0, 6.0));
    public NumberSetting cps = add(new NumberSetting("CPS", 10.0, 1.0, 20.0));
    public BooleanSetting playersOnly = add(new BooleanSetting("PlayersOnly", true));
    public BooleanSetting targetLock = add(new BooleanSetting("TargetLock", true));
    public NumberSetting reachLimit = add(new NumberSetting("ReachLimit", 3.01, 2.5, 3.5));
    public ModeSetting profile = add(new ModeSetting("Profile", "Legit", "Legit", "SpookyTime", "FunTime", "HvH", "Grim", "Matrix"));
    private LivingEntity locked;
    private long lastAttack;
    public KillAura() { super("KillAura", "Автоатака с TargetLock", Category.COMBAT); }
    @Override public void onDisable() { locked = null; }
    @Override public void onTick() {
        if (mc.player == null || mc.world == null) return;
        LivingEntity t = resolve();
        TargetHud.target = t;
        if (t == null) return;
        long now = System.currentTimeMillis();
        if (now - lastAttack >= (long)(1000.0 / cps.getValue())) {
            lastAttack = now;
            mc.interactionManager.attackEntity(mc.player, t);
            mc.player.swingHand(Hand.MAIN_HAND);
        }
    }
    private LivingEntity resolve() {
        if (targetLock.getValue() && locked != null && !locked.isDead() && mc.player.distanceTo(locked) <= range.getValue() + 1) return locked;
        LivingEntity best = null; double bestD = Double.MAX_VALUE;
        for (var e : mc.world.getEntities()) {
            if (!(e instanceof LivingEntity le) || le == mc.player || le.isDead()) continue;
            if (playersOnly.getValue() && !(le instanceof PlayerEntity)) continue;
            double d = mc.player.distanceTo(le);
            if (d > range.getValue() || d > reachLimit.getValue()) continue;
            if (d < bestD) { bestD = d; best = le; }
        }
        locked = best;
        return best;
    }
}
'''
FILES["src/main/java/com/slimground/module/combat/TriggerBot.java"] = r'''package com.slimground.module.combat;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.LivingEntity;
import net.minecraft.util.Hand;
public class TriggerBot extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public NumberSetting delay = add(new NumberSetting("Delay", 50.0, 0.0, 500.0));
    private long last = 0;
    public TriggerBot() { super("TriggerBot", "Атака при наведении", Category.COMBAT); }
    @Override public void onTick() {
        if (mc.player == null || mc.crosshairTarget == null) return;
        if (!(mc.crosshairTarget instanceof net.minecraft.entity.EntityHitResult hit)) return;
        if (!(hit.getEntity() instanceof LivingEntity le) || le == mc.player) return;
        long now = System.currentTimeMillis();
        if (now - last >= delay.getValue()) {
            last = now;
            mc.interactionManager.attackEntity(mc.player, le);
            mc.player.swingHand(Hand.MAIN_HAND);
        }
    }
}
'''
FILES["src/main/java/com/slimground/module/combat/Hitbox.java"] = r'''package com.slimground.module.combat;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
public class Hitbox extends Module {
    public static Hitbox INSTANCE;
    public NumberSetting size = add(new NumberSetting("Size", 1.2, 1.0, 2.5));
    public Hitbox() { super("Hitbox", "Увеличение хитбоксов", Category.COMBAT); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/movement/Speed.java"] = r'''package com.slimground.module.movement;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
import net.minecraft.client.MinecraftClient;
public class Speed extends Module {
    public static Speed INSTANCE;
    public ModeSetting mode = add(new ModeSetting("Mode", "LegitHop", "LegitHop", "GrimCollide", "Custom", "Strafe", "Bhop"));
    public NumberSetting speed = add(new NumberSetting("Speed", 1.0, 0.5, 3.0));
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public Speed() { super("Speed", "Гибко настраиваемая скорость", Category.MOVEMENT); INSTANCE = this; }
    @Override public void onTick() {
        if (mc.player == null || !isEnabled()) return;
        if (mc.player.isSneaking() || mc.player.isUsingItem()) return;
        if (mc.player.isOnGround() && mc.player.input.pressingForward) mc.player.jump();
    }
}
'''
FILES["src/main/java/com/slimground/module/movement/MoveFix.java"] = r'''package com.slimground.module.movement;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.BooleanSetting;
public class MoveFix extends Module {
    public static MoveFix INSTANCE;
    public BooleanSetting strict = add(new BooleanSetting("Strict", true));
    public MoveFix() { super("MoveFix", "Движение по камере", Category.MOVEMENT); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/movement/AirStuck.java"] = r'''package com.slimground.module.movement;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
import net.minecraft.client.MinecraftClient;
public class AirStuck extends Module {
    public static AirStuck INSTANCE;
    public ModeSetting mode = add(new ModeSetting("Mode", "Smooth", "Smooth", "Hard", "Grim"));
    public NumberSetting holdTicks = add(new NumberSetting("HoldTicks", 60.0, 10.0, 400.0));
    private final MinecraftClient mc = MinecraftClient.getInstance();
    private int ticks; private boolean stuck;
    public AirStuck() { super("AirStuck", "Заморозка в воздухе", Category.MOVEMENT); INSTANCE = this; }
    @Override public void onDisable() { stuck = false; ticks = 0; }
    @Override public void onTick() {
        if (mc.player == null || !isEnabled()) return;
        if (mc.player.isOnGround()) { stuck = false; ticks = 0; return; }
        if (mc.player.getVelocity().y < -0.08) { stuck = true; ticks = 0; }
        if (!stuck) return;
        ticks++;
        if (ticks > holdTicks.getValue()) { stuck = false; return; }
        mc.player.setVelocity(mc.player.getVelocity().x * 0.85, 0, mc.player.getVelocity().z * 0.85);
        mc.player.fallDistance = 0;
    }
}
'''
FILES["src/main/java/com/slimground/module/movement/Sprint.java"] = r'''package com.slimground.module.movement;
import com.slimground.module.Category;
import com.slimground.module.Module;
import net.minecraft.client.MinecraftClient;
public class Sprint extends Module {
    public static Sprint INSTANCE;
    public Sprint() { super("Sprint", "Авто-спринт", Category.MOVEMENT); INSTANCE = this; }
    @Override public void onTick() {
        if (MinecraftClient.getInstance().player != null && isEnabled()) MinecraftClient.getInstance().player.setSprinting(true);
    }
}
'''
FILES["src/main/java/com/slimground/module/movement/NoSlow.java"] = r'''package com.slimground.module.movement;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.ModeSetting;
public class NoSlow extends Module {
    public static NoSlow INSTANCE;
    public ModeSetting mode = add(new ModeSetting("Mode", "Grim", "Grim", "Modern", "Full"));
    public NoSlow() { super("NoSlow", "Убрать замедление", Category.MOVEMENT); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/NoRender.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.BooleanSetting;
public class NoRender extends Module {
    public static NoRender INSTANCE;
    public BooleanSetting fire = add(new BooleanSetting("Fire", true));
    public BooleanSetting particles = add(new BooleanSetting("Particles", true));
    public BooleanSetting weather = add(new BooleanSetting("Weather", true));
    public NoRender() { super("NoRender", "Убирает лишние эффекты", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/ESP.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.util.math.Vec3d;
public class ESP extends Module {
    public static ESP INSTANCE;
    public NumberSetting range = add(new NumberSetting("Range", 64.0, 8.0, 256.0));
    public BooleanSetting names = add(new BooleanSetting("Names", true));
    public BooleanSetting health = add(new BooleanSetting("Health", true));
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public ESP() { super("ESP", "Игроки сквозь стены", Category.RENDER); INSTANCE = this; }
    @Override public void renderHud(DrawContext ctx) {
        if (!isEnabled() || mc.world == null || mc.player == null) return;
        for (PlayerEntity p : mc.world.getPlayers()) {
            if (p == mc.player) continue;
            double d = mc.player.distanceTo(p);
            if (d > range.getValue()) continue;
            int[] s = RenderUtil.worldToScreen(new Vec3d(p.getX(), p.getY() + p.getHeight() + 0.3, p.getZ()));
            if (s == null) continue;
            if (names.getValue()) ctx.drawText(mc.textRenderer, p.getName().getString(), s[0] - 20, s[1] - 12, 0xFFFFFFFF, false);
            if (health.getValue()) {
                float hp = p.getHealth() / p.getMaxHealth();
                ctx.fill(s[0] - 20, s[1], s[0] + 20, s[1] + 2, 0xFF222222);
                ctx.fill(s[0] - 20, s[1], s[0] - 20 + (int)(40 * hp), s[1] + 2, 0xFFAA66FF);
            }
        }
    }
}
'''
FILES["src/main/java/com/slimground/module/render/TargetESP.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class TargetESP extends Module {
    public static TargetESP INSTANCE;
    public ModeSetting theme = add(new ModeSetting("Theme", "Души", "Души", "Призраки", "Ромб", "Кольца", "Пламя", "Пульс"));
    public NumberSetting size = add(new NumberSetting("Size", 0.6, 0.2, 1.5));
    public TargetESP() { super("TargetESP", "Подсветка цели KillAura", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/Trails.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class Trails extends Module {
    public static Trails INSTANCE;
    public ModeSetting type = add(new ModeSetting("Type", "Линия", "Линия", "Лента", "Частицы"));
    public NumberSetting length = add(new NumberSetting("Length", 20.0, 5.0, 60.0));
    public Trails() { super("Trails", "След за игроками", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/TrailParticles.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class TrailParticles extends Module {
    public static TrailParticles INSTANCE;
    public ModeSetting particleType = add(new ModeSetting("Particle", "Душа", "Душа", "Звезда", "Пламя"));
    public NumberSetting amount = add(new NumberSetting("Amount", 2.0, 1.0, 8.0));
    public TrailParticles() { super("TrailParticles", "Частицы за игроками", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/Trajectories.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class Trajectories extends Module {
    public static Trajectories INSTANCE;
    public BooleanSetting arrows = add(new BooleanSetting("Arrows", true));
    public BooleanSetting pearls = add(new BooleanSetting("Pearls", true));
    public BooleanSetting potions = add(new BooleanSetting("Potions", true));
    public Trajectories() { super("Trajectories", "Траектория снарядов", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/CustomSky.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class CustomSky extends Module {
    public static CustomSky INSTANCE;
    public ModeSetting theme = add(new ModeSetting("Theme", "Фиолет", "Фиолет", "Закат", "Душа", "Космос", "Ночь"));
    public BooleanSetting stars = add(new BooleanSetting("Stars", true));
    public CustomSky() { super("CustomSky", "Кастомное небо", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/KillEffect.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class KillEffect extends Module {
    public static KillEffect INSTANCE;
    public ModeSetting type = add(new ModeSetting("Type", "Взрыв", "Взрыв", "Шахед", "Исчезновение", "Душа"));
    public NumberSetting size = add(new NumberSetting("Size", 1.0, 0.3, 3.0));
    public KillEffect() { super("KillEffect", "Эффект убийства", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/HitBubbles.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class HitBubbles extends Module {
    public static HitBubbles INSTANCE;
    public ModeSetting type = add(new ModeSetting("Type", "Пузыри", "Пузыри", "Кольцо", "Искры", "Волна"));
    public NumberSetting size = add(new NumberSetting("Size", 0.6, 0.2, 2.0));
    public HitBubbles() { super("HitBubbles", "Эффект при ударе", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/Meteors.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class Meteors extends Module {
    public static Meteors INSTANCE;
    public ModeSetting type = add(new ModeSetting("Type", "Огонь", "Огонь", "Лёд", "Душа"));
    public NumberSetting frequency = add(new NumberSetting("Frequency", 1.5, 0.2, 5.0));
    public Meteors() { super("Meteors", "Падающие метеориты", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/Wither.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class Wither extends Module {
    public static Wither INSTANCE;
    public ModeSetting weather = add(new ModeSetting("Weather", "Пепел", "Пепел", "Дождь", "Снег"));
    public NumberSetting density = add(new NumberSetting("Density", 100.0, 20.0, 400.0));
    public Wither() { super("Wither", "Кастомная погода", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/JumpCircle.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class JumpCircle extends Module {
    public static JumpCircle INSTANCE;
    public NumberSetting radius = add(new NumberSetting("Radius", 1.2, 0.5, 3.0));
    public NumberSetting duration = add(new NumberSetting("Duration", 600.0, 200.0, 2000.0));
    public JumpCircle() { super("JumpCircle", "Круг при прыжке", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/ViewModel.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class ViewModel extends Module {
    public static ViewModel INSTANCE;
    public NumberSetting rightX = add(new NumberSetting("RightX", 0.0, -1.0, 1.0));
    public NumberSetting rightY = add(new NumberSetting("RightY", 0.0, -1.0, 1.0));
    public NumberSetting scale = add(new NumberSetting("Scale", 1.0, 0.5, 1.5));
    public ViewModel() { super("ViewModel", "Позиция и масштаб рук", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/SwingAnimation.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class SwingAnimation extends Module {
    public static SwingAnimation INSTANCE;
    public ModeSetting type = add(new ModeSetting("Type", "Классика", "Классика", "Слеш", "Волна", "Круг"));
    public NumberSetting speed = add(new NumberSetting("Speed", 1.0, 0.5, 2.0));
    public SwingAnimation() { super("SwingAnimation", "Анимации удара", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/Zoom.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
import net.minecraft.client.MinecraftClient;
public class Zoom extends Module {
    public static Zoom INSTANCE;
    public NumberSetting zoom = add(new NumberSetting("Zoom", 4.0, 1.5, 10.0));
    private double oldFov = -1;
    public Zoom() { super("Zoom", "Приближение", Category.RENDER); INSTANCE = this; }
    @Override public void onEnable() {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.options != null) { oldFov = mc.options.getFov().getValue(); mc.options.getFov().setValue((int)(oldFov / zoom.getValue())); }
    }
    @Override public void onDisable() {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.options != null && oldFov > 0) mc.options.getFov().setValue((int) oldFov);
    }
}
'''
FILES["src/main/java/com/slimground/module/render/NoHurtCam.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import net.minecraft.client.MinecraftClient;
public class NoHurtCam extends Module {
    public static NoHurtCam INSTANCE;
    public NoHurtCam() { super("NoHurtCam", "Убирает тряску камеры", Category.RENDER); INSTANCE = this; }
    @Override public void onTick() {
        if (MinecraftClient.getInstance().player != null && isEnabled()) MinecraftClient.getInstance().player.hurtTime = 0;
    }
}
'''
FILES["src/main/java/com/slimground/module/render/Fullbright.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import net.minecraft.client.MinecraftClient;
public class Fullbright extends Module {
    public static Fullbright INSTANCE;
    public Fullbright() { super("Fullbright", "Ночное зрение", Category.RENDER); INSTANCE = this; }
    @Override public void onEnable() {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.options != null) mc.options.getGamma().setValue(10.0);
    }
    @Override public void onDisable() {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.options != null) mc.options.getGamma().setValue(1.0);
    }
}
'''
FILES["src/main/java/com/slimground/module/render/Tracers.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class Tracers extends Module {
    public static Tracers INSTANCE;
    public NumberSetting range = add(new NumberSetting("Range", 64.0, 8.0, 256.0));
    public Tracers() { super("Tracers", "Линии к игрокам", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/render/Animation.java"] = r'''package com.slimground.module.render;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
public class Animation extends Module {
    public static Animation INSTANCE;
    public ModeSetting screenType = add(new ModeSetting("ScreenAnim", "Слайд", "Слайд", "Fade", "Масштаб", "Bounce"));
    public NumberSetting screenSpeed = add(new NumberSetting("ScreenSpeed", 1.0, 0.3, 2.5));
    public BooleanSetting chunkFade = add(new BooleanSetting("ChunkFade", true));
    public Animation() { super("Animation", "Плавные анимации", Category.RENDER); INSTANCE = this; }
}
'''
FILES["src/main/java/com/slimground/module/pve/AutoEat.java"] = r'''package com.slimground.module.pve;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
import net.minecraft.client.MinecraftClient;
import net.minecraft.item.FoodComponent;
import net.minecraft.item.ItemStack;
import net.minecraft.util.Hand;
public class AutoEat extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public NumberSetting hungerThreshold = add(new NumberSetting("Hunger", 14.0, 1.0, 20.0));
    public AutoEat() { super("AutoEat", "Авто-еда", Category.PVE); }
    @Override public void onTick() {
        if (mc.player == null || !isEnabled()) return;
        if (mc.player.getHungerManager().getFoodLevel() > hungerThreshold.getValue()) return;
        if (mc.player.isUsingItem()) return;
        for (int i = 0; i < 9; i++) {
            ItemStack s = mc.player.getInventory().getStack(i);
            if (s.isEmpty() || !(s.getItem() instanceof net.minecraft.item.Item it)) continue;
            FoodComponent f = it.getFoodComponent();
            if (f == null) continue;
            mc.player.getInventory().selectedSlot = i;
            mc.interactionManager.interactItem(mc.player, Hand.MAIN_HAND);
            return;
        }
    }
}
'''
FILES["src/main/java/com/slimground/module/pve/AutoTotem.java"] = r'''package com.slimground.module.pve;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
import net.minecraft.client.MinecraftClient;
import net.minecraft.item.Items;
public class AutoTotem extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public NumberSetting health = add(new NumberSetting("Health", 10.0, 1.0, 20.0));
    public AutoTotem() { super("AutoTotem", "Авто-тотем", Category.PVE); }
    @Override public void onTick() {
        if (mc.player == null || !isEnabled()) return;
        if (mc.player.getMainHandStack().isOf(Items.TOTEM_OF_UNDYING)) return;
        for (int i = 9; i < 36; i++) if (mc.player.getInventory().getStack(i).isOf(Items.TOTEM_OF_UNDYING)) {
            mc.player.getInventory().selectedSlot = i;
            return;
        }
    }
}
'''
FILES["src/main/java/com/slimground/module/pve/AutoTool.java"] = r'''package com.slimground.module.pve;
import com.slimground.module.Category;
import com.slimground.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.item.ItemStack;
import net.minecraft.util.hit.BlockHitResult;
public class AutoTool extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public AutoTool() { super("AutoTool", "Лучший инструмент", Category.PVE); }
    @Override public void onTick() {
        if (mc.player == null || mc.world == null || !isEnabled()) return;
        if (!(mc.crosshairTarget instanceof BlockHitResult hit)) return;
        var st = mc.world.getBlockState(hit.getBlockPos());
        if (st.isAir()) return;
        int best = -1; float bs = 1f;
        for (int i = 0; i < 9; i++) {
            ItemStack s = mc.player.getInventory().getStack(i);
            if (s.isEmpty()) continue;
            float sp = s.getMiningSpeedMultiplier(st);
            if (sp > bs) { bs = sp; best = i; }
        }
        if (best != -1) mc.player.getInventory().selectedSlot = best;
    }
}
'''
FILES["src/main/java/com/slimground/module/pve/AutoRespawn.java"] = r'''package com.slimground.module.pve;
import com.slimground.module.Category;
import com.slimground.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.DeathScreen;
public class AutoRespawn extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public AutoRespawn() { super("AutoRespawn", "Авто-респавн", Category.PVE); }
    @Override public void onTick() {
        if (!isEnabled() || mc.player == null) return;
        if (mc.currentScreen instanceof DeathScreen) { mc.player.requestRespawn(); mc.setScreen(null); }
    }
}
'''
FILES["src/main/java/com/slimground/module/pve/AutoFish.java"] = r'''package com.slimground.module.pve;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.projectile.FishingBobberEntity;
import net.minecraft.item.Items;
import net.minecraft.util.Hand;
public class AutoFish extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public NumberSetting delay = add(new NumberSetting("Delay", 200.0, 50.0, 1000.0));
    private long last = 0;
    public AutoFish() { super("AutoFish", "Авто-рыбалка", Category.PVE); }
    @Override public void onTick() {
        if (mc.player == null || mc.world == null || !isEnabled()) return;
        if (!mc.player.getMainHandStack().isOf(Items.FISHING_ROD)) return;
        FishingBobberEntity b = mc.player.fishHook;
        long now = System.currentTimeMillis();
        if (b == null) {
            if (now - last >= delay.getValue()) { mc.interactionManager.interactItem(mc.player, Hand.MAIN_HAND); last = now; }
        } else if (b.getVelocity().lengthSquared() > 0.01) {
            mc.interactionManager.interactItem(mc.player, Hand.MAIN_HAND);
            last = now;
        }
    }
}
'''
FILES["src/main/java/com/slimground/module/misc/Optimized.java"] = r'''package com.slimground.module.misc;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
import net.minecraft.client.MinecraftClient;
public class Optimized extends Module {
    public static Optimized INSTANCE;
    public BooleanSetting fastGraphics = add(new BooleanSetting("FastGraphics", true));
    public BooleanSetting disableClouds = add(new BooleanSetting("NoClouds", true));
    public BooleanSetting disableFog = add(new BooleanSetting("NoFog", true));
    public BooleanSetting disableParticles = add(new BooleanSetting("NoParticles", true));
    public NumberSetting hudFpsLimit = add(new NumberSetting("HudFpsLimit", 60.0, 15.0, 120.0));
    public BooleanSetting lowFpsMode = add(new BooleanSetting("LowFpsMode", true));
    private final MinecraftClient mc = MinecraftClient.getInstance();
    private long lastHud = 0;
    public Optimized() { super("Optimized", "Гибкая оптимизация", Category.MISC); INSTANCE = this; }
    @Override public void onTick() {
        if (mc.options == null || !isEnabled()) return;
        if (fastGraphics.getValue()) mc.options.getGraphicsMode().setValue(net.minecraft.client.option.GraphicsMode.FAST);
        if (disableClouds.getValue()) mc.options.getCloudRenderMode().setValue(net.minecraft.client.option.CloudRenderMode.OFF);
        if (disableFog.getValue()) mc.options.getFogMode().setValue(net.minecraft.client.option.FogMode.OFF);
    }
    public boolean canRenderHud() {
        if (!isEnabled()) return true;
        long now = System.currentTimeMillis();
        if (now - lastHud < 1000.0 / hudFpsLimit.getValue()) return false;
        lastHud = now;
        return true;
    }
    public boolean isLowFps() {
        return isEnabled() && lowFpsMode.getValue() && mc.getCurrentFps() < 40;
    }
}
'''
FILES["src/main/java/com/slimground/module/misc/Configs.java"] = r'''package com.slimground.module.misc;
import com.slimground.module.Category;
import com.slimground.module.Module;
public class Configs extends Module {
    public static Configs INSTANCE;
    public Configs() { super("Configs", "Сохранение/удаление конфигов", Category.MISC); INSTANCE = this; }
}
'''
for path, content in FILES.items():
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("SlimGround files generated:", len(FILES))
