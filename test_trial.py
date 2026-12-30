import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
import trial


class TrialChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for folder in ("ai", "final", "input", "logs"):
            (self.root / folder).mkdir()
        self.img("input/a.png", "blue")
        self.img("input/b.png", "white")
        self.job = {"prompt": "test", "images": ["a.png", "b.png"],
                    "sha": [trial.digest(self.root / "input" / f) for f in ("a.png", "b.png")]}
        self.plan = self.root / "requests.json"
        self.plan.write_text(json.dumps({"a": self.job, "b": self.job}))

    def img(self, path, color, size=(13, 7), level=1):
        Image.new("RGB", size, color).save(self.root / path, compress_level=level)

    def test_resume(self):
        def state(old=None):
            return trial.checkpoint(self.root, old)["jobs"]["a"]["state"]
        self.assertEqual(state(), "no_receipt")
        (self.root / "logs/a.utc").touch()
        self.assertEqual(state(), "check_dispatch")
        (self.root / "logs/a.fail").touch()
        self.assertEqual(state(), "inspect_failure")
        self.img("ai/a.png", "red")
        self.assertEqual(state(), "post_required")
        old = trial.checkpoint(self.root)
        self.img("final/a.png", "pink")
        self.assertEqual(state(old), "review_required")

    def test_immutable(self):
        self.img("ai/a.png", "cyan")
        old = trial.checkpoint(self.root)
        p = self.root / "checkpoint.json"
        trial.save(old, p)
        with self.assertRaises(FileExistsError):
            trial.save({}, p)
        self.assertEqual(json.loads(p.read_text()), old)
        self.img("ai/a.png", "purple")
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root, old)
        (self.root / "ai/a.png").unlink()
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root, old)

    def test_wrong_input(self):
        self.img("input/a.png", "gray")
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root)

    def test_changed_prompt(self):
        old = trial.checkpoint(self.root)
        self.plan.write_text(self.plan.read_text().replace("test", "other"))
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root, old)

    def test_duplicate_encoded_differently(self):
        self.img("ai/a.png", "orange")
        self.img("ai/b.png", "orange", level=9)
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root)

    def test_unpaired(self):
        self.img("final/a.png", "red")
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root)
        self.img("ai/a.png", "red", size=(14, 7))
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root)

    def test_unsafe_paths(self):
        self.plan.write_text(self.plan.read_text().replace("a.png", "../a.png"))
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root)

    def test_duplicates(self):
        self.plan.write_text('{"a": {}, "a": {}}')
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root)

    def test_links(self):
        (self.root / "ai/a.png").symlink_to(self.root / "input/b.png")
        with self.assertRaises(ValueError):
            trial.checkpoint(self.root)


if __name__ == "__main__":
    unittest.main()
