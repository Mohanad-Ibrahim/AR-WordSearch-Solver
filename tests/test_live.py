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
from ar_wordsearch import app
from experiments.synthetic import board,pose,scene


class LiveFailures(unittest.TestCase):
    def session(self,frames=40,command=None,**patches):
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
                return True,frame

            camera.read.side_effect = read
            stack.enter_context(patch.object(sys,"argv",
                ["ar_wordsearch","--source","0","--live","--headless","--words","words.txt"]))
            self.text = stack.enter_context(redirect_stdout(StringIO()))
            stack.enter_context(redirect_stderr(StringIO()))
            for target,effect in patches.values():
                stack.enter_context(patch(target,side_effect=effect))
            with self.assertRaises(KeyboardInterrupt):
                app.main()
            log = next(Path("results/live_camera").iterdir())/"frames.jsonl"
            return [json.loads(line) for line in log.read_text().splitlines()]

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


if __name__=="__main__":
    unittest.main()
