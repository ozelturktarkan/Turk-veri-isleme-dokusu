"""İşlevlere yeni isim ve girdi ver. Test veya gövde hiçbir zaman çağrılmamalı."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def setUpModule():
    global cozum, on_eleme, py_ornek
    import cozum
    import on_eleme
    from cozum import py_ornek


TICK = chr(96)
CASES = {
    'pair': """assert find([5,5],10)==(0,1)
assert find([-1,1,2,0],2)==(2,3)
assert find([2],4) is None""",
    'words': """assert find('I İ i ı')=={'ı':2,'i':2}
assert find('İPEK4ipek')=={'ipek':2}
assert find('')=={}""",
    'brackets': """assert find('ev[]')
assert not find('}{')
assert not find('({)}')""",
    'search': """assert find([0,2,2],2)==1
assert find([1,5],4)==-1
assert find([],0)==-1""",
    'unique': """assert find(list('cdcc'))==['c','d']
assert find([])==[]
assert find([5,0,5])==[5,0]""",
    'palindrome': """assert find('')
assert find('½çÇ')
assert not find('2ç')
assert find('5a5')""",
    'mean2': """assert find([])==[]
assert find([2])==[]
assert find([2,3,4])==[2.5,3.5]
assert find([1e16,3,1])[-1]==2""",
}


def question(kind):
    if kind=='mean2':
        return ('Her defasında bir adım ilerleyen 2 elemanlı bir pencereyle hareketli ortalamaları '
                'hesaplayan \x60find(values)\x60 adlı bir Python fonksiyonu yazın. Ortalamaları liste olarak '
                'döndürün. Listede 2 elemandan az değer varsa boş liste döndürün.')
    before, rest = py_ornek.PROMPTS[kind][2].split('@ ')
    args, tail = rest.split(')',1)
    return before+TICK+'find'+args+')'+TICK+tail


def answer(kind):
    fence = TICK*3
    return (fence+'python\n'+py_ornek.body(kind,'find')+fence+'\nÖrnek testler\n'+
            fence+'python\n'+CASES[kind]+'\n'+fence)


class ExampleTests(unittest.TestCase):
    def check(self,q,a,ok=False):
        for tools in (['python'],['hesap'],['hesap','python']):
            r = on_eleme.inspect(dict(soru=q,yanıt=a,category='math_reasoning'),None,tools)
            self.assertEqual(r['durum'],'gecti' if ok else 'incele',tools)
            item=r['kontroller'][tools[-1] if len(tools)==1 else 'hesap']
            if ok:
                self.assertEqual(item['yontem'],'statik_ast')
                self.assertFalse(item['calistirildi'])
                self.assertTrue(item['ornek_hesabi'])
                self.assertEqual(item['test_sayisi'],a.count('assert '))

    def test_all_examples_with_different_data(self):
        for kind in CASES:
            with self.subTest(kind=kind):
                self.check(question(kind),answer(kind),True)
                self.check(question(kind)+' Ters sırayla döndür.',answer(kind))
                self.check(question(kind),answer(kind).replace('find','other',1))

    def test_broken_algorithms(self):
        mutations={'pair':('target - x','target + x'), 'words':('ıi','ii'),
                   'brackets':('not stack or','not stack and'), 'search':('lo <= hi','lo < hi'),
                   'unique':('not in','in'), 'palindrome':('c.isdigit()','c.isnumeric()'),
                   'mean2':('i - 1','i + 1')}
        for kind,(old,new) in mutations.items():
            with self.subTest(kind=kind):
                self.check(question(kind),answer(kind).replace(old,new,1))

    def test_incorrect_test_values(self):
        mutations={'pair':('(0,1)','(0,0)'), 'words':("'ı':2","'ı':1"),
                   'brackets':("not find('({)}')","find('({)}')"), 'search':('==1','==True'),
                   'unique':('[5,0]','[0,5]'), 'palindrome':("find('½çÇ')","find('4çÇ')"),
                   'mean2':('[-1]==2','[-1]==0')}
        for kind,(old,new) in mutations.items():
            with self.subTest(kind=kind):
                self.check(question(kind),answer(kind).replace(old,new,1))

    def test_unsupported_or_incomplete(self):
        a = answer('words')
        q = question('words')
        for sample in [a.replace("'ı':2","'ı':0,'ı':2"),
                       a.replace("assert find('')=={}",''),
                       a.replace("find('')","find('x'*1000)"),
                       a.replace("find('')","find('"+'x'*300+"')"),
                       a.replace('İPEK4ipek','İPEK ipek'),a.replace('find','Counter')]:
            self.check(q,sample)
        self.check(q.replace('find','Counter'),a.replace('find','Counter'))
        self.check(question('mean2').replace('2 eleman','3 eleman'),answer('mean2'))
        self.check(question('search'),answer('search').replace('[0,2,2]','[2,2,0]'))
        self.check(question('mean2'),answer('mean2').replace('1e16','1e9999'))

    def test_no_execution_and_no_extra_code(self):
        for kind in CASES:
            q,a=question(kind),answer(kind)
            cases=[a.replace('def find','import os\ndef find'),
                   a.replace('def find','@decorator\ndef find'),
                   a.replace('def find',"open('note.txt')\ndef find"),
                   a.replace('assert find','assert other',1),
                   a.replace('assert find(', "assert find(open('x'), ",1),
                   a.replace('assert find','print(1)\nassert find',1),
                   a.replace('Örnek testler','import os'), a.replace('Örnek testler','gizli()'),
                   a.replace('Örnek testler','Örnek testler\n'+TICK*3),
                   a.replace('assert find','assert True, 0\nassert find',1),
                   a+'ek', a+' '*17000]
            with self.subTest(kind=kind), patch('builtins.exec',side_effect=AssertionError('exec')), \
                    patch('builtins.eval',side_effect=AssertionError('eval')), \
                    patch('builtins.open',side_effect=AssertionError('open')):
                self.check(q,a,True)
                for bad in cases:
                    self.check(q,bad)
