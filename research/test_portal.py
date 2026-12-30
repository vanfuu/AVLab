"""Synthetic boundary tests. These do not establish accuracy on photographs."""
import unittest
import numpy as np
from research.portal import Portal, locate


class PortalTests(unittest.TestCase):
    p = Portal(120, 252, 40, 140, 19.8)

    def fixture(self, left=120, right=252):
        a = np.full((180, 410), 180.)
        a[40:140, left:right] = 45
        return a

    def test_exact(self):
        r = locate(self.fixture(), self.p)
        self.assertEqual((r['left'], r['right'], r['state']), (120, 252, 'within_screen'))

    def test_width(self):
        for x, s in [(271, 'within_screen'), (272, 'flag'), (230, 'flag'), (320, 'flag')]:
            self.assertEqual(locate(self.fixture(right=x), self.p)['state'], s)

    def test_shift(self):
        self.assertEqual(locate(self.fixture(90, 222), self.p)['state'], 'flag')

    def test_no_edges(self):
        self.assertEqual(locate(self.fixture(120, 120), self.p)['state'], 'review')

    def test_invalid(self):
        for data in [np.zeros((4, 4)), np.zeros((200, 400, 3)), self.fixture() * np.nan]:
            with self.assertRaises(ValueError):
                locate(data, self.p)
