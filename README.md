# EditVideo

`output/vox_style_edit.mp4` — klip asal (VID-20260928-WA0017) dengan background dibuang dan diedit semula gaya Vox:
latar kertas bertekstur + grid, subjek sebagai potongan "sticker" bergaris putih, kad tajuk animasi,
diagram (ikon orang, carta duit menurun, garis masa 2 tahun, kiraan RM), cop "TETAP PEMBAZIRAN", dan sari kata.

`vox_render.py` — skrip render (perlukan frame 30fps + mask `rembg u2net_human_seg` + font Google).

## Wakaf tapak kubah Masjid Al-Muttaqin, Taman Selasih

`output/masjid_al_muttaqin_wakaf.mp4` — rakaman ajakan menyumbang, disulam dengan infografik (62.5s, 9:16).
Kod dalam `masjid/`: `overlay.html` (infografik + kapsyen), `audio.py` (suara + kesan bunyi), `build.sh` (render penuh).
Angka, akaun dan nombor telefon diambil daripada poster rasmi masjid.
