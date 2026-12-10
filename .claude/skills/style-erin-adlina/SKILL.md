---
name: "style-erin-adlina"
description: "Style \"erin adlina\": edit atau buat video talking-head 9:16 gaya editorial majalah mewah (cover RELIEF serif Didone, nombor emas, subtitle kata kunci emas, cop merah BUKAN, notifikasi bank, keratan berita bertampal, sparkle, confetti, checklist). Guna bila user sebut style erin adlina / style majalah."
---

# Style Erin Adlina (Editorial Majalah Mewah)

Guna skill ni bila user minta "style erin adlina" (atau "style majalah") untuk EDIT video talking-head yang dia upload, atau BUAT video explainer kewangan/edukasi baru. Rujukan asal: video TikTok "RELIEF – The Budget 2027 Issue" (tax relief vs tax refund).

PENTING: tiru GAYA sahaja. Jangan letak handle, watermark, nama atau logo pencipta asal dalam hasil. Guna handle/nama user sendiri; kalau tiada, tanya atau biarkan kosong.

## 0. Profil user (guna secara automatik)
- Nama: Huda Azman — "Kakak AIA Johor", ejen takaful AIA Public Takaful (Johor)
- Handle TikTok & Instagram: **@aiajb_huda** (sama untuk kedua-dua)
- Anugerah: AIA Elite Pro Life Planner 2022, AIA Health Advisor 2023, AIA Life Advisor 2024
- Niche: Takaful · Hijabstyling · Family. Platform: TikTok + IG Reels (9:16)
- Letak handle kecil (kicker emas, huruf kecil) di cover pembuka & penutup sahaja; jangan watermark sepanjang video
- Jangan masukkan nombor telefon/link WhatsApp dalam video melainkan user minta

## 1. Format
- 9:16, 1080x1920, 30 fps, H.264 (crf 18) + AAC 192k, faststart
- Footage penuh skrin (bukan dalam kad). Semua grafik di SEPERTIGA ATAS (y 80–620) supaya muka tak tertutup
- Subtitle di tengah-bawah dada (y≈1150–1250). Elak kanan bawah (UI TikTok)

## 2. Palet
| Peranan | Warna |
|---|---|
| Tajuk cover / teks utama overlay | putih #FFFFFF (atau krim #F5EFE3) |
| Nombor & kata kunci penting | emas gradient #E6CC8F → #C9A465 → #B8925A |
| Kata kunci dalam subtitle | emas #E3C27A |
| Kotak subtitle | hitam #141414 @ 75% opacity, radius 6 |
| Kad (notifikasi, bubble, pill) | putih #FFFFFF, teks #111, shadow lembut 0 8px 24px rgba(0,0,0,.35) |
| "Salah" / cop / coret | merah cop #C8102E (dengan tekstur dakwat lusuh) |
| Label kecil (kicker) | putih/emas 70% opacity |
Latar footage: gelap hangat (coklat-charcoal), jangan cerahkan; grade sedikit warm, kontras sederhana.

## 3. Tipografi (HANYA dua keluarga + satu sans)
- Tajuk cover / nombor besar: serif Didone tebal berkontras tinggi — Bodoni Moda 900 atau Playfair Display 900. Cover 150–170px, nombor 110–130px, letter-spacing −1px
- Quote / definisi / perkataan penekanan: serif ITALIC nipis (Playfair Display Italic 400 / Cormorant Italic), 48–64px
- Kicker / label: sans huruf besar kecil 20–24px, letter-spacing 0.3em (Inter 600). Cth "THE BUDGET 2027 ISSUE", "CONTOH", "LET ME EXPLAIN", "SOMEONE:", "YOU STILL NEED TO UNDERSTAND"
- Subtitle: sans tebal (Inter 700 / SF Pro Bold) 40–44px, 2–4 perkataan sekali, SATU kata kunci warna emas
- Font dari npm: @fontsource/bodoni-moda, @fontsource/playfair-display, @fontsource/inter (Google Fonts selalunya tak boleh dicapai)

