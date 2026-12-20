"""İşlev gövdeleri için AST referansları ve örnek testlerin ayrı doğrulaması.

Veriden işlev yüklenmez. Bir assert ifadesinden yalnız sınırlı sabitler okunur.
Beklenen dönüş değeri Doku'nun kendi, görevle sınırlı hesabından gelir.
"""
import ast
from fractions import Fraction
import math
import re
import unicodedata

from .ortak import require


# Kalıbın tamamı, imza ve çıktı koşulları birlikte eşleşmeli.
PROMPTS = {
    'pair': ('İki sayının toplamı', 'farklı indeksler, ilk uygun çift veya None',
             'Bir tam sayı listesi ve bir hedef değer veriliyor. Toplamı hedefe eşit, farklı konumlardaki '
             'iki sayının indekslerini (i, j) biçiminde döndüren @ (nums, target) adlı bir Python fonksiyonu '
             'yazın. i < j olmalı. Birden fazla çözüm varsa herhangi birini, çözüm yoksa None döndürün. '
             'Beklenen çalışma süresi O(n) olsun.'),
    'words': ('Türkçe sözcük sıklığı', 'Türkçe I/İ, harf dışı ayraçlar',
              'Türkçe bir metinde her kelimenin kaç kez geçtiğini bir sözlük olarak döndüren @ (text) adlı '
              'bir Python fonksiyonu yazın. Ardışık harfler bir kelime oluştursun. Diğer karakterler ayraç '
              'olsun. Türkçe büyük ve küçük harfleri eşleştirin ve anahtarları küçük harfle yazın.'),
    'brackets': ('Parantez eşleme', 'üç tür parantez ve iç içe sıralama',
                 'Bir metindeki normal, köşeli ve süslü parantezlerin doğru sırayla açılıp kapandığını '
                 'denetleyen @ (s) adlı bir Python fonksiyonu yazın. Diğer karakterleri yok sayın. '
                 'Tüm parantezler doğru eşleşiyorsa True, aksi hâlde False döndürün.'),
    'search': ('İkili arama', 'sıralı girdi, eşleşen indeks veya -1',
               'Küçükten büyüğe sıralanmış bir listede ikili arama yapan @ (sorted_list, target) adlı bir '
               'Python fonksiyonu yazın. Hedef listedeyse eşleşen bir indeksi, yoksa -1 döndürün.'),
    'unique': ('Tekrar kaldırma', 'ilk görülme sırası',
               'Sözlük anahtarı olarak kullanılabilen öğelerden oluşan bir listede tekrarları kaldıran '
               '@ (items) adlı bir Python fonksiyonu yazın. Öğelerin ilk görülme sırasını koruyun.'),
    'palindrome': ('Palindrom', 'harfler, rakamlar ve karakter başına lower',
                   'Yalnızca harf ve rakamları dikkate alarak bir metnin palindrom olup olmadığını belirleyen '
                   '@ (s) adlı bir Python fonksiyonu yazın. Her karakteri Python’un lower yöntemiyle küçük '
                   'harfe çevirerek karşılaştırın. Boş metin için True döndürün.'),
}


def prompt(template):
    before, after = template.split('@ ')
    signature, end = after.split(')',1)
    tick = chr(96)
    return re.compile(re.escape(before+tick)+r'([A-Za-z][A-Za-z0-9_]{0,63})'+
                      re.escape(signature+')'+tick+end))


PATTERNS = {key:prompt(row[2]) for key,row in PROMPTS.items()}

