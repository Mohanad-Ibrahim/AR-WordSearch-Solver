"""Every course reference must point at a real notebook section and cell.

The notebooks are course material and are not part of the repository. Without them the
checks are skipped.
"""
import ast
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = {p.name:p for p in (ROOT/"lectures").rglob("*.ipynb") if not p.name.startswith("._")}
LABELS = {"Lecture 1":"lecture1_computer_vision.ipynb",
          "Lab 2":"CV_Lab2_3_Filtering_and_Morphological_Operations.ipynb",
          "Lab 4":"CV_Lab4_Skeleton_and_Frequency_Filters.ipynb",
          "Lab 5":"CV_Lab5_Interpolation_Pyramids_Contours_and_Hough.ipynb",
          "Lab 6":"CV_Lab6_Feature_Detection_and_Matching.ipynb",
          "Lab 7":"CV_Lab7_Segmentation_Background_Subtraction_and_Motion.ipynb"}
# OpenCV names such as warpPerspective, MORPH_CLOSE, ORB_create or Sobel.
NAME = re.compile(r"\b(?:[a-z]+\d?[A-Z]\w*|[A-Z]{2,}_\w+|BFMatcher|GaussianBlur|VideoCapture|Sobel)\b")


def cells(name):
    data = json.loads(NOTEBOOKS[name].read_text(encoding="utf8"))
    return ["".join(c["source"]) for c in data["cells"]]


def source_references():
    """(where, notebook, sections, cells, text) from the comments of the package."""
    for path in sorted((ROOT/"ar_wordsearch").glob("*.py")):
        book = None
        for number,line in enumerate(path.read_text(encoding="utf8").splitlines(),1):
            if m := re.match(r"# (Lecture \d|Lab \d), (\S+\.ipynb)$",line):
                book = m.groups()
            elif m := re.match(r"#   section (.+?), cells? ([\d/]+): (.+)$",line):
                yield f"{path.name}:{number}",book,m[1],m[2],m[3]


def table_references():
    """The same from the rows of docs/LECTURE_TRACEABILITY.md."""
    text = (ROOT/"docs/LECTURE_TRACEABILITY.md").read_text(encoding="utf8")
    for number,line in enumerate(text.splitlines(),1):
        for label,section,where,use in re.findall(r"(Lecture \d|Lab \d) §([\d. and]+?), cells? ([\d/]+) \((.+?)\)",line):
            yield f"LECTURE_TRACEABILITY.md:{number}",(label,LABELS[label]),section,where,use


@unittest.skipUnless(NOTEBOOKS,"course notebooks are not on this machine")
class CourseReferences(unittest.TestCase):
    def check(self,references):
        count = 0
        for where,(label,name),sections,numbers,use in references:
            with self.subTest(where=where,use=use):
                self.assertEqual(LABELS[label],name)
                text = cells(name)
                cited = [int(n) for n in numbers.split("/")]
                content = "\n".join(text[n] for n in cited)
                for wanted in NAME.findall(use):
                    self.assertIn(wanted,content)
                for section in sections.split(" and "):
                    # The last heading with this kind of number before the cell.
                    pattern = (rf"^#+ .*?(?<![\d.]){re.escape(section)}\b" if "." in section
                               else rf"^#+ (?:Section )?{section}[.:]")
                    heading = [i for i,t in enumerate(text) if re.search(pattern,t,re.M)]
                    self.assertTrue(heading,f"section {section}")
                    self.assertTrue(any(i<=max(cited) for i in heading))
                    following = [i for i,t in enumerate(text) if i>heading[0]
                                 and re.search(r"^#+ (?:Section )?\d+(?:\.\d+)?[.: ]",t,re.M)
                                 and not re.search(rf"^#+ {re.escape(section)}\.",t,re.M)]
                    self.assertTrue(any(heading[0]<=n<min(following,default=len(text)) for n in cited),
                                    f"section {section} does not contain cells {numbers}")
            count += 1
        return count

    def test_comments_in_the_source(self):
        self.assertGreater(self.check(source_references()),40)

    def test_traceability_table(self):
        self.assertGreater(self.check(table_references()),30)


class Coverage(unittest.TestCase):
    def test_documented_functions_exist(self):
        names = set()
        for path in (ROOT/"ar_wordsearch").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
                if isinstance(node,ast.ClassDef):
                    names.add((path.name,node.name))
                    names |= {(path.name,f"{node.name}.{f.name}") for f in node.body
                              if isinstance(f,ast.FunctionDef)}
                elif isinstance(node,ast.FunctionDef):
                    names.add((path.name,node.name))
        text = (ROOT/"docs/FUNCTION_REFERENCE.md").read_text(encoding="utf8")
        listed = re.findall(r"^### `(\w+\.py)` · `([\w.]+)",text,re.M)
        self.assertGreater(len(listed),40)
        self.assertEqual([x for x in listed if x not in names],[])


if __name__=="__main__":
    unittest.main()
