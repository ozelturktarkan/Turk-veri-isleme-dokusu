"""Önceki kullanıcı sorusunun alanlarını güncelleyerek yeni bir hesap kur.

Kalıplar yalnızca sabit metin ve türü sınırlı alanlar içerir. Kullanıcının
tam iletisi bir kalıba uymalıdır. Yanıttan veya kayıt etiketinden girdi alma.
"""
from dataclasses import dataclass
import re
from string import Formatter

import hesap
import odeme
from . import ara_islem
from .ortak import require


NUM = r'[0-9]{1,12}'
VALUE = NUM + r'(?:[.,/]' + NUM + ')?'
INT = r'-?[0-9]{1,8}'
COEFF = r'-?[0-9]{0,8}'
SIDE = COEFF + r'x [+-] [0-9]{1,8}'
LINE = COEFF + r'x [+-] [0-9]{0,8}y'
DATE = r'[0-9]{1,2} (?:' + '|'.join(hesap.AY) + r') [0-9]{4}'
WEEKDAY = '|'.join(hesap.GUN)
UNITS = dict(km='kilometre', m='metre', cm='santimetre', s='saniye', min='dakika',
             h='saat', g='gram', kg='kilogram', mL='mililitre', L='litre',
             **{'m²':'metrekare', 'cm²':'santimetrekare'})
SYMBOL = {name: u for u, long in UNITS.items() for name in (u, long)}
RULES = {}


def pattern(text, types):
    parts = []
    seen = set()
    for literal, key, _, _ in Formatter().parse(text):
        parts.append(re.escape(literal))
        if key is not None:
            if key in seen:
                parts.append(f'(?P={key})')
            else:
                parts.append(f'(?P<{key}>{types[key]})')
                seen.add(key)
    return re.compile(''.join(parts))


class Rule:
    def __init__(self, label, question, forms, **types):
        self.label = label
        self.question = question
        self.first = pattern(question, types)
        self.follow = tuple(pattern(form, types) for form in forms)
        RULES[label] = self


Rule('Kesirli işlem',
     'Tam olarak hesaplayın; sonuç tam sayı değilse en sade kesir olarak verin: ({inside}) {tail}', [
    'Parantezin içi aynı kalsın. Devamı “{tail}” olursa ne çıkar?',
    'Aynı parantezden sonra “{tail}” işlemlerini yapsak sonuç ne olur?',
    'Sadece parantezin içini {inside} olarak değiştirsek sonuç ne olur?',
    'Çarpan ve bölen aynı kalsın. Parantezde {inside} olsaydı ne bulurduk?',
    'Peki ({inside}) {tail} işlemini de aynı sırayla yapar mısın?',
    'Şu ifadeyi de aynı şekilde hesaplar mısın?\n({inside}) {tail}',
    'Aynı yöntemi ({inside}) {tail} için uygularsak ne çıkar?',
    'Bir de ({inside}) {tail} işlemini yapalım. Sonucu yine en sade biçimde verir misin?',
    'Bu defa sayıları değiştirelim. ({inside}) {tail} kaç eder?',
    'Bunu da adım adım hesaplar mısın?\n({inside}) {tail}'],
    inside=rf'-?{VALUE} [+-] -?{VALUE}', tail=rf'[×÷] -?{VALUE} [×÷] -?{VALUE}')

Rule('Denklem', "x'i bulun: {left} = {right}", [
    'Sol taraf aynı kalsın. Sağ taraf {right} olursa x kaç olur?',
    'Sağ tarafı değiştirmeden sol tarafa {left} yazsak x kaç çıkar?',
    'Peki denklem {left} = {right} olursa x kaç olur?',
    'Bir de şu denklemde aynı işlemleri yapar mısın?\n{left} = {right}',
    'Aynı yolla {left} = {right} denklemini de çözebilir misin?',
    'Bu kez {left} = {right} olsun. x değerini bulup kontrol eder misin?',
    'Şunu da benzer şekilde çözelim mi?\n{left} = {right}',
    'Burada da x’i yalnız bırakabilir misin?\n{left} = {right}'],
    left=SIDE, right=SIDE)

