"""Live evidence is optional. Losing it must never stop the solver."""
import json
import os
import sys
import tempfile
import unittest
from contextlib import ExitStack,redirect_stderr,redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch
import cv2 as cv
import numpy as np
from ar_wordsearch import app
from experiments.synthetic import board,pose,scene


class Session(unittest.TestCase):
    def session(self,frames=40,command=None,images=None,options=(),**patches):
        """Run the real --live loop on a fake camera inside a throwaway directory."""
        frame = scene(board()[0],pose())
        home = os.getcwd()
        with ExitStack() as stack:
            folder = stack.enter_context(tempfile.TemporaryDirectory())
            stack.callback(os.chdir,home)
            os.chdir(folder)
            Path("words.txt").write_text("RIVER\nCLOUD\n")
            camera = stack.enter_context(patch.object(cv,"VideoCapture")).return_value
            camera.get.return_value = 30
            camera.getBackendName.return_value = "FAKE"
            self.read = 0

            def read():
                self.read += 1
                if command is not None and self.read==5:
                    path = next(Path("results/live_camera").iterdir())/"command.json"
                    path.write_text(command,encoding="utf8")
                if self.read>frames:
                    raise KeyboardInterrupt
                return True,frame if images is None else images(self.read)

            camera.read.side_effect = read
            stack.enter_context(patch.object(sys,"argv",
                ["ar_wordsearch","--source","0","--live","--headless","--words","words.txt",*options]))
            self.text = stack.enter_context(redirect_stdout(StringIO()))
            stack.enter_context(redirect_stderr(StringIO()))
            for target,effect in patches.values():
                stack.enter_context(patch(target,side_effect=effect))
            with self.assertRaises(KeyboardInterrupt):
                app.main()
            folder = next(Path("results/live_camera").iterdir())
            path = folder/"losses"/"losses.jsonl"
            self.losses = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
            self.images = {p.name:(cv.imread(str(p)),p.stat().st_size) for p in folder.glob("losses/*.jpg")}
            return [json.loads(line) for line in (folder/"frames.jsonl").read_text().splitlines()]


class LiveFailures(Session):
    def test_locked_summary(self):
        # Windows refuses to replace latest.json while another program reads it.
        rows = self.session(replace=("pathlib.Path.replace",PermissionError(5,"Access is denied")))
        self.assertEqual(len(rows),40)
        self.assertEqual(rows[-1]["state"],"TRACK")
        self.assertEqual(self.text.getvalue().count("Live evidence"),1)

    def test_failed_capture(self):
        rows = self.session(write=("ar_wordsearch.live.cv.imwrite",lambda *a:False))
        self.assertEqual(len(rows),40)

    def test_bad_commands(self):
        for command in ("[1,2]","{",'{"words":"assets/word_lists"}','{"phase":7}','{"words":7}'):
            with self.subTest(command=command):
                self.assertEqual(len(self.session(command=command)),40)


class LossRecords(Session):
    """What happened just before tracking was lost must be visible afterwards."""

    def setUp(self):
        self.page = scene(board()[0],pose())
        self.blank = np.full_like(self.page,180)

    def blink(self,period):
        """The page disappears for two frames in every period after the first 15 frames."""
        def image(k):
            frame = self.blank if k>15 and k%period<2 else self.page
            frame = frame.copy()
            frame[0,0] = k%251
            return frame
        return image

    def test_loss_and_recovery(self):
        rows = self.session(frames=50,images=self.blink(20))
        self.assertEqual(rows[-1]["state"],"TRACK")
        self.assertEqual(len(self.losses),2)
        event = self.losses[0]
        self.assertIn("points",event["reason"])
        self.assertIn("score",event["evidence"])
        self.assertEqual(event["frame"],20)
        self.assertEqual(event["recovered"]["frames"],2)
        self.assertEqual(event["recovered"]["how"],"found again")
        self.assertEqual([k["state"] for k in event["frames"]],["TRACK"]*3+["LOST"])
        image,_ = self.images[event["image"]]
        self.assertGreater(image.shape[1],3*image.shape[0])

    def test_disk_use_is_bounded(self):
        with patch("ar_wordsearch.live.LOSSES",3):
            self.session(frames=80,images=self.blink(8))
        self.assertGreater(len(self.losses),5)
        self.assertEqual(len(self.images),3)
        self.assertLess(max(size for _,size in self.images.values()),400_000)

    def test_images_are_optional(self):
        rows = self.session(frames=50,images=self.blink(20),options=["--no-loss-images"])
        self.assertEqual(len(self.losses),2)
        self.assertEqual(self.images,{})
        self.assertEqual(len(rows),50)

    def test_full_disk(self):
        rows = self.session(frames=50,images=self.blink(20),write=("ar_wordsearch.live.cv.imwrite",lambda *a:False))
        self.assertEqual(len(rows),50)
        self.assertEqual(rows[-1]["state"],"TRACK")


class RepeatedImages(Session):
    def test_panel_is_not_drawn_again(self):
        drawn = []
        original = app.dashboard
        page = scene(board()[0],pose())

        def image(k):
            # Every image arrives twice, as from DroidCam.
            frame = page.copy()
            frame[0,0] = k//2%251
            return frame
        rows = self.session(images=image,draw=("ar_wordsearch.app.dashboard",
                            lambda *a,**k:drawn.append(1) or original(*a,**k)))
        repeats = sum(r["repeated"] and r["state"]=="TRACK" for r in rows)
        self.assertGreater(repeats,10)
        self.assertLessEqual(len(drawn),len(rows)-repeats+1)


if __name__=="__main__":
    unittest.main()
