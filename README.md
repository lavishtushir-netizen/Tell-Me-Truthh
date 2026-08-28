# 🌸 Cute Crush Questionnaire Website 💌

An interactive crush questionnaire with sweet pastel aesthetics, sakura petals, music chimes, and a **Secret Admin Dashboard** to view all answers and timestamps.

## 📁 Files in this folder
- `index.html` -> Main questionnaire (self-contained with styling & scripts)
- `admin.html` -> Secret admin dashboard to see your crush's answers (PIN: `1234`)
- `server.py` -> Python server that hosts the site and saves responses

## 🚀 How to Run on Your Mac
1. Open Terminal (`Command + Space` -> type `Terminal`).
2. Run:
   ```bash
   cd ~/Desktop/nananana
   python3 server.py
   ```
3. Open in your browser:
   - **Questionnaire:** http://localhost:3000
   - **Admin Dashboard:** http://localhost:3000/admin (PIN: `1234`)

## 🌐 How to Upload & Share Live (Render - Free)
1. Upload `index.html`, `admin.html`, and `server.py` to your GitHub repo.
2. Go to [render.com](https://render.com) -> New Web Service.
3. Select your repo.
4. Settings:
   - **Start Command:** `python3 server.py`
   - **Build Command:** *(leave blank or type `echo "Build complete"`)*
5. Click **Deploy Web Service** to get your live `https://...` link!
