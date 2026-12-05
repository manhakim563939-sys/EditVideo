# Aimi Curtain — Penerangan jenis langsir & kain (TikTok / Reels)

Sumber: Drive › "penerangan jenis langsir dan material" (2:48, 1080×1920, 50fps). `public/main.mp4` ialah proksi 30fps
sumber itu dan tidak disimpan dalam Git (220MB): jana semula dengan
`ffmpeg -i <sumber> -an -vf fps=30 -c:v libx264 -crf 18 -pix_fmt yuv420p public/main.mp4`.

7 video, semua 1440×2560 (2K), 30fps, CRF 17, AAC 256k:

| Fail | Isi | Potongan sumber (s) |
|---|---|---|
| `AimiCurtain_Penerangan_Penuh_2K.mp4` | Video penuh: 3 jenis jahitan, kain & bajet, 3 jenis kain + harga, faktor harga, CTA | 0.9–167.7 |
| `AimiCurtain_Pendek1_Eyelet_2K.mp4` | Eyelet, paling ramai pilih | 5.2–18.6 + 106.1–112.05 |
| `AimiCurtain_Pendek2_SFold_2K.mp4` | S fold / ripple fold | 18.7–52.45 + 98.6–103.05 |
| `AimiCurtain_Pendek3_SingaporePleat_2K.mp4` | Singapore pleat | 52.45–75.8 |
| `AimiCurtain_Pendek4_KainBajet_2K.mp4` | Kenapa harga langsir berbeza (kali 2/3/4) | 75.8–80.3 + 83.5–94.05 + 103.1–115.15 |
| `AimiCurtain_Pendek5_JenisKain_2K.mp4` | Basic RM30 / Medium RM39 / Premium RM48 semeter | 115.1–153.45 |
| `AimiCurtain_Pendek6_FaktorHarga_2K.mp4` | Apa yang tentukan harga + CTA nombor telefon | 112.0–115.15 + 153.45–167.74 |

Sari kata asal dibuang dengan crop dan diganti sari kata baru yang dibetulkan (`audio/edits.py`).
Tiada muzik latar (suara Aimi sahaja). Potongan & sari kata: `audio/edits.py` → `src/edits.json`.
Render: `npx remotion render src/index.ts <Penuh|Pendek1..6> out/x.mp4 --scale=1.3333333333333333 --crf=17`.
