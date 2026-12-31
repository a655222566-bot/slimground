import os

def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

write("src/main/java/com/slimground/util/RenderUtil.java", r'''package com.slimground.util;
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
    public static int withAlpha(int rgb, int alpha) {
        return ((alpha & 255) << 24) | (rgb & 0xFFFFFF);
    }
    public static void roundRect(DrawContext ctx, int x, int y, int w, int h, int r, int color) {
        if (w <= 0 || h <= 0) return;
        if (r <= 0) { ctx.fill(x, y, x + w, y + h, color); return; }
        if (r > w / 2) r = w / 2;
        if (r > h / 2) r = h / 2;
        ctx.fill(x + r, y, x + w - r, y + h, color);
        ctx.fill(x, y + r, x + r, y + h - r, color);
        ctx.fill(x + w - r, y + r, x + w, y + h - r, color);
        for (int i = 0; i < r; i++) {
            int dx = (int) Math.sqrt(r * r - (r - i) * (r - i));
            int yy = y + i;
            if (yy < y + h / 2) {
                ctx.fill(x + r - dx, yy, x + r, yy + 1, color);
                ctx.fill(x + w - r, yy, x + w - r + dx, yy + 1, color);
            }
            int yb = y + h - 1 - i;
            if (yb >= y + h / 2) {
                ctx.fill(x + r - dx, yb, x + r, yb + 1, color);
                ctx.fill(x + w - r, yb, x + w - r + dx, yb + 1, color);
            }
        }
    }
    public static void card(DrawContext ctx, int x, int y, int w, int h, int r, int bg, int border) {
        roundRect(ctx, x - 1, y - 1, w + 2, h + 2, r + 1, border);
        roundRect(ctx, x, y, w, h, r, bg);
    }
    public static void glowCard(DrawContext ctx, int x, int y, int w, int h, int r, int bg, int accent) {
        roundRect(ctx, x - 3, y - 3, w + 6, h + 6, r + 2, (accent & 0x00FFFFFF) | 0x22000000);
        roundRect(ctx, x - 1, y - 1, w + 2, h + 2, r + 1, (accent & 0x00FFFFFF) | 0x55000000);
        roundRect(ctx, x, y, w, h, r, bg);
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
    public static void logo(DrawContext ctx, int x, int y, int s, int c1, int c2) {
        roundRect(ctx, x, y, s, s, s / 4, 0xFF140B28);
        roundRect(ctx, x - 1, y - 1, s + 2, s + 2, s / 4 + 1, 0x55AA66FF);
        int cx = x + s / 2, cy = y + s / 2;
        for (int i = 0; i < 3; i++) {
            int col = lerpColor(c1, c2, i / 2f);
            int w = (int)(s * (0.58 - i * 0.12));
            int h = Math.max(2, s / 12);
            roundRect(ctx, cx - w / 2, cy - s / 6 + i * (s / 6), w, h, h / 2, col);
        }
        ctx.fill(cx + s / 5, y + s / 8, cx + s / 5 + s / 9, y + s / 8 + s / 9, c2);
        ctx.fill(cx - s / 3, y + s - s / 4, cx - s / 3 + s / 10, y + s - s / 4 + s / 10, c1);
    }
}
''')

write("src/main/java/com/slimground/gui/Theme.java", r'''package com.slimground.gui;
public enum Theme {
    DARK("Dark", 0xE60A0A12, 0xD912121D, 0xFF1D1D2B, 0xFF2C2C42, 0xFF9B6BFF, 0xFFFFFFFF, 0xFF9696B0),
    SOULS("Souls", 0xE6071118, 0xD90C1820, 0xFF132630, 0xFF1E3D4A, 0xFF4FD1C5, 0xFFE8FFFF, 0xFF7FA7A7),
    GHOSTS("Ghosts", 0xE60C0C15, 0xD9131320, 0xFF1E1E30, 0xFF2D2D48, 0xFFB3A0FF, 0xFFF4F2FF, 0xFF9B9BB5),
    DIAMOND("Diamond", 0xE611110B, 0xD91A1A10, 0xFF262618, 0xFF3D3D26, 0xFFFFD166, 0xFFFFFBE6, 0xFFA8A88A);
    public final String display;
    public final int bg, panel, card, line, accent, text, sub;
    Theme(String display, int bg, int panel, int card, int line, int accent, int text, int sub) {
        this.display = display; this.bg = bg; this.panel = panel; this.card = card; this.line = line; this.accent = accent; this.text = text; this.sub = sub;
    }
    public static Theme current = DARK;
    public static void next() { current = values()[(current.ordinal() + 1) % values().length]; }
}
''')

