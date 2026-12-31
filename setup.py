import json, os, urllib.request

def get_json(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SlimGround"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        print("API warn:", e)
        return None

# Авто-подбор точных версий под 1.21.11
yarn_data = get_json("https://meta.fabricmc.net/v2/versions/yarn/1.21.11")
loader_data = get_json("https://meta.fabricmc.net/v2/versions/loader")
fapi_data = get_json("https://api.modrinth.com/v2/project/fabric-api/version?game_versions=%5B%221.21.11%22%5D&loaders=%5B%22fabric%22%5D")

yarn = yarn_data[0]["version"] if yarn_data else "1.21.11+build.1"
loader = next((x["version"] for x in loader_data if x.get("stable")), "0.16.10") if loader_data else "0.16.10"
fapi = fapi_data[0]["version_number"] if fapi_data else "0.119.4+1.21.11"

with open("gradle.properties", "w", encoding="utf-8") as f:
    f.write(f"""org.gradle.jvmargs=-Xmx2G
minecraft_version=1.21.11
yarn_mappings={yarn}
loader_version={loader}
fabric_version={fapi}
mod_version=1.0.0
maven_group=com.slimground
archives_base_name=slimground
""")

FILES = {
"src/main/resources/slimground.mixins.json": r'''{
  "required": true,
  "package": "com.slimground.mixin",
  "compatibilityLevel": "JAVA_21",
  "client": ["TitleScreenMixin"],
  "injectors": { "defaultRequire": 0 }
}''',

"src/main/java/com/slimground/SlimGround.java": r'''package com.slimground;

import com.slimground.command.ChatCommandManager;
import com.slimground.config.ConfigManager;
import com.slimground.hud.HudManager;
import com.slimground.module.ModuleManager;
import com.slimground.module.misc.Optimized;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class SlimGround implements ClientModInitializer {
    public static final String NAME = "SlimGround";
    public static final String VERSION = "1.0.0";
    public static final Logger LOGGER = LoggerFactory.getLogger(NAME);
    public static MinecraftClient mc;
    private static KeyBinding openGui;

    @Override
    public void onInitializeClient() {
        mc = MinecraftClient.getInstance();
        ConfigManager.init();
        ModuleManager.init();
        ChatCommandManager.init();
        HudManager.init();
        ConfigManager.load();

        openGui = KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.slimground.gui", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_RIGHT_SHIFT, "category.slimground"));

        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (openGui.wasPressed()) client.setScreen(new com.slimground.gui.ClickGuiScreen());
            ModuleManager.onTick();
        });

        HudRenderCallback.EVENT.register((ctx, tickCounter) -> {
            if (Optimized.INSTANCE == null || Optimized.INSTANCE.canRenderHud()) {
                HudManager.render(ctx);
                ModuleManager.renderHud(ctx);
            }
        });
        LOGGER.info("{} {} loaded", NAME, VERSION);
    }
}''',

"src/main/java/com/slimground/module/Category.java": r'''package com.slimground.module;
public enum Category {
    COMBAT("Combat"), MOVEMENT("Movement"), RENDER("Render"), PVE("PVE"), MISC("Misc");
    public final String name;
    Category(String name){ this.name = name; }
}''',

"src/main/java/com/slimground/module/setting/Setting.java": r'''package com.slimground.module.setting;
public abstract class Setting<T> {
    private final String name; private T value; private final T def;
    public Setting(String name, T def){ this.name=name; this.value=def; this.def=def; }
    public String getName(){ return name; }
    public T getValue(){ return value; }
    public void setValue(T v){ this.value=v; }
    public void reset(){ this.value=def; }
}''',

"src/main/java/com/slimground/module/setting/BooleanSetting.java": r'''package com.slimground.module.setting;
public class BooleanSetting extends Setting<Boolean> {
    public BooleanSetting(String n, boolean d){ super(n, d); }
}''',

"src/main/java/com/slimground/module/setting/NumberSetting.java": r'''package com.slimground.module.setting;
public class NumberSetting extends Setting<Double> {
    public final double min, max;
    public NumberSetting(String n, double d, double min, double max){ super(n, d); this.min=min; this.max=max; }
}''',

"src/main/java/com/slimground/module/setting/ModeSetting.java": r'''package com.slimground.module.setting;
import java.util.Arrays; import java.util.List;
public class ModeSetting extends Setting<String> {
    public final List<String> modes;
    public ModeSetting(String n, String d, String... m){ super(n, d); this.modes=Arrays.asList(m); }
    public void next(){ int i=modes.indexOf(getValue()); setValue(modes.get((i+1)%modes.size())); }
}''',

"src/main/java/com/slimground/module/Module.java": r'''package com.slimground.module;
import com.slimground.module.setting.Setting;
import net.minecraft.client.gui.DrawContext;
import java.util.ArrayList; import java.util.List;
public abstract class Module {
    private final String name, desc; private final Category cat;
    private boolean enabled; private int keyBind = -1;
    private final List<Setting<?>> settings = new ArrayList<>();
    public Module(String n, String d, Category c){ name=n; desc=d; cat=c; }
    protected <T extends Setting<?>> T add(T s){ settings.add(s); return s; }
    public void toggle(){ setEnabled(!enabled); }
    public void setEnabled(boolean v){ if(enabled==v)return; enabled=v; if(v)onEnable(); else onDisable(); }
    public void onEnable(){} public void onDisable(){} public void onTick(){}
    public void renderHud(DrawContext ctx){}
    public String getName(){ return name; } public String getDescription(){ return desc; }
    public Category getCategory(){ return cat; } public boolean isEnabled(){ return enabled; }
    public int getKeyBind(){ return keyBind; } public void setKeyBind(int k){ keyBind=k; }
    public List<Setting<?>> getSettings(){ return settings; }
}''',

"src/main/java/com/slimground/module/ModuleManager.java": r'''package com.slimground.module;
import com.slimground.module.combat.*; import com.slimground.module.misc.*;
import com.slimground.module.movement.*; import com.slimground.module.pve.*;
import com.slimground.module.render.*;
import net.minecraft.client.gui.DrawContext;
import java.util.*;

public class ModuleManager {
    private static final List<Module> MODULES = new ArrayList<>();
    public static void init() {
        add(new KillAura()); add(new TriggerBot()); add(new Hitbox());
        add(new Speed()); add(new MoveFix()); add(new AirStuck()); add(new Sprint()); add(new NoSlow());
        add(new NoRender()); add(new ESP()); add(new TargetESP()); add(new Trails());
        add(new TrailParticles()); add(new Trajectories()); add(new CustomSky());
        add(new KillEffect()); add(new HitBubbles()); add(new Meteors()); add(new Wither());
        add(new JumpCircle()); add(new ViewModel()); add(new SwingAnimation());
        add(new Zoom()); add(new NoHurtCam()); add(new Fullbright()); add(new Tracers()); add(new Animation());
        add(new AutoEat()); add(new AutoTotem()); add(new AutoTool()); add(new AutoRespawn()); add(new AutoFish());
        add(new Optimized()); add(new Configs());
    }
    public static void add(Module m){ MODULES.add(m); }
    public static List<Module> getModules(){ return MODULES; }
    public static List<Module> getByCategory(Category c){ return MODULES.stream().filter(m -> m.getCategory()==c).toList(); }
    public static Module getByName(String n){ return MODULES.stream().filter(m -> m.getName().equalsIgnoreCase(n)).findFirst().orElse(null); }
    public static void onTick(){ for(Module m: MODULES) if(m.isEnabled()) try{ m.onTick(); }catch(Exception ignored){} }
    public static void renderHud(DrawContext ctx){ for(Module m: MODULES) if(m.isEnabled()) try{ m.renderHud(ctx); }catch(Exception ignored){} }
}''',

"src/main/java/com/slimground/config/ConfigManager.java": r'''package com.slimground.config;
import com.google.gson.*; import com.slimground.SlimGround; import com.slimground.module.Module;
import com.slimground.module.ModuleManager; import com.slimground.module.setting.*;
import net.fabricmc.loader.api.FabricLoader;
import java.nio.file.*; import java.util.*;

public class ConfigManager {
    private static final Path DIR = FabricLoader.getInstance().getConfigDir().resolve("slimground");
    private static final Path CONFIGS = DIR.resolve("configs");
    public static void init(){ try{ Files.createDirectories(CONFIGS); }catch(Exception e){} }
    public static void load(){ load("active"); }
    public static void save(){ save("active"); }
    public static void save(String name){
        try{
            Files.createDirectories(CONFIGS);
            JsonObject root = new JsonObject(); JsonObject mods = new JsonObject();
            for(Module m: ModuleManager.getModules()){
                JsonObject mo = new JsonObject(); mo.addProperty("enabled", m.isEnabled()); mo.addProperty("keybind", m.getKeyBind());
                JsonObject so = new JsonObject();
                for(Setting<?> s: m.getSettings()){
                    if(s instanceof BooleanSetting b) so.addProperty(s.getName(), b.getValue());
                    else if(s instanceof NumberSetting n) so.addProperty(s.getName(), n.getValue());
                    else if(s instanceof ModeSetting ms) so.addProperty(s.getName(), ms.getValue());
                }
                mo.add("settings", so); mods.add(m.getName(), mo);
            }
            root.add("modules", mods);
            Files.writeString(CONFIGS.resolve(name + ".json"), new GsonBuilder().setPrettyPrinting().create().toJson(root));
        }catch(Exception e){ SlimGround.LOGGER.error("cfg save", e); }
    }
    public static void load(String name){
        try{
            Path f = CONFIGS.resolve(name + ".json"); if(!Files.exists(f)) return;
            JsonObject root = JsonParser.parseString(Files.readString(f)).getAsJsonObject();
            JsonObject mods = root.getAsJsonObject("modules");
            for(Module m: ModuleManager.getModules()){
                if(!mods.has(m.getName())) continue;
                JsonObject mo = mods.getAsJsonObject(m.getName());
                if(mo.has("enabled")) m.setEnabled(mo.get("enabled").getAsBoolean());
                if(mo.has("keybind")) m.setKeyBind(mo.get("keybind").getAsInt());
                if(mo.has("settings")){
                    JsonObject so = mo.getAsJsonObject("settings");
                    for(Setting<?> s: m.getSettings()){
                        if(!so.has(s.getName())) continue;
                        JsonElement el = so.get(s.getName());
                        if(s instanceof BooleanSetting b) b.setValue(el.getAsBoolean());
                        else if(s instanceof NumberSetting n) n.setValue(el.getAsDouble());
                        else if(s instanceof ModeSetting ms) ms.setValue(el.getAsString());
                    }
                }
            }
        }catch(Exception e){ SlimGround.LOGGER.error("cfg load", e); }
    }
    public static void delete(String name){ try{ Files.deleteIfExists(CONFIGS.resolve(name + ".json")); }catch(Exception e){} }
    public static List<String> list(){
        List<String> out = new ArrayList<>();
        try{ if(Files.exists(CONFIGS)) try(DirectoryStream<Path> ds = Files.newDirectoryStream(CONFIGS, "*.json")){
            for(Path p: ds) out.add(p.getFileName().toString().replace(".json",""));
        }}catch(Exception e){}
        return out;
    }
}''',

"src/main/java/com/slimground/command/ChatCommandManager.java": r'''package com.slimground.command;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.slimground.config.ConfigManager; import com.slimground.module.Module; import com.slimground.module.ModuleManager;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;
import static net.minecraft.server.command.CommandManager.literal;

public class ChatCommandManager {
    public static void init(){
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, reg) -> {
            dispatcher.register(literal("bind").then(literal("reset").executes(c -> {
                for(Module m: ModuleManager.getModules()) m.setKeyBind(-1);
                c.getSource().sendFeedback(Text.literal("All binds cleared")); return 1;
            })).then(net.minecraft.command.argument.IdentifierArgumentType.identifier()... ));
        });
    }
}''',

"src/main/java/com/slimground/mixin/TitleScreenMixin.java": r'''package com.slimground.mixin;
import com.slimground.gui.CustomMainMenuScreen;
import net.minecraft.client.MinecraftClient; import net.minecraft.client.gui.screen.TitleScreen;
import org.spongepowered.asm.mixin.Mixin; import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(TitleScreen.class)
public class TitleScreenMixin {
    @Inject(method = "init", at = @At("HEAD"), cancellable = true, require = 0)
    private void onInit(CallbackInfo ci){
        MinecraftClient.getInstance().setScreen(new CustomMainMenuScreen());
        ci.cancel();
    }
}''',
}

# Write Java skeleton files (remaining written below cleanly)
for path, content in FILES.items():
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("Generated base files")
