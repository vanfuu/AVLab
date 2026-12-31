"""Read-only review queue for upright openings. No delivery or auto-edit authority."""
from dataclasses import asdict
import json
from pathlib import Path
from PIL import Image
from .portal import Portal, locate


def route(result, box):
    """C3j position limits scaled by projected width in the current frame."""
    scale = (box.right - box.left) / 132.4
    if result["state"] == "within_screen":
        return "keep"
    if (result["state"] == "flag"
            and box.left - 17*scale <= result["left"] <= box.left + 11*scale
            and box.right + box.tolerance < result["right"] <= box.right + 89*scale):
        return "trial_copy"
    return "manual"


def review(reference, sample, box):
    """Use a known-good control to identify views where the edge check is unreliable."""
    if reference.size != sample.size:
        raise ValueError("Control and sample must be registered at the same resolution")
    control = locate(reference.convert("L"), box)
    candidate = locate(sample.convert("L"), box)
    original = route(candidate, box)
    reliable = control["state"] == "within_screen"
    return dict(portal=asdict(box), control=control, candidate=candidate,
                original_route=original, control_passed=reliable,
                proposed_route=original if reliable else "manual")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("sample", type=Path)
    parser.add_argument("box", nargs=5, type=float, metavar="PX",
                        help="projected left right top bottom tolerance")
    args = parser.parse_args()
    with Image.open(args.reference) as ref, Image.open(args.sample) as shot:
        print(json.dumps(review(ref, shot, Portal(*args.box)), allow_nan=False))
