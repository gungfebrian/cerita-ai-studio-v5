"""pindai.py P01:02,05 P02 ...: pindai lompatan gerak semua shot dalam satu giliran kunci, tanpa merender. Hasil di cek/pindai.txt"""
import os, shlex, sys; sys.dont_write_bytecode = True
import produksi as q, v62
B = v62.B; perintah = []
for a in sys.argv[1:]:
    ep, _, pilih = a.partition(":")
    for n, f0, f1 in q.shots(ep):
        if pilih and n not in pilih.split(","): continue
        perintah.append(f"echo '## {ep} Sh{n} {f0}-{f1}'; V62_STILL={f0} {shlex.join(map(str, [*v62.BL, v62.skrip(ep), '--', ep, n, 'hd']))} 2>&1 | grep -E 'LOMPAT|GERAK|Error'")
v62.berat(B/"P01", ["/bin/bash", "-c", "\n".join(perintah)], v62.HD_MIB, B/"cek/pindai.txt", {"V62_GERAK": os.environ.get("V62_GERAK", "1")})