SYSTEM = '{line1} = {rhs1}\n{line2} = {rhs2}'
Rule('Denklem sistemi', 'Denklem sistemini çözün:\n'+SYSTEM, [
    'Katsayıları koruyup sağ tarafları sırasıyla {rhs1} ve {rhs2} yaparsak çözüm ne olur?',
    'İlk denklem aynı kalsın. İkinci denklemi {line2} = {rhs2} yaparsak çözüm ne olur?',
    'İkinci denklemi koruyup ilkini {line1} = {rhs1} olarak değiştirirsek x ve y kaç çıkar?',
    *[prefix+'\n'+SYSTEM for prefix in (
        'Bir de şu sistemi aynı yöntemle çözer misin?',
        'Peki denklemler böyle olsaydı x ve y kaç çıkardı?',
        'Bu kez şu iki denklemi birlikte çözebilir miyiz?',
        'Aynı kuralı şu sisteme de uygular mısın?',
        'Şu örnekte de determinantları kullanarak çözümü gösterir misin?',
        'Yeni katsayılarla da deneyelim. Bu sistemin çözümü nedir?',
        'Cramer kuralıyla bir örnek daha yapabilir miyiz?',
        'Şu sistem için de x ve y değerlerini bulup kontrol eder misin?')]],
    line1=LINE, line2=LINE, rhs1=INT, rhs2=INT)

Rule('Birim dönüşümü', '{x} {src} kaç {dst} eder?', [
    'Peki {x} {src} için sonuç kaç {dst} olur?',
    'Aynı dönüşümü {x} {src} için de yapar mısın?',
    'Bir de {x} {src} değerini çevirebilir misin?',
    '{x} {src} olsaydı kaç {dst} ederdi?',
    'Bu kez {x} {src} ile aynı işlemi yapsak ne buluruz?',
    '{x} {src} için de sonucu {dst} cinsinden yazar mısın?'],
    x=VALUE, src='|'.join(SYMBOL), dst='|'.join(SYMBOL))

Rule('Asal çarpanlar', '{x} sayısını asal çarpanlarına ayırın.', [
    'Peki {x} sayısı için ne buluruz?',
    '{x} sayısını da aynı yöntemle ayırır mısın?',
    'Bir de {x} için asal çarpanları gösterebilir misin?',
    'Aynı işlemi {x} için yapsak sonuç ne olur?',
    'Bu kez sayı {x} olsun. Asal çarpanlara ayırırken bölme adımlarını da gösterir misin?'],
    x=r'[1-9][0-9]{0,7}')

Rule('EBOB ve EKOK', "{x} ve {y} sayılarının EBOB ve EKOK'unu bulun.", [
    'Peki {x} ve {y} için ikisini de bulur musun?',
    'Aynı hesabı {x} ile {y} için de yapabilir miyiz?',
    'Sayılar {x} ve {y} olursa EBOB ve EKOK kaç olur?',
    'Bir de {x} ve {y} ile Öklid algoritmasını kullanıp iki sonucu da gösterir misin?',
    'Bu defa {x} ile {y} alalım. İki sonuç ne çıkar?'],
    x=r'[1-9][0-9]{0,11}', y=r'[1-9][0-9]{0,11}')

Rule('Musluk', 'Bir musluk bir depoyu {x} saatte, başka bir musluk aynı depoyu {y} saatte dolduruyor. '
     'İki musluk birlikte açılırsa depo kaç dakikada dolar?', [
    'Peki musluklar tek başlarına aynı depoyu sırasıyla {x} ve {y} saatte doldursaydı, '
    'birlikte açıldıklarında depo kaç dakikada dolardı?'], x=NUM, y=NUM)

Rule('Tarif ölçekleme', '{n} kişilik bir tarifte {flour} g un ve {sugar} g şeker kullanılıyor. '
     '{m} kişi için kaç gram un ve şeker gerekir?', [
    'Kişi sayıları değişmesin. İlk tarifte {flour} g un ve {sugar} g şeker olsaydı yeni miktarlar ne olurdu?',
    'Aynı oranlama ile {n} kişilik tarifteki {flour} g un ve {sugar} g şekeri {m} kişiye göre ayarlar mısın?',
    'Bir de {n} kişilik tarifte {flour} g un ve {sugar} g şeker kullanıldığını düşünelim. {m} kişiye ne kadar gerekir?'],
    n=NUM, m=NUM, flour=VALUE, sugar=VALUE)

