"""Önerme, kıyas, koşul, sıra ve atama sorularını kısıtlardan çöz."""
from itertools import permutations, product
import re

from .ortak import Result, require


BOOLEAN = re.compile(
    r'p = (Doğru|Yanlış), q = (Doğru|Yanlış), r = (Doğru|Yanlış) olduğuna göre (.+) '
    r'ifadesinin doğruluk değerini bul\. \(∧ ve, ∨ veya, ¬ değil, → ise, ⊕ ya da\)')


def boolean_tree(expr):
    """Öncelik tahmini yapmadan tam parantezli ifadeyi çözümle."""
    require(0<len(expr)<=200)
    stream=iter(expr.replace(' ',''))
    def parse():
        ch=next(stream,'')
        if ch in ('p','q','r'):
            return ch
        if ch=='¬':
            return ('¬',parse())
        require(ch=='(')
        a=parse()
        op=next(stream,'')
        if op==')':
            return a  # Fazladan gruplama işlem sırasını değiştirmez.
        require(op in ('∧','∨','→','⊕'))
        b=parse()
        require(next(stream,'')==')')
        return (op,a,b)
    tree=parse()
    require(next(stream,None) is None)
    return tree


def boolean_value(tree, env, steps=None):
    if isinstance(tree,str):
        return env[tree]
    op=tree[0]
    a=boolean_value(tree[1],env,steps)
    if op=='¬':
        value=not a
    else:
        b=boolean_value(tree[2],env,steps)
        value={'∧':a and b,'∨':a or b,'→':not a or b,'⊕':a!=b}[op]
    if steps is not None:
        steps[tree]=value
    return value


def boolean(expr, env):
    return boolean_value(boolean_tree(expr),env)


def truth_table(tree):
    """Satır sırası p, q, r için 000, 001, …, 111."""
    return tuple(boolean_value(tree,dict(zip('pqr',values)))
                 for values in product((False,True),repeat=3))


def boolean_steps(solution, answer):
    """Yazılan alt ifadeleri sorunun ağacına ve değerlerine bağla."""
    if '\n' not in answer:
        return True  # Kısa yanıtın sonucu zaten ayrı karşılaştırılır.
    lines=answer.splitlines()
    if lines[0]=='En içteki alt ifadelerden dışa doğru değerlendirelim:':
        lines=lines[1:]
    expected=dict(solution.steps)
    seen=set()
    for line in lines[:-1]:
        if not line.strip():
            continue
        m=re.fullmatch(r'- (.{1,200}) = (Doğru|Yanlış)',line)
        if not m:
            return False
        node=boolean_tree(m[1])
        if node not in expected or expected[node]!=(m[2]=='Doğru'):
            return False
        seen.add(node)
    return seen==expected.keys() and lines[-1].startswith('Sonuç:')


def proposition(line):
    mode,body=line.removesuffix('.').split(' ',1)
    require(mode in ('Bütün','Hiçbir','Bazı'))
    # İki sözcüklü sınıf adını çekiminden önce birleştir.
    body=body.replace('satranç oyuncuları','satranç_oyuncusu').replace('satranç oyuncusu','satranç_oyuncusu')
    negative=body.endswith(' değildir')
    subject,target=body.removesuffix(' değildir').split()
    subject=re.sub(r'(lar|ler)$','',subject)
    if not negative:
        require(re.search('[dt][ıiuü]r$',target))
        target=target[:-3]
    require(mode=='Bazı' or negative==(mode=='Hiçbir'))
    return mode=='Bazı',subject,target,not negative


def syllogism(q):
    m=re.fullmatch(r'Öncüller:\n(.+?)\n\nSonuç: ([^\n]+)\n\nBu sonuç öncüllerden mantıksal olarak çıkar mı\? Açıkla\.',q,re.S)
    if not m:
        return
    lines=m[1].splitlines()
    require(1<=len(lines)<=5)
    premises=[proposition(re.sub(r'^\d+\. ','',line)) for line in lines]
    some,x,y,sign=proposition(m[2])
    # Sonucun değili de eklenince bir model kalıyorsa çıkarım zorunlu değil.
    # Her varoluşsal önerme farklı bir tanıkla sağlanabilir.
    negation=(not some,x,y,not sign)
    labels=sorted({t for p in premises+[negation] for t in p[1:3]})
    require(len(labels)<=6)
    def possible(statements):
        candidates=[]
        for bits in product((True,False),repeat=len(labels)):
            state=dict(zip(labels,bits))
            if all(not state[a] or state[b]==val for exists,a,b,val in statements if not exists):
                candidates.append(state)
        return bool(candidates) and all(any(c[a] and c[b]==val for c in candidates)
                                        for exists,a,b,val in statements if exists)
    require(possible(premises))
    valid=not possible(premises+[negation])
    explain='Öncüller ile sonucun değili bir arada sağlanamıyor.' if valid else 'Öncüller doğruyken sonucun yanlış olduğu bir dağılım mümkün.'
    return Result('Kategorik kıyas','Evet' if valid else 'Hayır',explain,'syllogism')


