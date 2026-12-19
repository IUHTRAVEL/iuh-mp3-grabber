# IUH MP3 Grabber — Online Website

Mobile + PC dono par browser mein chalta hai. Kuch install nahi karna parta
(user ke liye). Link paste karo → Convert → MP3 download.
Sirf apni ya permission wali content download karein. Max 30 minute video.

## Files
- `index.html` — mobile/PC design (black + gold, IUH Studio)
- `app.py` — server (YouTube/Facebook/Instagram/TikTok/X/Vimeo/SoundCloud)
- `Dockerfile` — hosting ke liye (ffmpeg + yt-dlp andar)
- `render.yaml` — Render free deploy setting
- `requirements.txt` — yt-dlp

## Free hosting options (20 Dec 2026 check)
1. **Render (recommended, free)** — Docker web service, card nahi chahiye,
   512MB RAM, 750 free hours/month. Kami: 15 minute idle ke baad sleep,
   pehli dafa khulne mein ~1 minute lagta hai. Account + GitHub connect
   lazmi hai, is liye publish se pehle IUH ki approval chahiye.
2. **Hugging Face Spaces** — Docker Space ab free account par nahi banta,
   PRO $9/month chahiye. Is liye free nahi raha.
3. **Koyeb** — naye account par card/paid plan chahiye, free wala purane
   accounts ke liye hai. Recommend nahi.
4. **GitHub Pages / Netlify free** — sirf static page chalega, MP3 convert
   wala server nahi chalega. Is kaam ke liye kaafi nahi.

## Publish karne ka tareeqa (approval ke baad)
1. Ye folder GitHub repo mein push karo.
2. render.com par account banao (GitHub se sign in).
3. New → Blueprint → repo select karo (`render.yaml` khud parh lega),
   ya New → Web Service → Docker → Free plan.
4. Deploy ke baad link milega jaisay `https://iuh-mp3-grabber.onrender.com`
   (naam availability deploy par confirm hogi).
5. Google search mein lane ke liye: site live hone ke baad Google Search
   Console mein link submit karna hoga; search mein ana time leta hai,
   guarantee nahi hoti.

## Sach / limits
- Kuch sites (khaas tor par YouTube) hosting server ki IP ko bot samajh kar
  rok sakti hain ("Sign in to confirm you're not a bot"). Local test mein
  YouTube + Facebook dono chale, lekin live hosting par ye risk rahega.
- Private/login wali video nahi chalegi, sirf public link.
- Free hosting par aik waqt mein 1 conversion, file 30 minute baad delete.
- Offline ye nahi chal sakta: link wali video internet se hi ayegi.

## Local test
```
pip install -r requirements.txt   # ffmpeg bhi chahiye
python app.py                     # http://localhost:8080
```