write("src/main/java/com/slimground/gui/ClickGuiScreen.java", r'''package com.slimground.gui;
import com.slimground.config.ConfigManager;
import com.slimground.module.Category;
import com.slimground.module.Module;
import com.slimground.module.ModuleManager;
import com.slimground.module.setting.*;
import com.slimground.util.RenderUtil;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;
import java.util.List;
public class ClickGuiScreen extends Screen {
    private static final String[] TABS = {"Combat", "Movement", "Render", "PVE", "Misc", "Configs"};
    private int tab = 0;
    private boolean lmb = false, rmb = false, f6 = false;
    private static final int WIN_W = 430, WIN_H = 260, TAB_W = 96;
    public ClickGuiScreen() { super(Text.literal("SlimGround")); }
    @Override public void render(DrawContext ctx, int mx, int my, float delta) {
        Theme t = Theme.current;
        int wx = (this.width - WIN_W) / 2, wy = (this.height - WIN_H) / 2;
        RenderUtil.roundRect(ctx, wx - 4, wy - 4, WIN_W + 8, WIN_H + 8, 14, 0x66000000);
        RenderUtil.roundRect(ctx, wx, wy, WIN_W, WIN_H, 12, t.bg);
        RenderUtil.roundRect(ctx, wx, wy, TAB_W, WIN_H, 12, t.panel);
        RenderUtil.logo(ctx, wx + 10, wy + 10, 22, 0xFFAA66FF, 0xFF4FD1C5);
        ctx.drawText(this.textRenderer, "SlimGround", wx + 38, wy + 14, t.text, false);
        ctx.drawText(this.textRenderer, "v1.0", wx + 38, wy + 24, t.sub, false);
        int ty = wy + 44;
        for (int i = 0; i < TABS.length; i++) {
            boolean sel = i == tab;
            if (sel) RenderUtil.roundRect(ctx, wx + 6, ty - 2, TAB_W - 12, 20, 6, t.line);
            ctx.drawText(this.textRenderer, TABS[i], wx + 16, ty + 4, sel ? t.accent : t.text, false);
            ty += 24;
        }
        RenderUtil.roundRect(ctx, wx + TAB_W + 10, wy + 10, WIN_W - TAB_W - 20, 20, 8, t.card);
        ctx.drawText(this.textRenderer, "/ SlimGround / " + TABS[tab], wx + TAB_W + 18, wy + 16, t.sub, false);
        ctx.drawText(this.textRenderer, "Theme: " + t.display + " [F6]", wx + WIN_W - 118, wy + 16, t.accent, false);
        if (tab == TABS.length - 1) {
            renderConfigs(ctx, wx + TAB_W + 14, wy + 40, t);
        } else {
            Category c = Category.values()[Math.min(tab, Category.values().length - 1)];
            List<Module> mods = ModuleManager.getByCategory(c);
            int colW = (WIN_W - TAB_W - 34) / 2, sx = wx + TAB_W + 12, sy = wy + 38;
            for (int i = 0; i < mods.size() && i < 12; i++) {
                Module m = mods.get(i);
                int cx = sx + (i % 2) * (colW + 10), cy = sy + (i / 2) * 42;
                boolean hov = mx >= cx && mx <= cx + colW && my >= cy && my <= cy + 36;
                RenderUtil.card(ctx, cx, cy, colW, 36, 7, hov ? t.line : t.card, (t.accent & 0xFFFFFF) | 0x33000000);
                ctx.drawText(this.textRenderer, m.getName(), cx + 8, cy + 6, t.text, false);
                String d = m.getDescription();
                if (d.length() > 22) d = d.substring(0, 22);
                ctx.drawText(this.textRenderer, d, cx + 8, cy + 18, t.sub, false);
                int tx = cx + colW - 30, yy = cy + 8;
                RenderUtil.roundRect(ctx, tx, yy, 22, 11, 5, m.isEnabled() ? t.accent : t.line);
                RenderUtil.roundRect(ctx, tx + (m.isEnabled() ? 11 : 1), yy + 1, 10, 9, 4, 0xFFFFFFFF);
            }
        }
        boolean downL = GLFW.glfwGetMouseButton(this.client.getWindow().getHandle(), 0) == GLFW.GLFW_PRESS;
        boolean downR = GLFW.glfwGetMouseButton(this.client.getWindow().getHandle(), 1) == GLFW.GLFW_PRESS;
        boolean downF6 = GLFW.glfwGetKey(this.client.getWindow().getHandle(), GLFW.GLFW_KEY_F6) == GLFW.GLFW_PRESS;
        boolean downEsc = GLFW.glfwGetKey(this.client.getWindow().getHandle(), GLFW.GLFW_KEY_ESCAPE) == GLFW.GLFW_PRESS;
        if (downF6 && !f6) Theme.next();
        f6 = downF6;
        if (downEsc) { this.close(); return; }
        boolean clickL = downL && !lmb, clickR = downR && !rmb;
        lmb = downL; rmb = downR;
        if (clickL || clickR) {
            int ytab = wy + 44;
            for (int i = 0; i < TABS.length; i++) {
                if (mx >= wx && mx <= wx + TAB_W && my >= ytab - 2 && my <= ytab + 20) { tab = i; return; }
                ytab += 24;
            }
            if (tab == TABS.length - 1) {
                int x = wx + TAB_W + 14, y = wy + 56;
                if (my >= y && my <= y + 18) for (int i = 0; i < 3; i++) {
                    if (mx >= x + i * 70 && mx <= x + i * 70 + 64) {
                        if (i == 0) ConfigManager.save(ModuleManager.configName);
                        else if (i == 1) ConfigManager.load(ModuleManager.configName);
                        else ConfigManager.delete(ModuleManager.configName);
                        return;
                    }
                }
                return;
            }
            Category c = Category.values()[Math.min(tab, Category.values().length - 1)];
            List<Module> mods = ModuleManager.getByCategory(c);
            int colW = (WIN_W - TAB_W - 34) / 2, sx = wx + TAB_W + 12, sy = wy + 38;
            for (int i = 0; i < mods.size() && i < 12; i++) {
                Module m = mods.get(i);
                int cx = sx + (i % 2) * (colW + 10), cy = sy + (i / 2) * 42;
                if (mx >= cx && mx <= cx + colW && my >= cy && my <= cy + 36) {
                    if (clickL) m.toggle();
                    else if (!m.getSettings().isEmpty()) {
                        Setting<?> s = m.getSettings().get(0);
                        if (s instanceof BooleanSetting b) b.setValue(!b.getValue());
                        else if (s instanceof ModeSetting ms) ms.next();
                        else if (s instanceof NumberSetting ns) {
                            double v = ns.getValue() + 1;
                            if (v > ns.max) v = ns.min;
                            ns.setValue(v);
                        }
                    }
                    return;
                }
            }
        }
        super.render(ctx, mx, my, delta);
    }
    private void renderConfigs(DrawContext ctx, int x, int y, Theme t) {
        ctx.drawText(this.textRenderer, "Config: " + ModuleManager.configName, x, y, t.text, false);
        String[] acts = {"Save", "Load", "Delete"};
        for (int i = 0; i < 3; i++) {
            RenderUtil.roundRect(ctx, x + i * 70, y + 14, 64, 18, 5, t.line);
            ctx.drawText(this.textRenderer, acts[i], x + i * 70 + 14, y + 19, t.text, false);
        }
        int ly = y + 40;
        for (String c : ConfigManager.list()) {
            RenderUtil.roundRect(ctx, x, ly, 220, 18, 5, t.card);
            ctx.drawText(this.textRenderer, c, x + 8, ly + 5, t.text, false);
            ly += 22;
            if (ly > y + 170) break;
        }
    }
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
    private static final int ACCENT = 0xFF9B6BFF, PANEL = 0xD9161622, TEXT = 0xFFFFFFFF;
    private boolean lmb = false;
    public CustomMainMenuScreen() { super(Text.literal("SlimGround")); }
    @Override public void render(DrawContext ctx, int mx, int my, float delta) {
        int w = this.width, h = this.height;
        ctx.fillGradient(0, 0, w, h, 0xFF07060D, 0xFF18102E);
        RenderUtil.roundRect(ctx, w / 2 - 180, -80, 360, 220, 110, 0x229B6BFF);
        RenderUtil.roundRect(ctx, -60, h - 180, 260, 220, 110, 0x224FD1C5);
        GarlandRenderer.render(ctx, w);
        int logo = 72, lx = w / 2 - 36, ly = 62;
        RenderUtil.logo(ctx, lx, ly, logo, 0xFFAA66FF, 0xFF4FD1C5);
        RenderUtil.drawGradientText(ctx, SlimGround.NAME, w / 2 - 42, ly + logo + 10, 0xFFAA66FF, 0xFF4FD1C5);
        String nick = this.client != null ? this.client.getSession().getUsername() : "Player";
        RenderUtil.roundRect(ctx, w / 2 - 70, ly + logo + 28, 140, 18, 9, PANEL);
        ctx.drawText(this.textRenderer, "Welcome, " + nick, w / 2 - 55, ly + logo + 33, 0xFFB3A0FF, false);
        int bw = 210, bh = 22, cx = w / 2 - bw / 2, by = h / 2 - 6;
        String[] labels = {"Одиночная игра", "Мультиплеер", "Аккаунты"};
        for (int i = 0; i < labels.length; i++) {
            int y = by + i * 28;
            boolean hov = mx >= cx && mx <= cx + bw && my >= y && my <= y + bh;
            RenderUtil.card(ctx, cx, y, bw, bh, 8, hov ? 0xFF2A1D4D : PANEL, (ACCENT & 0xFFFFFF) | 0x33000000);
            ctx.drawText(this.textRenderer, labels[i], cx + bw / 2 - this.textRenderer.getWidth(labels[i]) / 2, y + 7, hov ? ACCENT : TEXT, false);
        }
        int oy = by + 3 * 28;
        int hw = (bw - 8) / 2;
        RenderUtil.card(ctx, cx, oy, hw, bh, 8, PANEL, (ACCENT & 0xFFFFFF) | 0x22000000);
        ctx.drawText(this.textRenderer, "Настройки", cx + 24, oy + 7, TEXT, false);
        RenderUtil.card(ctx, cx + hw + 8, oy, hw, bh, 8, PANEL, (ACCENT & 0xFFFFFF) | 0x22000000);
        ctx.drawText(this.textRenderer, "Выход", cx + hw + 44, oy + 7, TEXT, false);
        RenderUtil.card(ctx, w / 2 - 32, h - 44, 28, 24, 7, PANEL, (ACCENT & 0xFFFFFF) | 0x33000000);
        ctx.drawText(this.textRenderer, "CFG", w / 2 - 28, h - 36, ACCENT, false);
        RenderUtil.card(ctx, w / 2 + 4, h - 44, 28, 24, 7, PANEL, (ACCENT & 0xFFFFFF) | 0x33000000);
        ctx.drawText(this.textRenderer, "ACC", w / 2 + 8, h - 36, 0xFF4FD1C5, false);
        boolean down = GLFW.glfwGetMouseButton(this.client.getWindow().getHandle(), 0) == GLFW.GLFW_PRESS;
        if (down && !lmb) {
            for (int i = 0; i < 3; i++) {
                int y = by + i * 28;
                if (mx >= cx && mx <= cx + bw && my >= y && my <= y + bh) {
                    if (i == 0) this.client.setScreen(new SelectWorldScreen(this));
                    if (i == 1) this.client.setScreen(new MultiplayerScreen(this));
                    if (i == 2) this.client.setScreen(new AccountsScreen());
                }
            }
            if (my >= oy && my <= oy + bh) {
                if (mx >= cx && mx <= cx + hw) this.client.setScreen(new OptionsScreen(this, this.client.options));
                if (mx >= cx + hw + 8 && mx <= cx + bw) this.client.scheduleStop();
            }
            if (my >= h - 44 && my <= h - 20) {
                if (mx >= w / 2 - 32 && mx <= w / 2 - 4) this.client.setScreen(new ClickGuiScreen());
                if (mx >= w / 2 + 4 && mx <= w / 2 + 32) this.client.setScreen(new AccountsScreen());
            }
        }
        lmb = down;
        super.render(ctx, mx, my, delta);
    }
}
''')

print("DESIGN PART 1 APPLIED")
