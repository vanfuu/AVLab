"""Projected opening check for an upright planar facade. Never edits inputs."""
from dataclasses import dataclass, asdict
import numpy as np


@dataclass(frozen=True)
class Portal:
    left: float
    right: float
    top: float
    bottom: float
    tolerance: float


def locate(gray, box):
    """Find a pair of jambs near the expected position. Coordinates in image pixels."""
    a = np.asarray(gray, dtype=float)
    if a.ndim != 2 or not np.isfinite(a).all():
        raise ValueError("Expected finite grayscale plane")
    l,r,t,b,d = asdict(box).values()
    if not (0 < l < r < a.shape[1] and 0 < t < b < a.shape[0] and
            0 < d < r-l and b-t >= 24 and r-l >= 24):
        raise ValueError("Invalid portal")
    w,h = r-l,b-t
    def find(center, polarity, low, high):
        candidates = []
        for x in range(max(9, round(center+low*w)),min(a.shape[1]-9, round(center+high*w))):
            col = polarity*(a[:,x:x+3].mean(1) - a[:,x-3:x].mean(1))
            core = col[round(t+.15*h):round(b-.2*h)]
            above = col[max(0,round(t-.35*h)):max(0,round(t-.12*h))]
            if not len(above):
                continue
            strength = np.clip(core,0,48).mean() + .002*np.clip(core,0,255).mean()
            stop = np.clip(np.abs(above),0,48).mean()
            score = strength - .68*stop - 3*abs(center-x)/w
            candidates.append((float(score),x))
        if not candidates:
            return None,0
        score,x = max(candidates)
        return x,round(score,2)
    left,lc = find(l,-1,-.31,.12)
    right,rc = find(r,1,-.42,.88)
    if left is None or right is None or min(lc,rc) < 5 or right <= left:
        state = "review"
    elif abs(right-r)>d or abs(right-left-w)>d or abs(left-l)>d:
        state = "flag"
    else:
        state = "within_screen"
    return dict(left=left,right=right,left_score=lc,right_score=rc,state=state)


def main():
    """Read one frame, print a screening result, and leave the file untouched."""
    import argparse
    import json
    from PIL import Image
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frame")
    parser.add_argument("box", nargs=5, type=float, metavar="PX",
                        help="left right top bottom tolerance in frame pixels")
    args = parser.parse_args()
    with Image.open(args.frame) as frame:
        check = locate(frame.convert("L"), Portal(*args.box))
    print(json.dumps(check, allow_nan=False))


if __name__ == "__main__":
    main()
