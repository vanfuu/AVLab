"""V0.1 adapter. Read opaque palette outputs when convert optimized a flat image."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'v01'))
import av
original=av.img
def decoded(path):
 if path.parent==Path(sys.argv[2])/'result':
  with av.Image.open(path) as im:
   if im.mode=='P' and im.format=='PNG' and im.n_frames==1 and 'transparency' not in im.info:
    return av.np.asarray(im.convert('RGB'))
 return original(path)
av.img=decoded
if __name__=='__main__':av.main()
