import os
import shutil
import subprocess
import textwrap
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import requests


def _font(size, bold=False):
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _product_image(product, uploads):
    value = product.image or ""
    if value and os.path.isfile(os.path.join(uploads, value)):
        try:
            return Image.open(os.path.join(uploads, value)).convert("RGB")
        except Exception:
            return None
    if value.startswith(("https://", "http://")):
        try:
            response = requests.get(value, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            response.raise_for_status()
            return Image.open(BytesIO(response.content)).convert("RGB")
        except Exception:
            pass
    return None


def _hex(value, fallback):
    try:
        value = value.lstrip("#")
        if len(value) == 6:
            return tuple(int(value[i:i+2], 16) for i in (0, 2, 4))
    except Exception:
        pass
    return fallback


def _gradient(size, top, bottom):
    base = Image.new("RGB", size, top)
    px = base.load()
    for y in range(size[1]):
        t = y / max(1, size[1] - 1)
        color = tuple(int(top[i] * (1-t) + bottom[i] * t) for i in range(3))
        for x in range(size[0]):
            px[x, y] = color
    return base


def _wrap(draw, text, font, max_width):
    words, lines, line = (text or "").split(), [], ""
    for word in words:
        trial = (line + " " + word).strip()
        if draw.textbbox((0, 0), trial, font=font)[2] <= max_width:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def make_video(product, campaign, uploads, videos, design=None):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception as exc:
            raise RuntimeError("No FFmpeg executable was found. Run: python -m pip install -r requirements.txt") from exc

    style = (campaign.style or "Product Showcase").lower()
    # Each style has its own composition, colour system, typography and copy treatment.
    themes = {
        "product showcase": {"bg": "#F7E9DD", "bottom": "#E9E5F5", "accent": "#A65375", "ink": "#30243C", "tag": "EDITOR'S PICK", "headline": "A closer look at something special", "cta": "DISCOVER IT TODAY", "layout": "showcase"},
        "promotional / discount": {"bg": "#FFE1A8", "bottom": "#FFB7A5", "accent": "#C23D35", "ink": "#54251F", "tag": "DON'T MISS THIS", "headline": "Your next favourite find", "cta": "SHOP THE COLLECTION", "layout": "promo"},
        "cinematic": {"bg": "#18283B", "bottom": "#49345D", "accent": "#E6B66F", "ink": "#FFF7E9", "tag": "THE FEATURE PRESENTATION", "headline": "Made to make an impression", "cta": "EXPERIENCE THE DIFFERENCE", "layout": "cinema"},
        "minimalist": {"bg": "#F6F5F0", "bottom": "#E9E8E1", "accent": "#65756A", "ink": "#242B27", "tag": "LESS, BUT BETTER", "headline": "Simply worth discovering", "cta": "EXPLORE THE DETAILS", "layout": "minimal"},
        "social reel": {"bg": "#B9E9E5", "bottom": "#F4C6D9", "accent": "#6548B8", "ink": "#282044", "tag": "TRENDING FIND", "headline": "Wait until you see this", "cta": "TAP TO FIND OUT MORE", "layout": "reel"},
    }
    theme = themes.get(style, themes["product showcase"])
    supplied = design or {}
    # Agent palette can refine the selected style without erasing its distinct layout.
    if supplied.get("palette") and len(supplied["palette"]) >= 3:
        theme["bg"] = supplied["palette"][0]
        theme["accent"] = supplied.get("accent") or supplied["palette"][1]
        theme["ink"] = supplied["palette"][2]
    bg = _hex(theme["bg"], (247, 233, 221))
    bottom = _hex(theme["bottom"], (233, 229, 245))
    accent = _hex(theme["accent"], (166, 83, 117))
    ink = _hex(theme["ink"], (48, 36, 60))
    white = (255, 255, 255)
    W, H = 720, 1280
    canvas = _gradient((W, H), bg, bottom)
    draw = ImageDraw.Draw(canvas)
    layout = theme["layout"]

    if layout == "promo":
        draw.ellipse((430, -150, 850, 270), fill=(255, 239, 188))
        draw.polygon([(0, 820), (720, 640), (720, 1280), (0, 1280)], fill=accent)
        draw.rounded_rectangle((35, 35, 685, 1245), radius=38, outline=white, width=5)
        product_box = (55, 300, 665, 850)
        title_y, desc_y = 900, 1010
    elif layout == "cinema":
        draw.ellipse((390, 150, 900, 660), outline=accent, width=5)
        draw.ellipse((-230, 650, 300, 1180), outline=white, width=3)
        draw.rounded_rectangle((28, 28, 692, 1252), radius=28, outline=accent, width=3)
        product_box = (65, 300, 655, 850)
        title_y, desc_y = 900, 1010
    elif layout == "minimal":
        draw.rectangle((0, 0, 720, 20), fill=accent)
        draw.line((58, 230, 662, 230), fill=accent, width=2)
        product_box = (70, 300, 650, 830)
        title_y, desc_y = 890, 1000
    elif layout == "reel":
        draw.ellipse((490, -120, 850, 240), fill=white)
        draw.ellipse((-150, 930, 180, 1260), fill=accent)
        draw.rounded_rectangle((28, 28, 692, 1252), radius=48, outline=accent, width=8)
        draw.rounded_rectangle((42, 42, 678, 1238), radius=38, outline=white, width=3)
        product_box = (65, 280, 655, 820)
        title_y, desc_y = 870, 990
    else:
        draw.ellipse((500, -100, 850, 250), fill=(255, 244, 222))
        draw.ellipse((-170, 900, 200, 1270), fill=(216, 240, 228))
        draw.rounded_rectangle((28, 28, 692, 1252), radius=34, outline=accent, width=4)
        product_box = (48, 270, 672, 830)
        title_y, desc_y = 880, 1000

    title_font = _font(43 if layout in ("promo", "reel") else 39, True)
    small_font = _font(17, True)
    draw.rounded_rectangle((55, 62, 430 if layout != "minimal" else 370, 112), radius=22, fill=accent)
    draw.text((76, 76), theme["tag"], font=small_font, fill=white if layout != "minimal" else (255, 255, 255))
    headline_font = _font(27 if layout == "cinema" else 25, True)
    draw.text((58, 145), theme["headline"], font=headline_font, fill=ink)

    # Distinct product presentation card; product art uses contain so it is never cropped.
    card_fill = (255, 255, 255) if layout != "cinema" else (36, 43, 62)
    draw.rounded_rectangle(product_box, radius=32, fill=card_fill)
    image = _product_image(product, uploads)
    if image:
        image.thumbnail((product_box[2]-100, product_box[3]-100))
        x = (W-image.width)//2
        y = product_box[1] + ((product_box[3]-product_box[1])-image.height)//2
        canvas.paste(image, (x, y))
        draw = ImageDraw.Draw(canvas)
    else:
        draw.text((W//2, (product_box[1]+product_box[3])//2), "PRODUCT SPOTLIGHT", font=_font(28, True), fill=accent, anchor="mm")

    name = product.title or "Featured product"
    name_lines = _wrap(draw, name, title_font, 600)[:2]
    y = title_y
    for line in name_lines:
        draw.text((58, y), line, font=title_font, fill=ink)
        y += 53
    description = (product.description or "A product selected from our catalogue.").strip()
    desc_font = _font(18)
    for line in _wrap(draw, description, desc_font, 590)[:2]:
        draw.text((60, desc_y), line, font=desc_font, fill=ink)
        desc_y += 29

    # Price is shown only when the catalogue supplied one; never invent a discount.
    if product.price:
        price_text = str(product.price).strip()
        draw.rounded_rectangle((58, 1080, 300, 1132), radius=18, fill=white)
        draw.text((78, 1094), price_text[:24], font=_font(22, True), fill=accent)
    cta_y = 1160 if not product.price else 1180
    draw.rounded_rectangle((55, cta_y, 665, cta_y+68), radius=23, fill=accent)
    draw.text((W//2, cta_y+34), theme["cta"], font=_font(21, True), fill=white, anchor="mm")

    os.makedirs(videos, exist_ok=True)
    png = os.path.join(videos, f"campaign_{campaign.id}_frame.png")
    mp4 = os.path.join(videos, f"campaign_{campaign.id}.mp4")
    canvas.save(png, quality=95)
    # A slightly different motion treatment per style.
    zoom = "min(zoom+0.0010,1.09)" if layout in ("cinema", "reel") else "min(zoom+0.00065,1.06)"
    vf = f"zoompan=z='{zoom}':d=192:s=720x1280:fps=24,format=yuv420p"
    try:
        subprocess.run([ffmpeg, "-y", "-loop", "1", "-i", png, "-t", "8", "-r", "24",
                        "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", mp4], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as exc:
        details = exc.stderr.decode("utf-8", errors="replace") if exc.stderr else str(exc)
        raise RuntimeError("FFmpeg could not render the MP4: " + details[-1800:]) from exc
    finally:
        if os.path.exists(png):
            os.remove(png)
    return os.path.basename(mp4)
