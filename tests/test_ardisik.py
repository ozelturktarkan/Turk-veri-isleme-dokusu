"""Yeni sayılarla bağlam, zincirin kesilmesi ve yanlış kabul sınamaları."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
# Test keşfinde DOKU_HOME ayarlanmadan veri deposunu açma.
def setUpModule():
    global diyalog, ardisik, ara_islem
    import diyalog
    from cozum import ardisik, ara_islem


class FollowupTests(unittest.TestCase):
    def passed(self, *pairs):
        state, reason, info = diyalog.check(pairs, True, True)
        self.assertEqual(state, 'gecti', reason)
        self.assertTrue(all(t['durum']=='gecti' for t in info['turlar']))
        return info['turlar']

    def refused(self, *pairs):
        state, reason, info = diyalog.check(pairs, True, True)
        self.assertIn(state, ('incele','ayir'), reason)
        return info['turlar']

    def test_equations_update_then_stop(self):
        first = ("x'i bulun: 2x + 2 = x + 5", 'x = 3')
        second = ('Sol taraf aynı kalsın. Sağ taraf x + 8 olursa x kaç olur?', 'x = 6')
        third = ('Sağ tarafı değiştirmeden sol tarafa 3x + 2 yazsak x kaç çıkar?', 'x = 3')
        turns = self.passed(first,second,third)
        self.assertEqual([t.get('dayanak') for t in turns],[None,1,2])
        self.refused(first,second,(third[0], 'x = 3/2'))
        turns = self.refused(first,(second[0], 'x = 3'),third)
        self.assertNotIn('dayanak',turns[2])
        turns = self.refused((first[0],'x = 6'),second)
        self.assertNotIn('dayanak',turns[1])
        self.refused(first,(second[0].replace('x + 8','2x + 8'),'x = 6'))
        self.refused(first,('Konuyu değiştir.', 'Olur.'),second)
        self.refused(first,('2 + 3','5'),second)

    def test_keep_coefficients_in_order(self):
        pair = ('Denklem sistemini çözün:\nx + y = 4\nx - y = 2','x = 3, y = 1')
        q = 'Katsayıları koruyup sağ tarafları sırasıyla -3 ve 5 yaparsak çözüm ne olur?'
        self.passed(pair,(q,'x = 1, y = -4'))
        self.refused(pair,(q,'x = 1, y = 4'))
        self.refused(pair,('İlk denklem aynı kalsın. İkinci denklemi 2x + 2y = 8 yaparsak çözüm ne olur?',
                           'x = 3, y = 1'))

    def test_units_and_intermediate_steps(self):
        pair = ('2 km kaç m eder?', '2000 m')
        q = 'Aynı dönüşümü 3 kilometre için de yapar mısın?'
        a = '1 km = 1000 m.\n3 × 1000 = 3000\n\n**Cevap:** 3000 m'
        self.assertTrue(self.passed(pair,(q,a))[1]['ara_islem'])
        for wrong in (a.replace('1000','1001',1), a.replace('×','÷'), a.replace(' m.',' m².'),
                      a.replace('3000 m','3000 km'), a.replace('3000\n','3001\n'),
                      '**Cevap:** 8 m\n'+a, 'x'*4097, None, True):
            self.refused(pair,(q,wrong))
        for other in (q.replace('kilometre','metre'), q+' Sonuca 5 ekle.', q.replace('3','0/0'),
                      q.replace('3','2'*3000), '3 km için de sonucu santimetre cinsinden yazar mısın?'):
            self.refused(pair,(other,a))

    def test_fraction_order_and_signs(self):
        first = ('Tam olarak hesaplayın; sonuç tam sayı değilse en sade kesir olarak verin: '
                 '(-1/2 + 1) × 3 ÷ 2', '3/4')
        q = 'Parantezin içi aynı kalsın. Devamı “÷ 2 × 3” olursa ne çıkar?'
        self.passed(first,(q,'3/4'))
        self.refused(first,(q,'6/8'))
        self.refused(first,(q.replace('÷ 2','÷ 0'),'3/4'))
        self.refused(first,('Bunu da adım adım hesaplar mısın?\n(-1/2 + 1) ÷ 2 × 3','3/4'))

    def test_calendar_validates_weekdays(self):
        first = ('28 Şubat 2024 bir Çarşamba günüdür. 1 gün sonra haftanın hangi günüdür ve tarih nedir?',
                 'Perşembe, 29 Şubat 2024')
        q = ('Başlangıç yine haftanın aynı gününe denk geliyor. 6 Mart 2024 tarihinden 1 gün '
             'sonra hangi tarihe ve haftanın hangi gününe ulaşırız?')
        self.passed(first,(q,'Perşembe, 7 Mart 2024'))
        self.refused(first,(q.replace('6 Mart','7 Mart'),'Cuma, 8 Mart 2024'))
        self.refused(first,(q.replace('6 Mart','31 Şubat'),'Cuma, 8 Mart 2024'))
        self.refused(first,('Bir de 7 Mart 2024 Cuma gününden 1 gün ileri gidelim. Tarih ve haftanın günü ne olur?',
                            'Cuma, 8 Mart 2024'))

    def test_dates_must_be_contiguous(self):
        first = ('1 Mart 2025 ile 8 Mart 2025 arasında kaç gün vardır (başlangıç günü sayılmaz, bitiş günü sayılır)?','7 gün')
        q = 'Peki 28 Şubat 2024 ile 2 Mart 2024 arasında aynı kuralla kaç gün var?'
        a = '28 Şubat 2024 → 1 Mart 2024: 2\n1 Mart 2024 → 2 Mart 2024: 1\n2 + 1 = 3\n**Cevap:** 3 gün'
        self.passed(first,(q,a))
        self.refused(first,(q,a.replace('\n1 Mart','\n29 Şubat')))
        self.refused(first,(q,a.replace('28 Şubat 2024','28 Şubat')))

    def test_payment_is_not_answer(self):
        first = ('Ece, tanesi 4 TL olan 2 kitap ve tanesi 1 TL olan 2 ayraç alıyor. '
                 'Ece ödemeyi 30 TL ile yapıyor. Ece ne kadar para üstü alır?', '20 TL')
        q = ('Bu kez Ali tanesi 6 TL olan 2 defter ve tanesi 1 TL olan 3 kalem alsın. '
             'Aynı tutarla ödeme yaparsa ne kadar para üstü alır?')
        self.passed(first,(q,'15 TL'))
        self.refused(first,(q,'5 TL'))
        self.refused(first,(q.replace('Aynı tutarla','Yeterli parayla'),'15 TL'))
        self.refused((first[0],'30 TL'),(q,'15 TL'))

    def test_rounding(self):
        first = ('Bir ceketin fiyatı 100 TL. Ceket %50 indirimli satılıyor ve indirimli fiyata %1 KDV ekleniyor. '
                 'Son fiyat nedir? Tam yarım kuruşu yukarı yuvarlayın.', '50,50 TL')
        q = 'Peki aynı oranlarla 1 TL tutarındaki bir ceket kaça gelir? Tam yarım kuruşu yine yukarı yuvarla.'
        self.passed(first,(q,'0,51 TL'))
        self.refused(first,(q,'0,50 TL'))
        self.refused((first[0].split(' Tam yarım')[0],first[1]),(q,'0,51 TL'))

    def test_every_rule_has_step_check(self):
        self.assertEqual(ardisik.RULES.keys(),ara_islem.CHECKS.keys())
