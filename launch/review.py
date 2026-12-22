from pathlib import Path

from PIL import Image, ImageDraw

d = Path("tmp/film")
for tag in ["portrait", "wide"]:
    files = sorted(d.glob(tag + "-*.jpg"), key=lambda p: float(p.stem.split("-")[1]))
    w, h, cols = (254, 452, 5) if tag == "portrait" else (458, 258, 3)
    sheet = Image.new(
        "RGB", (cols * w, ((len(files) + cols - 1) // cols) * (h + 17)), "#26313d"
    )
    for j, f in enumerate(files):
        a = Image.open(f).resize((w, h), Image.Resampling.LANCZOS)
        x = j % cols * w
        y = j // cols * (h + 17)
        sheet.paste(a, (x, y))
        ImageDraw.Draw(sheet).text((x + 4, y + h), f.stem, fill="#ffffff")
    if files:
        sheet.save(d / (tag + ".jpg"), quality=94)
