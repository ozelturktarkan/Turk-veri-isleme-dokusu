"""Sınırlı hesap kalıplarında açıklamanın sayısal izini de karşılaştır.

Sadece soru alanlarından beklenen işlem dizileri üretilir. Metin yürütülmez.
Serbest anlatımın doğruluğu hakkında karar verilmez. Başka bir çözüm yolu
aynı sonucu verse dahi burada doğrulanamazsa incelemeye bırakılır.
"""
from collections import Counter
from datetime import timedelta
from fractions import Fraction
import re

import hesap
from .ortak import require


# İşaretli sayılar ve bağımsız çıkarma işareti farklı öğelerdir.
TOKEN = re.compile(r'-?[0-9]+(?:[.,/][0-9]+)?|[+×÷·=%^→-]|(?<!\w)/(?!\w)|'
                   r'(?<![^\W\d])(?:D[xy]?|[xy])\b|\b(?:'+'|'.join(hesap.GUN+hesap.AY)+r')\b')
NUMBER = re.compile(r'-?[0-9]+(?:[.,/][0-9]+)?')
UNIT = re.compile(r'(?<!\w)(?:km/sa|km|cm²|m²|cm|m|g|kg|s|h|min|L|mL|TL|saat|dakika)(?!\w)')


def signature(text):
    tokens = TOKEN.findall(text.replace('−','-'))
    require(len(tokens) <= 1024)
    require(all(len(t) <= 90 for t in tokens))
    return [hesap.sayı(t) if NUMBER.fullmatch(t) else t for t in tokens]


def numbers(fields, keys):
    return [hesap.sayı(fields[key]) for key in keys.split()]


def fractions(f, text):
    a, op, b = f['inside'].split()
    s, c, t, d = f['tail'].split()
    x, y, u, v = map(hesap.sayı, (a,b,c,d))
    first = hesap.ISLEM[op](x,y)
    second = hesap.ISLEM[s](first,u)
    last = hesap.ISLEM[t](second,v)
    prefix = ''
    if text.startswith('Çarpan ve böleni'):
        prefix = f'({a} {op} {b}) {s} {c} {t} {d} '
    steps = [f'{x} {op} {y} = {first}']
    for left, symbol, right, result in ((first,s,u,second),(second,t,v,last)):
        expression = f'{left} {symbol} {right}'
        if symbol=='÷' and f'÷ ({right})' in text and right.denominator > 1:
            expression += f' = {left} × {1/right}'
        steps.append(f'{expression} = {result}')
    if text.startswith('Adım '):
        steps = [f'{i} {line}' for i,line in enumerate(steps,1)]
    if 'Ondalık sayıyı' in text:
        steps.append(f'{last} = {last}' + (f' = {last}' if text.splitlines()[-1].count('=')==2 else ''))
    return prefix + ' '.join(steps)


def linear(f, text):
    def split(side):
        k, op, n = side.split()
        return hesap.katsayı(k[:-1]), int(op+n)

    def term(k):
        return ('-' if k==-1 else '' if k==1 else str(k))+'x'

    a,b = split(f['left'])
    c,d = split(f['right'])
    x = Fraction(d-b,a-c)
    prefix = ''
    if text.startswith(('Sol taraf','Sağ taraf')):
        prefix = f"{f['left']} = {f['right']} "
    elif text.startswith('Sağdaki'):
        prefix = term(c)+' '
    elif text.startswith('x terimlerini'):
        prefix = f'x x {a-c} '
    elif text.startswith('Yine x'):
        prefix = 'x '
    elif text.startswith("x'li"):
        prefix = 'x '
    steps = (f'{term(a)} - ({term(c)}) = {d} - ({b}) '
             f'{term(a-c)} = {d-b} x = {d-b} / {a-c} = {x}')
    for u,w in ((a,b),(c,d)):
        steps += f" {u}·{x} {'+' if w>=0 else '-'} {abs(w)} = {u*x+w}"
    return prefix+steps


def system(f, text):
    def row(line):
        x, sign, y = line.split()
        return hesap.katsayı(x[:-1]), hesap.katsayı(sign+y[:-1])

    a,b = row(f['line1'])
    d,e = row(f['line2'])
    c,h = int(f['rhs1']), int(f['rhs2'])
    det, dx, dy = a*e-b*d, c*e-b*h, a*h-c*d
    x,y = Fraction(dx,det),Fraction(dy,det)
    prefix = ''
    if text.startswith('Katsayılar değişmediği'):
        prefix = f"D {f['line1']} = {c} {f['line2']} = {h} "
    return (prefix+f'D = ({a})({e}) - ({b})({d}) = {det} '
            f'Dx = ({c})({e}) - ({b})({h}) = {dx} x = {dx} / {det} = {x} '
            f'Dy = ({a})({h}) - ({c})({d}) = {dy} y = {dy} / {det} = {y} '
            f'{a}·{x} + {b}·{y} = {c} {d}·{x} + {e}·{y} = {h}')


