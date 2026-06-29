from PIL import Image
for src, out in [("gtactw_jp_KRPOC__29883.png","band_krpoc.png"),
                 ("gtactw_jp_RULER__20313.png","band_ruler.png")]:
    im = Image.open(src).convert("RGB")
    w,h = im.size
    # dialogue band ~ y 350..368 in the 256x384 combined grab
    band = im.crop((0, 348, w, 372)).resize((w*5, 24*5), Image.NEAREST)
    band.save(out)
    print("wrote", out, im.size)
