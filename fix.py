import os

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

write("src/main/java/com/slimground/SlimGround.java", r'''package com.slimground;
import com.slimground.command.ChatCommandManager;
import com.slimground.config.ConfigManager;
import com.slimground.hud.HudManager;
import com.slimground.module.ModuleManager;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.client.MinecraftClient;
import org.lwjgl.glfw.GLFW;
public class SlimGround implements ClientModInitializer {
    public static final String NAME = "SlimGround";
    public static MinecraftClient mc;
    private boolean rshiftDown = false;
    @Override public void onInitializeClient() {
        mc = MinecraftClient.getInstance();
        ConfigManager.init(); ModuleManager.init(); ChatCommandManager.init(); HudManager.init(); ConfigManager.load();
        ClientTickEvents.END_CLIENT_TICK.register(c -> {
            if (c.getWindow() != null) {
                long h = c.getWindow().getHandle();
                boolean down = GLFW.glfwGetKey(h, GLFW.GLFW_KEY_RIGHT_SHIFT) == GLFW.GLFW_PRESS;
                if (down && !rshiftDown) c.setScreen(new com.slimground.gui.ClickGuiScreen());
                rshiftDown = down;
            }
            ModuleManager.onTick();
        });
        HudRenderCallback.EVENT.register((ctx, tick) -> {
            if (ModuleManager.optimized == null || ModuleManager.optimized.canRenderHud()) {
                HudManager.render(ctx);
                ModuleManager.renderHud(ctx);
            }
        });
    }
}
''')

write("src/main/java/com/slimground/module/pve/AutoEat.java", r'''package com.slimground.module.pve;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
import net.minecraft.client.MinecraftClient;
import net.minecraft.component.DataComponentTypes;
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
            if (s.isEmpty() || !s.contains(DataComponentTypes.FOOD)) continue;
            mc.player.getInventory().setSelectedSlot(i);
            mc.interactionManager.interactItem(mc.player, Hand.MAIN_HAND);
            return;
        }
    }
}
''')

write("src/main/java/com/slimground/module/pve/AutoTotem.java", r'''package com.slimground.module.pve;
import com.slimground.module.Category;
import com.slimground.module.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.item.Items;
public class AutoTotem extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public AutoTotem() { super("AutoTotem", "Авто-тотем", Category.PVE); }
    @Override public void onTick() {
        if (mc.player == null || !isEnabled()) return;
        if (mc.player.getMainHandStack().isOf(Items.TOTEM_OF_UNDYING)) return;
        for (int i = 9; i < 36; i++) if (mc.player.getInventory().getStack(i).isOf(Items.TOTEM_OF_UNDYING)) {
            mc.player.getInventory().setSelectedSlot(i);
            return;
        }
    }
}
''')

write("src/main/java/com/slimground/module/pve/AutoTool.java", r'''package com.slimground.module.pve;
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
        if (best != -1) mc.player.getInventory().setSelectedSlot(best);
    }
}
''')

write("src/main/java/com/slimground/module/movement/Speed.java", r'''package com.slimground.module.movement;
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
        if (mc.player.isOnGround() && mc.options.forwardKey.isPressed()) mc.player.jump();
    }
}
''')

write("src/main/java/com/slimground/module/combat/TriggerBot.java", r'''package com.slimground.module.combat;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.NumberSetting;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.LivingEntity;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.EntityHitResult;
public class TriggerBot extends Module {
    private final MinecraftClient mc = MinecraftClient.getInstance();
    public NumberSetting delay = add(new NumberSetting("Delay", 50.0, 0.0, 500.0));
    private long last = 0;
    public TriggerBot() { super("TriggerBot", "Атака при наведении", Category.COMBAT); }
    @Override public void onTick() {
        if (mc.player == null || mc.crosshairTarget == null) return;
        if (!(mc.crosshairTarget instanceof EntityHitResult hit)) return;
        if (!(hit.getEntity() instanceof LivingEntity le) || le == mc.player) return;
        long now = System.currentTimeMillis();
        if (now - last >= delay.getValue()) {
            last = now;
            mc.interactionManager.attackEntity(mc.player, le);
            mc.player.swingHand(Hand.MAIN_HAND);
        }
    }
}
''')

write("src/main/java/com/slimground/module/misc/Optimized.java", r'''package com.slimground.module.misc;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.setting.*;
import net.minecraft.client.MinecraftClient;
public class Optimized extends Module {
    public static Optimized INSTANCE;
    public BooleanSetting fastGraphics = add(new BooleanSetting("FastGraphics", true));
    public NumberSetting hudFpsLimit = add(new NumberSetting("HudFpsLimit", 60.0, 15.0, 120.0));
    public BooleanSetting lowFpsMode = add(new BooleanSetting("LowFpsMode", true));
    private final MinecraftClient mc = MinecraftClient.getInstance();
    private long lastHud = 0;
    public Optimized() { super("Optimized", "Гибкая оптимизация", Category.MISC); INSTANCE = this; }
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
''')

write("src/main/java/com/slimground/gui/AccountsScreen.java", r'''package com.slimground.gui;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;
import java.nio.file.*; import java.util.*;
public class AccountsScreen extends Screen {
    private final List<String> accounts = new ArrayList<>();
    public AccountsScreen() { super(Text.literal("Accounts")); try { Path f = FabricLoader.getInstance().getConfigDir().resolve("slimground/accounts.txt"); if (Files.exists(f)) for (String s : Files.readAllLines(f)) if (!s.isBlank()) accounts.add(s.trim()); } catch (Exception e) {} }
    @Override public void render(DrawContext ctx, int mx, int my, float delta) {
        int w = this.width, h = this.height;
        ctx.fillGradient(0, 0, w, h, 0xFF07070D, 0xFF1A1030);
        ctx.drawText(this.textRenderer, "Аккаунты", w / 2 - 30, 30, 0xFFAA66FF, false);
        int ly = 60;
        for (String a : accounts) { ctx.drawText(this.textRenderer, a, w / 2 - 90, ly, 0xFFFFFFFF, false); ly += 20; }
        super.render(ctx, mx, my, delta);
    }
}
''')