## 4. Katalog effect (guna ikut kandungan)
1. **Cover majalah (hook & outro)** — kicker kecil + tajuk 1 perkataan besar (cth "RELIEF"). Letak layer tajuk DI BELAKANG kepala (segmentasi orang, cth mediapipe/rembg) supaya kepala tutup sedikit huruf, macam cover sebenar. Outro: cover sama datang balik + "COVER STORY" + italic "X ≠ Y" (loop)
2. **Subtitle perkataan-demi-perkataan** — kotak hitam, kata kunci emas, sepanjang video kecuali bila grafik besar sedang tunjuk ayat sama
3. **Keratan berita bertampal** — screenshot artikel (putih) dengan pita selotep krim di bucu, rotate ±2°, shadow; masuk pop 0.9→1.03→1. Sumber kedua bertindih sedikit (kolaj). Kapsyen sumber kecil di bawah
4. **Nombor besar emas** — kicker kecil di atas ("SO MAKSUDNYA… KITA SEMUA DAPAT") + perkataan italic/serif kecil + angka emas besar ("extra RM3,000")
5. **Sparkle + sunburst** — 4–6 bintang 4-bucu emas berkelip (scale 0→1→0.8, stagger), sunburst garis halus emas 15% opacity berputar perlahan di belakang kepala. Untuk momen positif/terima kasih
6. **Kad definisi kamus** — kicker "LET ME EXPLAIN" + istilah italic + "(n.)" kecil + definisi serif 2 baris, kata penting italic
7. **Notifikasi bank palsu** — kad putih bulat (radius 24) ala iOS: ikon bank, "Incoming transfer", jumlah tebal. Masuk slide turun 40px + blur 10→0 (0.3s). JANGAN guna logo bank sebenar
8. **Coret + cop "BUKAN"** — garis merah melintang dilukis kiri→kanan (0.25s), kemudian cop getah merah senget −8° tekstur lusuh, masuk scale 1.4→1 + shake kecil (0.2s)
9. **Pill info** — kapsul gelap border putih tipis, teks kecil ("falls within your 18% tax bracket"), fade+naik 10px
10. **Formula visual** — dua nilai serif besar sebelah-menyebelah ("RM3,000   18%"), kemudian berubah (crossfade/scale) ke jawapan
11. **Jawapan besar** — italic kecil "you save approximately" + nombor emas besar + italic "in tax"; nombor boleh count-up 0.6s. Tutup dengan cop merah kecil "BUKAN RM3,000"
12. **Cop disclaimer** — cop merah "PROPOSED" / "BELUM LULUS" sebelah keratan berita
13. **Speech bubble** — bubble putih dengan ekor, label "SOMEONE:" + quote italic dalam tanda petik. Untuk suara orang lain
14. **Pull-quote** — 2 baris serif italic putih besar ("Tax relief is / a bonus."), tiada kotak
15. **Checklist berperingkat** — kicker + baris italic, setiap baris ada ✓ bulat emas, muncul TEPAT bila disebut; perkataan terakhir italic
16. **Confetti** — kepingan emas/merah/putih jatuh dari atas 1.5s, untuk "Congratulations" (boleh sarkastik)
17. **Punch-in zoom & jump cut** — buang semua jeda; zoom 1.0 → 1.1–1.2 pada penekanan (cut terus atau ease 0.2s); tukar tahap zoom setiap jump cut supaya nampak macam dua kamera

## 5. Gerak (prinsip)
- Grafik masuk TEPAT pada perkataan yang disebut (−0.05s), keluar bila topik bertukar. Jangan biar grafik lama di skrin
- Default masuk: fade + scale 0.95→1, 6–8 frame, ease-out. Keluar: fade 4–5 frame
- Cop: scale 1.4→1 back-out + rotate. Kad: slide + blur. Teks besar: fade + sedikit tracking (letter-spacing 0.05em→0)
- Tiada linear; tiada transisi flashy (tiada slash wipe/spin). Elegan dan tenang
- Satu grafik utama di skrin pada satu masa (paling banyak 2 jika bertindih kolaj)

## 6. Bunyi
- Suara: highpass 70Hz → compressor ringan → loudnorm I=−14 TP=−1.5
- SFX halus sahaja: "ding" lembut untuk notifikasi, "thud" untuk cop, shimmer untuk sparkle, pop kertas untuk confetti, swish halus untuk keratan berita
- Muzik: pilihan, piano/lo-fi mewah perlahan, volume rendah, duck ikut suara. Tawarkan versi tanpa muzik untuk trending sound

## 7. Cara kerja
1. Salin video ke folder kerja; ffprobe; contact sheet untuk faham kandungan & posisi kepala
2. Transkrip + timestamp perkataan (faster-whisper; language='ms' + initial_prompt istilah topik; campur BM/English). Betulkan salah dengar; yang tak pasti tanya user
3. Rancang: hook cover → poin dengan nombor/definisi/kad → "BUKAN" twist → checklist/pull-quote → outro cover callback. Pilih effect dari §4 ikut apa yang disebut
4. Segmentasi orang untuk layer cover di belakang kepala (hanya bahagian cover)
5. Overlay: HTML dengan render(t) deterministik, screenshot frame telus (puppeteer/playwright, omitBackground)
6. Komposit Python: footage (zoom/jump cut) → layer belakang-kepala → orang → overlay depan → subtitle; encode libx264 via pipe
7. Audio mix + SFX, mux, faststart
8. Semak contact sheet + burst frame pada setiap grafik; pastikan muka tak tertutup dan grafik tak bertindih
9. Hantar MP4; senaraikan apa perlu disahkan (angka, ejaan, sumber berita, handle)

## 8. Struktur cerita (template)
1. Hook: cover "TAJUK" + subtitle soalan
2. Berita/fakta: keratan bertampal + nombor emas
3. Salah faham: notifikasi/anggapan → coret + "BUKAN"
4. Penerangan: kad definisi → formula → jawapan besar emas
5. Nasihat: speech bubble "orang cakap…" → pull-quote → checklist ✓
6. Penutup: cover callback "X ≠ Y" + soalan kepada penonton
