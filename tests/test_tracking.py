"""The solved puzzle belongs to the paper. Movement changes only the pose."""
import unittest
import cv2 as cv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from ar_wordsearch.engine import Engine
from ar_wordsearch.geometry import rectangle
from ar_wordsearch.preprocessing import gray
from ar_wordsearch.reader import matrix
from ar_wordsearch.tracker import Tracker
from ar_wordsearch.overlay import palette
from ar_wordsearch.view import FOOTER,MISSING,STATE_ROW,dashboard
from ar_wordsearch.source import load_words
from ar_wordsearch.detector import centred,detect,lattice
from experiments.motion import caption,clutter,measure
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


def sheet(font,seed,letters="BDEHNPRU",n=10):
    """An upright board using only letters of nearly the same size."""
    image = Image.new("L",(80*n+1,)*2,255)
    draw = ImageDraw.Draw(image)
    face = ImageFont.truetype(f"C:/Windows/Fonts/{font}.ttf",49)
    rng = np.random.default_rng(seed)
    for r,c in np.ndindex(n,n):
        draw.text((80*c+40,80*r+40),str(rng.choice(list(letters))),font=face,anchor="mm",fill=0)
    draw.rectangle((0,0,80*n,80*n),outline=0,width=7)
    return cv.resize(np.asarray(image),(512,512),interpolation=cv.INTER_AREA)


class Jumps(unittest.TestCase):
    def test_large_steps_do_not_slip_to_the_next_letter(self):
        # Pitch is 46 px. LK alone locks on to a neighbouring letter beyond half of it.
        for step in ([28,0],[46,0],[0,-40],[70,30]):
            with self.subTest(step=step):
                t = Tracker(gray(paper(pose())),pose())
                q = t.step(gray(paper(pose(offset=step))))
                self.assertIsNotNone(q,t.reason)
                self.assertLess(np.linalg.norm(q-pose(offset=step),axis=1).max(),2)

    def test_jump_with_scale_and_rotation(self):
        # The whole-page search alone picked a wrong letter here, two cells away.
        for seed in (88,401,7):
            start = gray(paper(pose(side=500),seed=seed))
            for change in (dict(side=470),dict(side=530),dict(side=500,angle=4),
                           dict(side=475,angle=-3),dict(side=475,offset=[45,20])):
                with self.subTest(seed=seed,**change):
                    t = Tracker(start,pose(side=500))
                    q = t.step(gray(paper(pose(**change),seed=seed)))
                    self.assertIsNotNone(q,t.reason)
                    self.assertLess(np.linalg.norm(q-pose(**change),axis=1).max(),4)

    def test_hand_arriving_during_movement(self):
        # One large flat shape appears at once and must not drag the pose along.
        for step in ([0,0],[12,-8],[46,0]):
            for side,tone in ((-1,(60,60,60)),(1,(110,150,200))):
                with self.subTest(step=step,side=side):
                    t = Tracker(gray(paper(pose())),pose())
                    q = pose(offset=step,side=470)
                    frame = paper(q)
                    centre = q.mean(0)+np.float32([side*110,60])
                    cv.ellipse(frame,tuple(map(int,centre)),(105,150),20,0,360,tone,-1)
                    found = t.step(gray(frame))
                    self.assertIsNotNone(found,t.reason)
                    self.assertLess(np.linalg.norm(found-q,axis=1).max(),4)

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


class Outline(unittest.TestCase):
    def test_caption_across_the_frame(self):
        # DroidCam burns white text into the image. Where a letter of it touches the
        # thin black frame, the contour gets a notch and stops being a quadrilateral.
        for x in (-340,-268,-224,-172,-128,-76,-4,44):
            with self.subTest(x=x):
                q = pose(offset=[x,0])
                frame = paper(q)
                caption(frame)
                grids = detect(frame)
                self.assertEqual([(g.rows,g.cols) for g in grids],[(10,10)])
                self.assertLess(np.linalg.norm(grids[0].q-q,axis=1).max(),4)

    def test_even_letter_sizes(self):
        # Monospaced capitals vary little in size, yet far more than printed dots.
        for font in ("consola","consolab","courbd"):
            for seed in range(4):
                with self.subTest(font=font,seed=seed):
                    self.assertEqual(lattice(sheet(font,seed))[:2],(10,10))

    def test_dots_are_not_letters(self):
        dots = np.full((801,801),255,np.uint8)
        for r,c in np.ndindex(10,10):
            cv.circle(dots,(80*c+40,80*r+40),18,0,-1)
        self.assertIsNone(lattice(cv.resize(dots,(512,512),interpolation=cv.INTER_AREA)))


class Display(unittest.TestCase):
    def test_outline_is_attached_to_the_paper(self):
        e,_ = solved()
        q = pose(offset=[40,-20])
        frame = paper(q)
        changed = np.any(e.process(frame)!=frame,axis=2)
        centre = q.mean(0)
        for a,b in zip(q,np.roll(q,-1,axis=0)):
            for t in (.2,.5,.8):
                x,y = np.int32((a+t*(b-a))*.995+centre*.005)
                self.assertTrue(changed[y-3:y+4,x-3:x+4].any(),(x,y))

    def test_word_list_survives_a_hidden_page(self):
        e,frame = solved()
        shown = dashboard(frame,e,20)
        out = e.process(BLANK)
        self.assertIsNone(e.overlay)
        np.testing.assert_array_equal(out,BLANK)
        e.process(BLANK)
        self.assertIn("solution kept",e.note)
        hidden = dashboard(frame,e,20)
        # Below the state line the bar keeps the found and missing words.
        np.testing.assert_array_equal(hidden[STATE_ROW:-FOOTER],shown[STATE_ROW:-FOOTER])


