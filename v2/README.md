# Online2Easy v9.2
Upload the v2 folder to the existing pongallery/online2easy-assets repository. Keep v1 intact (camera data and fallback). Enable Pages on main/root. Check /v2/manifest.json before installing XML.

โมดูล video, calculator, exif โหลดเมื่อเปิดเมนู; EXIF ต้องกดเปิดก่อนเลือกไฟล์. เมนูเปรียบเทียบรองรับกล้องจาก v1 และเลนส์จาก v2/data/lenses.json (ยังว่าง). เพิ่มเลนส์หลังตรวจสอบแหล่งข้อมูล: brand, model, mount, focal, aperture, source. ห้ามเก็บ API key บน GitHub Pages. Manifest จำกัดชื่อไฟล์ที่ธีมอนุญาต; โมดูลใหม่ต้องเพิ่มจุดเชื่อมต่อและ allowlist ในธีม. Dashboard ตรวจ HTTP/JSON ไม่ใช่ functional test. หากมีปัญหาให้คืนธีม v9.1.
