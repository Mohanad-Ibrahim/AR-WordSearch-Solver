import unittest
from unittest.mock import patch
from contextlib import ExitStack,redirect_stdout
from io import StringIO
import sys
from ar_wordsearch import app
from experiments import snapshots
from pathlib import Path
import tempfile
import numpy as np
import cv2 as cv
from ar_wordsearch.engine import Engine
from ar_wordsearch.detector import detect
from ar_wordsearch.source import VideoSource,load_words
from ar_wordsearch.reader import matrix
from ar_wordsearch.words import search
from experiments.truth import archived,cases,present,puzzles
from experiments.synthetic import pose,scene,board,WORDS,occlude
from experiments.evaluate import blur


class Integration(unittest.TestCase):
    def test_supplied(self):
        for name,f,index,truth,words,absent in cases():
            with self.subTest(name=name):
                e = Engine(words)
                grids = detect(f)
                self.assertEqual(len(grids),1 if name.startswith("example") else 2)
                e.index = sorted(range(len(grids)),key=lambda i:grids[i].q[:,0].mean())[index]
                out = e.process(f,still=True)
                self.assertEqual((e.grid.rows,e.grid.cols),(len(truth),len(truth)))
                sol = e.solution
                self.assertFalse(sol.ambiguous)
                self.assertEqual(matrix(sol.cells),truth)
                self.assertEqual([w for w,m in sol.matches.items() if not m],absent)
                if name.startswith("example"):
                    key = next(Path("assets/examples").glob(name+"_solution.*"))
                    target = cv.imread(str(key))[:len(f)]
                else:
                    challenge = archived("Word_Search_Word_Lists_v2.zip",f"challenge/{name}.txt")
                    self.assertEqual([w for w,m in search(sol.cells,challenge).items() if not m],absent)
                for w,paths in sol.matches.items():
                    for m in paths:
                        self.assertFalse(m.uncertain)
                        self.assertEqual("".join(truth[r][c] for r,c in m.path),w)
                        for pos in m.path:
                            x,y = np.int32(sol.cells[pos].camera)
                            def changed(image):
                                diff = cv.absdiff(image[y-5:y+6,x-5:x+6],f[y-5:y+6,x-5:x+6])
                                return diff.max()>35
                            self.assertTrue(changed(out))
                            if name.startswith("example"):
                                self.assertTrue(changed(target))

    def test_reference_labels(self):
        # Pin the official negatives so a label bug cannot silently redefine them.
        absent = {name:missing for name,_,_,_,_,missing in cases()}
        self.assertEqual(absent,dict(example_1=["ROBOT"],example_2=["ROBOT"],
            puzzle_a_atlas=["VOLCANO"],puzzle_b_cedar=["DESERT"],puzzle_c_nova=["ASTEROID"],
            puzzle_d_quartz=["DATABASE"],puzzle_e_orion=["PENGUIN"],puzzle_f_harbor=["SUBMARINE"],
            puzzle_g_maple=["SCULPTURE"],puzzle_h_summit=["CIRCLE"]))
        self.assertEqual(sum(len(w) for _,_,_,_,w,_ in cases()),124)

    def test_operator_lists(self):
        # Whatever the operator writes in assets/word_lists, agree with the answer key.
        for name,image,side,truth in puzzles():
            frame = cv.imread(image)
            grids = detect(frame)
            for file in sorted(Path("assets/word_lists").glob("*/"+name+".txt")):
                with self.subTest(file=str(file)):
                    words = load_words(file)
                    e = Engine(words)
                    e.index = sorted(range(len(grids)),key=lambda i:grids[i].q[:,0].mean())[side]
                    e.process(frame,still=True)
                    found = [w for w,m in e.solution.matches.items() if m]
                    self.assertEqual(found,[w for w in words if present(truth,w)])

    def test_negative(self):
        a = np.full((720,1280,3),225,np.uint8)
        self.assertFalse(detect(a))
        cv.rectangle(a,(200,80),(900,660),(30,30,30),7)
        self.assertFalse(detect(a))
        for i in range(12):
            cv.putText(a,"ordinary lines of text on a page",(240,140+40*i),0,.8,(0,0,0),2)
        self.assertFalse(detect(a))
        cv.rectangle(a,(240,150),(720,555),(85,85,85),-1)
        self.assertFalse(detect(a))

    def test_rotation_and_lines(self):
        for n,angle in [(8,45),(12,120),(16,271)]:
            image,truth = board(n,seed=994+n,lines=True)
            q = pose(side=470,angle=angle)
            e = Engine(WORDS)
            e.process(scene(image,q),True)
            self.assertEqual(matrix(e.solution.cells),truth)
            self.assertLess(np.linalg.norm(e.grid.q-q,axis=1).max(),5)

    def test_tracking(self):
        frame = scene(board()[0],pose())
        e = Engine(WORDS)
        for state in ("LOCK","LOCK","READ","READ","TRACK"):
            e.process(frame)
            self.assertEqual(e.state,state)
        cache = e.overlay
        for kind in ("hand","finger","pen"):
            test,mask = occlude(frame,kind)
            out = e.process(test)
            self.assertEqual(e.state,"TRACK")
            self.assertIs(cache,e.overlay)
            self.assertTrue(np.any(test!=out))
            np.testing.assert_array_equal(out[mask>0],test[mask>0])
            e.process(frame)
        self.assertEqual(e.detections,1)
        other,truth = board(seed=88)
        replacement = scene(other,pose())
        np.testing.assert_array_equal(e.process(replacement),replacement)
        self.assertEqual(e.state,"LOST")
        for _ in range(6):
            e.process(replacement)
        self.assertEqual(matrix(e.solution.cells),truth)
        self.assertEqual(e.state,"TRACK")
        e.process(np.zeros_like(frame))
        self.assertEqual(e.state,"LOST")
        self.assertIsNone(e.overlay)

    def test_blur_gate(self):
        for angle in (0,45,90):
            f = blur(scene(board()[0],pose()),15,angle)
            e = Engine(WORDS)
            for _ in range(6):
                e.process(f)
                self.assertFalse(e.samples)

    def test_ui_events_and_snapshot_scoring(self):
        # Exercise the actual CLI loop without a desktop or physical camera.
        args = ["ar_wordsearch","--source","assets/print/page1.png","--words",
                "assets/word_lists/challenge/puzzle_a_atlas.txt"]
        with ExitStack() as stack:
            stack.enter_context(redirect_stdout(StringIO()))
            stack.enter_context(patch.object(sys,"argv",args))
            for fn in ("namedWindow","resizeWindow","imshow","destroyWindow","destroyAllWindows"):
                stack.enter_context(patch.object(cv,fn))
            stack.enter_context(patch.object(cv,"getWindowProperty",return_value=1))
            stack.enter_context(patch.object(cv,"waitKey",side_effect=list(map(ord,"dnsdrq"))))
            saved = stack.enter_context(patch.object(app,"save"))
            selected = []
            original = app.dashboard

            def monitor(out,e,*rest):
                selected.append(e.grid.rows)
                return original(out,e,*rest)

            stack.enter_context(patch.object(app,"dashboard",side_effect=monitor))
            app.main()
            self.assertEqual(selected,[12,12,8,8,8,12])
            self.assertEqual(saved.call_count,2)
            # Grade only the original file in memory. Never label this as a camera capture.
            stack.enter_context(patch.object(sys,"argv",["snapshots","puzzle_a_atlas",
                "assets/print/page1.png","--grid","2"]))
            table = stack.enter_context(patch.object(snapshots,"table"))
            snapshots.main()
            row = table.call_args.args[1][0]
            self.assertEqual((row["accuracy"],row["tp"],row["fp"]),(1.,8,0))

    def test_paused_video_and_release(self):
        f = scene(board()[0],pose())
        with ExitStack() as stack:
            stack.enter_context(patch.object(sys,"argv",["ar_wordsearch","--source","0"]))
            for fn in ("namedWindow","resizeWindow","imshow","destroyAllWindows"):
                stack.enter_context(patch.object(cv,fn))
            stack.enter_context(patch.object(cv,"getWindowProperty",return_value=1))
            stack.enter_context(patch.object(cv,"waitKey",side_effect=[32,-1,32,ord("q")]))
            camera = stack.enter_context(patch.object(cv,"VideoCapture")).return_value
            camera.read.return_value = (True,f)
            camera.get.return_value = 30
            app.main()
            self.assertEqual(camera.read.call_count,2)
            camera.release.assert_called_once()

    def test_inputs(self):
        with tempfile.TemporaryDirectory(dir=".") as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                VideoSource(d)
            file = root/"words.txt"
            file.write_text("A\nHELLO!\n")
            with self.assertRaises(ValueError):
                load_words(file)
            for name in ("b.png","a.png"):
                cv.imwrite(str(root/name),board()[0])
            with VideoSource(d) as stream:
                self.assertEqual([s for s,_ in stream],["a.png","b.png"])
