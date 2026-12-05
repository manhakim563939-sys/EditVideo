"""Builds src/edits.json: corrected captions (source-video times) and the cut list of each edit.
Captions come from the burned-in subtitles of the source, corrected by hand. *word* = gold."""
import json, os
CAP = [
 (1.0, 4.3, "Langsir yang ada kat *Aimi Curtain* tu ada banyak jenis"),
 (5.3, 7.6, "Tapi yang biasa customer pilih ialah jenis *eyelet* macam ni"),
 (7.8, 11.6, "Pakai kayu, dan juga dia pakai *ring*"),
 (11.8, 13.5, "Dia pakai ring macam ni"),
 (13.7, 16.5, "Dari segi kebaikan dia, dari segi *alun*"),
 (16.7, 18.5, "Alun dia nampak *cantik* macam ni"),
 (18.8, 21.5, "Yang ke-2, yang *latest*"),
 (21.6, 25.2, "Antara yang *hot*, yang orang selalu pilih"),
 (25.4, 26.7, "*S fold* ataupun *ripple fold*"),
 (26.8, 29.0, "Cara guna dia macam ni, kita *butang*"),
 (29.0, 31.8, "Sangkut macam ni dan guna *track* macam ni"),
 (32.0, 33.5, "Kelebihan dia yang ni"),
 (33.5, 36.5, "Dalam ni dia ada *tali*, so dia punya"),
 (36.6, 39.6, "gerakan tu agak *terhad*. Bila kita tarik"),
 (39.7, 43.3, "depan, yang belakang tu akan *terikut sama*"),
 (43.4, 46.8, "Langsir akan *teralun cantik* berbanding eyelet"),
 (47.0, 48.4, "Dan kalau kita tarik, nampak"),
 (48.5, 52.4, "belakang tu jadi *renggang-renggang* kat sini"),
 (52.5, 54.6, "Yang ke-3, *Singapore pleat* macam ni"),
 (54.6, 57.0, "Lipatan dah *siap-siap* macam tu. Kelebihan dia,"),
 (57.3, 60.8, "*tak nampak track*. Yang ni kita pakai railing biasa"),
 (60.9, 64.1, "Railing biasa yang *common* kita guna"),
 (64.3, 66.5, "Yang *trend* sekarang, orang suka pakai yang ni"),
 (66.7, 69.4, "Yang ni dia sama konsep dengan"),
 (69.5, 72.6, "*eyelet*. Segi ketahanan, kita guna *butang*"),
 (72.9, 75.7, "Nak cuci, nak basuh tu agak *senang*"),
 (75.9, 78.2, "Penggunaan kain tu *mempengaruhi bajet*"),
 (78.3, 80.2, "Sebab yang ni kita akan"),
 (83.6, 84.4, "*kali 2*. Kalau kita nak kedut,"),
 (84.6, 86.4, "biasa *kali 3* dah okey"),
 (86.7, 87.9, "Kalau nak *cantik* lagi,"),
 (87.9, 90.0, "*kali 4*. Penggunaan kain banyak sikit"),
 (90.5, 94.0, "Tu yang *menentukan bajet*. Yang ke-2, jenis kain"),
 (94.1, 98.6, "Aimi Curtain ada *3 jenis*: *basic*, *medium*, *premium*"),
 (98.7, 100.8, "S fold ni biasa kita akan"),
 (100.8, 103.0, "*kali 3*. Penggunaan kain jadi banyak sikit"),
 (103.2, 106.1, "Beza dengan yang ni, kain dia *kali 2* sahaja"),
 (106.2, 109.4, "Contoh eyelet, kalau nak cantik kena *kali 4*"),
 (109.8, 112.0, "So lagi banyak kain, *lagi cantik*"),
 (112.1, 115.1, "Lagi banyak gelung. Customer selalu tanya pasal *harga*"),
 (115.2, 117.2, "Untuk yang ni, *basic blackout*"),
 (117.2, 118.3, "Yang ni *murah* sikit"),
 (118.4, 120.6, "Untuk *medium*, dia ada yang macam"),
 (120.7, 122.3, "*tekstur* macam ni"),
 (122.3, 124.2, "Untuk *premium*"),
 (124.2, 126.7, "Dari segi material, kalau kita tengok"),
 (126.7, 129.9, "*basic*, kain ni mudah"),
 (130.0, 131.2, "mudah *tertarik benang*"),
 (131.3, 134.3, "Kalau nak pakai untuk *bilik*, yang ni"),
 (134.7, 138.2, "dicadangkan. Yang ni semeter *RM30*"),
 (138.3, 140.4, "Yang ni semeter *RM39*, yang ni *RM48*"),
 (140.5, 142.3, "Boleh pakai untuk *ruang tamu*"),
 (142.5, 145.1, "Yang *premium*, dia lagi *flowy*"),
 (145.1, 148.8, "Lagi cantik. Langsir akan *teralun cantik*, flowy"),
 (149.1, 151.0, "Memang nampak *premium*"),
 (151.1, 153.4, "*5, 6 tahun* tu masih lagi okey"),
 (153.5, 156.5, "Satu lagi yang mempengaruhi *harga*"),
 (157.0, 160.4, "*Ketinggian* dan *kelebaran* tingkap"),
 (160.5, 163.8, "Bagi warga *Kulim* yang nak tempah langsir"),
 (164.3, 167.7, "atau nak *consult*, hubungi nombor di bawah"),
]
# Overlays at source times: chapter tags, fabric multiplier chips, price cards, size factor.
OV = [
 {"k": "chapter", "s": 5.3, "e": 18.6, "n": "1", "t": "EYELET"},
 {"k": "chapter", "s": 18.8, "e": 52.4, "n": "2", "t": "S FOLD / RIPPLE FOLD"},
 {"k": "chapter", "s": 52.5, "e": 75.7, "n": "3", "t": "SINGAPORE PLEAT"},
 {"k": "chapter", "s": 75.9, "e": 115.1, "n": "", "t": "KAIN & BAJET"},
 {"k": "chapter", "s": 115.2, "e": 153.4, "n": "", "t": "3 JENIS KAIN"},
 {"k": "chapter", "s": 153.5, "e": 160.4, "n": "", "t": "FAKTOR HARGA"},
 {"k": "mult", "s": 83.6, "e": 94.0, "at": [83.6, 84.6, 87.9]},
 {"k": "mult", "s": 98.7, "e": 112.0, "at": [103.2, 100.8, 106.2]},
 {"k": "price", "s": 115.2, "e": 153.4, "at": [115.2, 118.4, 122.3], "p": [134.7, 138.3, 139.3]},
 {"k": "size", "s": 157.0, "e": 160.4},
]
CTA = (160.5, 167.7)
EDITS = {
 "Penuh": {"title": ["JENIS LANGSIR", "& KAIN", "DI AIMI CURTAIN"], "cuts": [[0.9, 167.74]]},
 "Pendek1": {"title": ["LANGSIR EYELET", "PALING RAMAI PILIH"], "cuts": [[5.2, 18.6], [106.1, 112.05]]},
 "Pendek2": {"title": ["S FOLD / RIPPLE FOLD", "YANG PALING HOT"], "cuts": [[18.7, 52.45], [98.6, 103.05]]},
 "Pendek3": {"title": ["SINGAPORE PLEAT", "TAK NAMPAK TRACK"], "cuts": [[52.45, 75.8]]},
 "Pendek4": {"title": ["KENAPA HARGA", "LANGSIR BERBEZA?"], "cuts": [[75.8, 80.3], [83.5, 94.05], [103.1, 115.15]]},
 "Pendek5": {"title": ["BASIC, MEDIUM", "ATAU PREMIUM?"], "cuts": [[115.1, 153.45]]},
 "Pendek6": {"title": ["APA YANG TENTUKAN", "HARGA LANGSIR?"], "cuts": [[112.0, 115.15], [153.45, 167.74]]},
}
out = {"fps": 30, "endCard": 3.0, "intro": 0.0, "edits": {}}
for name, e in EDITS.items():
    t = 0.0; segs = []; caps = []; ovs = []
    for a, b in e["cuts"]:
        segs.append({"s": round(t, 3), "e": round(t + b - a, 3), "in": a})
        m = lambda x: round(t + x - a, 3)
        for cs, ce, tx in CAP:
            if cs >= a - 0.05 and cs < b - 0.2:
                caps.append({"s": m(max(cs, a)), "e": m(min(ce, b)), "t": tx})
        for o in OV:
            if o["s"] < b and o["e"] > a:
                q = dict(o); q["s"] = m(max(o["s"], a)); q["e"] = m(min(o["e"], b))
                for key in ("at", "p"):
                    if key in o: q[key] = [m(x) for x in o[key]]
                ovs.append(q)
        t += b - a
    out["edits"][name] = {"title": e["title"], "segs": segs, "caps": caps, "ovs": ovs, "dur": round(t, 3), "cta": any(a <= CTA[0] < b for a, b in e["cuts"])}
json.dump(out, open(os.path.join(os.path.dirname(__file__), "..", "src", "edits.json"), "w"), indent=1)
for k, v in out["edits"].items(): print(k, v["dur"], len(v["caps"]), len(v["ovs"]))