def difference(f, text):
    day = hesap.tarih(*f['start'].split())
    end = hesap.tarih(*f['end'].split())
    # En fazla yanıtta verilen aralıklar kadar çalış. Gün gün dizi oluşturma.
    lengths, steps = [], []
    def date(d):
        return f'{d.day} {hesap.AY[d.month-1]} {d.year}'

    for line in text.splitlines():
        if '→' not in line:
            continue
        left, right = line.split(' → ')
        right, n = right.split(': ')
        require(len(left.split())==len(right.split())==3)
        require(hesap.tarih(*left.split()) == day)
        until = hesap.tarih(*right.split())
        length = (until-day).days
        require(0 < length and str(length)==n and until<=end)
        steps.append(f'{date(day)} → {date(until)} {length}')
        lengths.append(n)
        day = until
    require(day==end and lengths)
    if len(lengths)>1:
        steps.append(' + '.join(lengths)+' = '+str(sum(map(int,lengths))))
    return ' '.join(steps)


def weekday(f, text):
    start = hesap.tarih(*f['date'].split())
    n = int(f['days'])
    end = start + timedelta(days=n)
    day, last = hesap.GUN[start.weekday()], hesap.GUN[end.weekday()]
    weeks, days = divmod(n,7)
    prefix = ''
    if text.startswith(('Başlangıç günü yine','Bu kez')):
        prefix = day+' '
    if not days:
        steps = f'{n} {weeks}'
    elif '7 günde' in text:
        steps = f'7 {n} = 7 × {weeks} + {days} {day} {days} {last}'
    elif 'hafta' in text:
        steps = f'{n} {weeks} {days} {day} {days} {last}'
    else:
        require(n==days)
        steps = f'{day} {days} {last}'
    return prefix+steps+f" {f['date']} {n} {end.day} {hesap.AY[end.month-1]} {end.year}"


def division(f, text):
    x,y = int(f['x']),int(f['y'])
    a,b = x,y
    steps = []
    while b:
        q,r = divmod(a,b)
        steps.append(f'{a} = {q} × {b} + {r}')
        a,b = b,r
    if len(steps)>1:
        steps.append(str(a))
    return ' '.join(steps)+f' {x} {y} = {a} {x} {y} = {x} × {y} ÷ {a} = {x*y//a}'


def factors(f, text):
    n = int(f['x'])
    steps, primes = [], Counter()
    # Bölme adımını ve bölenlerin çarpan listesindeki yerini ayrı doğrula.
    _, canonical = hesap.beklenen(f"{n} sayısını asal çarpanlarına ayırın.")
    for item in canonical.split(' = ')[1].split(' × '):
        p,_,power = item.partition('^')
        p = int(p)
        primes[p] = int(power or 1)
        for _ in range(primes[p]):
            steps.append(f'{n} ÷ {p} = {n//p}')
            n //= p
    if text.startswith('Yine'):
        steps.insert(0,'1')
    elif 'en küçük asal böleni ' in text.splitlines()[0]:
        steps.insert(0,f"{f['x']} {min(primes)}")
    elif text.startswith('Bu kez'):
        steps.insert(0,f['x'])
    if 'kez bölen' in text:
        steps.extend(f'{p} {count}' for p,count in primes.items() if count>1)
    return ' '.join(steps)


def conversion(f, text):
    u,v = f['src'],f['dst']
    scale = next(table for table in hesap.BIRIM if u in table and v in table)
    big,small = sorted((u,v),key=scale.get,reverse=True)
    k = Fraction(scale[big],scale[small])
    x = hesap.sayı(f['x'])
    require(UNIT.findall(text)==[big,small] and f'1 {big} = {k} {small}' in text)
    return f"1 = {k} {x} {'×' if big==u else '÷'} {k} = {x*scale[u]/scale[v]}"


def savings(f, text):
    start,inc,goal = numbers(f,'start inc goal')
    need = goal-start
    weeks,rem = divmod(need,inc)
    k = weeks+bool(rem)
    prefix = ''
    for intro, values in (('Başlangıç yine',(start,inc)), ('Haftalık',(inc,goal)),
                          ('Başlangıç tutarını',(start,)), ('Her hafta',(inc,)),
                          ('Hedef yine',(goal,)), (f'{start} TL',(start,goal))):
        if text.startswith(intro):
            prefix = ' '.join(map(str,values))+' '
    steps = f'{goal} - {start} = {need} '
    if rem:
        steps += f'{need} = {inc} × {weeks} + {rem} {weeks} {start+inc*weeks} '
    else:
        steps += f'{need} ÷ {inc} = {weeks} '
    return prefix+steps+f'{k} {start} + {inc} × {k} = {start+inc*k}'