# Türkçe cümlelerin olumlu ve olumsuz biçimlerini P ve Q önermelerine eşle.
# Karar aşağıda P → Q doğruluk tablosundan üretilir.
CLAUSES={
    'Dükkân kapalıysa ışıklar sönüktür': ('Dükkân kapalı','Dükkân açık','Işıklar sönük','Işıklar yanıyor'),
    'Yağmur yağarsa maç iptal edilir': ('Yağmur yağıyor','Yağmur yağmıyor','Maç iptal edildi','Maç iptal edilmedi'),
    'Pil biterse telefon kapanır': ('Pil bitti','Pil bitmedi','Telefon kapandı','Telefon kapanmadı'),
    'Alarm çalarsa bekçi uyanır': ('Alarm çaldı','Alarm çalmadı','Bekçi uyandı','Bekçi uyanmadı'),
    'Önbellek eskiyse sayfa eski veriyi gösterir': ('Önbellek eski','Önbellek güncel','Sayfa eski veriyi gösteriyor','Sayfa eski veriyi göstermiyor'),
    'Sunucu aşırı yüklenirse istekler zaman aşımına uğrar': ('Sunucu aşırı yüklendi','Sunucu aşırı yüklenmedi','İstekler zaman aşımına uğradı','İstekler zaman aşımına uğramadı'),
    'Bir şekil kareyse dört kenarı vardır': ('Şekil bir kare','Şekil kare değil','Şeklin dört kenarı var','Şeklin dört kenarı yok'),
    "Bir sayı 6'ya bölünüyorsa 3'e de bölünür": ("Sayı 6'ya bölünüyor","Sayı 6'ya bölünmüyor","Sayı 3'e bölünüyor","Sayı 3'e bölünmüyor"),
    'Sıcaklık sıfırın altına düşerse gölet donar': ('Sıcaklık sıfırın altına düştü','Sıcaklık sıfırın altına düşmedi','Gölet dondu','Gölet donmadı'),
    'Elif çalışırsa sınavı geçer': ('Elif çalıştı','Elif çalışmadı','Elif sınavı geçti','Elif sınavı geçemedi'),
    'Testler başarısız olursa sürüm durdurulur': ('Testler başarısız oldu','Testler başarılı oldu','Sürüm durduruldu','Sürüm durdurulmadı'),
    'Anahtar açıksa lamba yanar': ('Anahtar açık','Anahtar kapalı','Lamba yanıyor','Lamba yanmıyor')
}
FORMS=('modus ponens','öncülü yadsıma','ardılı onaylama','modus tollens')


def conditional(q):
    m=re.fullmatch(r'Kural: (.+)\.\nBilgi: (.+)\.\nÖne sürülen sonuç: (.+)\.\n\n'
                   r'Bu sonuç, kural ve bilgiden kesin olarak çıkar mı\? Akıl yürütme biçimini de belirt\.',q)
    if not m:
        return
    terms=CLAUSES[m[1]]
    given,claim=[terms.index(t.replace('Istekler','İstekler')) for t in m.groups()[1:]]
    require((given,claim) in ((0,2),(1,3),(2,0),(3,1)))
    table=[(p,not p,b,not b) for p,b in product((False,True),repeat=2) if not p or b]
    valid=all(row[claim] for row in table if row[given])
    result='Evet' if valid else 'Hayır'
    return Result('Koşullu çıkarım',result+' · '+FORMS[given],'P → Q ve verilen bilgi ile uyumlu durumlar sınandı.','conditional')