Rule('Birikim', '{name}{suffix} {start} TL birikimi var ve her hafta {inc} TL ekliyor. '
     'Kaç tam hafta sonra {name}{suffix} en az {goal} TL parası olur?', [
    'Başlangıç tutarı ve haftalık birikim aynı kalsın. {goal} TL hedefine kaç haftada ulaşılır?',
    'Yalnızca başlangıçtaki parayı {start} TL yapsak aynı hedefe kaç haftada ulaşılır?',
    'Başlangıç tutarı ve hedef aynı kalsın. Her hafta {inc} TL eklersem kaç hafta gerekir?',
    'Her hafta yine aynı miktarı ekleyelim. Başta {start} TL varsa {goal} TL hedefine kaç haftada ulaşırız?',
    'Haftalık tutarı değiştirmeden, {start} TL ile başlayınca en az {goal} TL biriktirmek kaç hafta sürer?',
    'Aynı parayla başlayıp haftada {inc} TL eklesek {goal} TL hedefine ne zaman ulaşırız?',
    'Hedefi sabit tutalım. İlk birikim {start} TL, haftalık ekleme {inc} TL olursa kaç hafta gerekir?',
    'Peki {start} TL ile başlayıp haftada {inc} TL eklersem en az {goal} TL biriktirmem kaç hafta sürer?',
    'Bu kez {name} başlangıçta {start} TL ile yola çıksın. Haftada {inc} TL biriktirirse {goal} TL hedefine ilk ne zaman ulaşır?',
    'Aynı hesabı {start} TL başlangıç ve haftada {inc} TL birikimle yapar mısın? Hedef en az {goal} TL.',
    'Bir de {name} için hesaplayalım. Şu an {start} TL var, her hafta {inc} TL ekleniyor. Kaç tam hafta sonra en az {goal} TL olur?'],
    name=odeme.NAME, suffix=r"['’]n?[ıiuü]n", start=odeme.PRICE, inc=odeme.PRICE, goal=odeme.PRICE)

Rule('İndirim ve KDV', 'Bir ceketin fiyatı {price} TL. Ceket %{off} indirimli satılıyor ve indirimli '
     'fiyata %{tax} KDV ekleniyor. Son fiyat nedir?', [
    'İndirim ve KDV oranları aynı kalsın. Ceketin etiket fiyatı {price} TL olsaydı ne öderdim?',
    'Peki aynı oranlarla {price} TL tutarındaki bir ceket kaça gelir?',
    'Yalnızca başlangıç fiyatını {price} TL yaparsak son fiyat ne olur?',
    'Bir de {price} TL üzerinden aynı indirimi ve KDV’yi uygular mısın?',
    'Ceket indirimden önce {price} TL olsa aynı oranlarla toplam kaç TL öderim?',
    'Bu kez etiket fiyatı {price} TL olsun. Oranları değiştirmeden tekrar hesaplar mısın?',
    'KDV oranı değişmesin. {price} TL fiyatlı cekete %{off} indirim uygulanırsa ne öderim?',
    '{price} TL tutarındaki cekete aynı indirimi yapıp ardından %{tax} KDV eklersek fiyat ne olur?',
    'Bir de {price} TL üzerinden %{off} indirim ve indirimli tutara %{tax} KDV ile hesaplar mısın?'],
    price=odeme.PRICE, off=VALUE, tax=VALUE)

Rule('Yaş', 'Bir ebeveyn {age} yaşında. {years} yıl sonra ebeveynin yaşı, çocuğunun o zamanki yaşının '
     '{ratio} katı olacak. Çocuk şimdi kaç yaşında?', [
    'Aynı koşullarda ebeveyn bugün {age} yaşında olsa çocuk kaç yaşında olurdu?',
    'Yaşların oranı bu kez de aynı olsun. Ebeveyn bugün {age} yaşındaysa ve bu oran {years} yıl sonra sağlanacaksa çocuk bugün kaç yaşındadır?',
    'Peki ebeveynin bugünkü yaşı {age} olsa ve {years} yıl sonra aynı kat ilişkisi sağlansa çocuğun bugünkü yaşı ne olur?',
    'Bu kez ebeveyn {age} yaşında. {years} yıl sonra yaşı çocuğunun o zamanki yaşının {ratio} katı olacaksa çocuk bugün kaç yaşında?'],
    age=NUM, years=NUM, ratio=NUM)

