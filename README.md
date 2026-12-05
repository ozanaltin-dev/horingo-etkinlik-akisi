# Horingo etkinlik akışı (yalnızca test)

Biletix'in herkese açık etkinlik listesinden (site haritası + etkinlik sayfalarındaki
schema.org verisi) Denizli etkinliklerini günde iki kez çeker ve
`public/events-denizli.json` dosyasına yazar. Horingo mobil uygulamasının test
sürümü bu dosyayı okur.

- Çalışma: GitHub Actions, Türkiye saatiyle 06:00 ve 15:00. Elle çalıştırmak için
  Actions → "Etkinlikleri güncelle" → Run workflow.
- Yerelde: `python fetch_events.py --city denizli`
- Etkinlikler değişmediyse dosya yazılmaz, kayıt oluşmaz.
- Bubilet otomatik erişimi engellediği için kullanılmıyor.

**Bu akış geçicidir.** Bilet firmalarıyla anlaşma yapılınca kapatılacak; uygulama
backend'in `GET /events?city=` ucuna bağlanacak.

## Dosya biçimi

```json
{
  "city": "Denizli",
  "updatedAt": "2026-12-06T00:00:00+00:00",
  "count": 24,
  "events": [{
    "id": "biletix-5FXDE",
    "title": "İki Şehrin Hikayesi",
    "category": "Sahne",
    "startDate": "2026-12-09T20:00:00+03:00",
    "venue": "Nihat Zeybekci Kültür Merkezi - Mehmet Gazi Salonu",
    "district": "Pamukkale",
    "lat": 37.75, "lng": 29.09,
    "imageUrl": "https://…",
    "price": 550, "currency": "TRY",
    "ticketUrl": "https://www.biletix.com/etkinlik/…",
    "source": "biletix"
  }]
}
```

Kategoriler: Konser, Sahne (tiyatro, stand-up), Çocuk, Spor, Sergi, Gastronomi, Atölye, Diğer.
