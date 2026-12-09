import copy
import unittest
from run_project import LETTERS, validate
def example():
    return dict(schema='recordline.training-job.v2',task='support-routing-es',evaluationKind='synthetic-smoke-only',
                training=[dict(q='Me han cobrado.',l='billing',origin='Autorizado'),
                          dict(q='No encuentro el paquete.',l='shipping',origin='Ficticio')],
                evaluation=[dict(q=f'Ejemplo reservado {i}',l=l,origin='Prueba ficticia reservada') for i,l in enumerate(LETTERS)])
class Project(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(tuple(map(len,validate(example()))),(2,6))
    def test_wrong_kind(self):
        x=example();x['evaluationKind']='customer-verified'
        with self.assertRaises(ValueError): validate(x)
    def test_contact(self):
        x=example();x['training'][0]['q']='prueba@example.test'
        with self.assertRaises(ValueError): validate(x)
    def test_untyped_input(self):
        x=example();x['training'][0]['l']=[]
        with self.assertRaises(ValueError): validate(x)
    def test_masqueraded_holdout(self):
        x=example();x['evaluation'][3]['origin']='Autorizado'
        with self.assertRaises(ValueError): validate(x)
    def test_own_evaluation(self):
        x=example();x['evaluationKind']='user-held-out'
        for r in x['evaluation']: r['origin']='Lote nuevo'
        self.assertEqual(len(validate(x)[1]),6)
    def test_same_declared_own_source(self):
        x=example();x['evaluationKind']='user-held-out'
        for r in x['evaluation']: r['origin']='¡AUTORIZADO!'
        with self.assertRaisesRegex(ValueError,'origen de evaluación'): validate(x)
    def test_english_synthetic_origin(self):
        x=example()
        for r in x['evaluation']: r['origin']='Fictional held-out evaluation'
        self.assertEqual(len(validate(x)[1]),6)
    def test_english_synthetic_not_user_held(self):
        x=example();x['evaluationKind']='user-held-out'
        for r in x['evaluation']: r['origin']='Fictional held-out evaluation'
        with self.assertRaises(ValueError): validate(x)
    def test_obscure_contact_rejected(self):
        x=example();x['training'][0]['q']='Teléfono: ＋１（３０３）５５５－０１２９'
        with self.assertRaises(ValueError): validate(x)
        x['training'][0]['q']='Teléfono: 612\u200b345\u200b679'
        with self.assertRaises(ValueError): validate(x)
if __name__=='__main__': unittest.main()
