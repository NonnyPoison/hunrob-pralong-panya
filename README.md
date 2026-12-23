# หุ่นรบประลองปัญญา — รุ่น GitHub Pages + JSON + Cloudflare Worker

โปรเจกต์นี้ย้ายฐานข้อมูลจาก Google Sheets มาเก็บเป็น **ไฟล์ JSON ใน GitHub Repo** (`data/*.json`) และรันหน้าเกมบน **GitHub Pages** (โหลดไวมาก ไม่มี iframe Google Apps Script)

## โครงสร้างไฟล์
- `index.html` — หน้าเกม 3 มิติ (Three.js `0.147.0`) + ระบบ Admin SPA
- `data/sets.json` — รายการชุดคำถาม (4 ชุด)
- `data/questions.json` — คำถามทั้งหมด (80 ข้อ ระดับประถม)
- `data/matches.json` — ประวัติการแข่งขัน
- `data/settings.json` — ค่าเริ่มต้นของเวลาต่อข้อและความยาวการแข่ง
- `worker/` — **Cloudflare Worker Proxy** สำหรับบันทึกผลแข่งและแก้ไขข้อสอบผ่านหน้าเว็บ Admin โดยไม่เปิดเผย `GITHUB_TOKEN` หรือ `ADMIN_PASSWORD` ให้ฝั่ง Browser

## ขั้นตอนที่ 1: นำขึ้น GitHub Pages (เล่นเกมได้ทันที!)
1. สร้าง Repository ใหม่บน GitHub (เช่น `hunrob-pralong-panya`)
2. อัปโหลดไฟล์ทั้งหมดในโฟลเดอร์นี้ (`index.html`, `data/`, `worker/`, `README.md`) ขึ้น branch `main`
3. ไปที่ **Settings → Pages**
   - Source: **Deploy from a branch**
   - Branch: **`main`** / **`/ (root)`** → กด **Save**
4. เปิดใช้งานได้ที่:
   - ลิงก์ผู้เล่น (ซ่อนระบบ Admin): `https://<USERNAME>.github.io/<REPO>/?mode=play`
   - ลิงก์ Admin: `https://<USERNAME>.github.io/<REPO>/`

> แค่ขั้นตอนที่ 1 ก็เล่นเกม 3D และดูชุดคำถามทั้ง 80 ข้อได้ทันทีแล้วครับ!

## ขั้นตอนที่ 2 (ทางเลือก): เปิดบันทึกประวัติ & แก้ไขข้อสอบผ่านหน้า Admin ด้วย Cloudflare Worker
1. สร้าง **Fine-grained Personal Access Token** บน GitHub:
   - ให้สิทธิ์เฉพาะ Repo นี้ (`Contents: Read and write`)
2. แก้ค่า `GITHUB_OWNER` และ `GITHUB_REPO` ใน `worker/wrangler.jsonc`
3. Deploy Worker:
   ```bash
   cd worker
   npx wrangler login
   npx wrangler secret put GITHUB_TOKEN
   npx wrangler secret put ADMIN_PASSWORD
   npx wrangler deploy
   ```
4. นำ URL ของ Worker ที่ได้ (เช่น `https://hunrob-github-api.xxx.workers.dev`) มาใส่ในตัวแปร `API_BASE_URL` บนสุดของ `<script>` ในไฟล์ `index.html` แล้ว push ขึ้น GitHub อีกครั้ง
