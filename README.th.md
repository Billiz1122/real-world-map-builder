# Real World Map Builder · สกิลและปลั๊กอินสร้างแมพ 3D สำหรับ Blender และ Roblox

ใช้กับ Agent ที่อ่าน SKILL.md และรันคำสั่งในเครื่องได้ หรือเรียกจาก Python โดยตรง ดูตัวอย่างคำสั่งทั้งหมดใน [README.md](README.md)

[English](README.md) · [คู่มือคำสั่งและผลทดสอบ](docs/advanced.md)

**ติดตั้งสกิลผ่าน Skills CLI สำหรับ Codex, Claude Code หรือ GitHub Copilot**

~~~sh
npx skills add Billiz1122/real-world-map-builder --skill real-world-map-builder
~~~

[Codex plugin](docs/install.md#codex-via-github) · [SKILL.md](real-world-map-builder/SKILL.md) · [Agent guide](llms.txt)

**V4.3 เลือกคุณภาพสูงอัตโนมัติ** สั่ง “ปั้นโมเดลจุดนี้ให้หน่อย” พร้อมพิกัดได้เลย ระบุ “คุณภาพกลาง” หรือ “คุณภาพต่ำ” เฉพาะเมื่อต้องการลดรายละเอียด โปรแกรมสร้างผังตั้งต้นจาก OSM แล้ว Agent ต้องเก็บรายละเอียดต่อจากภาพที่มี พร้อมบอกส่วนที่ตรวจไม่ได้ [วิธีตรวจรายละเอียด](real-world-map-builder/references/detail.md)

| Quality | Scan px | Texture px/m | Auto views per face | Texture corrections |
|---|---:|---:|---:|---:|
| **high** | 3200 | 128 | 5 | ≤ 5 |
| --quality medium | 2000 | 64 | 3 | ≤ 2 |
| --quality low | 1280 | 32 | 2 | ≤ 1 |

## ป้ายวงเวียนหาดบางแสน · V4.3

[ภาพถ่ายจาก SSC Thailand](https://sscthailand.org/assets/sscprogram/sssc/img/2022/main07.jpg) · [Street View ด้านหน้า](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.28394%2C100.915847&heading=232&pitch=5&fov=65) · [Street View ด้านหลัง](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.283678%2C100.915531&heading=57&pitch=4&fov=32) · [ตำแหน่งวงเวียน](https://www.openstreetmap.org/node/6283064564)

งานนี้ใช้ Agent ปรับโมเดลเดิมใน Blender ลองเทียบขอบม้วนสีขาวคาดทอง รอยต่อแผ่นป้าย และขั้นบันไดด้านหน้า แล้วดูตราพังงาเรือด้านหลัง

| รุ่นก่อน | V4.3 High |
|:---:|:---:|
| <img src="docs/images/sign43/Old-Front.webp" width="460" alt="รุ่นก่อน · ด้านหน้า"> | <img src="docs/images/sign43/V43-Front.webp" width="460" alt="V4.3 · ด้านหน้า"> |
| <img src="docs/images/sign43/Old-Rear.webp" width="460" alt="รุ่นก่อน · ด้านหลัง"> | <img src="docs/images/sign43/V43-Rear.webp" width="460" alt="V4.3 · ด้านหลัง"> |

**[ดูภาพเทียบครบ 11 มุม รวมภาพระยะใกล้](docs/bang-saen-sign.md)**

ทั้งสองคอลัมน์เป็นภาพเรนเดอร์ที่ใช้กล้องและแสงเดียวกัน ภาพ Street View ด้านหน้าและหลังใช้ยืนยันสถานที่ ขนาด ตัวอักษร ลวดลาย และส่วนที่ถูกบังยังเป็นค่าประมาณ คำสั่ง build สร้างผังตั้งต้น ส่วนรายละเอียดป้ายเป็นงานปั้นเพิ่มเติมเฉพาะจุด

**ผลตรวจเมื่อนำ FBX กลับเข้า Blender** · รุ่นเต็มมี 66 เมช รวม 186,530 สามเหลี่ยม รุ่นสำหรับ Roblox ลดเหลือ 148,592 สามเหลี่ยม พร้อมฝังเท็กซ์เจอร์สีขนาด 2048 × 2048 พิกเซล ยังไม่ได้ทดสอบประสิทธิภาพใน Roblox Studio

<details>
<summary>ค้นภาพใกล้เคียงและสร้างลิงก์ Street View</summary>

**StreetFree แบบฟรี** · [คู่มือ Agent และวิธีสร้าง EXE](real-world-map-builder/references/street.md) · ค้นภาพจาก Panoramax พร้อมเครดิต ทำภาพจากไฟล์ 360° ของคุณ และสร้างลิงก์ Google Maps โดยไม่เปิดเบราว์เซอร์ ไม่ต้องมีคีย์ ภาพจาก Google ไม่รวมในโหมดนี้

~~~bash
python real-world-map-builder/scripts/rwm.py streetfree 13.28394 100.915847 --heading 232 --radius 200
~~~

สร้างลิงก์ Google Maps ในเครื่องโดยไม่ดาวน์โหลดภาพ

~~~bash
python real-world-map-builder/scripts/streetview.py 13.28394 100.915847 --heading 232 --pitch 5 --fov 65
~~~

</details>

## หาดบางแสน · ภาพจริงเทียบกับโมเดล

| BEFORE · ภาพถ่ายจริง | AFTER · โมเดล Blender |
|:---:|:---:|
| <img src="docs/images/BangSaen-Photo.jpg" alt="Bang Saen beach umbrellas, real photo" width="460"> | <img src="docs/images/Beach-After.png" alt="Bang Saen umbrellas, Blender render" width="460"> |
| <img src="docs/images/Walk-Photo.jpg" alt="Bang Saen palm promenade, real photo" width="460"> | <img src="docs/images/Walk-After.png" alt="Bang Saen promenade, Blender render" width="460"> |

ภาพซ้ายใช้เทียบกับฉากจำลองที่สร้างไว้แล้ว ตำแหน่งกล้อง สี และจำนวนร่มต่างกัน ตัวอย่างนี้สร้างจากผัง OpenStreetMap และสคริปต์ Blender

[Slyronit](https://commons.wikimedia.org/wiki/File:Bang_Saen_Beach_03.jpg) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) &nbsp; / &nbsp; [CHAMRAT CHAROENKHET](https://commons.wikimedia.org/wiki/File:View_Bang_Saen_-_panoramio.jpg) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

## ติดตั้งอัตโนมัติบน Windows x64

[ดาวน์โหลด ZIP](https://github.com/Billiz1122/real-world-map-builder/archive/refs/heads/main.zip) แล้วแตกทั้งโฟลเดอร์ไว้ในที่เก็บถาวร เลือกดับเบิลคลิกเพียงไฟล์เดียว

| ต้องการใช้ | ไฟล์ |
|---|---|
| ปลั๊กอิน Codex ผ่าน Marketplace ของโครงการ | **Install-Codex.cmd** ต้องมีคำสั่ง codex plugin add ใน PATH |
| สกิลสำหรับ Codex, Claude Code และ GitHub Copilot | **Install.cmd** |

ทั้งสองแบบเตรียม Python และไลบรารีให้ผู้ใช้ปัจจุบัน ตรวจหา Blender เดิม และดาวน์โหลด Blender แบบพกพาเมื่อจำเป็น ต้องใช้อินเทอร์เน็ตและพื้นที่ว่างหลาย GB สำหรับการติดตั้งครั้งแรก เปิดแชตใหม่แล้วสั่ง “ใช้ Real World Map Builder ตรวจเครื่องและรันตัวอย่าง Blender”

### ติดตั้งปลั๊กอินจาก GitHub ผ่าน Codex CLI

หากต้องการใช้ GitHub เป็นแหล่งปลั๊กอินโดยตรง เลือกใช้สองคำสั่งนี้แทนไฟล์ติดตั้ง ต้องมี Git และ Codex CLI ที่รองรับปลั๊กอิน

~~~sh
codex plugin marketplace add Billiz1122/real-world-map-builder
codex plugin add real-world-map-builder@billiz-maps
~~~

ตัวเรียกบน Windows จะจัดเตรียมเครื่องมือเมื่อใช้งาน Blender ครั้งแรก คำสั่ง StreetFree แยกจาก Blender และไม่เปิดเบราว์เซอร์ ดู[คู่มือการติดตั้งและถอดปลั๊กอิน](docs/install.md)

### ตัวเลือกเพิ่มเติม

- ใช้ `Install.cmd --upgrade` เพื่อสำรองและแทนที่สกิลเดิม
- ใช้ `Install.cmd --runtime-only --scan` เมื่อต้องการ COLMAP และ OpenMVS
- Hunyuan3D และ Paint มีขนาดใหญ่ ควรตรวจ GPU พื้นที่ว่าง และเงื่อนไขการใช้ก่อนเลือกติดตั้ง
- หากใช้ macOS หรือ Linux ต้องเตรียม Python 3.11, uv และ Blender เองก่อน

## หาดบางแสน ชลบุรี

![ภาพมุมสูงของตัวอย่างหาดบางแสน](docs/images/BangSaen.png)

พื้นที่จำลอง 236 × 190 เมตร รวม 37 ชิ้น 56,004 สามเหลี่ยม แนวชายฝั่ง ทางเดิน และถนนอิงข้อมูล © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) อาคาร ร่ม ต้นมะพร้าว และสีเป็นงานออกแบบประกอบฉาก

![มุมมองจากชายหาด](docs/images/Promenade.png)

หลังตั้งค่า Blender ตามคู่มือด้านล่าง ใช้คำสั่งนี้จากโฟลเดอร์หลักของรีโปเพื่อสร้างตัวอย่าง พร้อมไฟล์ Blender, FBX และภาพสี่มุม เลือกโฟลเดอร์ปลายทางใหม่ทุกครั้ง ตัวอย่างนี้ใช้สคริปต์เฉพาะที่ทำงานออฟไลน์ได้

~~~powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/bang_saen.py -- work/bang-saen
~~~

## ตัวอย่างจากคำสั่ง build

![ตัวอย่างโมเดลย่านบาร์เซโลนาที่สร้างจากข้อมูลแผนที่](docs/images/district.png)

พื้นที่ 240 × 240 เมตร มีโมเดลอาคาร 50 ชิ้น ต้นไม้ 106 ต้น รวม 7,820 สามเหลี่ยม ใช้สีและแสงสำหรับภาพนำเสนอ ความสูงอาคารประเมินจากจำนวนชั้น 39 หลัง อีก 11 หลังใช้ค่าเริ่มต้น ข้อมูลแผนที่ © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)

## เลือกวิธีสร้างแมพ

| สิ่งที่มี | คำสั่ง | สิ่งที่จะได้ |
|---|---|---|
| พิกัดและขอบเขต | build | โครงแมพ หน่วยเมตร แผนผัง และรายการมุมที่ควรถ่าย |
| วิดีโอหรือภาพของอาคาร | capture | ภาพที่ผ่านการคัดเบื้องต้น พร้อมเหตุผลที่ข้ามภาพอื่น |
| ภาพที่ทราบตำแหน่งกล้องและจุดอ้างอิง | fit | โมเดลที่ปรับตามภาพ แผ่นรวม Texture และแผนภาพจุดที่ต่าง |
| ภาพจริงหลายมุมที่มีส่วนทับซ้อนกัน | scan | โมเดล OBJ และไฟล์วัสดุจาก COLMAP/OpenMVS |
| ภาพวัตถุเดี่ยวพื้นหลังโปร่งใส | shape และ paint | โมเดล GLB ที่ AI ประมาณรูปทรงและสี |
| OBJ หรือ GLB ที่รู้ความกว้างจริง | assemble | Blender ต้นฉบับ รุ่นลดจำนวนสามเหลี่ยม และ FBX |

## ตั้งค่า Windows เองสำหรับผู้ใช้ขั้นสูง

ติดตั้ง Python 3.11, uv, Git, curl และ Blender แล้วเปิด PowerShell ถ้า Blender อยู่ใน PATH ให้ใช้คำสั่งด้านล่างได้เลย ถ้าอยู่ที่อื่นให้เปลี่ยนบรรทัด $blender เป็นพาธเต็มของ blender.exe

~~~powershell
git clone https://github.com/Billiz1122/real-world-map-builder.git
Set-Location real-world-map-builder
$env:RWM_HOME = Join-Path $env:LOCALAPPDATA "rwm-runtime"
$blender = (Get-Command blender -ErrorAction Stop).Source
python setup.py $env:RWM_HOME
$py = Join-Path $env:RWM_HOME "venv/Scripts/python.exe"
$cli = (Resolve-Path "real-world-map-builder/scripts/rwm.py").Path
& $py $cli doctor
& $py $cli fit real-world-map-builder/references/example.json work/demo --blender $blender
~~~

เปิด `work/demo/Editable.blend` เพื่อแก้ไข หรือ `Game.fbx` เพื่อนำเข้าเกม ตัวอย่างนี้ใช้ภาพจำลอง 2 มุมในการสร้าง และอีก 1 มุมในการตรวจสอบ

![ภาพอ้างอิง ผลเรนเดอร์ และภาพไฮไลต์จุดที่ต่าง](docs/images/validation.png)

## ติดตั้งให้ AI Agent เฉพาะโปรเจกต์ด้วยตนเอง

เลือกตำแหน่งภายในโปรเจกต์ตาม Agent แล้วทำตาม[คำสั่งคัดลอกและตั้งค่า](README.md#install-for-ai-agents) ให้คัดลอกโฟลเดอร์ชั้นในที่มี SKILL.md พร้อม scripts และ references ทั้งหมด

| Agent | ตำแหน่งไฟล์หลังติดตั้ง |
|---|---|
| Codex | `.agents/skills/real-world-map-builder/SKILL.md` |
| Claude Code | `.claude/skills/real-world-map-builder/SKILL.md` |
| GitHub Copilot | `.github/skills/real-world-map-builder/SKILL.md` |

สำหรับ Agent อื่น ให้เปิดอ่าน [SKILL.md](real-world-map-builder/SKILL.md) แล้วเรียก CLI ด้วย Python ของสภาพแวดล้อมที่ติดตั้งไว้ Agent ต้องเข้าถึงไฟล์และรันคำสั่งได้ หากต้องการตรวจภาพก็ต้องรองรับการดูภาพด้วย

หากต้องการสร้างโมเดลจากภาพซ้อนกัน ให้เพิ่ม `--scan` ตอนเรียก setup.py ส่วน Hunyuan3D ใช้ `--hunyuan --paint` เมื่ออ่านเงื่อนไขของ Tencent แล้ว ดู[รายละเอียดการติดตั้งเพิ่มเติม](docs/advanced.md#optional-backends)

## ตัวอย่างคำสั่งสำหรับ Agent

> ใช้ $real-world-map-builder สร้างแมพจากพิกัดและภาพที่แนบ ตรวจมุมกล้อง คัดภาพซ้ำ เปรียบเทียบหน้าร้านทุกด้าน แล้วส่งออก Blender และ FBX แยกส่วนที่วัดจริงกับส่วนที่ประมาณ

ขนาดพื้นที่ของ build เป็นสี่เหลี่ยม ค่าที่ใส่คือครึ่งหนึ่งของความยาวด้าน เช่น 120 จะได้พื้นที่ 240 × 240 เมตร ส่วน scan ยังไม่มีมาตราส่วนจริงจนกว่าจะเทียบกับระยะอ้างอิง ห้ามถือว่าพื้นผิวด้านที่กล้องมองไม่เห็นเป็นข้อมูลที่วัดได้

เก็บไฟล์ต้นฉบับ แบบจำลอง น้ำหนักโมเดล และพาธเครื่องไว้นอกที่เก็บซอร์ส เมื่อแจกจ่ายแมพให้ตรวจสิทธิ์ภาพและระบุเครดิตตามแหล่งข้อมูล ดู [ข้อมูลส่วนประกอบภายนอก](THIRD_PARTY.md)
