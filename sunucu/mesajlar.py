"""İletişim formundan gelen mesajları gösterir: python sunucu/mesajlar.py"""

import sys
import time

from uyelik import veritabani

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

with veritabani() as db:
    mesajlar = db.execute("SELECT * FROM mesajlar ORDER BY id DESC").fetchall()

print(f"{len(mesajlar)} mesaj var.")
for m in mesajlar:
    print("-" * 60)
    print(time.strftime("%d.%m.%Y %H:%M", time.localtime(m["tarih"])), "|", m["konu"])
    print(f"{m['ad']} <{m['eposta']}>")
    print(m["mesaj"])
