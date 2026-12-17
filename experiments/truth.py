"""Independent test data only. Manual transcription of the two supplied images.

Expected targets come from the untouched course archives in references/. The lists
under assets/ belong to the operator and may be edited without changing the labels.
"""
from pathlib import Path
from math import isqrt
import re
from zipfile import ZipFile
import cv2 as cv

EXAMPLES = [
    """ELSBKQGBCN NGCHCERNBS DHDUUSRBSS MBHEBRMNEJ CAMERAROEN
    PERDTESIJL IRVRTFDSSS XUILGLDIRW EXICSBTVGP LFVRRENROC""".split(),
    """MQLEXVGIOCAH TOADICWPNOAQ UXNSCLYBGRZB SLIVFATGXNLS
    YOLSJVMKSECP NFWPSEZEORVU FFZFRKGVRXQL GLEXIPSDIADE
    CDNBSISREISN KDLJRJTYORGR IEDTZADWZPHE KREXMFILTERK""".split()
]


def printed():
    html = next(Path("references").glob("*.html")).read_text(encoding="utf-8")
    for svg in re.findall("<svg.*?</svg>",html,re.S):
        letters = "".join(re.findall(">([A-Z])</text>",svg))
        n = isqrt(len(letters))
        assert n*n == len(letters)
        yield [letters[i:i+n] for i in range(0,len(letters),n)]


def archived(archive,member):
    with ZipFile(Path("references")/archive) as files:
        return files.read(member).decode("utf-8-sig").split()


def present(rows,word):
    """Plain coordinate scan. Deliberately shares no code with words.search."""
    for r in range(len(rows)):
        for c in range(len(rows[0])):
            for dr,dc in ((0,1),(1,0),(1,1),(1,-1),(0,-1),(-1,0),(-1,-1),(-1,1)):
                i,j = r+dr*(len(word)-1),c+dc*(len(word)-1)
                if (0<=i<len(rows) and 0<=j<len(rows[0])
                        and all(rows[r+k*dr][c+k*dc]==ch for k,ch in enumerate(word))):
                    return True
    return False


def puzzles():
    """Yield identifier, sheet image, left/right position and answer key letters."""
    names = sorted(p.stem for p in Path("assets/word_lists/challenge").glob("*.txt"))
    for i,(name,grid) in enumerate(zip(names,printed())):
        yield name,f"assets/print/page{i//2+1}.png",i%2,grid


def cases():
    for i, suffix in enumerate(["png","jpg"]):
        name = f"example_{i+1}"
        words = archived("Examples.zip","words.txt")
        yield (name,cv.imread(f"assets/examples/{name}.{suffix}"),0,EXAMPLES[i],words,
               [w for w in words if not present(EXAMPLES[i],w)])
    for name,image,side,grid in puzzles():
        words = [w for kind in ("full","challenge")
                 for w in archived("Word_Search_Word_Lists_v2.zip",f"{kind}/{name}.txt")]
        words = list(dict.fromkeys(words))
        yield name,cv.imread(image),side,grid,words,[w for w in words if not present(grid,w)]
