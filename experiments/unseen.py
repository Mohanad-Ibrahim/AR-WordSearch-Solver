"""Print material for the final physical session. The application never reads the key.

A new puzzle in a font that is outside the template bank (Trebuchet), plus a page of
ordinary text that must be rejected. Run python -m experiments.unseen to recreate it.
"""
from pathlib import Path
from string import ascii_uppercase as ABC
import numpy as np
from PIL import Image,ImageDraw,ImageFont

OUT = Path("assets/validation")
N = 13
WORDS = "ORANGE WINDOW LEVEL SILVER BRIDGE PLANET TIGER MARBLE CANDLE ZEBRA".split()
ABSENT = {"ZEBRA"}
PAGE = 1654,2339        # A4 at 200 dpi
TEXT = """The harbour was quiet in the early morning. A few boats moved slowly
along the wall and the first workers opened their shops. Nobody looked at
the old clock above the market, although it had stopped many years ago.

On the second day the weather changed. Clouds came from the north and the
streets became empty before noon. The children stayed inside and drew maps
of places they had never seen, with long rivers and very high mountains.

This page contains ordinary text. It has rows of letters, but no frame and
no regular columns, so the program has to answer that there is no grid."""


def puzzle(seed=1312):
    rng = np.random.default_rng(seed)
    cells = np.full((N,N),"")
    directions = [(a,b) for a in (-1,0,1) for b in (-1,0,1) if a or b]
    for i,word in enumerate(w for w in WORDS if w not in ABSENT):
        dr,dc = directions[i%8]
        while True:
            r,c = rng.integers(0,N,2)
            path = [(r+k*dr,c+k*dc) for k in range(len(word))]
            if all(0<=a<N and 0<=b<N and cells[a,b] in ("",ch) for (a,b),ch in zip(path,word)):
                break
        for position,ch in zip(path,word):
            cells[position] = ch
    empty = cells==""
    cells[empty] = rng.choice(list(ABC),empty.sum())
    return ["".join(row) for row in cells]


def font(name,size):
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}.ttf",size)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows = puzzle()
    page = Image.new("L",PAGE,255)
    draw = ImageDraw.Draw(page)
    side,x0,y0 = 100,(PAGE[0]-N*100)//2,420
    draw.text((PAGE[0]//2,220),"VALIDATION PUZZLE",font=font("trebucbd",60),anchor="mm",fill=0)
    for r,c in np.ndindex(N,N):
        draw.text((x0+side*c+side//2,y0+side*r+side//2),rows[r][c],font=font("trebuc",58),anchor="mm",fill=0)
    draw.rectangle((x0,y0,x0+side*N,y0+side*N),outline=0,width=7)
    for i,word in enumerate(WORDS):
        draw.text((x0+260*(i%5),y0+side*N+110+70*(i//5)),word,font=font("trebuc",40),fill=0)
    text = Image.new("L",PAGE,255)
    ImageDraw.Draw(text).multiline_text((170,300),TEXT,font=font("times",42),fill=0,spacing=26)
    page.save(OUT/"print.pdf",save_all=True,append_images=[text],resolution=200)
    page.save(OUT/"puzzle.png")
    text.save(OUT/"text_page.png")
    (OUT/"words.txt").write_text("\n".join(WORDS)+"\n",encoding="utf8")
    (OUT/"key.txt").write_text("\n".join(rows)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