# Bunlar yalnızca söz dizimi ağacı karşılaştırması için okunur.
BODIES = {
    'pair': """
def FUNCTION(nums, target):
    seen = {}
    for j, x in enumerate(nums):
        if target - x in seen:
            return (seen[target - x], j)
        seen.setdefault(x, j)
    return None
""",
    'words': """
from collections import Counter
from unicodedata import normalize

def FUNCTION(text):
    text = normalize('NFC', text).translate(str.maketrans('Iİ', 'ıi')).lower()
    words = ''.join(c if c.isalpha() else ' ' for c in text).split()
    return dict(Counter(words))
""",
    'brackets': """
def FUNCTION(s):
    pairs = {')':'(', ']':'[', '}':'{'}
    stack = []
    for c in s:
        if c in '([{':
            stack.append(c)
        elif c in pairs:
            if not stack or stack.pop() != pairs[c]:
                return False
    return not stack
""",
    'search': """
def FUNCTION(sorted_list, target):
    lo, hi = 0, len(sorted_list) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if sorted_list[mid] == target:
            return mid
        if sorted_list[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
""",
    'unique': """
def FUNCTION(items):
    seen = set()
    result = []
    for x in items:
        if x not in seen:
            seen.add(x)
            result.append(x)
    return result
""",
    'palindrome': """
def FUNCTION(s):
    cleaned = [c.lower() for c in s if c.isalpha() or c.isdigit()]
    return cleaned == cleaned[::-1]
""",
    'mean2': """
from statistics import mean

def FUNCTION(values):
    return [mean((values[i - 1], values[i])) for i in range(1, len(values))]
""",
}


def body(kind, name):
    return BODIES[kind].replace('FUNCTION',name)


def scalar(node):
    sign = 1
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):
        sign,node = -1,node.operand
    require(isinstance(node,ast.Constant))
    value = node.value
    if type(value) in (int,float):
        require(abs(value)<=10**100 and math.isfinite(value))
        return sign*value
    require(sign==1 and type(value) is str and len(value)<=256)
    return value


def items(node):
    require(isinstance(node,ast.List) and len(node.elts)<=64)
    return [scalar(x) for x in node.elts]


def expected(node):
    if isinstance(node,ast.List):
        return items(node)
    if isinstance(node,ast.Tuple):
        require(len(node.elts)==2)
        pair = tuple(map(scalar,node.elts))
        require(all(type(i) is int for i in pair))
        return pair
    if isinstance(node,ast.Dict):
        require(len(node.keys)<=64)
        result = {}
        for k,v in zip(node.keys,node.values):
            key,value = scalar(k),scalar(v)
            require(type(key) is str and key not in result and type(value) is int)
            result[key] = value
        return result
    return scalar(node)


