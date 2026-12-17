"""The solved puzzle belongs to the paper. Movement changes only the pose."""
import unittest
import cv2 as cv
import numpy as np
from ar_wordsearch.engine import Engine
from ar_wordsearch.geometry import rectangle
from ar_wordsearch.preprocessing import gray
from ar_wordsearch.reader import matrix
from ar_wordsearch.tracker import Tracker
from experiments.motion import clutter,measure
from experiments.synthetic import WORDS,board,pose

BLANK = np.full((720,1280,3),180,np.uint8)


def paper(q,seed=401,n=10):
    source,_ = board(n,seed=seed)
    H = cv.getPerspectiveTransform(rectangle(*source.shape[1::-1]),np.float32(q))
    frame = clutter()
    margin = np.float32([[-60,-60],[source.shape[1]+60,-60],
                         [source.shape[1]+60,source.shape[0]+60],[-60,source.shape[0]+60]])
    cv.fillConvexPoly(frame,np.int32(cv.perspectiveTransform(margin[None],H)[0]),(245,)*3)
    return cv.warpPerspective(source,H,(1280,720),dst=frame,borderMode=cv.BORDER_TRANSPARENT)


def solved(q=None):
    e = Engine(WORDS)
    frame = paper(pose() if q is None else q)
    for _ in range(6):
        e.process(frame)
    assert e.state=="TRACK",e.note
    return e,frame


class Jumps(unittest.TestCase):
    def test_large_steps_do_not_slip_to_the_next_letter(self):
        # Pitch is 46 px. LK alone locks on to a neighbouring letter beyond half of it.
        for step in ([28,0],[46,0],[0,-40],[70,30]):
            with self.subTest(step=step):
                t = Tracker(gray(paper(pose())),pose())
                q = t.step(gray(paper(pose(offset=step))))
                self.assertIsNotNone(q,t.reason)
                self.assertLess(np.linalg.norm(q-pose(offset=step),axis=1).max(),2)

    def test_rejection_is_explained(self):
        t = Tracker(gray(paper(pose())),pose())
        self.assertIsNone(t.step(gray(BLANK)))
        self.assertIn("points",t.reason)

    def test_corner_outside_the_image(self):
        e,_ = solved()
        for x in range(0,521,40):
            q = pose(offset=[x,0])
            out = e.process(paper(q))
            self.assertEqual(e.state,"TRACK",(x,e.note))
        self.assertGreater(q.max(),1279)
        self.assertLess(np.linalg.norm(e.grid.q-q,axis=1).max(),5)


class Persistence(unittest.TestCase):
    def test_recovers_without_reading_again(self):
        e,frame = solved()
        solution = e.solution
        for _ in range(20):
            np.testing.assert_array_equal(e.process(BLANK),BLANK)
            self.assertNotEqual(e.state,"TRACK")
        for q in (pose(angle=100,offset=[150,20]),pose(side=380,tilt=30)):
            moved = paper(q)
            out = e.process(moved)
            self.assertEqual(e.state,"TRACK")
            self.assertIs(e.solution,solution)
            self.assertTrue(np.any(out!=moved))
            self.assertLess(np.linalg.norm(e.grid.q-q,axis=1).max(),4)
            e.process(BLANK)

    def test_recovers_when_the_outline_is_broken(self):
        e,frame = solved()
        solution = e.solution
        e.process(BLANK)
        q = pose(angle=12,offset=[60,0])
        moved = paper(q)
        # A hand hides one corner, so no closed quadrilateral exists.
        cv.circle(moved,tuple(np.int32(q[0])),70,(95,130,185),-1)
        e.process(moved)
        self.assertEqual(e.state,"TRACK",e.note)
        self.assertIs(e.solution,solution)
        self.assertLess(np.linalg.norm(e.grid.q-q,axis=1).max(),5)

    def test_replacement_is_never_drawn_with_old_words(self):
        e,_ = solved()
        old = e.solution
        other = paper(pose(angle=8),seed=88)
        for _ in range(12):
            out = e.process(other)
            if e.solution is old:
                self.fail("old solution is active on a different puzzle")
            if e.state!="TRACK":
                np.testing.assert_array_equal(out,other)
        self.assertEqual(e.state,"TRACK")
        self.assertEqual(matrix(e.solution.cells),board(seed=88)[1])
        e.process(BLANK)
        e.process(paper(pose(offset=[40,0])))
        self.assertIs(e.solution,old)

    def test_reset_forgets(self):
        e,frame = solved()
        e.reset()
        e.process(frame)
        self.assertEqual(e.state,"LOCK")

    def test_loss_reason_is_reported(self):
        e,_ = solved()
        e.process(BLANK)
        self.assertEqual(e.state,"LOST")
        self.assertIn("points",e.reason)


class Sequences(unittest.TestCase):
    def test_moving_page(self):
        for name in ("pan_x","shake","combined"):
            with self.subTest(name=name):
                row = measure(name,seconds=5.)
                self.assertGreater(row["tracked"]/row["visible"],.95,row)
                self.assertEqual(row["stale"],0,row)


if __name__=="__main__":
    unittest.main()