BASKET = 'tanesi {p} TL olan {n} {item} ve tanesi {p2} TL olan {m} {item2}'
Rule('Para üstü', '{name}, '+BASKET+' alıyor. {name} ödemeyi {paid} TL ile yapıyor. '
     '{name} ne kadar para üstü alır?', [
    basket+' '+payment
    for basket in (
        'Bu kez {name} '+BASKET+' alsın.',
        'Bu sefer {name}, '+BASKET.replace('tanesi', 'birim fiyatı')+' alsın.',
        'Bir alışveriş daha hesaplayalım. {name} '+BASKET.replace(' ve ', ' ile ')+' alıyor.',
        'Şu sepeti de hesaplar mısın? {name} '+BASKET+' alıyor.')
    for payment in ('Aynı tutarla ödeme yaparsa ne kadar para üstü alır?',
                    'Ödediği tutar önceki örnekle aynıysa para üstü ne olur?',
                    'Aynı miktarda para verirse kaç TL geri alır?',
                    '{paid} TL verirse ne kadar para üstü alır?')],
    name=odeme.NAME, p=odeme.PRICE, p2=odeme.PRICE, paid=odeme.PRICE,
    n=r'[1-9][0-9]{0,7}', m=r'[1-9][0-9]{0,7}',
    item=r'[a-zçğıöşüâîû]{1,40}', item2=r'[a-zçğıöşüâîû]{1,40}')

Rule('Ortalama hız', '{name} önce {x} km yolu {u} km/sa hızla, ardından {y} km yolu {v} km/sa hızla '
     'gidiyor. Tüm yolculuğun ortalama hızı kaç km/sa olur?', [
    'Hızları ve sıralarını değiştirmeyelim. {name} ilk etapta {x} km, ikinci etapta {y} km gitse ortalama sürati ne olur?',
    '{name} aynı iki mesafeyi sırasıyla {u} km/sa ve {v} km/sa hızla gitse ortalama sürati kaç çıkar?',
    'Bu kez {name} önce {x} km yolu {u} km/sa, sonra {y} km yolu {v} km/sa hızla gidiyor. Aynı yöntemle ortalama sürati bulabilir misin?',
    'Peki {name} ilk {x} km boyunca {u} km/sa, sonraki {y} km boyunca {v} km/sa hızla gitse yolculuğun ortalama sürati ne olur?',
    'Bir de {name} için hesaplayalım. İlk etap {x} km ve hız {u} km/sa, ikinci etap {y} km ve hız {v} km/sa. Ortalama sürat kaç km/sa olur?'],
    name=odeme.NAME, x=VALUE, y=VALUE, u=VALUE, v=VALUE)

Rule('Gün farkı', '{start} ile {end} arasında kaç gün vardır (başlangıç günü sayılmaz, bitiş günü sayılır)?', [
    'Peki {start} ile {end} arasında aynı kuralla kaç gün var?',
    'Bir de {start} ile {end} arasını aynı şekilde hesaplar mısın?',
    '{start} ile {end} arasındaki gün sayısını da bulabilir misin? İlk günü yine sayma.',
    'Bu kez başlangıç {start}, bitiş {end} olsun. Aynı şekilde sayınca kaç gün eder?',
    'Aynı hesabı {start} ile {end} için yapar mısın?',
    'Tarihleri değiştirelim. {start} ile {end} arasında yine başlangıcı hariç tutarsak kaç gün kalır?'],
    start=DATE, end=DATE)

Rule('Takvim', '{date} bir {weekday} günüdür. {days} gün sonra haftanın hangi günüdür ve tarih nedir?', [
    'Başlangıç yine haftanın aynı gününe denk geliyor. {date} tarihinden {days} gün sonra hangi tarihe ve haftanın hangi gününe ulaşırız?',
    'Peki aynı yöntemle {date} tarihinden {days} gün sonrasını da bulabilir misin? Haftanın günü de olsun.',
    'Bu defa {date} tarihinden başlayalım. {days} gün ilerlersek haftanın hangi gününe ve hangi tarihe geliriz?',
    'Bir de {date} {weekday} gününden {days} gün ileri gidelim. Tarih ve haftanın günü ne olur?'],
    date=DATE, weekday=WEEKDAY, days=r'[0-9]{1,6}')


@dataclass(frozen=True)
class Problem:
    rule: Rule
    fields: dict
    rounding: str = ''

    def question(self):
        return self.rule.question.format_map(self.fields) + self.rounding


