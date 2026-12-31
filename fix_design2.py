import os
def write(p, c):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: f.write(c)

write("src/main/java/com/slimground/util/FontUtil.java", r'''package com.slimground.util;
import com.slimground.SlimGround;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.text.Style;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
public class FontUtil {
    private static final Identifier FONT = Identifier.of("slimground", "inter");
    private static Boolean hasCustom = null;
    private static boolean custom() {
        if (hasCustom == null) {
            try {
                MinecraftClient mc = SlimGround.mc;
                hasCustom = mc != null && mc.getResourceManager().getResource(Identifier.of("slimground", "font/inter.json")).isPresent();
            } catch (Exception e) { hasCustom = false; }
        }
        return hasCustom;
    }
    public static int width(String s) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null) return 0;
        Text t = custom() ? Text.literal(s).setStyle(Style.EMPTY.withFont(FONT)) : Text.literal(s);
        return mc.textRenderer.getWidth(t);
    }
    public static void draw(DrawContext ctx, String s, int x, int y, int color) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null) return;
        Text t = custom() ? Text.literal(s).setStyle(Style.EMPTY.withFont(FONT)) : Text.literal(s);
        int soft = (color & 0x00FFFFFF) | 0x55000000;
        ctx.drawText(mc.textRenderer, t, x + 1, y + 1, soft, false);
        ctx.drawText(mc.textRenderer, t, x, y, color, false);
    }
    public static void drawCentered(DrawContext ctx, String s, int cx, int y, int color) {
        draw(ctx, s, cx - width(s) / 2, y, color);
    }
}
''')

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
        double nx = (cx / cz) * f / aspect, ny = (cy / cz) * f;
        return new int[]{(int)((nx * 0.5 + 0.5) * sw), (int)((0.5 - ny * 0.5) * sh)};
    }
    public static int lerpColor(int a, int b, float t) {
        int ar=(a>>16)&255, ag=(a>>8)&255, ab=a&255, br=(b>>16)&255, bg=(b>>8)&255, bb=b&255;
        int r=(int)(ar+(br-ar)*t), g=(int)(ag+(bg-ag)*t), bl=(int)(ab+(bb-ab)*t);
        return (r<<16)|(g<<8)|bl;
    }
    public static int clampX(int x, int w, int sw) { return Math.max(2, Math.min(x, sw - w - 2)); }
    public static int clampY(int y, int h, int sh) { return Math.max(2, Math.min(y, sh - h - 2)); }
    public static void roundRect(DrawContext ctx, int x, int y, int w, int h, int r, int color) {
        if (w <= 0 || h <= 0) return;
        if (r <= 0) { ctx.fill(x, y, x + w, y + h, color); return; }
        r = Math.min(r, Math.min(w / 2, h / 2));
        ctx.fill(x + r, y, x + w - r, y + h, color);
        ctx.fill(x, y + r, x + r, y + h - r, color);
        ctx.fill(x + w - r, y + r, x + w, y + h - r, color);
        for (int i = 0; i < r; i++) {
            int dx = (int) Math.sqrt(r * r - (r - i) * (r - i));
            ctx.fill(x + r - dx, y + i, x + r, y + i + 1, color);
            ctx.fill(x + w - r, y + i, x + w - r + dx, y + i + 1, color);
            ctx.fill(x + r - dx, y + h - 1 - i, x + r, y + h - i, color);
            ctx.fill(x + w - r, y + h - 1 - i, x + w - r + dx, y + h - i, color);
        }
    }
    public static void softCard(DrawContext ctx, int x, int y, int w, int h, int r, int bg, int accent) {
        roundRect(ctx, x - 3, y - 3, w + 6, h + 6, r + 2, (accent & 0xFFFFFF) | 0x22000000);
        roundRect(ctx, x - 1, y - 1, w + 2, h + 2, r + 1, (accent & 0xFFFFFF) | 0x55000000);
        roundRect(ctx, x, y, w, h, r, bg);
    }
    public static void logo(DrawContext ctx, int x, int y, int s, int c1, int c2) {
        roundRect(ctx, x, y, s, s, s / 4, 0xFF140B28);
        roundRect(ctx, x - 1, y - 1, s + 2, s + 2, s / 4 + 1, 0x55AA66FF);
        int cx = x + s / 2, cy = y + s / 2;
        for (int i = 0; i < 3; i++) {
            int col = lerpColor(c1, c2, i / 2f);
            int w = (int)(s * (0.58 - i * 0.12)), h = Math.max(2, s / 12);
            roundRect(ctx, cx - w / 2, cy - s / 6 + i * (s / 6), w, h, h / 2, col);
        }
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
''')
p = "src/main/java/com/slimground/util/RenderUtil.java"
if os.path.exists(p):
    s = open(p, encoding="utf-8").read()
    if "void card(" not in s:
        s = s.replace("public static void softCard(", """public static void card(DrawContext ctx, int x, int y, int w, int h, int r, int bg, int border) {
        roundRect(ctx, x - 1, y - 1, w + 2, h + 2, r + 1, border);
        roundRect(ctx, x, y, w, h, r, bg);
    }
    public static void softCard(""")
        open(p, "w", encoding="utf-8").write(s)

write("src/main/java/com/slimground/hud/HudManager.java", r'''package com.slimground.hud;
import com.slimground.SlimGround;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import java.util.ArrayList; import java.util.List;
public class HudManager {
    public static final List<HudElement> ELEMENTS = new ArrayList<>();
    public static void init() {
        ELEMENTS.clear();
        ELEMENTS.add(new TopHud());
        ELEMENTS.add(new Watermark());
        ELEMENTS.add(new EffectHud());
        ELEMENTS.add(new TargetHud());
        ELEMENTS.add(new ArmorHud());
        ELEMENTS.add(new KeybindHud());
    }
    public static void render(DrawContext ctx) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null || mc.getWindow() == null) return;
        int sw = mc.getWindow().getScaledWidth(), sh = mc.getWindow().getScaledHeight();
        for (HudElement e : ELEMENTS) if (e.enabled) e.render(ctx, sw, sh);
    }
}
''')

write("src/main/java/com/slimground/hud/HudElement.java", r'''package com.slimground.hud;
import net.minecraft.client.gui.DrawContext;
public abstract class HudElement {
    public String name; public boolean enabled = true;
    public HudElement(String name) { this.name = name; }
    public abstract void render(DrawContext ctx, int sw, int sh);
}
''')

write("src/main/java/com/slimground/hud/TopHud.java", r'''package com.slimground.hud;
import com.slimground.SlimGround;
import com.slimground.util.FontUtil;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
public class TopHud extends HudElement {
    public TopHud() { super("TopHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null || mc.player == null) return;
        int w = 230, h = 44;
        int x = RenderUtil.clampX(sw / 2 - w / 2, w, sw);
        int y = 6;
        RenderUtil.softCard(ctx, x, y, w, h, 10, 0xD912121D, 0xFFAA66FF);
        RenderUtil.logo(ctx, x + 6, y + 7, 30, 0xFFAA66FF, 0xFF4FD1C5);
        RenderUtil.drawGradientText(ctx, SlimGround.NAME, x + 42, y + 7, 0xFFAA66FF, 0xFF4FD1C5);
        FontUtil.draw(ctx, mc.getSession().getUsername(), x + 42, y + 20, 0xFFFFFFFF);
        int fps = mc.getCurrentFps();
        String stats = fps + " FPS | 0 CPS | 0 ms";
        FontUtil.draw(ctx, stats, x + 118, y + 20, 0xFF9696B0);
        RenderUtil.softCard(ctx, x + w - 28, y + 8, 20, 20, 6, 0xFF140B28, 0xFF4FD1C5);
        RenderUtil.logo(ctx, x + w - 24, y + 12, 12, 0xFF4FD1C5, 0xFFAA66FF);
    }
}
''')

write("src/main/java/com/slimground/hud/Watermark.java", r'''package com.slimground.hud;
import com.slimground.SlimGround;
import com.slimground.util.FontUtil;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
public class Watermark extends HudElement {
    public Watermark() { super("Watermark"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc; if (mc == null) return;
        int x = 8, y = 8, w = 130, h = 20;
        RenderUtil.softCard(ctx, x, y, w, h, 7, 0xD912121D, 0xFFAA66FF);
        FontUtil.draw(ctx, SlimGround.NAME + " 1.0", x + 8, y + 6, 0xFFAA66FF);
    }
}
''')

write("src/main/java/com/slimground/hud/EffectHud.java", r'''package com.slimground.hud;
import com.slimground.SlimGround;
import com.slimground.util.FontUtil;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.entity.effect.StatusEffectInstance;
public class EffectHud extends HudElement {
    public EffectHud() { super("EffectHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null || mc.player == null) return;
        var effects = mc.player.getStatusEffects();
        if (effects.isEmpty()) return;
        int x = 8, y = 34, w = 132;
        int count = Math.min(effects.size(), 6);
        int h = 18 + count * 16;
        if (y + h > sh - 10) {
            h = Math.max(18, sh - y - 12);
            count = Math.max(0, (h - 18) / 16);
        }
        RenderUtil.softCard(ctx, x, y, w, h, 8, 0xD912121D, 0xFF4FD1C5);
        FontUtil.draw(ctx, "Effects", x + 8, y + 6, 0xFF4FD1C5);
        int ly = y + 18, i = 0;
        for (StatusEffectInstance e : effects) {
            if (i >= count) break;
            String name = e.getEffectType().value().getName().getString();
            if (name.length() > 12) name = name.substring(0, 12);
            String time = " " + (e.getDuration() / 20) + "s";
            RenderUtil.roundRect(ctx, x + 6, ly, w - 12, 14, 4, 0x441E3D4A);
            FontUtil.draw(ctx, name + time, x + 10, ly + 4, 0xFFE8FFFF);
            ly += 16; i++;
        }
    }
}
''')

write("src/main/java/com/slimground/hud/TargetHud.java", r'''package com.slimground.hud;
import com.slimground.SlimGround;
import com.slimground.util.FontUtil;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.entity.LivingEntity;
public class TargetHud extends HudElement {
    public static LivingEntity target;
    public TargetHud() { super("TargetHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null || target == null || target.isDead() || mc.player == null) return;
        int w = 150, h = 40;
        int x = RenderUtil.clampX(sw / 2 - w / 2, w, sw);
        int y = RenderUtil.clampY(sh - 86, h, sh);
        RenderUtil.softCard(ctx, x, y, w, h, 9, 0xD912121D, 0xFF9B6BFF);
        RenderUtil.roundRect(ctx, x + 7, y + 7, 26, 26, 6, 0xFF2A1D4D);
        ctx.fill(x + 14, y + 14, x + 17, y + 17, 0xFF9B6BFF);
        ctx.fill(x + 23, y + 14, x + 26, y + 17, 0xFF9B6BFF);
        ctx.fill(x + 15, y + 22, x + 25, y + 24, 0xFF6C4AB6);
        String name = target.getName().getString();
        if (name.length() > 14) name = name.substring(0, 14);
        FontUtil.draw(ctx, name, x + 38, y + 7, 0xFFFFFFFF);
        float hp = Math.max(0, Math.min(1, target.getHealth() / target.getMaxHealth()));
        RenderUtil.roundRect(ctx, x + 38, y + 21, 102, 6, 3, 0xFF252538);
        RenderUtil.roundRect(ctx, x + 38, y + 21, (int)(102 * hp), 6, 3, 0xFF9B6BFF);
        String dist = String.format("%.1f m", mc.player.distanceTo(target));
        FontUtil.draw(ctx, dist, x + w - 44, y + 30, 0xFF9696B0);
    }
}
''')

write("src/main/java/com/slimground/hud/ArmorHud.java", r'''package com.slimground.hud;
import com.slimground.SlimGround;
import com.slimground.util.FontUtil;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.item.ItemStack;
import net.minecraft.entity.EquipmentSlot;
public class ArmorHud extends HudElement {
    public ArmorHud() { super("ArmorHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc;
        if (mc == null || mc.player == null) return;
        int w = 96, h = 48;
        int x = RenderUtil.clampX(sw - w - 8, w, sw);
        int y = RenderUtil.clampY(sh - 56, h, sh);
        RenderUtil.softCard(ctx, x, y, w, h, 8, 0xD912121D, 0xFF4FD1C5);
        FontUtil.draw(ctx, "Armor", x + 6, y + 5, 0xFF4FD1C5);
        EquipmentSlot[] slots = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
        int sx = x + 4;
        for (EquipmentSlot s : slots) {
            ItemStack st = mc.player.getEquippedStack(s);
            RenderUtil.roundRect(ctx, sx, y + 16, 20, 20, 4, 0x66303046);
            if (!st.isEmpty()) {
                ctx.drawItem(st, sx + 2, y + 18);
                int pct = st.getMaxDamage() > 0 ? (int)((st.getMaxDamage() - st.getDamage()) * 100f / st.getMaxDamage()) : 100;
                FontUtil.draw(ctx, pct + "%", sx + 1, y + 37, pct > 50 ? 0xFF7FE07F : 0xFFFF7070);
            }
            sx += 22;
        }
    }
}
''')

write("src/main/java/com/slimground/hud/KeybindHud.java", r'''package com.slimground.hud;
import com.slimground.SlimGround;
import com.slimground.module.Module;
import com.slimground.module.ModuleManager;
import com.slimground.util.FontUtil;
import com.slimground.util.RenderUtil;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import org.lwjgl.glfw.GLFW;
public class KeybindHud extends HudElement {
    public KeybindHud() { super("KeybindHud"); }
    @Override public void render(DrawContext ctx, int sw, int sh) {
        MinecraftClient mc = SlimGround.mc; if (mc == null) return;
        int w = 132, x = 8, y = 132;
        int count = 0;
        for (Module m : ModuleManager.getModules()) if (m.isEnabled() && m.getKeyBind() != -1 && count < 4) count++;
        if (count == 0) return;
        int h = 18 + count * 16;
        if (y + h > sh - 10) return;
        RenderUtil.softCard(ctx, x, y, w, h, 8, 0xD912121D, 0xFF9B6BFF);
        FontUtil.draw(ctx, "Binds", x + 8, y + 6, 0xFF9B6BFF);
        int ly = y + 18;
        for (Module m : ModuleManager.getModules()) {
            if (!m.isEnabled() || m.getKeyBind() == -1) continue;
            String key = GLFW.glfwGetKeyName(m.getKeyBind(), 0);
            if (key == null) key = "?";
            RenderUtil.roundRect(ctx, x + 6, ly, w - 12, 14, 4, 0x4430204A);
            FontUtil.draw(ctx, m.getName() + " [" + key.toUpperCase() + "]", x + 10, ly + 4, 0xFFFFFFFF);
            ly += 16;
            if (ly > y + h - 12) break;
        }
    }
}
''')

print("FONT + HUD FIX APPLIED")