def assignment(q):
    m=re.fullmatch(r'([^\n]+) adlı ([23456]) kişinin her biri şu seçeneklerden farklı bir [\w ]+ seçmiştir: ([^\n]+)\.'
                   r'\n\nİpuçları:\n(.+)\n\nKim neyi seçmiştir\?',q,re.S)
    if not m:
        return
    names=re.split(r', | ve ',m[1])
    options=m[3].split(', ')
    require(len(names)==len(options)==len(set(names))==len(set(options))==int(m[2]))
    allowed={name:set(options) for name in names}
    for line in m[4].splitlines():
        t=re.fullmatch(r'\d+\. (\w+) ([\w ]+) (seçmiştir|seçmemiştir)\.',line)
        require(t and t[1] in allowed and t[2] in options)
        if t[3]=='seçmiştir':
            allowed[t[1]].intersection_update([t[2]])
        else:
            allowed[t[1]].discard(t[2])
    candidates=[p for p in permutations(options) if all(x in allowed[y] for x,y in zip(p,names))]
    require(len(candidates)==1)
    answer=', '.join(f'{name} → {item}' for name,item in zip(names,candidates[0]))
    return Result('Mantık tablosu',answer,'Bütün birebir eşlemelerden yalnızca biri tüm ipuçlarını sağlıyor.','assignment')


def ranking(q):
    m=re.fullmatch(r'(.+)\. Buna göre en (\w+) kimdir, en (\w+) kimdir ve en \2 olandan en \3 olana doğru '
                   r'sıralamada (\d+)\. sırada kim vardır\?',q)
    if not m:
        return
    edges=set()
    for clause in m[1].split('. '):
        t=re.fullmatch(r"(\w+), (\w+)'(?:dan|den|tan|ten) daha (\w+?)[dt][iıuü]r",clause)
        require(t and t[3] in (m[2],m[3]))
        edges.add((t[1],t[2]) if t[3]==m[2] else (t[2],t[1]))
    remaining={x for pair in edges for x in pair}
    order=[]
    while remaining:
        first=remaining-{v for u,v in edges if u in remaining}
        require(len(first)==1)
        order.append(first.pop())
        remaining.remove(order[-1])
    k=int(m[4])
    require(1<=k<=len(order))
    answer=f'en {m[2]} {order[0]}, en {m[3]} {order[-1]}, {k}. sırada {order[k-1]} vardır.'
    return Result('Karşılaştırma sırası',answer,'Tek sıralama · '+' > '.join(order))


def solve(q):
    if q.startswith('Öncüller:'):
        return syllogism(q)
    if q.startswith('Kural:'):
        return conditional(q)
    if 'İpuçları:\n' in q and 'adlı' in q:
        return assignment(q)
    if 'Buna göre en ' in q:
        return ranking(q)
    m=BOOLEAN.fullmatch(q)
    if m:
        env={key:m[i]=='Doğru' for i,key in enumerate('pqr',1)}
        steps={}
        truth=boolean_value(boolean_tree(m[4]),env,steps)
        return Result('Önerme mantığı','Doğru' if truth else 'Yanlış',
                      f'{m[4]} ifadesindeki işleçler verilen p, q ve r değerleriyle değerlendirildi.',
                      mode='boolean',steps=tuple(steps.items()))
    m=re.fullmatch(r'(\d+) \w+ oluşan bir grupta (\d+) kişi [\w ]+, (\d+) kişi [\w ]+; (\d+) kişi ise her iki gruba da giriyor\. '
                   r'Kaç kişi bu iki gruptan en az birine giriyor, kaç kişi yalnızca birincisine giriyor ve kaç kişi hiçbirine girmiyor\?',q)
    if m:
        n,a,b,both=map(int,m.groups())
        union=a+b-both
        require(both<=min(a,b) and union<=n)
        return Result('Dahil etme ve çıkarma',f'En az biri {union}, yalnızca birincisi {a-both}, hiçbiri {n-union} kişidir.',
                      f'Kesişim bir kez çıkarıldı. Birleşim {a} + {b} − {both} = {union}.',
                      inputs=(n,a,b,both))
    m=re.fullmatch(r'İki basamaklı bir sayının rakamlarının toplamı (\d+) ediyor\. Rakamları yer değiştirdiğinde sayı '
                   r'(\d+) (azalıyor|artıyor)\. Bu sayı kaçtır\?',q)
    if m:
        delta=int(m[2])*(-1 if m[3]=='azalıyor' else 1)
        valid=[x for x in range(10,100) if x//10+x%10==int(m[1]) and x%10*10+x//10-x==delta]
        require(len(valid)==1)
        return Result('Basamak bulmacası',str(valid[0]),'İki basamaklı sayılardan yalnızca biri toplam ve ters çevirme koşulunu sağlıyor.',
                      inputs=(int(m[1]),delta))
