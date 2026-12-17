"""Independent test data only. Manual transcription of the two supplied images."""
from pathlib import Path
from math import isqrt
import re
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


def cases():
    for i, suffix in enumerate(["png","jpg"]):
        name = f"example_{i+1}"
        yield name,cv.imread(f"assets/examples/{name}.{suffix}"),0,EXAMPLES[i],Path("words.txt").read_text().split(),["ROBOT"]
    challenges = sorted(Path("assets/word_lists/challenge").glob("*.txt"))
    for i, grid in enumerate(printed()):
        file = challenges[i]
        words = (file.parents[1]/"full"/file.name).read_text().split()
        absent = list(set(file.read_text().split())-set(words))
        yield file.stem,cv.imread(f"assets/print/page{i//2+1}.png"),i%2,grid,words+absent,absent