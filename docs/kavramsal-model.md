# Kavramsal Model: Kişisel Finans Takip Uygulaması

Bu doküman, uygulamanın veritabanı tasarlanmadan önceki **kavramsal modelini** anlatır: sistemde hangi varlıklar (nesneler) var, her birinin hangi bilgileri tuttuğu, varlıkların birbirine nasıl bağlandığı ve hangi kurallara uyulması gerektiği.

Kavramsal model, tabloları ve veri tiplerini düşünmeden önce **"neyi takip ediyoruz?"** sorusunun cevabıdır. Bir sonraki adım olan ER diyagramı ([er-diyagrami.png](../diyagram/er-diyagrami.png)) bu modelin PostgreSQL tablolarına dönüştürülmüş hâlidir.

![Kavramsal model](../diyagram/kavramsal-model.png)

**Gösterim:** dikdörtgen = varlık, eşkenar dörtgen = ilişki, 1 / N = kardinalite (bir / çok). Kalın çizgi zorunlu katılımı gösterir: örneğin her işlem mutlaka bir hesaba bağlıdır, ama bir hesabın hiç işlemi olmayabilir.

---

## 1. Sistemin amacı

Kullanıcı; banka, nakit ve kredi kartı hesaplarındaki para hareketlerini kaydeder, bunları kategorilere ayırır, kategori bazında aylık bütçe koyar ve birikim hedeflerini takip eder. Sistem bu kayıtlardan aylık özet, bütçe durumu ve hesap bakiyelerini hesaplar.

## 2. Varlıklar ve nitelikleri

| Varlık | Ne anlatır? | Temel nitelikler (anahtar **kalın**) |
|---|---|---|
| **Kullanıcı** | Uygulamayı kullanan kişi | **kullanıcı no**, ad, soyad, e-posta, kayıt tarihi |
| **Hesap** | Paranın durduğu yer: banka hesabı, cüzdan, kredi kartı | **hesap no**, hesap adı, hesap türü, açılış bakiyesi |
| **Kategori** | Para hareketinin ne için olduğu (Maaş, Market, Kira…) | **kategori no**, kategori adı, tür (gelir / gider) |
| **İşlem** | Tek bir gelir ya da gider kaydı | **işlem no**, tutar, tarih, açıklama |
| **Transfer** | Kullanıcının kendi iki hesabı arasında para aktarımı | **transfer no**, tutar, tarih, açıklama |
| **Tekrarlayan İşlem** | Her ay aynı gün tekrar eden işlemin tanımı (kira, maaş) | **tekrar no**, tutar, ayın günü, açıklama, aktif mi |
| **Bütçe** | Bir kategori için belirli bir aya konan harcama limiti | **bütçe no**, ay, yıl, limit tutarı |
| **Hedef** | Birikim hedefi (tatil fonu, laptop…) | **hedef no**, hedef adı, hedef tutar, biriken tutar, son tarih |

**Türetilen (saklanmayan) bilgiler:** Hesabın *güncel bakiyesi*, aylık *toplam gelir/gider*, bütçede *harcanan ve kalan tutar*, hedefe ulaşmak için *aylık biriktirilmesi gereken tutar*. Bunlar veritabanında ayrı bir alanda tutulmaz, her seferinde işlemlerden hesaplanır. Böylece kayıtlar ile toplamlar hiçbir zaman birbiriyle çelişmez.

## 3. İlişkiler ve kardinaliteler