def reference(kind, args):
    """Sonuç ile örneğin kapsadığı durumları döndür. Kullanıcı kodu çağrılmaz."""
    require(len(args)==(2 if kind in ('pair','search') else 1))
    if kind in ('brackets','palindrome','words'):
        text = scalar(args[0])
        require(type(text) is str)
        if kind=='words':
            s = unicodedata.normalize('NFC',text).replace('I','ı').replace('İ','i').lower()
            counts = {}
            for word in ''.join(c if c.isalpha() else ' ' for c in s).split():
                counts[word] = counts.get(word,0)+1
            cases = {'empty' if not text else 'text'}
            if {'I','İ'}<=set(text):
                cases.add('turkish')
            if any(c.isdigit() for c in text):
                cases.add('separator')
            return counts, cases
        if kind=='brackets':
            s = ''.join(c for c in text if c in '()[]{}')
            while any(p in s for p in ('()','[]','{}')):
                s = s.replace('()','').replace('[]','').replace('{}','')
            cases = {'bad' if s else 'good'}
            if any(c not in '()[]{}' for c in text):
                cases.add('other')
            return not s, cases
        chars = [c.lower() for c in text if c.isalpha() or c.isdigit()]
        ok = all(chars[i]==chars[-1-i] for i in range(len(chars)//2))
        cases = {'empty' if not text else 'good' if ok else 'bad'}
        if any(c.isdigit() for c in text):
            cases.add('digit')
        if any(c.isnumeric() and not c.isdigit() and not c.isalpha() for c in text):
            cases.add('non_digit')
        return ok, cases
    if kind=='unique' and isinstance(args[0],ast.Call):
        # Yalnız list('...') gösterimi. İfade ya da çağrı çalıştırma.
        call = args[0]
        require(isinstance(call.func,ast.Name) and call.func.id=='list' and
                not call.keywords and len(call.args)==1)
        s = scalar(call.args[0])
        require(type(s) is str and len(s)<=64)
        values = list(s)
    else:
        values = items(args[0])
    if kind=='unique':
        require(all(type(x) in (int,str) for x in values))
        kept = list(dict.fromkeys(values))
        return kept, {'empty' if not values else 'repeat' if len(values)>len(kept) else 'unique'}
    if kind=='mean2':
        require(all(type(v) in (int,float) for v in values))
        means = [float((Fraction(a)+Fraction(b))/2) for a,b in zip(values,values[1:])]
        cases = {'empty' if not values else 'single' if len(values)==1 else 'window'}
        if any(y!=int(y) for y in means):
            cases.add('fraction')
        return means, cases
    target = scalar(args[1])
    require(all(type(v) is int for v in [*values,target]))
    if kind=='pair':
        # Aynı toplamı veren çiftlerde gövdenin seçeceği j ve sonra i önceliği.
        for j in range(1,len(values)):
            for i in range(j):
                if values[i]+values[j]==target:
                    return (i,j), {'found','equal' if values[i]==values[j] else 'distinct'}
        return None, {'absent'}
    require(kind=='search' and sorted(values)==values)
    lo, hi = 0,len(values)-1
    while lo<=hi:
        mid = (lo+hi)//2
        if values[mid]==target:
            return mid, {'found'}
        if target<values[mid]:
            hi = mid-1
        else:
            lo = mid+1
    return -1, {'absent' if values else 'empty'}


COVERAGE = {
    'pair': {'distinct','equal','absent'},
    'words': {'empty','turkish','separator'},
    'brackets': {'good','bad','other'},
    'search': {'found','absent','empty'},
    'unique': {'empty','repeat'},
    'palindrome': {'good','bad','empty','digit','non_digit'},
    'mean2': {'empty','single','window','fraction'},
}


def verify_examples(kind, name, module):
    require(2<=len(module.body)<=24)
    covered, seen = set(),set()
    for stmt in module.body:
        require(isinstance(stmt,ast.Assert) and stmt.msg is None)
        test = stmt.test
        if kind in ('brackets','palindrome'):
            negative = isinstance(test,ast.UnaryOp) and isinstance(test.op,ast.Not)
            call, answer = (test.operand,False) if negative else (test,True)
        else:
            require(isinstance(test,ast.Compare) and len(test.ops)==1)
            call, output = test.left,test.comparators[0]
            if isinstance(test.ops[0],ast.Is):
                require(kind=='pair' and isinstance(output,ast.Constant) and output.value is None)
                answer = None
            else:
                require(isinstance(test.ops[0],ast.Eq))
                answer = expected(output)
        last = kind=='mean2' and isinstance(call,ast.Subscript)
        if last:
            index = scalar(call.slice)
            require(type(index) is int and index==-1)
            call = call.value
        require(isinstance(call,ast.Call) and not call.keywords and
                isinstance(call.func,ast.Name) and call.func.id==name)
        signature = ast.dump(call)
        require(signature not in seen)
        seen.add(signature)
        correct, cases = reference(kind,call.args)
        if last:
            require(correct)
            correct = correct[-1]
        if kind=='search':
            require(type(answer) is int)
        if kind=='unique':
            require(isinstance(answer,list) and all(type(x) in (str,int) for x in answer))
        require(correct==answer)
        covered.update(cases)
    require(COVERAGE[kind]<=covered)
    return len(module.body)


def check_note(kind, note):
    """Yalnız ilgili terimlerin satır içi gösterimine izin ver."""
    note = note.removesuffix('Örnek testler').strip()
    if not note:
        return
    terms = {'pair':('O(n)',), 'search':('O(log n)',),
             'palindrome':('\x60isdigit()\x60','\x60isalpha()\x60','\x60lower()\x60','\x60½\x60')}
    for term in terms.get(kind,()):
        note = note.replace(term,' ')
    require(re.fullmatch(r'[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû.,’\' \n]+',note))
    require(not re.search(r'(?i)\b(?:import|from|def|class|assert|exec|eval|pass|return|raise|yield|global|del)\b',note))
