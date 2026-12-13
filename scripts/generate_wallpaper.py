import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1200

# 1. Base luminous pearl-ice gradient
grad = Image.new("RGBA", (2, 2))
grad.putpixel((0, 0), (244, 248, 252, 255))
grad.putpixel((1, 0), (233, 241, 248, 255))
grad.putpixel((0, 1), (226, 236, 245, 255))
grad.putpixel((1, 1), (214, 228, 240, 255))
base = grad.resize((W, H), Image.Resampling.BICUBIC)

def add_glass_wave(canvas, y_base, amp1, freq1, phase1, amp2, freq2, phase2, fill_rgba, rim_rgba, blur_radius=18):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    pts = []
    for x in range(0, W + 20, 20):
        y = (
            y_base
            + amp1 * math.sin(freq1 * (x / W) * 2 * math.pi + phase1)
            + amp2 * math.cos(freq2 * (x / W) * 2 * math.pi + phase2)
        )
        pts.append((x, y))
    poly = pts + [(W, H), (0, H)]
    draw.polygon(poly, fill=fill_rgba)
    if blur_radius > 0:
        layer = layer.filter(ImageFilter.GaussianBlur(blur_radius))
    canvas = Image.alpha_composite(canvas, layer)

    # Specular liquid glass edge highlight
    rim_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rim_draw = ImageDraw.Draw(rim_layer)
    rim_draw.line(pts, fill=rim_rgba, width=4)
    rim_layer = rim_layer.filter(ImageFilter.GaussianBlur(2))
    return Image.alpha_composite(canvas, rim_layer)

# 2. Layered Liquid Glass Waves
base = add_glass_wave(base, 420, 110, 1.1, 0.4, 45, 2.3, 1.1, (190, 214, 236, 115), (255, 255, 255, 210), 22)
base = add_glass_wave(base, 580, 135, 0.9, 1.8, 55, 2.0, 0.3, (165, 204, 228, 125), (255, 255, 255, 230), 14)
base = add_glass_wave(base, 740, 120, 1.2, 3.1, 50, 2.5, 2.0, (206, 204, 238, 105), (255, 255, 255, 220), 16)
base = add_glass_wave(base, 900, 95, 1.0, 4.4, 35, 1.8, 1.2, (242, 247, 252, 165), (255, 255, 255, 240), 10)

# Save clean wallpaper
clean_path = "assets/wallpapers/loka-liquid-glass.png"
base.convert("RGB").save(clean_path, "PNG")

# 3. Create branded wallpaper with Loka OS Liquid Glass logo & typography
branded = base.copy()
logo = Image.open("assets/branding/logo/loka-logo-256.png").convert("RGBA")
branded.alpha_composite(logo, (210, 460))

draw = ImageDraw.Draw(branded)
try:
    font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
    font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
except Exception:
    font_title = ImageFont.load_default()
    font_sub = ImageFont.load_default()

draw.text((495, 520), "Loka OS", fill=(54, 78, 98, 245), font=font_title)
draw.text((498, 608), "Noble Edition  •  Kelompok 5 PA2", fill=(86, 112, 134, 230), font=font_sub)

branded_path = "assets/wallpapers/loka-liquid-glass-branded.png"
branded.convert("RGB").save(branded_path, "PNG")
print("Wallpapers generated successfully.")