def start(q):
    if not isinstance(q, str) or len(q) > 1024:
        return
    q = q.strip().replace('\r\n', '\n')
    rounding = ''
    if q.startswith('Bir ceketin'):
        for suffix in (hesap.YUKARI, hesap.KURUS):
            if q.endswith(' '+suffix):
                rounding = ' '+suffix
                q = q[:-len(rounding)]
                break
    for rule in RULES.values():
        m = rule.first.fullmatch(q)
        if m:
            return Problem(rule, m.groupdict(), rounding)


def advance(prev, q):
    require(isinstance(q, str) and len(q) <= 1024)
    q = q.strip().replace('\r\n', '\n')
    label, old = prev.rule.label, prev.fields
    rounding = prev.rounding
    if label == 'İndirim ve KDV':
        if q.endswith(' Tam yarım kuruşu yine yukarı yuvarla.'):
            require(rounding == ' '+hesap.YUKARI)
            q = q.removesuffix(' Tam yarım kuruşu yine yukarı yuvarla.')
        elif q.endswith(' Sonucu en yakın kuruşa yuvarla.'):
            rounding = ' '+hesap.KURUS
            q = q.removesuffix(' Sonucu en yakın kuruşa yuvarla.')
    for form in prev.rule.follow:
        match = form.fullmatch(q)
        if not match:
            continue
        new = match.groupdict()
        if label == 'Birim dönüşümü':
            for unit in ('src', 'dst'):
                if unit in new:
                    new[unit] = SYMBOL[new[unit]]
                    require(new[unit] == old[unit])
        if label == 'Takvim':
            weekday = hesap.GUN[hesap.tarih(*new['date'].split()).weekday()]
            if q.startswith('Başlangıç yine'):
                require(weekday == old['weekday'])
            require(new.setdefault('weekday', weekday) == weekday)
        if label == 'Gün farkı':
            require(hesap.tarih(*new['start'].split()) <= hesap.tarih(*new['end'].split()))
        return Problem(prev.rule, old | new, rounding)
    raise ValueError('Takip sorusu çözülemedi.')


def validate(problem, a, result):
    """Hem bağımsız hem yeniden kurulan tur aynı denetimden geçer."""
    if result[0] != 'gecti':
        return result
    if not isinstance(a, str) or len(a) > 4096 or a.count('**Cevap:**') > 1:
        return 'incele', 'Bağlam için tek ve okunabilir bir sonuç gerekli.'
    label = problem.rule.label
    info = dict(result[2]) if len(result)==3 else {}
    info.update(sablon=label, cozuldu=True)
    try:
        name, value = hesap.beklenen(problem.question())
        require(name==label)
        if label=='Para üstü':
            require(value>=0 and odeme.FINAL.fullmatch(a.rsplit('**Cevap:**',1)[-1].strip()))
            info['beklenen'] = odeme.tl(info['fark_kurus'])+' TL'
        elif label=='Birim dönüşümü':
            info['beklenen'] = f'{value[0]} {value[1]}'
        elif label=='Gün farkı':
            require(value>=0)
        info.setdefault('beklenen', hesap.göster(value)[:600])
        head, marker, final = a.partition('**Cevap:**')
        if marker and head.strip():
            require(final.strip() and not re.search(
                r'(?i)\b(?:yanlıştır|yanlış|değildir|geçersiz|hatalı|hesaplanamaz)\b',head))
            ara_islem.verify(problem, head.strip())
            info['kanit'] = 'Soru girdileri, sayısal ara adımlar ve sonuç'
            info['ara_islem'] = True
        else:
            info['kanit'] = 'Soru girdileri ve sonuç'
        return 'gecti', result[1], info
    except (ValueError, ArithmeticError, KeyError, StopIteration):
        return 'incele', 'Koşullar veya ara işlemler hesapla doğrulanamadı.', info


def check(prev, q, a):
    try:
        problem = advance(prev, q)
        require(isinstance(a, str) and len(a)<=4096)
        full = problem.question()
        result = hesap.check(full, a)
        require(result)
        result = validate(problem, a, result)
        if (result[0]=='gecti' and not result[2].get('ara_islem')
                and any(cue in q for cue in ('adım adım', 'bölme adımlarını', 'kontrol eder misin',
                                              'determinantları', 'Öklid algoritmasını'))):
            return ('incele','İstenen çözüm adımları doğrulanamadı.',result[2]), None
        return result, problem if result[0]=='gecti' else None
    except (ValueError, ArithmeticError, KeyError):
        return ('incele', 'Takip sorusunun koşulları veya yanıtı güvenle doğrulanamadı.',
                dict(cozuldu=False)), None