class Corners(unittest.TestCase):
    def test_a_wrong_corner_is_never_read(self):
        # Live session, 18 December: one corner was .75 cells off when a 16 x 16 page was
        # read. The frame line crossed the cells there and became the letters J and I.
        _,key = board(16,seed=401)
        q = pose()
        frame = paper(q,n=16)
        pitch = np.linalg.norm(q[1]-q[0])/16
        for corner in range(4):
            with self.subTest(corner=corner):
                e = Engine(WORDS)
                e.process(frame)
                self.assertEqual(e.state,"LOCK")
                wrong = e.grid.q.copy()
                wrong[corner] += .75*pitch*np.float32([0,1 if corner<2 else -1])
                e.grid.update(wrong)
                e.tracker = Tracker(gray(frame),wrong)
                for _ in range(16):
                    e.process(frame.copy())
                    if e.solution is not None and e.state=="TRACK":
                        break
                self.assertEqual(e.state,"TRACK",e.note)
                self.assertEqual(matrix(e.solution.cells),key)

    def test_centred_letters_confirm_the_corners(self):
        q = pose()
        frame = gray(paper(q,n=16))
        pitch = np.linalg.norm(q[1]-q[0])/16
        self.assertGreater(centred(frame,q,16,16),.9)
        for corner in range(4):
            wrong = q.copy()
            wrong[corner,1] += .75*pitch*(1 if corner<2 else -1)
            self.assertLess(centred(frame,wrong,16,16),.3)


class StatusBar(unittest.TestCase):
    """Assignment T5 page 5: the bar lies on the frame itself."""
    def setUp(self):
        self.e,self.frame = solved()
        # Symmetric content, so only mirrored text could change the bar.
        self.plain = np.full_like(self.frame,120)

    def bar(self,image):
        """Rows of the upper half of the display that differ from the plain video."""
        return np.flatnonzero(np.any(image[:len(image)//2]!=120,axis=(1,2)))

    def test_bar_lies_on_the_video_and_leaves_most_of_it_visible(self):
        shown = dashboard(self.plain,self.e,20)
        h,w = self.plain.shape[:2]
        self.assertAlmostEqual(shown.shape[1]/shown.shape[0],w/h,delta=.01)
        rows = self.bar(shown)
        self.assertGreater(len(rows),0)
        self.assertLess(rows.max(),.2*len(shown))

    def test_found_words_use_their_line_colours_and_missing_words_do_not(self):
        shown = dashboard(self.plain,self.e,20)[STATE_ROW:]
        def painted(color):
            return np.any(np.all(shown==color,axis=2))
        matches = self.e.solution.matches
        self.assertTrue(any(matches.values()))
        self.assertFalse(all(matches.values()))
        for word,color in palette(self.e.words).items():
            self.assertEqual(painted(color),bool(matches[word]),word)
        self.assertTrue(painted(MISSING))

    def test_state_and_rate_are_shown(self):
        first = dashboard(self.plain,self.e,20)[:STATE_ROW]
        self.assertTrue(np.any(first!=dashboard(self.plain,self.e,11)[:STATE_ROW]))
        self.e.state = "LOST"
        self.assertTrue(np.any(first!=dashboard(self.plain,self.e,20)[:STATE_ROW]))

    def test_time_of_every_stage_is_shown(self):
        # Assignment T1 page 3: the loop shows the rate and the time of each stage.
        self.e.times = dict(flow=8.2,verify=5.1)
        shown = dashboard(self.plain,self.e,20)
        self.assertTrue(np.any(shown[-FOOTER:]!=120))
        self.assertFalse(np.any(shown[-2*FOOTER:-FOOTER]!=120))
        for changed in (dict(flow=9.9,verify=5.1),dict(flow=8.2)):
            self.e.times = changed
            self.assertTrue(np.any(dashboard(self.plain,self.e,20)[-FOOTER:]!=shown[-FOOTER:]))

    def test_mirrored_video_keeps_readable_text(self):
        np.testing.assert_array_equal(dashboard(self.plain,self.e,20),
                                      dashboard(self.plain,self.e,20,True))
        self.plain[300:400,:40] = 0
        mirrored = dashboard(self.plain,self.e,20,True)
        middle = len(mirrored)//2
        self.assertEqual(mirrored[middle,-1].tolist(),[0,0,0])
        self.assertEqual(mirrored[middle,0].tolist(),[120]*3)

    def test_longest_supplied_list_fits(self):
        words = load_words("assets/word_lists/full/puzzle_d_quartz.txt")
        shown = dashboard(self.plain,Engine(words),20)
        self.assertLess(self.bar(shown).max(),.25*len(shown))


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

    def test_page_leaving_quickly(self):
        # The page is a smear while it leaves. Nothing may be drawn at a guessed pose.
        for seed in range(3):
            with self.subTest(seed=seed):
                self.assertEqual(measure("leave",seed=seed)["stale"],0)

    def test_replacement_sharing_many_letters(self):
        # The planted words of the 8 x 8 pages lie in the same rows. A third of the
        # cells agree, so the new page is neither clearly the same nor clearly another.
        # Weak evidence needs several sightings, so this takes longer than a clear change.
        row = measure("replace",seed=2)
        self.assertFalse(row["open_gap"],row)
        self.assertLessEqual(max(row["recovery_s"]),1.,row)
        self.assertEqual(row["stale"],0,row)


if __name__=="__main__":
    unittest.main()
