import unittest, hashlib, json, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from runtime.video import optical_frame, encode, frame_paths
from runtime.optics_reference import render
ROOT=Path(__file__).resolve().parents[1]
class TestAdapter(unittest.TestCase):
    def test_reference_hash(self):
        self.assertEqual(hashlib.sha256((ROOT/'runtime/optics_reference.py').read_bytes()).hexdigest(),json.loads((ROOT/'evidence/provenance.json').read_text())['sha256'])
    def test_reference_equivalence(self):
        im=Image.fromarray(np.random.default_rng(42).integers(0,256,(1368,1296,3),dtype=np.uint8)); self.assertTrue(np.array_equal(np.asarray(render(im)),np.asarray(optical_frame(im))))
    def test_dimensions(self):
        for size in [(1920,1080),(1080,1920),(1080,1080),(319,181)]:
            self.assertEqual(optical_frame(Image.new('RGB',size,'#abc123')).size,size)
    def test_black(self): self.assertEqual(np.asarray(optical_frame(Image.new('RGB',(319,181)))).max(),0)
    def test_smooth(self):
        im=Image.new('RGB',(319,181),'red');self.assertEqual(optical_frame(im,mode='smooth').tobytes(),im.tobytes())
    def test_unknown_mode(self):
        with self.assertRaises(ValueError): optical_frame(Image.new('RGB',(8,8)),mode='custom')
    def test_alpha_rejected(self):
        with self.assertRaises(ValueError): optical_frame(Image.new('RGBA',(8,8)))
    def test_gap(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new('RGB',(8,8)).save(Path(d)/'000001.png')
            with self.assertRaises(ValueError): frame_paths(d)
    def test_encode(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for i in range(12): Image.new('RGB',(319,181),(i*15,60,100)).save(p/f'{i:06}.png')
            result=encode(p,p/'out.mp4','24000/1001');self.assertEqual(result['frames'],12);self.assertEqual(result['width'],319);self.assertEqual(result['encoder_processes'],1);self.assertTrue(result['decoded'])
            with self.assertRaises(FileExistsError): encode(p,p/'out.mp4',30)
if __name__=='__main__':unittest.main()
