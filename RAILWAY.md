# Railway তে চালানোর নিয়ম
1. এই ফোল্ডারের সব ফাইল একটা **Private** GitHub repo তে তুলুন (main.py তে বটের পাসওয়ার্ড লেখা আছে)।
2. railway.com → New Project → Deploy from GitHub repo.
3. Variables এ যোগ করুন: `ADMIN_PASSWORD` = আপনার অ্যাডমিন পাসওয়ার্ড।
4. সার্ভিসে Volume যোগ করুন, Mount path: `/app/users` (না দিলে redeploy করলে অ্যাকাউন্ট মুছে যাবে)।
5. Settings → Networking → Generate Domain. অ্যাডমিন পেজ: `/admin`
