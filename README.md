# Online2Easy Assets — v1

สร้าง public repository ชื่อ online2easy-assets ในบัญชี pongallery (หากเป็นบัญชีอื่น ให้แก้ base URL ใน XML)
อัปโหลดโฟลเดอร์ v1 และไฟล์ index.html, .nojekyll, README.md ไปที่ root ของ main branch
Settings > Pages > Deploy from a branch > main / (root) > Save
เปิด https://pongallery.github.io/online2easy-assets/ และตรวจสอบลิงก์ JSON ก่อนติดตั้ง XML
สำรองธีม V9.0 แล้ว Restore V9.1; เปิดฐานข้อมูลกล้อง ตรวจข้อความข้อมูลจาก GitHub และทดสอบตัวกรอง

แก้ข้อมูลที่ v1/data/cameras.json โดยรักษา schemaVersion:1 และ fields brand,model,year,type,sensor,mp,mount; year และ mp เป็นตัวเลข
ข้อมูล 12 รุ่นย้ายจาก V9.0 โดยไม่ได้ตรวจสอบสเปกใหม่
โค้ด v1/js/camera.js โหลดเฉพาะเมื่อ hash เป็น #o2-camera-db; หาก GitHub ล่มมีข้อมูลสำรองใน XML
เพิ่มโมดูลอนาคตใน v1/js/ และข้อมูลใน v1/data/; ต้องเพิ่มตัวเรียกในธีมครั้งแรกสำหรับโมดูลใหม่
ใช้ v2/ สำหรับการเปลี่ยน schema ที่ไม่เข้ากัน และเก็บ v1 ไว้เพื่อ rollback
ห้ามเก็บ API key หรือข้อมูลส่วนตัวใน public repo
GitHub Pages ยังไม่ได้เปิดใช้งานหรือทดสอบจริงจากไฟล์ชุดนี้