def shopping(f, text):
    u,n,v,m,pay = numbers(f,'p n p2 m paid')
    total = u*n+v*m
    if 'Bir defterle' in text:
        require(n==m and (f['item'], f['item2'])==('defter','kalem'))
        steps = f'{u} + {v} = {u+v} {n} × {u+v} = {total}'
    else:
        items = [s.split()[0].lower() for s in text.splitlines() if ' × ' in s]
        require(items==[f['item'], f['item2']])
        steps = f'{n} × {u} = {u*n} {m} × {v} = {v*m} {u*n} + {v*m} = {total}'
    prefix = f'{pay} ' if 'TL.' in text.splitlines()[0] and '×' not in text.splitlines()[0] else ''
    return prefix+steps+f' {pay} - {total} = {pay-total}'


def speed(f, text):
    x,u,y,v = numbers(f,'x u y v')
    a,b = x/u,y/v
    avg = (x+y)/(a+b)
    prefix = ''
    units = ['saat','saat','km','saat','km/sa','km/sa','km/sa']
    if text.startswith('Hızları'):
        prefix = f'{u} {v} '
        units = ['km/sa','km/sa']+units
    elif text.startswith('Mesafeler'):
        prefix = f'{x} {y} '
        units = ['km','km']+units
    require(UNIT.findall(text)==units)
    steps = (f'{x} ÷ {u} = {a} {y} ÷ {v} = {b} {x} + {y} = {x+y} '
             f'{a} + {b} = {a+b} = ÷ = {x+y} ÷ {a+b} = {avg} ')
    if a==b:
        steps += f'{u} + {v} ÷ 2 = {avg}'
    else:
        steps += f'{u} {v} {u if a>b else v}'
    return prefix+steps+f' {avg}'


def discount(f, text):
    price,off,tax = numbers(f,'price off tax')
    cut = price*off/100
    net = price-cut
    vat = net*tax/100
    prefix = f'%{off} %{tax} ' if '%' in text else ''
    return (prefix+f'{price} × {off} ÷ 100 = {cut} {price} - {cut} = {net} '
            f'{net} × {tax} ÷ 100 = {vat} {net} + {vat} = {net+vat}')


def age(f, text):
    p,n,k = numbers(f,'age years ratio')
    child = (p+n)/k
    prefix = '' if text.startswith('Çocuğun') else f'{n} {k} '
    return (prefix+f'x {n} = {p} + {n} = {p+n} = x + {n} {p+n} = {k}(x + {n}) '
            f'x + {n} = {p+n} ÷ {k} = {child} x = {child} - {n} = {child-n}')


def recipe(f, text):
    n,m,x,y = numbers(f,'n m flour sugar')
    require(UNIT.findall(text)==['g','g'])
    require(re.findall(r'(?m)^(Un|Şeker):',text)==['Un','Şeker'])
    prefix = '' if text.startswith('Ölçek') else f'{n} {m} '
    return prefix+f'{m} ÷ {n} = {m/n} {x} × {m} ÷ {n} = {x*m/n} {y} × {m} ÷ {n} = {y*m/n}'


def work(f, text):
    x,y = numbers(f,'x y')
    a,b = 1/x,1/y
    h = 1/(a+b)
    steps = f'{a} {b} {a} + {b} = {a+b} '
    if 'Süre =' in text:
        require(UNIT.findall(text)==['saat','saat'])
        return steps+f'= 1 ÷ {a+b} = {h} {h} × 60 = {60*h} {60*h}'
    require(UNIT.findall(text)==['saat','dakika'])
    return steps+f'1 ÷ {a+b} = {h} {h} × 60 = {60*h}'


CHECKS = {'Kesirli işlem': fractions, 'Denklem': linear, 'Denklem sistemi': system,
          'Birim dönüşümü': conversion, 'EBOB ve EKOK': division, 'Asal çarpanlar': factors,
          'Gün farkı': difference, 'Takvim': weekday, 'Birikim': savings, 'Para üstü': shopping,
          'Ortalama hız': speed, 'İndirim ve KDV': discount, 'Yaş': age,
          'Tarif ölçekleme': recipe, 'Musluk': work}


def verify(problem, text):
    if problem.rule.label in ('Para üstü','İndirim ve KDV','Birikim'):
        require(set(UNIT.findall(text)) <= {'TL'})
    expected = CHECKS[problem.rule.label](problem.fields,text)
    require(signature(text)==signature(expected))
