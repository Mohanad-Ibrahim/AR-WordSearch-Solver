"""Which puzzle, what covers it, and how poor is the view are three separate questions."""
import unittest
from unittest.mock import patch
import cv2 as cv
import numpy as np
from ar_wordsearch import engine
from ar_wordsearch.geometry import transform,rectangle
from ar_wordsearch.reader import matrix
from experiments.synthetic import board,pose
from tests.test_tracking import BLANK,paper,solved


def smear(frame,length,angle=0):
    """Motion blur along a straight line."""
    kernel = np.zeros((length,length),np.float32)
    c = length//2
    d = np.array([np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))])*c
    cv.line(kernel,tuple(map(int,np.rint(c-d))),tuple(map(int,np.rint(c+d))),1.,1)
    return cv.filter2D(frame,-1,kernel/kernel.sum())


def noisy(frame,seed):
    noise = np.random.default_rng(seed).normal(0,2,frame.shape)
    return np.uint8(np.clip(frame+noise,0,255))


def printed(q):
    """Corners on the centre of the frame line, 3 of 801 pixels inside its outer edge."""
    H = cv.getPerspectiveTransform(rectangle(801,801),np.float32(q))
    return transform([[3,3],[797,3],[797,797],[3,797]],H)


def hand(frame,q,share):
    """A large skin-coloured shape over the lower part of the page."""
    corners = transform([[0,1-share],[1,1-share],[1,1.4],[0,1.4]],
                        cv.getPerspectiveTransform(np.float32([[0,0],[1,0],[1,1],[0,1]]),np.float32(q)))
    out = frame.copy()
    cv.fillConvexPoly(out,np.int32(corners),(105,130,185))
    return out


class SamePuzzle(unittest.TestCase):
    """Reading again costs half a second and risks another answer."""
    def setUp(self):
        self.e,_ = solved()
        self.solution = self.e.solution
        self.read = patch.object(engine,"orient",wraps=engine.orient)
        self.orient = self.read.start()
        self.addCleanup(self.read.stop)

    def show(self,frames):
        for k,frame in enumerate(frames):
            self.e.process(noisy(frame,k))
        self.assertEqual(self.orient.call_count,0,"the letters were read again")
        self.assertIs(self.e.puzzle.solution,self.solution)

    def test_blur(self):
        for length in (9,17,25):
            for angle in (0,50):
                with self.subTest(length=length,angle=angle):
                    self.show([BLANK]+[smear(paper(pose(offset=[4*k,0])),length,angle) for k in range(10)])
                    self.show([paper(pose())]*3)
                    self.assertEqual(self.e.state,"TRACK",self.e.note)

    def test_hand_over_the_page(self):
        for share in (.35,.5,.65):
            with self.subTest(share=share):
                self.show([BLANK]+[hand(paper(pose(angle=k)),pose(angle=k),share) for k in range(10)])
                self.show([paper(pose())]*3)
                self.assertEqual(self.e.state,"TRACK",self.e.note)

    def test_one_sighting_of_another_page(self):
        # One frame is not enough to give up a solved puzzle.
        self.show([paper(pose()),paper(pose(),seed=88),paper(pose())])
        self.assertEqual(self.e.state,"TRACK",self.e.note)


class Alignment(unittest.TestCase):
    """Small errors are corrected. The neighbouring letter is never accepted."""
    def setUp(self):
        self.e,_ = solved()
        self.q = pose()
        self.cell = 46.

    def frames(self):
        page = paper(self.q)
        yield "sharp",page
        yield "soft",cv.GaussianBlur(page,(0,0),2)
        yield "moving",smear(page,11,20)

    def test_small_offset_is_corrected(self):
        for name,frame in self.frames():
            for step in ([0,0],[5,4],[-6,3],[4,-7]):
                with self.subTest(view=name,step=step):
                    q,view = self.e.puzzle.inspect(noisy(frame,1),self.q+np.float32(step))
                    self.assertEqual(view.verdict,"same",view.agreement)
                    self.assertLess(np.linalg.norm(q-printed(self.q),axis=1).max(),1.5)
                    self.assertEqual(view.covered.sum(),0)

    def test_next_letter_is_rejected(self):
        for name,frame in self.frames():
            for step in ([1,0],[0,1],[-1,0],[1,-1]):
                with self.subTest(view=name,step=step):
                    _,view = self.e.puzzle.inspect(noisy(frame,1),self.q+self.cell*np.float32(step))
                    self.assertNotEqual(view.verdict,"same",view.agreement)
                    self.assertLess(view.agreement,.4)

    def test_other_puzzles_are_rejected(self):
        for seed in (88,7,12):
            for name,frame in (("sharp",paper(self.q,seed=seed)),
                               ("soft",cv.GaussianBlur(paper(self.q,seed=seed),(0,0),2.5))):
                with self.subTest(view=name,seed=seed):
                    _,view = self.e.puzzle.inspect(noisy(frame,1),self.q)
                    self.assertNotEqual(view.verdict,"same",view.agreement)