| # | İlişki | Kardinalite | Açıklama |
|---|---|---|---|
| 1 | Kullanıcı **sahiptir** Hesap | 1 : N | Bir kullanıcının birden çok hesabı olabilir; her hesap tek bir kullanıcıya aittir. |
| 2 | Kullanıcı **tanımlar** Kategori | 1 : N | Her kullanıcı kendi kategorilerini oluşturur. |
| 3 | Kullanıcı **belirler** Bütçe | 1 : N | Bir kullanıcı birçok aylık bütçe koyabilir. |
| 4 | Kullanıcı **koyar** Hedef | 1 : N | Bir kullanıcının birden çok birikim hedefi olabilir. |
| 5 | Hesap **içerir** İşlem | 1 : N | Her işlem tam olarak bir hesapta gerçekleşir. |
| 6 | Kategori **sınıflandırır** İşlem | 1 : N | Her işlem tam olarak bir kategoriye aittir; işlemin gelir mi gider mi olduğu kategoriden anlaşılır. |
| 7 | Kategori **için belirlenir** Bütçe | 1 : N | Bir kategoriye farklı aylar için farklı bütçeler konabilir. |
| 8 | Hesap **gönderir** Transfer | 1 : N | Transferin çıktığı hesap (kaynak). |
| 9 | Hesap **alır** Transfer | 1 : N | Transferin girdiği hesap (hedef). |
| 10 | Hesap / Kategori **kullanır** Tekrarlayan İşlem | 1 : N | Tekrarlayan tanım, hangi hesaptan ve hangi kategoride işlem oluşacağını belirtir. |
| 11 | Tekrarlayan İşlem **üretir** İşlem | 1 : N (isteğe bağlı) | Bir tanımdan her ay bir işlem oluşturulur. Elle girilen işlemlerin bir tanımla bağı yoktur. |

Transfer varlığının Hesap ile **iki ayrı** ilişkisi vardır (gönderir / alır). Bunun sebebi, aynı transferde bir hesabın para veren, diğerinin para alan olmasıdır.

## 4. İş kuralları

1. İşlem, transfer ve tekrarlayan işlem tutarları **sıfırdan büyük** olmalıdır. Gelir mi gider mi olduğu tutarın işaretinden değil, **kategorinin türünden** anlaşılır.
2. Bir kategorinin türü yalnızca **gelir** ya da **gider** olabilir; hesap türü yalnızca **nakit, banka** ya da **kredi kartı** olabilir.
3. Bir hesabın güncel bakiyesi şöyle hesaplanır:
   **açılış bakiyesi + gelirler − giderler + gelen transferler − giden transferler**
4. Transfer gelir ya da gider **sayılmaz**: aylık özeti ve bütçeyi etkilemez, sadece paranın hangi hesapta olduğunu değiştirir. (Örnek: bankadan kredi kartı borcunu ödemek bir harcama değildir; harcama kartla alışveriş yapıldığında zaten kaydedilmiştir.)
5. Bir transferin kaynak ve hedef hesabı **aynı olamaz**.
6. Aynı kullanıcı, aynı kategori için aynı ay ve yıla **yalnızca bir** bütçe koyabilir.
7. Bir bütçenin "harcanan" tutarı, o kategoride o ay yapılan giderlerin toplamıdır; limit aşılırsa kullanıcı uyarılır.
8. Tekrarlayan işlemin günü **1 ile 28 arasında** olmalıdır (her ayda bulunan günler, Şubat dahil).
9. Bir tekrarlayan tanımdan aynı ay için **en fazla bir** işlem oluşturulur. Tanım silinirse daha önce oluşturulan işlemler kalır, sadece tanımla bağları kopar.
10. İşlemi ya da tekrarlayan tanımı olan bir kategori **silinemez** (geçmiş kayıtlar anlamını yitirmesin diye).
11. Hedefin biriken tutarı sıfırın altına düşemez.

## 5. Kavramsal modelden tablolara geçiş

| Kavramsal modeldeki | Veritabanındaki karşılığı |
|---|---|
| Her varlık | Bir tablo (`kullanicilar`, `hesaplar`, `islemler`…) |
| Varlığın anahtarı | `SERIAL PRIMARY KEY` sütunu (`hesap_id` gibi) |
| 1 : N ilişki | "Çok" tarafındaki tabloya eklenen yabancı anahtar (FOREIGN KEY). Örnek: `islemler.hesap_id → hesaplar.hesap_id` |
| Hesap'ın Transfer ile iki ilişkisi | `transferler` tablosunda iki yabancı anahtar: `kaynak_hesap_id` ve `hedef_hesap_id` |
| İsteğe bağlı ilişki (üretir) | Boş bırakılabilen yabancı anahtar: `islemler.tekrar_id` |
| İş kuralları 1, 2, 5, 6, 8 | `CHECK` ve `UNIQUE` kısıtları (veritabanı kuralı zorla uygular) |
| İş kuralları 3, 4, 7, 9, 10, 11 | Uygulama kodunda ve sorgularda uygulanır |

Tabloların tamamı: [sql/01_veritabani.sql](../sql/01_veritabani.sql) · ER diyagramı: [diyagram/er-diyagrami.png](../diyagram/er-diyagrami.png)
