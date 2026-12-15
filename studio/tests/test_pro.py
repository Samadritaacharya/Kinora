import json, tempfile, unittest, sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import studio, pro
class LabTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
  for n in ['assets','workflows','projects']: (self.root/n).mkdir()
  (self.root/'assets'/'demo.png').write_bytes(b'test-only')
  def asset(n):
   if Path(n).name!=n or not (self.root/'assets'/n).is_file(): raise ValueError('bad asset')
   return self.root/'assets'/n
  self.base=SimpleNamespace(ROOT=self.root,WORK=self.root/'workflows',ASSETS=self.root/'assets',PROJECTS=self.root/'projects',slug=studio.slug,asset=asset,atomic_json=studio.atomic_json,validate=lambda p:p,sha=studio.sha,RENDER_LOCK=studio.RENDER_LOCK,probe=lambda p:{'streams':[{'codec_type':'video'}]})
  self.lab=pro.Lab(self.base)
 def tearDown(self): self.tmp.cleanup()
 def test_references_consent(self):
  with self.assertRaises(ValueError): self.lab.element({'id':'p','references':['demo.png']})
  e=self.lab.element({'id':'p','description':'black hair','references':['demo.png'],'rights':'owned','consent':True})
  s=self.lab.shot({'action':'She smiles','elements':['p'],'lens':85});self.assertEqual(s['references'],['demo.png']);self.assertIn('85mm',s['prompt']);self.assertIn('black hair',s['prompt'])
 def test_unreviewed(self):
  self.lab.element({'id':'p','rights':'unreviewed'}); self.assertRaises(ValueError,self.lab.shot,{'action':'hello','elements':['p']})
 def test_one_pass(self): self.assertEqual(pro.graph_replace({'a':'{{PROMPT}}','b':'{{SEED}}'},{'PROMPT':'{{SEED}}','SEED':9}),{'a':'{{SEED}}','b':9})
 def test_preflight(self):
  g={'1':{'class_type':'Loader','inputs':{'ckpt_name':'missing'}},'2':{'class_type':'CloudApi','inputs':{}}}
  info={'Loader':{'input':{'required':{'ckpt_name':[['available']]}}},'CloudApi':{'api_node':True}}
  self.assertEqual(len(self.lab.preflight(g,info)),2)
 def test_review_gate(self):
  d={'id':'p','shots':[{'approved':False,'asset':'demo.png','setup':{'action':'door'}}]}
  self.assertRaises(ValueError,self.lab.edit_project,d);d['shots'][0]['approved']=True
  p=self.lab.edit_project(d);self.assertEqual(p['scenes'][0]['asset'],'demo.png');self.assertRaises(ValueError,self.lab.edit_project,d)
 def test_agent_chain(self):
  replies=[{'title':'A film','hook':'A hook','beats':[{'name':'one','action':'door opens','narration':'Look'},{'name':'two','action':'door closes','narration':'Done'}]}, {'cameras':[{'framing':'wide','move':'locked','lens':35,'lighting':'moonlight','seconds':3}]*2}, {'verdict':'review','notes':['Check continuity']}]
  with patch.object(self.lab,'model_chat',side_effect=replies) as m:
   r=self.lab.direct({'topic':'a door','count':2},lambda x:None);self.assertEqual(m.call_count,3);self.assertFalse(r['shots'][0]['approved']);self.assertTrue((self.lab.data/(r['id']+'.json')).exists())
 def test_agent_invalid_duration_recovery(self):
  beats=[{'name':'one','action':'door opens','narration':'Look'},{'name':'two','action':'door closes','narration':'Done'}]
  cam={'framing':'wide','move':'locked','lens':35,'lighting':'moonlight'}
  replies=[{'title':'A film','hook':'A hook','beats':beats},{'cameras':[dict(cam,seconds=24),dict(cam,seconds='invalid')]},{'verdict':'review','notes':[]}]
  with patch.object(self.lab,'model_chat',side_effect=replies):
   r=self.lab.direct({'topic':'a door','count':2},lambda x:None)
  self.assertEqual([s['setup']['seconds'] for s in r['shots']],[4.0,4.0])
  with self.assertRaises(ValueError): self.lab.shot({'action':'door','seconds':24})
 def test_missing_local_model(self):
  self.base.request=lambda *a,**k:{'models':[{'name':'test','size':1,'remote_host':'example'}]}
  self.assertRaises(ValueError,self.lab.model_chat,'test','role',{}, {})
 def test_generation_cache(self):
  (self.root/'models.json').write_text(json.dumps([{'id':'test','workflow':'test','kind':'image','name':'Test','output_node':'2','local_only':True}]))
  (self.root/'workflows'/'test.json').write_text(json.dumps({'1':{'class_type':'Prompt','inputs':{'text':'{{PROMPT}}'}},'2':{'class_type':'SaveImage','inputs':{}}}))
  calls=[]
  def req(url,*a,**k):
   calls.append(url)
   if url.endswith('object_info'):return {'Prompt':{},'SaveImage':{}}
   if url.endswith('/prompt'):return {'prompt_id':'pid'}
   if '/history/' in url:return {'pid':{'status':{'completed':True},'outputs':{'2':{'images':[{'filename':'x.png','type':'output'}]}}}}
   if '/view?' in url:return b'fake-image-for-mock-only'
   raise AssertionError(url)
  self.base.request=req
  with patch.object(pro.time,'sleep'):
   a=self.lab.generate({'model':'test','action':'door'},lambda x:None);b=self.lab.generate({'model':'test','action':'door'},lambda x:None)
  self.assertEqual(a['asset'],b['asset']);self.assertTrue(b['cached']);self.assertEqual(sum(u.endswith('/prompt') for u in calls),1)
 def test_batch_review_and_partial_failure(self):
  (self.root/'models.json').write_text(json.dumps([{'id':'test','workflow':'test','kind':'video','name':'Test','output_node':'2','local_only':True}]))
  shots=[{'name':'one','setup':{'action':'door opens'},'approved':False},{'name':'two','setup':{'action':'door closes'},'approved':False},{'name':'three','setup':{'action':'door waits'},'approved':True,'asset':'demo.png'}]
  d={'model':'test','shots':shots}
  self.assertRaises(ValueError,self.lab.batch,d,lambda x:None);d['prompts_reviewed']=True
  with patch.object(self.lab,'generate',side_effect=[{'asset':'demo.png'},RuntimeError('GPU failed')]) as m:
   r=self.lab.batch(d,lambda x:None);self.assertEqual(m.call_count,2);self.assertEqual(r['failures'],1);self.assertFalse(r['shots'][0]['approved']);self.assertTrue(r['shots'][2]['approved'])
 def test_job_interruption(self):
  self.base.atomic_json(self.lab.jobs/'job.json',{'status':'running'});new=pro.Lab(self.base);self.assertEqual(new.job('job')['status'],'interrupted')
if __name__=='__main__': unittest.main()
