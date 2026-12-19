# Real World Map Builder · สกิลและปลั๊กอินสร้างแมพ 3D สำหรับ Blender และ Roblox

ใช้กับ Agent ที่อ่าน SKILL.md และรันคำสั่งในเครื่องได้ หรือเรียกจาก Python โดยตรง ดูตัวอย่างคำสั่งทั้งหมดใน [README.md](README.md)

[English](README.md) · [คู่มือคำสั่งและผลทดสอบ](docs/advanced.md)

**ติดตั้งสกิลผ่าน Skills CLI สำหรับ Codex, Claude Code หรือ GitHub Copilot**

~~~sh
npx skills add Billiz1122/real-world-map-builder --skill real-world-map-builder
~~~

[Codex plugin](docs/install.md#codex-via-github) · [SKILL.md](real-world-map-builder/SKILL.md) · [Agent guide](llms.txt)

**V4.7 เลือกคุณภาพสูงอัตโนมัติ** สั่ง “ปั้นโมเดลจุดนี้ให้หน่อย” พร้อมพิกัดได้เลย ระบุ “คุณภาพกลาง” หรือ “คุณภาพต่ำ” เฉพาะเมื่อต้องการลดรายละเอียด โปรแกรมสร้างผังตั้งต้นจาก OSM แล้ว Agent ต้องเก็บรายละเอียดต่อจากภาพที่มี พร้อมบอกส่วนที่ตรวจไม่ได้ [วิธีตรวจรายละเอียด](real-world-map-builder/references/detail.md)

### V4.7 · ปั้นใน Blender ก่อน แล้วแยกโซนสำหรับเกม

สั่ง “ปั้นแมพสำหรับ Roblox” แล้ว Agent จะเลือกโปรไฟล์ให้เอง ตรวจ[ผิวน้ำ ฟองคลื่น และวัสดุรายชิ้น](real-world-map-builder/references/materials.md) จากภาพ แยกเมืองเป็น[ไฟล์ FBX ตามความหนาแน่น](real-world-map-builder/references/optimize.md#v47-adaptive-zones) โดยใช้พิกัดกลางเดียวกัน แล้วนำไฟล์กลับมาตรวจใน Blender ส่วนแสงและประสิทธิภาพใน Studio ต้องทดสอบแยก

### V4.6 · Optimize ตามเกมที่ต้องการ

สั่ง “ปั้นจุดนี้แล้ว Optimize สำหรับ Roblox บนมือถือ” ได้เลย สกิลเก็บโมเดลต้นฉบับไว้ แล้วแยก Game.blend, Game.fbx และ optimization.json ให้ตรวจ รองรับ Roblox, Unity, Unreal, Godot และงบที่กำหนดเอง [วิธีเลือกโปรไฟล์และตรวจผล](real-world-map-builder/references/optimize.md)

~~~sh
python real-world-map-builder/scripts/rwm.py optimize work/map/Map.blend work/roblox --target roblox
~~~

### V4.5 · วิเคราะห์แผนที่ ภาพดาวเทียม และภาพถนนร่วมกัน

[คู่มือและตัวอย่าง](real-world-map-builder/references/fusion.md) ใช้ผัง 2D กำหนดแนวฐานอาคาร ภาพมุมสูงที่แก้ความบิดเบี้ยวแล้วช่วยตรวจขอบและสีหลังคา ส่วนภาพถนนช่วยปรับความสูงและผนัง เมื่อ Agent เตรียมข้อมูลกล้องกับจุดอ้างอิงแล้ว Blender จะเรนเดอร์เทียบและเก็บรอบที่คลาดเคลื่อนน้อยที่สุดจากชุดฝึก ตัวอย่างนี้ใช้ภาพจำลองและทำงานออฟไลน์ได้

~~~sh
python real-world-map-builder/scripts/rwm.py fit real-world-map-builder/references/example45.json work/fusion45
~~~

**V4.7 · ค้นภาพถนนหลายมุม** — Agent ค้น Panoramax และ Wikimedia Commons เบื้องหลังฟรี คัดภาพที่เห็นจุดเดียวกัน แล้วเทียบแก้รูปทรงและ Texture เมื่อมีข้อมูลกล้องและจุดอ้างอิง หรือส่งภาพซ้อนกันเข้า COLMAP และ OpenMVS

[คู่มือภาพหลายมุม](real-world-map-builder/references/street.md) · ใช้กล้องออฟไลน์ถ่ายจากไฟล์ 360° ของคุณได้โดยไม่ต่อเน็ต การค้นภาพออนไลน์ฟรีไม่ต้องใช้คีย์ ส่วน Google Street View เป็นตัวเลือกแยก ลิงก์แผนที่อย่างเดียวไม่มีไฟล์ภาพสำหรับปั้นโมเดล

~~~sh
python real-world-map-builder/scripts/rwm.py views 13.2837971 100.9156841 work/photos --radius 200
~~~

สำรวจตามพิกัดและรัศมีที่ผู้ใช้กำหนด แต่ละพาโนรามาที่ใช้ได้ให้ภาพสูงสุด 24 มุม พร้อมวันที่และดัชนี CSV แผน Google Maps แยกลิงก์ที่ยังไม่ได้ตรวจออกจากภาพจริง

~~~sh
python real-world-map-builder/scripts/rwm.py survey LAT LON work/survey --radius 200 --osm --open-panos
~~~

### ปั้นเมืองใน Blender

[วิธีสร้างทั้งเมือง](real-world-map-builder/references/city.md) · แบ่งเมืองเป็นโซน ทำต่อจากจุดเดิมได้ และรวมใน City.blend มีรายการภาพให้ตรวจรายอาคาร เมื่อเตรียมจุดอ้างอิงและข้อมูลกล้องแล้ว ระบบปรับรูปทรงและ Texture ซ้ำและแทนที่อาคารเดิม รายละเอียดที่ทำได้ขึ้นอยู่กับภาพที่มีและการตรวจแต่ละจุด

~~~sh
python real-world-map-builder/scripts/rwm.py city LAT LON work/city --source work/area.json --cols 10 --rows 8 --half 150 --limit 4 --open-panos
~~~

| Quality | Scan px | Texture px/m | Auto views per face | Texture corrections |
|---|---:|---:|---:|---:|
| **high** | 3200 | 128 | 5 | ≤ 5 |
| --quality medium | 2000 | 64 | 3 | ≤ 2 |
| --quality low | 1280 | 32 | 2 | ≤ 1 |

## ป้ายวงเวียนหาดบางแสน · V4.3

![ป้ายต้อนรับหาดบางแสน ตัวอักษรไทยสีทองและขอบม้วน](docs/images/sign43/V43-Angle.webp)

| ด้านหน้า | ด้านหลัง |
|:---:|:---:|
| ![ด้านหน้า](docs/images/sign43/V43-Front.webp) | ![ด้านหลัง](docs/images/sign43/V43-Rear.webp) |

**[ดูภาพเรนเดอร์ครบ 11 มุม](docs/bang-saen-sign.md)** · [ภาพถ่ายจาก SSC Thailand](https://sscthailand.org/assets/sscprogram/sssc/img/2022/main07.jpg) · [Street View ด้านหน้า](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.28394%2C100.915847&heading=232&pitch=5&fov=65) · [Street View ด้านหลัง](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.283678%2C100.915531&heading=57&pitch=4&fov=32) · [ตำแหน่งวงเวียน](https://www.openstreetmap.org/node/6283064564)

หลังตรวจตำแหน่งจากด้านหน้าและด้านหลัง Agent ปั้นตัวอักษร ขอบม้วน และตราพังงาเรือเพิ่มใน Blender คำสั่ง build สร้างผังตั้งต้น ขนาดและส่วนที่มองไม่เห็นยังเป็นค่าประมาณ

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

พื้นที่จำลอง 236 × 190 เมตร รวม 37 ชิ้น 56,004 สามเหลี่ยม แนวชายฝั่ง ทางเดิน และถนนอิงข้อมูล © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) อาคาร ร่ม ต้นมะพร้าว และสีเป็นงานออกแบบประกอบฉาก

หลังตั้งค่า Blender ตามคู่มือด้านล่าง ใช้คำสั่งนี้จากโฟลเดอร์หลักของรีโปเพื่อสร้างตัวอย่าง พร้อมไฟล์ Blender, FBX และภาพสี่มุม เลือกโฟลเดอร์ปลายทางใหม่ทุกครั้ง ตัวอย่างนี้ใช้สคริปต์เฉพาะที่ทำงานออฟไลน์ได้

~~~powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/bang_saen.py -- work/bang-saen
~~~

## ตัวอย่างจากคำสั่ง build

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
