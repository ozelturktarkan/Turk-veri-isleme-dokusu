"""Çok turlu, çözümlü hesap örneklerinin kopyalarını yalnızca bellekte değiştir."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import diyalog
from cozum import ardisik


def change(text):
    number = re.search(r'[0-9]+', text)
    if not number:
        raise ValueError('Değiştirilecek sayı yok.')
    return text[:number.start()]+str(int(number[0])+1)+text[number.end():]


def run(path):
    count = Counter()
    failures = []
    with Path(path).open(encoding='utf-8-sig') as f:
        for row,line in enumerate(f,1):
            pairs = diyalog.turns(json.loads(line))
            if not pairs or not ardisik.start(pairs[0][0]):
                continue
            report = diyalog.check(pairs,True,True)
            if report[0]!='gecti':
                raise AssertionError((row,report[1]))
            count['konuşma'] += 1
            for i,(q,a) in enumerate(pairs):
                head, sep, final = a.partition('**Cevap:**')
                turn = report[2]['turlar'][i]
                if turn.get('dayanak') != (i or None) or not turn.get('ara_islem'):
                    raise AssertionError((row,turn))
                tests = [('ara işlem',q,change(head)+sep+final),
                         ('sonuç',q,head+sep+change(final))]
                if i:
                    count['takip'] += 1
                    tests.extend([('ek koşul',q+' Ayrıca sonucu ikiyle çarp.',a),
                                  ('çift yanıt',q,'**Cevap:** 0\n'+a)])
                for key,question,answer in tests:
                    changed = pairs.copy()
                    changed[i] = question,answer
                    verdict = diyalog.check(changed,True,True)
                    steps = verdict[2]['turlar']
                    count[key] += 1
                    if (steps[i]['durum'] not in ('incele','ayir')
                            or any(t.get('dayanak') or t['durum']=='gecti' for t in steps[i+1:])):
                        failures.append((row,i+1,key))
    if not count['takip']:
        raise ValueError('Desteklenen çözümlü hesap bulunamadı.')
    print(json.dumps(dict(count,kaçan=len(failures)),ensure_ascii=False,indent=2))
    if failures:
        raise AssertionError(failures[:10])


if __name__=='__main__':
    run(sys.argv[1])
