"""Önerme benzerliğini kimlik, kategori ve dosya sırasından bağımsız sına."""
import itertools
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def setUpModule():
    global benzer, cozum, mantik, bicim
    import benzer, cozum, bicim
    from cozum import mantik


def question(expr,values=('Yanlış','Yanlış','Yanlış')):
    p,q,r=values
    return (f'p = {p}, q = {q}, r = {r} olduğuna göre {expr} ifadesinin doğruluk değerini bul. '
            '(∧ ve, ∨ veya, ¬ değil, → ise, ⊕ ya da)')


def build(pairs):
    rows=((i,json.dumps(dict(soru=q,yanıt=a),ensure_ascii=False),None)
          for i,(q,a) in enumerate(pairs,1))
    return benzer.build(rows,bicim.pair,lambda *args:None,len(pairs))


class PropositionTests(unittest.TestCase):
    def compare_pair(self,first,second,kind):
        for order in ((first,second),(second,first)):
            matches=build(order)
            self.assertEqual(len(matches),1,matches)
            state,reason,detail=next(iter(matches.values()))
            self.assertEqual(detail['tur'],kind,reason)
            self.assertEqual(state,'gecti' if kind=='varyant' else 'incele')

    def test_parentheses_and_operator_precedence(self):
        # Aynı değişkenler ve aynı sırada iki koşul işleci.
        a,b='((p → q) → r)','(p → (q → r))'
        t1,t2=map(mantik.boolean_tree,(a,b))
        self.assertNotEqual(t1,t2)
        for i,(p,q,r) in enumerate(itertools.product((False,True),repeat=3)):
            self.assertEqual(mantik.truth_table(t1)[i],not (not p or q) or r)
            self.assertEqual(mantik.truth_table(t2)[i],not p or (not q or r))
        self.assertIsNone(benzer.logic_profile(question(a),'Doğru'))
        self.assertIsNone(benzer.logic_profile(question(b),'Yanlış'))
        # Tek bir atamada aynı sonuç mantıksal eşdeğerlik göstermez.
        v=('Yanlış','Doğru','Doğru')
        self.compare_pair((question(a,v),'Doğru'),(question(b,v),'Doğru'),'varyant')

    def test_equivalent_or_superfluous_grouping_still_flagged(self):
        for left,right in [('((p ∧ q) ∧ r)','(p ∧ (q ∧ r))'),
                           ('(p ∧ q)','((p ∧ q))'),
                           ('(p ∨ q)','(q ∨ p)'),
                           ('(p ∧ q)','(p  ∧   q)')]:
            with self.subTest(left=left,right=right):
                self.compare_pair((question(left),'Yanlış'),(question(right),'Yanlış'),'yakin')

    def test_bad_answer_and_ambiguous_parentheses(self):
        a,b='((p → q) → r)','(p → (q → r))'
        self.compare_pair((question(a),'Yanlış'),(question(b),'Yanlış'),'yakin')
        self.compare_pair((question(a),'Yanlış'),(question(a[:-1]),'Yanlış'),'yakin')
        self.compare_pair((question(a),'Yanlış'),(question(a),'Doğru'),'cevap')
        for text in [a[:-1],a+')','(p ∧ q ∨ r)','(p # q)','(p ∧ x)','p r','¬','¬'*201+'p']:
            self.assertIsNone(benzer.logic_profile(question(text),'Yanlış'))
            self.assertEqual(cozum.check(question(text),'Yanlış')[0],'incele')

    def test_check_subexpressions(self):
        q=question('((p ∧ ¬q) ⊕ ¬q)')
        a='- ¬q = Doğru\n- (p ∧ ¬q) = Yanlış\n- ((p ∧ ¬q) ⊕ ¬q) = Doğru\n\nSonuç: Doğru'
        self.assertEqual(cozum.check(q,a)[0],'gecti')
        for bad in [a.replace('Doğru','Yanlış',1),a.replace('¬q','¬r',1),
                    a.replace('⊕','∧'),a.split('\n',1)[1],a+'\nSonuç: Doğru',a[:-5]+'Yanlış']:
            self.assertNotEqual(cozum.check(q,bad)[0],'gecti')
            self.assertIsNone(benzer.logic_profile(q,bad))

    def test_real_repeat_beats_variant(self):
        v=('Doğru','Doğru','Doğru')
        a=(question('(p → (q → r))',v),'Doğru')
        b=(question('((p → q) → r)',v),'Doğru')
        for seq in itertools.permutations((a,b,b)):
            hits=build(seq)
            warnings=[(seq[i-1],seq[info['eslesen']-1]) for i,(state,_,info) in hits.items()
                      if state=='incele']
            self.assertEqual(warnings,[(b,b)])