class Covering(unittest.TestCase):
    def hidden(self,frame):
        e,_ = solved()
        for k in range(3):
            e.process(noisy(frame,k))
        self.assertEqual(e.state,"TRACK",e.note)
        cells = cv.resize(e.blocked,(10,10),interpolation=cv.INTER_AREA)>127
        return e,cells

    def test_shadow_covers_nothing(self):
        page = paper(pose())
        for softness in (1,6,25):
            with self.subTest(softness=softness):
                mask = np.zeros(page.shape[:2],np.float32)
                cv.fillConvexPoly(mask,np.int32([[600,100],[1000,60],[1100,700],[680,700]]),1.)
                shade = 1-.5*cv.GaussianBlur(mask,(0,0),softness)[:,:,None]
                _,cells = self.hidden(np.uint8(page*shade))
                self.assertEqual(cells.sum(),0)

    def test_blur_covers_nothing(self):
        page = paper(pose())
        for name,frame in (("soft",cv.GaussianBlur(page,(0,0),2)),("moving",smear(page,11,30))):
            with self.subTest(view=name):
                self.assertEqual(self.hidden(frame)[1].sum(),0)

    def test_objects_are_respected(self):
        page = paper(pose())
        for name,tone,width in (("finger",(105,130,185),60),("pen",(50,45,40),14),("white pen",(150,190,235),18)):
            with self.subTest(object=name):
                frame = page.copy()
                mask = np.zeros(page.shape[:2],np.uint8)
                for image,value in ((frame,tone),(mask,255)):
                    cv.line(image,(660,380),(900,719),value,width)
                e,_ = self.hidden(frame)
                out = e.process(noisy(frame,9))
                drawn = np.any(out!=noisy(frame,9),axis=2)
                drawn &= cv.erode(mask,np.ones((5,5),np.uint8))>0
                # The outline of the page may cross the object. The words may not.
                inside = np.zeros_like(mask)
                cv.fillConvexPoly(inside,np.int32(pose()*.96+pose().mean(0)*.04),255)
                self.assertEqual(int((drawn & (inside>0)).sum()),0)


class ReferenceImage(unittest.TestCase):
    """The first image is not always the best one."""
    def start(self):
        """Read a page that moves and is slightly out of focus."""
        e = engine.Engine(("RIVER","CLOUD"))
        for k in range(12):
            q = pose(offset=[3.*k,-2.*k])
            e.process(noisy(smear(cv.GaussianBlur(paper(q),(0,0),1.1),5,-34),k))
            if e.state=="TRACK":
                return e,q
        self.fail(e.note)

    def test_better_image_replaces_it(self):
        e,q = self.start()
        first = e.puzzle.quality
        for k in range(25):
            e.process(noisy(paper(q),100+k))
        self.assertEqual(e.state,"TRACK",e.note)
        self.assertGreater(e.updates,0)
        self.assertGreater(e.puzzle.quality,1.1*first)
        self.assertLess(np.linalg.norm(e.grid.q-printed(q),axis=1).max(),1.2)

    def test_letters_of_a_poor_first_image_are_corrected(self):
        # S looks like B in the moving first image. The sharp image must settle it.
        e,q = self.start()
        self.assertNotEqual(matrix(e.solution.cells),board(seed=401)[1])
        reads = e.reads
        for k in range(25):
            e.process(noisy(paper(q),100+k))
            self.assertEqual(e.state,"TRACK",e.note)
        self.assertEqual(matrix(e.solution.cells),board(seed=401)[1])
        self.assertEqual(e.reads,reads)

    def test_updates_do_not_drift(self):
        e,_ = self.start()
        for k in range(150):
            q = pose(side=430+30*np.sin(k/20),angle=12*np.sin(k/15),offset=[60*np.sin(k/25),0])
            e.process(noisy(paper(q),k))
            self.assertEqual(e.state,"TRACK",(k,e.note))
            if k>30:
                self.assertLess(np.linalg.norm(e.pose-printed(q),axis=1).max(),1.5,k)
        self.assertLess(e.updates,6)
        self.assertEqual(matrix(e.solution.cells),board(seed=401)[1])

    def test_covered_page_is_never_stored(self):
        e,q = self.start()
        frame = paper(q)
        cv.line(frame,(640,380),(800,719),(105,130,185),60)
        for k in range(25):
            e.process(noisy(frame,k))
        self.assertEqual(e.updates,0)


class Repeated(unittest.TestCase):
    """The driver returns the same phone image several times."""
    def test_tracking_returns_the_same_result(self):
        e,_ = solved()
        frame = paper(pose(offset=[9,0]))
        out = e.process(frame)
        for _ in range(3):
            self.assertIs(e.process(frame.copy()),out)
            self.assertNotIn("flow",e.times)

    def test_search_is_not_repeated(self):
        e,_ = solved()
        e.process(BLANK)
        count = e.detections
        e.process(BLANK.copy())
        self.assertEqual(e.detections,count)

    def test_the_callers_buffer_may_be_reused(self):
        e,_ = solved()
        frame = paper(pose())
        e.process(frame)
        frame[:] = BLANK
        np.testing.assert_array_equal(e.process(frame),BLANK)
        self.assertNotEqual(e.state,"TRACK")


if __name__=="__main__":
    unittest.main()
