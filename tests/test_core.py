import unittest
from itertools import permutations
import numpy as np
import cv2 as cv
from ar_wordsearch.geometry import Grid,rectangle,cell_map,order,transform,DIRECTIONS
from ar_wordsearch.detector import lattice,period
from ar_wordsearch.reader import normalize,compare,decode,templates,BANK
from ar_wordsearch.solve import Solution,vote
from ar_wordsearch.words import search
from ar_wordsearch.overlay import layer,project
from experiments.synthetic import board


def letters(rows):
    g = Grid(rectangle(48*len(rows[0]),48*len(rows)),len(rows),len(rows[0]),48)
    cells = cell_map(g)
    for (r,c),cell in cells.items():
        cell.letter = rows[r][c]
        cell.top = ((cell.letter,.95),)
        cell.confidence = 1.
    return g,cells


class Geometry(unittest.TestCase):
    def test_order_and_inverse(self):
        q = np.float32([[65,10],[160,67],[110,160],[11,94]])
        for p in permutations(q):
            np.testing.assert_allclose(order(p),q)
        g = Grid(q,9,13,48)
        test = np.float32([[30,80],[55,96]])
        np.testing.assert_allclose(transform(transform(test,g.H),g.inverse),test,atol=.0001)
        self.assertEqual(g.rotated(1).size,(432,624))

    def test_neighbors(self):
        g,c = letters(["ONE","TWO","SIX"])
        self.assertEqual(len(c[1,1].neighbors),8)
        self.assertEqual(len(c[0,0].neighbors),3)
        self.assertEqual(c[0,0].rect,(0,0,48,48))
        np.testing.assert_allclose(c[2,2].camera,[120,120])

    def test_double_peaks(self):
        for n in range(8,17):
            profile = np.tile([0,0,1,2,0,2,1,0,0],n)
            self.assertEqual(period(profile)[0],n)
        patch = cv.resize(board(11,lines=True)[0],(512,512))
        self.assertEqual(lattice(cv.cvtColor(patch,cv.COLOR_BGR2GRAY))[:2],(11,11))


class Reader(unittest.TestCase):
    def test_normalization(self):
        im = np.zeros((60,60),np.uint8)
        im[8:48,26:34] = 255
        im[3,3] = 255
        glyph = normalize(im)
        self.assertEqual(cv.boundingRect(glyph),(12,3,4,22))
        np.testing.assert_array_equal(glyph,normalize(np.roll(im,4,axis=0)))

    def test_templates(self):
        glyphs = np.load(BANK)["glyphs"][0]
        self.assertGreaterEqual(len(templates()[0]),26*4)
        scores,raw = compare(glyphs)
        cells = decode(Grid(rectangle(260,10),1,26,10),scores,raw)
        self.assertEqual("".join(c.letter for c in cells.values()),"ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        for c in cells.values():
            self.assertEqual(len(set(dict(c.top))),3)
            self.assertGreater(c.raw,.99)

    def test_voting(self):
        a,b = np.array([[.9,.8]]),np.array([[.79,.9]])
        s,_,agreement = vote([(a,a),(b,b),(a,a)])
        self.assertEqual(s.argmax(),0)
        self.assertAlmostEqual(agreement,2/3)


class Search(unittest.TestCase):
    def test_directions(self):
        for dr,dc in DIRECTIONS:
            rows = np.full((5,5),"X")
            for i,ch in enumerate("CAT"):
                rows[2+i*dr,2+i*dc] = ch
            _,c = letters(rows)
            m = search(c,["CAT","DOG","TAC"])
            self.assertEqual(m["CAT"][0].direction,(dr,dc))
            self.assertFalse(m["DOG"])
            self.assertEqual(m["CAT"][0].end,m["TAC"][0].start)

    def test_overlap_palindrome(self):
        _,c = letters(["ABA","BXB","ABA"])
        self.assertEqual(len(search(c,["ABA"])["ABA"]),4)
        self.assertFalse(search(c,["ABAB"])["ABAB"])

    def test_conservative(self):
        _,c = letters(["COLD"])
        x = c[0,2]
        x.top = (("L",.82),("R",.81),("I",.56))
        self.assertFalse(search(c,["CORD"])["CORD"])
        x.confidence = .1
        self.assertTrue(search(c,["CORD"])["CORD"][0].uncertain)
        self.assertFalse(search(c,["COID"])["COID"])
        self.assertFalse(search(c,["CORD"],False)["CORD"])
        self.assertEqual(x.letter,"L")

    def test_layer_and_alpha(self):
        g,c = letters(["AAA","BBB","CCC"])
        overlay = layer(Solution(g,c,search(c,["BBB","ABC"]),0,False,1.))
        frame = np.full((144,144,3),200,np.uint8)
        output = project(frame,g,overlay)
        for i,j in [(72,72),(20,20),(72,24)]:
            p = overlay[i,j]
            expected = p[:3]+200*(1-p[3]/255.)
            np.testing.assert_allclose(output[i,j],expected,atol=1)
        self.assertGreater(overlay[72,72,3],129)
        np.testing.assert_array_equal(project(frame,g,overlay,np.full((3,3),255,np.uint8)),frame)