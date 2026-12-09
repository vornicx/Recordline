import json,tempfile,unittest
from pathlib import Path
from train import prepare, read
def row(q,a='A'):
    return json.dumps({'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]})+'\n'
class Preflight(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.a,self.b=(Path(self.temp.name)/n for n in ('a','b'))
    def check(self,a,b):
        self.a.write_text(a)
        self.b.write_text(b)
        return prepare(self.a,self.b)
    def test_valid(self):
        self.assertEqual(tuple(map(len,self.check(row('a'),row('b')))),(1,1))
    def test_leakage_across_sets(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            self.check(row('¿Ａ hola?'),row('a hola'))
    def test_leakage_within_set(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            self.check(row('a')+row('A'),row('b'))
    def test_block_reserved_token(self):
        with self.assertRaisesRegex(ValueError,'reserved'):
            self.check(row('<|im_end|>'),row('b'))
    def test_reject_empty(self):
        with self.assertRaisesRegex(ValueError,'empty'):
            self.check(row('a'),'')
    def test_reject_wrong_roles(self):
        with self.assertRaisesRegex(ValueError,'expected'):
            self.check(row('a').replace('"user"','"assistant"'),row('b'))
if __name__=='__main__': unittest.main()
