# EditVideo

`output/vox_style_edit.mp4` — klip asal (VID-20260928-WA0017) dengan background dibuang dan diedit semula gaya Vox:
latar kertas bertekstur + grid, subjek sebagai potongan "sticker" bergaris putih, kad tajuk animasi,
diagram (ikon orang, carta duit menurun, garis masa 2 tahun, kiraan RM), cop "TETAP PEMBAZIRAN", dan sari kata.

`vox_render.py` — skrip render (perlukan frame 30fps + mask `rembg u2net_human_seg` + font Google).

`output/wartawan_cuaca_lawak.mp4` — drama pendek "wartawan cuaca" diedit jadi lawak: pakej berita TV
(LIVE, nama Alia/Janna, ticker), B-roll AI (termometer, telur goreng atas jalan, burung depan aircond),
zoom dramatik + "dun dun dun", bulatan "ZON BENCANA" pada ketiak dengan lalat, cahaya syurga pada deodoran,
kad penutup, dan SFX (Epidemic Sound melalui Higgsfield).

`comedy_render.py` — skrip render (perlukan src.mp4, broll/*.png, sfx/*.mp3, fonts Anton/Bangers/Inter).

`output/wartawan_cuaca_lawak_v2.mp4` (53s) — versi v2 dengan jeda dramatik di setiap sambungan: static TV
"menyambung ke lokasi", freeze + zoom, drumroll hitam-putih sebelum "ketiak saya" dan sebelum produk,
hujan 😂 + gelak, "krik... krik..." pada muka selamba Alia, "HMMM...", "WAJIB ADA!".

`output/wartawan_cuaca_lawak_v3.mp4` (46s) — v3: jeda dikurangkan kepada 4 (static ke lokasi, jeda hitam-putih
sebelum "ketiak saya" tanpa drum, gelak natural selepas punchline, "krik... krik..."), gelak natural di penutup.

`output/wartawan_cuaca_lawak_v4.mp4` (46s) — sama seperti v3 tetapi tiada bunyi gelak; diganti bunyi "toink"
(spring kartun) selepas "ketiak saya" dan pada kad penutup.

`output/wartawan_cuaca_lawak_v5.mp4` (46s) — v4 + bunyi & teks "HAA...?" (suara perempuan terkejut) pada reaksi
selamba Alia selepas "ketiak saya", diikuti "krik... krik...".

`output/wartawan_cuaca_lawak_v6.mp4` (47s) — v5 + babak burung lebih dramatik: angin sejuk & ❄️ dari aircond,
zoom mengejut + gegar + warna sejuk pada "aircond" dengan hentakan orkestra, teks "AIRCOND!! 🥶",
jeda 1.1s "AHHH... SEJUKNYA 😌" dengan bunyi angin aircond.

## `output/selfie_01_dramatik.mp4`

Skit "selfie 01" (27.9s, 1080x1920). Suara dan rakaman asal dikekalkan; babak
tanpa dialog (tangan diangkat, tangan ditarik, deodorant keluar) dijadikan
slow-motion. B-roll katak / hazmat / tangan ke langit dijana dengan z_image.

- `selfie_render.py` - potongan, slow-motion, kamera, transition, bunyi
- `selfie_hyperframes/index.html` - motion graphic (HyperFrames), dirender lutsinar
  dengan `npx hyperframes render --format mov` lalu ditindih oleh skrip di atas.
  Folder `assets/` (gsap, font, `plan.js`, `selfie.jpg`) tidak disimpan di sini;
  dua fail terakhir dihasilkan oleh `selfie_render.py plan`.

`output/selfie_01_dramatik_v2.mp4`: subtitle asal di bahagian atas dibuang (crop
melepasi baris 142 px) dan punch-in zoom ditambah ikut dialog (`SHOTS` dalam skrip).

## `output/barang_naik_dramatik.mp4` dan `output/review_produk_dramatik.mp4`

Dua lagi skit (30.9s dan 37.5s) dengan gaya yang sama: suara dan rakaman asal
dikekalkan, subtitle asal dibuang dengan crop, zoom ikut dialog, B-roll z_image.

- `skit_render.py` - enjin umum (potongan, slow-motion, zoom, warna, bunyi)
- `skits/<nama>.py` - tetapan setiap skit (`naik`, `review`)
- `skits/<nama>.html`, `common.js`, `common.css` - motion graphic HyperFrames

## `output/wartawan_cuaca_dramatik.mp4`

Skit pertama diedit semula (47.7s) dengan enjin yang sama (`skits/cuaca.py`,
`skits/cuaca.html`): subtitle asal dibuang, zoom ikut dialog, gelak tidak dipakai.

## `output/baki_rm12_dramatik.mp4`

Skit "baki rm12" (37s): setiap perbelanjaan digunting kecuali deodoran.
Enjin sama, tetapan dalam `skits/rm12.py` dan `skits/rm12.html`.

## `output/overthinking_dramatik.mp4`

Skit "overthinking 01" (32s): "ada bau pelik" rupanya bau bonus.
Enjin sama, tetapan dalam `skits/otk.py` dan `skits/otk.html`. Suara asal lewat 0.26-0.40 saat
berbanding mulut, jadi `VOICE` memainkan suara setiap klip lebih awal.

## `output/kongsi_kereta_dramatik.mp4`

Skit "kongsi kereta" (42s): jimat minyak, tapi IPU dalam kereta naik sampai deodoran keluar.
Enjin sama, tetapan dalam `skits/krt.py` dan `skits/krt.html`. Suara asal lewat 0.22-0.40 saat, dibetulkan ikut klip.

## `output/pinjam_barang_dramatik.mp4`

Skit "pinjam barang" (43s): buku hutang Janna naik sampai RM47.50, yang free cuma deodoran.
Enjin sama, tetapan dalam `skits/pjm.py` dan `skits/pjm.html`. Suara asal lewat 0.2 saat di awal hingga 0.64 saat
di akhir, dibetulkan ikut klip. Bahagian senyap di 34.5-34.7 dan 36.4-36.9 serta hujung klip (38.4 ke atas) dipotong.
Bunyi meme `m_*` dalam `SFX` diambil dari dua klip TikTok yang diberi pengguna; failnya tidak disimpan di sini.

## `output/perbentangan_bos_dramatik.mp4`

Skit "perbentangan bos" (37.4s): slide cantik, tapi markah bos jatuh bila Janna angkat tangan.
Enjin sama, tetapan dalam `skits/bos.py` dan `skits/bos.html`. Sari kata asal di atas, jadi `ROWS` bermula dari baris 166.
Suara asal lewat 0.22 saat di awal hingga 0.66 saat di akhir, dibetulkan ikut klip.
Satu zoom bagi kebanyakan babak. Semua bunyi lawak (`m_*`) dipotong daripada dua klip rujukan pengguna; failnya tidak disimpan di sini.

## `output/interview_kerja_dramatik.mp4`

Skit "interview kerja" (44.1s): calon hampir sempurna, sampai Janna tunjuk cara angkat trofi.
Enjin sama, tetapan dalam `skits/itv.py` dan `skits/itv.html`. `ROWS` boleh jadi fungsi masa: di sini potongan atas dibuka semula semasa trofi diangkat, sebab tiada sari kata pada saat itu.
Suara asal lewat 0.21 saat di awal hingga 0.48 saat di akhir, dibetulkan ikut klip (babak kertas GAGAL dianggarkan, mulut terlindung).
Bunyi lawak (`m_*`) dipotong daripada klip rujukan pengguna; failnya tidak disimpan di sini.

## `output/doktor_01_dramatik.mp4`

Skit "doktor 01" (33.4s): kawan-kawan Janna semua jauh, doktor jumpa puncanya bila dia angkat tangan.
Enjin sama, tetapan dalam `skits/dok.py` dan `skits/dok.html`. `ROWS` dibuka penuh pada 18.32-18.80 sebab kamera dekat dengan muka dan tiada sari kata.
Suara asal lewat 0.20 saat di awal hingga 0.49 saat di akhir, dibetulkan ikut klip (beberapa klip pendek dianggar ikut arah aliran).
Bunyi lawak (`m_*`) dipotong daripada klip rujukan pengguna; failnya tidak disimpan di sini.

## `output/doktor_01_lawak.mp4`

Versi lebih lawak bagi "doktor 01" (39.3s): kawan pindah ke bulan, scanner badan, lalat K.O, freeze "Better Call Deodoran", kad item legendary, dan kejutan masa peluk.
Potongan suara dan bibir sama dengan `doktor_01_dramatik.mp4`; tetapan dalam `skits/dok2.py` dan `skits/dok2.html`.

## `output/gelap_lawak.mp4`

Skit "gelap, letrik terputus" (46.1s): meter lampu, kucing gigit wayar, mod kucing dengan radar, hidung 8K, "Emotional Damage", Kuasa Wangi 9000, padanan bau, dan hantu yang nak deodoran.
Suara digerakkan 0.15 hingga 0.42s lebih awal ikut klip supaya padan dengan bibir. Ayat "aik, bau wangi" tiada suara dalam video asal, jadi ia dibawa oleh kapsyen dan bunyi. Tetapan dalam `skits/glp.py` dan `skits/glp.html`.

## `output/rekod_dulu_lawak.mp4`

Skit "rekod dulu baru makan" (36.0s): meter suhu burger jatuh dari 90°C ke -62°C, Polis Content, burger sampai ke langit, "Ketiak: The Movie", tahun 2085, pengesan tipu, dan kucing yang makan burger tu.
Suara dalam video asal makin lambat daripada bibir (0.20s di awal, 0.57s di hujung), jadi setiap klip digerakkan ikut kadar itu. Tetapan dalam `skits/rkd.py` dan `skits/rkd.html`.

## `output/nyamuk_lawak.mp4`

Skit "nyamuk pun menyerah" (50.0s): darah VVIP dalam muzium, nyamuk masuk wad, zon larangan terbang, Kuasa Wangi, skuad nyamuk, dan Sijil Manusia Biasa.
Babak Janna pakai Firea tiada dalam rakaman, jadi ia dibina daripada tangan tanpa muka, watak kartun dan gambar botol sebenar (`skits/firea.png`).
Suara digerakkan 0.30 hingga 0.62s lebih awal ikut klip supaya padan dengan bibir. Tetapan dalam `skits/nym.py` dan `skits/nym.html`.

## `output/peraturan_taman_lawak.mp4`

Skit "peraturan taman" (52.9s): papan peraturan, sidang tergempar haiwan, kejadian semalam pukul 5, poster DIKEHENDAKI, dan peraturan baru yang larang hidung besar.
Botol putih dalam rakaman diganti dengan Firea terus dalam tangan: `skits/tmn_swap.py` jejak gerakan botol dan tampal `skits/firea.png`, dengan jari Janna kekal di depan.
Audio akhir diturunkan 0.7 dB selepas render supaya tidak pecah. Suara digerakkan 0.28 hingga 0.46s lebih awal ikut klip supaya padan dengan bibir. Tetapan dalam `skits/tmn.py` dan `skits/tmn.html`; gambar poster ialah `skits/tmn_janna.jpg`.

## `output/gaji_masuk_lawak.mp4`

Skit "gaji masuk" (37.4s): gaji jadi perlawanan bola lawan bil (5-0), jam randik "umur gaji" berhenti tepat pada 30 saat, dompet dalam kenangan, dan resit yang bakinya habis kena caj SMS.
Botol dalam rakaman diganti dengan Firea (`skits/gaj_swap.py`): kedudukan ditanda pada beberapa bingkai, disambung dengan penjejakan gerakan, dan jari kekal di depan botol.
Suara digerakkan 0.28 hingga 0.37s lebih awal ikut klip supaya padan dengan bibir. Audio akhir diturunkan 0.8 dB selepas render supaya tidak pecah. Tetapan dalam `skits/gaj.py` dan `skits/gaj.html`.

Skit "azam tahun baru" (44.5s): senarai azam jadi fotostat, tabung ayam yang lapar, mesin masa undur sampai lukisan gua zaman batu, treadmill yang merindu, dan slip keputusan F, F, F, A+.
Botol dalam rakaman diganti dengan Firea dalam tiga syot (`skits/azm_swap.py`) sebelum suntingan dibuat.
Suara digerakkan 0.24 hingga 0.30s lebih awal ikut klip supaya padan dengan bibir. Audio akhir diturunkan 0.8 dB selepas render. Tetapan dalam `skits/azm.py` dan `skits/azm.html`.

Rakaman mentah "kualiti udara taman" (`output/taman_udara_suara_betul.mp4`): suara sahaja dibetulkan. Audio asal lewat 0.08s di awal dan bertambah pada setiap sambungan klip hingga 0.74s di hujung; setiap klip digerakkan ikut nilainya sendiri. Gambar tidak diubah.

## `output/bagi_dia_udara_lawak.mp4`

Skit "bagi dia udara" (54.0s): nyawa Alia jadi bateri yang jatuh setiap kali Janna dekat, oksigen lari bawa beg, kipas tahap taufan, graf sedar/pengsan masa telefon, dan laporan pengsan di hujung.
Babak Janna kagum tidak sempat dirakam. Dua gambar kartun dengan belon kata ("AJAIB! HANG DAH SEDAR!", "MAI AKU PELUK!") dan kad jarak 3 ke 0 langkah menyambung cerita antara Alia segar dan Janna dekat balik.
Suara digerakkan 0.20 hingga 0.50s lebih awal ikut klip supaya padan dengan bibir. Audio akhir diturunkan 1.3 dB selepas render. Tetapan dalam `skits/bdu.py` dan `skits/bdu.html`.
Versi kedua: keempat-empat gambar kartun ditukar kepada gambar gaya foto dengan muka Janna dan Alia (GPT Image 2.6 Flare, rujukan frame video asal). Audio akhir diturunkan 1.4 dB.

## Laporan kualiti udara (`skits/lku.py`, `skits/lku.html`)

`output/laporan_kualiti_udara_lawak.mp4` (60.0 s, versi kedua: kapsyen 40 jadi 9, gambar gaya foto, babak rawatan suspek). Siaran langsung TV HIDUNG: meter bau rendah dekat pokok, meletup 999+ dekat saksi.
Subtitle asal (bawah) dipotong keluar, jeda dipendekkan, dan suara diawalkan ikut bacaan SyncNet setiap klip (0.10–0.32 s).
Versi ketiga: gambar rawatan guna muka Janna dan gambar di bukit guna muka Alia (GPT Image 2.6 Flare).
Meter, angka dan komen live semuanya rekaan untuk lawak. Bunyi meme (`m_*`) tiada lesen dan tidak disimpan dalam repo.

## Undur sikit lagi (`skits/usl.py`, `skits/usl.html`)

`output/undur_sikit_lagi_lawak.mp4` (45.5 s). Kamera kesan ketiak dan minta undur, meter jarak naik dari 1 m sampai bulan, panggilan roaming, ketiak ditutup macam peti besi, dan galeri Alia yang kosong.
Subtitle asal (atas) dipotong keluar. Suara diawalkan 0.20–0.38 s ikut klip; klip muka depan disahkan dengan SyncNet, klip jauh dan tangan di mulut dianggar ikut bibir. Audio akhir diturunkan 1.4 dB.
Gambar gunung, bulan, satelit dan peti dijana AI (z_image). Bunyi meme (`m_*`) tiada lesen dan tidak disimpan dalam repo.
Versi kedua: sepuluh zoom masuk ikut punchline (0.28 s, 1.32x hingga 2.3x), dan zoom lebih kuat pada gambar satelit.
Versi ketiga: gambar gunung dan bulan guna muka Alia, dan gambar peti guna muka Janna (GPT Image 2.6 Flare, rujukan frame video asal). Gambar satelit kekal z_image.

## output/peluk_pokok_lawak.mp4

Sketsa "peluk pokok" (57.5 saat). Babak Janna sebak ("Dia dengar aku... dia faham aku!") tiada dalam rakaman, jadi ia dibina daripada gambar dan kapsyen gaya slot drama. Gambar Janna, Alia dan pokok botak dibuat dengan GPT Image 2.6 Flare guna frame video asal; ribut, banjir, kemarau dan bunga ros dengan z_image.
Bunga kecil dalam rakaman diganti dengan ros besar oleh `skits/pkp_swap.py` (jejak gerakan tangan) sebelum suntingan dibuat. Tetapan dalam `skits/pkp.py` dan `skits/pkp.html`. Audio akhir diturunkan 1.4 dB. Meter daun dan bahasa pokok rekaan untuk lawak.

## output/sesat_dalam_taman_lawak.mp4

Sketsa "sesat dalam taman" (48.4 saat). Rakaman asal taman yang cerah ditukar jadi suram dari babak kedua oleh `skits/sst_suram.py`: langit diganti dengan langit hutan (z_image) yang ikut gerakan kamera, latar disejukkan dan dikabuskan, pelakon dan botol kekal jelas. Selepas itu semua bingkai suram dicerahkan sedikit (`eq=gamma=1.18:saturation=1.06`) sebelum disambung dengan 4.76 saat pertama yang asal.
Gambar "3 jam kemudian", "Inspektor Hidung" dan "1 tahun kemudian" dibuat dengan GPT Image 2.6 Flare guna frame video asal; pokok kembar dengan z_image. Tetapan dalam `skits/sst.py` dan `skits/sst.html`. Audio akhir diturunkan 1.4 dB. "Janna Maps" dan jarak pintu keluar rekaan untuk lawak.

## `output/tukang_chup_bangku_lawak.mp4`

48.6 saat, 1080x1920. Konfigurasi `skits/bku.py`, grafik `skits/bku.html`.
Janna geliat, satu taman lari, lepas tu dia sewakan bangku. Tujuh gambar AI: taman penuh, orang lari, kulit majalah, bangku VIP, kamera laju, taman kosong dan babak akhir.
Botol Firea ialah produk sebenar dalam rakaman. Bunyi meme (`m_*`) dan imej tidak disimpan dalam repo.
