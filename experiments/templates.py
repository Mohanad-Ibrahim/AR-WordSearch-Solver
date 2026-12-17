"""Offline font rendering only. Runtime needs no font or PIL installation."""
from pathlib import Path
from string import ascii_uppercase
from PIL import Image, ImageFont, ImageDraw
import numpy as np
import cv2 as cv
from ar_wordsearch.reader import BANK, normalize

FONTS = "arial arialbd times timesbd cour courbd verdana verdanab calibri calibrib consola consolab segoeuib".split()


def render(name, size):
    font = ImageFont.truetype(str(Path("C:/Windows/Fonts")/(name+".ttf")),size)
    glyphs = []
    for ch in ascii_uppercase:
        img = Image.new("L",(size*2,size*2))
        ImageDraw.Draw(img).text((size,size),ch,255,font=font,anchor="mm")
        # Thin, antialiased diagonals can detach serif strokes at small sizes.
        for threshold in (120,90,60,30):
            mask = np.uint8(np.asarray(img)>threshold)*255
            if cv.connectedComponents(mask)[0]==2:
                break
        else:
            raise ValueError(f"Disconnected reference: {name} {size} {ch}")
        glyphs.append(normalize(mask))
    return glyphs


if __name__ == "__main__":
    variants = [(name,size) for name in FONTS for size in (26,64)]
    np.savez_compressed(BANK,glyphs=np.array([render(*v) for v in variants]),
                        variants=variants,alphabet=ascii_uppercase)
