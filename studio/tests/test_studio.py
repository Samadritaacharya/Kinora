import copy,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio
class StudioTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): studio.ensure_demo()
 def setUp(self): self.p=json.loads((studio.ROOT/'examples/princess.json').read_text())
 def test_valid(self): self.assertEqual(len(studio.validate(self.p)['scenes']),6)
 def test_traversal(self):
  self.p['scenes'][0]['asset']='../secret.png'
  with self.assertRaises(ValueError): studio.validate(self.p)
 def test_bad_duration(self):
  self.p['scenes'][0]['seconds']=float('nan')
  with self.assertRaises(ValueError): studio.validate(self.p)
 def test_placeholder(self): self.assertEqual(studio.substitute({'a':'{{SEED}}','b':'hello {{PROMPT}}'},{'SEED':42,'PROMPT':'world'}),{'a':42,'b':'hello world'})
 def test_srt(self): self.assertIn('00:00:04,000',studio.srt_text(self.p['scenes'],[4]*6))
 def test_templates(self):
  for name in ['wan','ltx']:
   data=json.loads((studio.WORK/(name+'.json')).read_text()); self.assertTrue(all('class_type' in n and 'inputs' in n for n in data.values()))
 def test_missing_workflow(self):
  with self.assertRaisesRegex(RuntimeError,'Add workflows'): studio.comfy({'engine':'custom'},'test',print)
if __name__=='__main__': unittest.main()
