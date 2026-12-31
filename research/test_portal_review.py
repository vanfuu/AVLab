import unittest
from PIL import Image
from .portal import Portal
from .portal_review import review


class ReviewTests(unittest.TestCase):
    box = Portal(120, 252, 40, 140, 19.8)

    def fixture(self, left=120, right=252):
        im = Image.new("L", (410, 180), 180)
        im.paste(45, (left, 40, right, 140))
        return im

    def test_control_must_be_readable(self):
        v = review(self.fixture(120, 215), self.fixture(120, 297), self.box)
        self.assertEqual(v["original_route"], "trial_copy")
        self.assertEqual(v["proposed_route"], "manual")
        self.assertFalse(v["control_passed"])

    def test_correct_frame(self):
        self.assertEqual(review(self.fixture(), self.fixture(), self.box)["proposed_route"], "keep")

    def test_right_growth(self):
        self.assertEqual(review(self.fixture(), self.fixture(120, 305), self.box)["proposed_route"], "trial_copy")

    def test_unclear_or_shifted(self):
        for shot in [self.fixture(120,120), self.fixture(82,275)]:
            self.assertEqual(review(self.fixture(), shot, self.box)["proposed_route"], "manual")

    def test_different_size(self):
        with self.assertRaises(ValueError):
            review(self.fixture(), Image.new("L",(100,100)), self.box)
