ARROW HEAD — Railway Deployment

1. ZIP ko GitHub repository me upload/extract karein.
2. Railway me New Project > Deploy from GitHub Repo select karein.
3. Variables me ye set karein (bahut zaroori):
   OWNER_USERNAME=ALOK
   OWNER_PASSWORD=ASHU (deploy se pehle strong password rakhein)
   SECRET_KEY=ek_lamba_random_secret
   DATA_DIR=/data
4. Railway service me Volume mount karein: /data (SQLite users/credits persist rahenge).
5. Deploy ke baad /login kholein.

Login defaults agar variables set nahi kiye: ALOK / ASHU. Security ke liye OWNER_PASSWORD aur SECRET_KEY zaroor badlein.

Aapke diye hue profile changes original source me apply kiye gaye hain:
Nickname format: ARROW + 5 random digits (jaise ARROW48291)
Bio: [b][c] BOT BY ARROW HEAD

NOTE: Supplied source ke account generator, proxy-based registration, guild joining aur automated BR rank actions ko public web panel se enable nahi kiya gaya. Dashboard asli supplied source files ko include karta hai, accs.txt se saved UID/region read karta hai, aur user/admin/credits manage karta hai.