write("src/main/java/com/slimground/gui/ClickGuiScreen.java", r'''package com.slimground.gui;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.ModuleManager;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;
import java.util.List;
public class ClickGuiScreen extends Screen {
    private static final String[] TABS = {"Combat", "Movement", "Render", "PVE", "Misc"};
    private int tab = 0;
    private boolean lmb = false;
    private static final int WIN_W = 380, WIN_H = 220, TAB_W = 80;
    public ClickGuiScreen() { super(Text.literal("SlimGround")); }
    @Override public void render(DrawContext ctx, int mx, int my, float delta) {
        Theme t = Theme.current;
        int wx = (this.width - WIN_W) / 2, wy = (this.height - WIN_H) / 2;
        ctx.fill(wx, wy, wx + WIN_W, wy + WIN_H, t.bg);
        ctx.fill(wx, wy, wx + TAB_W, wy + WIN_H, t.panel);
        int ty = wy + 20;
        for (int i = 0; i < TABS.length; i++) {
            ctx.drawText(this.textRenderer, TABS[i], wx + 8, ty, i == tab ? t.accent : t.text, false);
            ty += 20;
        }
        Category c = Category.values()[Math.min(tab, Category.values().length - 1)];
        List<Module> mods = ModuleManager.getByCategory(c);
        int sy = wy + 16;
        for (Module m : mods) {
            ctx.drawText(this.textRenderer, m.getName() + (m.isEnabled() ? " [ON]" : ""), wx + TAB_W + 10, sy, m.isEnabled() ? t.accent : t.text, false);
            sy += 18;
        }
        boolean down = GLFW.glfwGetMouseButton(this.client.getWindow().getHandle(), 0) == GLFW.GLFW_PRESS;
        if (down && !lmb) {
            int myTab = wy + 20;
            for (int i = 0; i < TABS.length; i++) {
                if (mx >= wx && mx <= wx + TAB_W && my >= myTab - 4 && my <= myTab + 14) tab = i;
                myTab += 20;
            }
            int mySy = wy + 16;
            for (Module m : mods) {
                if (mx >= wx + TAB_W && mx <= wx + WIN_W && my >= mySy - 4 && my <= mySy + 14) m.toggle();
                mySy += 18;
            }
        }
        lmb = down;
        super.render(ctx, mx, my, delta);
    }
    @Override public boolean shouldCloseOnEsc() { return true; }
}
''')

write("src/main/java/com/slimground/gui/CustomMainMenuScreen.java", r'''package com.slimground.gui;
import com.slimground.SlimGround;
import com.slimground.util.RenderUtil;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.multiplayer.MultiplayerScreen;
import net.minecraft.client.gui.screen.option.OptionsScreen;
import net.minecraft.client.gui.screen.world.SelectWorldScreen;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;
public class CustomMainMenuScreen extends Screen {
    private static final int ACCENT = 0xFFAA66FF, PANEL = 0xCC16161F, TEXT = 0xFFFFFFFF;
    private boolean lmb = false;
    public CustomMainMenuScreen() { super(Text.literal("SlimGround")); }
    @Override public void render(DrawContext ctx, int mx, int my, float delta) {
        int w = this.width, h = this.height;
        ctx.fillGradient(0, 0, w, h, 0xFF07070D, 0xFF1A1030);
        GarlandRenderer.render(ctx, w);
        int logo = 64, lx = w / 2 - 32, ly = 44;
        ctx.fill(lx, ly, lx + logo, ly + logo, 0xFF1A0F2E);
        ctx.fill(lx + 12, ly + 12, lx + logo - 12, ly + logo - 12, ACCENT);
        RenderUtil.drawGradientText(ctx, SlimGround.NAME, w / 2 - 34, ly + logo + 10, 0xFFAA66FF, 0xFF4FD1C5);
        int bw = 170, bh = 24, cx = w / 2 - bw / 2, by = h / 2 - 10;
        String[] labels = {"Одиночная игра", "Мультиплеер", "Настройки"};
        for (int i = 0; i < 3; i++) {
            int y = by + i * 30;
            boolean hov = mx >= cx && mx <= cx + bw && my >= y && my <= y + bh;
            ctx.fill(cx, y, cx + bw, y + bh, hov ? 0xFF2A1A4A : PANEL);
            ctx.drawText(this.textRenderer, labels[i], cx + 12, y + 8, hov ? ACCENT : TEXT, false);
        }
        boolean down = GLFW.glfwGetMouseButton(this.client.getWindow().getHandle(), 0) == GLFW.GLFW_PRESS;
        if (down && !lmb) {
            for (int i = 0; i < 3; i++) {
                int y = by + i * 30;
                if (mx >= cx && mx <= cx + bw && my >= y && my <= y + bh) {
                    if (i == 0) this.client.setScreen(new SelectWorldScreen(this));
                    if (i == 1) this.client.setScreen(new MultiplayerScreen(this));
                    if (i == 2) this.client.setScreen(new OptionsScreen(this, this.client.options));
                }
            }
        }
        lmb = down;
        super.render(ctx, mx, my, delta);
    }
}
''')
print("ALL FIXES APPLIED")
