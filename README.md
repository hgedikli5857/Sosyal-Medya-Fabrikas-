# Sosyal Medya Fabrikası 🏭

Composio üzerinden Instagram hesabını **profesyonelce yönetmek** için hazır bir araç seti.
Profil bilgisi çekme, gönderi ve istatistik (insights) listeleme, fotoğraf & carousel
paylaşımı, **zamanlanmış paylaşım**, yorum yönetimi ve DM gönderme özelliklerini içerir.

> Instagram bağlantısı ve tüm kimlik doğrulama (OAuth, token yenileme) Composio
> tarafında yönetilir. Bu proje sadece Composio API'sini çağırır — senin API
> anahtarınla.

---

## 🔐 Önce güvenlik

- **API anahtarını asla koda yazma, sohbete yapıştırma veya git'e gönderme.**
- Anahtar yalnızca `.env` dosyasında durur; `.gitignore` bu dosyayı git'ten dışlar.
- Anahtar sızarsa Composio panelinden hemen yenile (revoke & regenerate).

---

## 🚀 Kurulum

```bash
# 1) Bağımlılıkları kur
pip install -r requirements.txt

# 2) Ortam dosyasını hazırla
cp .env.example .env
#    .env dosyasını aç ve COMPOSIO_API_KEY değerini gir.
```

`.env` içeriği:

| Değişken | Açıklama |
|---|---|
| `COMPOSIO_API_KEY` | Composio API anahtarın (app.composio.dev → Settings → API Keys) |
| `COMPOSIO_USER_ID` | Instagram'ı bağladığın kullanıcı kimliği (genelde `default`) |
| `INSTAGRAM_ACCOUNT_ID` | (İsteğe bağlı) Instagram Business Account ID |

---

## ✅ İlk kontrol: bağlantıyı ve araçları doğrula

```bash
# Composio'nun hesabında sunduğu gerçek Instagram araçlarını (slug) listeler
python -m src.cli discover
```

Bu komut, Composio'daki güncel araç isimlerini gösterir. Eğer bir slug
`src/instagram_manager.py` içindeki sabitlerden farklıysa, oradaki değeri
`discover` çıktısındaki gerçek isimle güncelle. (Composio zaman zaman araç
isimlerini değiştirebilir; bu komut her zaman güncel doğruyu verir.)

---

## 📋 Komutlar

```bash
# Profil / hesap bilgisi
python -m src.cli profile

# Son gönderileri listele
python -m src.cli media --limit 5

# Bir gönderinin istatistikleri (erişim, beğeni, etkileşim...)
python -m src.cli insights <MEDIA_ID>

# Tek fotoğraf paylaş
python -m src.cli post --image "https://.../foto.jpg" --caption "Merhaba 🌿 #wellness"

# Çoklu görselli (carousel) gönderi
python -m src.cli carousel --images a.jpg b.jpg c.jpg --caption "Galeri"

# Video / Reels paylaş
python -m src.cli reel --video "https://.../video.mp4" --caption "Yeni Reel 🎬"

# Analitik özet raporu (son gönderilerin istatistikleri)
python -m src.cli report --limit 10

# Yorumları gör / yanıtla / sil
python -m src.cli comments <MEDIA_ID>
python -m src.cli reply <COMMENT_ID> "Teşekkürler! 🙏"
python -m src.cli delete-comment <COMMENT_ID>

# Bir gönderideki yorumlara toplu (otomatik) yanıt
python -m src.cli auto-reply <MEDIA_ID> "Teşekkürler! DM'den detay yazabilirsin 🌿" --limit 20

# DM
python -m src.cli conversations
python -m src.cli dm <RECIPIENT_ID> "Merhaba, nasıl yardımcı olabilirim?"
```

---

## 🗓️ Zamanlanmış paylaşım (içerik takvimi)

`content/posts.example.yaml` dosyasını kopyalayıp kendi takvimini oluştur:

```bash
cp content/posts.example.yaml content/posts.yaml
# posts.yaml içindeki time, caption, image/images alanlarını düzenle
```

Çalıştır:

```bash
# Tek seferlik kontrol: zamanı gelmiş gönderileri yayınla ve çık
python -m src.cli schedule --file content/posts.yaml --once

# Sürekli çalışan mod: her 60 saniyede bir kontrol eder
python -m src.cli schedule --file content/posts.yaml --interval 60
```

- Zamanı geçmiş veya `time` alanı boş olan gönderiler ilk kontrolde yayınlanır.
- Yayınlanan gönderiler `content/.published_state.json` içinde işaretlenir, böylece
  aynı gönderi iki kez paylaşılmaz.
- Sürekli mod için `screen`, `tmux`, `nohup` veya bir `cron` görevi kullanabilirsin.

---

## 🧩 Programatik kullanım

```python
from src.instagram_manager import InstagramManager

ig = InstagramManager()
print(ig.get_account_info())
ig.create_photo_post("https://.../foto.jpg", caption="Merhaba #wellness")
```

---

## 📁 Proje yapısı

```
.
├── src/
│   ├── config.py             # .env + Composio istemcisi
│   ├── instagram_manager.py  # çekirdek Instagram işlemleri
│   ├── scheduler.py          # içerik takvimi zamanlayıcısı
│   └── cli.py                # komut satırı arayüzü
├── content/
│   └── posts.example.yaml    # içerik takvimi örneği
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🎨 İçerik üretimi

Bu depoda ayrıca Sağlık & Wellness / Network Marketing odaklı Türkçe içerik üretmeye
yardımcı olan **sosyal-medya-asistani** becerisi mevcuttur (caption, hashtag, içerik
takvimi önerileri). Önce içerikleri bu asistanla üretip, ardından buradaki
`post` / `schedule` komutlarıyla yayınlayabilirsin.

---

## ⚠️ Notlar

- Instagram üzerinden görsel paylaşmak için **Instagram Business/Creator hesabı** ve
  bir Facebook Sayfası bağlantısı gerekir (Instagram Graph API şartı). Composio
  bağlantısını kurarken bunu sağlamış olman gerekir.
- Görsel URL'leri Instagram tarafından indirilebilecek, **halka açık** adresler olmalıdır.
- Composio araç isimleri (slug) değişebilir; sorun yaşarsan önce `discover` komutunu çalıştır.
