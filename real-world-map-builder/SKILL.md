---
name: real-world-map-builder
description: Default to high detail for “ปั้นโมเดลจุดนี้ให้หน่อย” or “model this place”. Build tiled city-scale scenes (ปั้นทั้งเมือง) and real-world 3D maps for Blender and Roblox Studio from OpenStreetMap (OSM), coordinates, map pins, or licensed photos. Use for a Blender city generator, street scenes, photo-to-3D photogrammetry with COLMAP and OpenMVS, 2D map, satellite and street view fusion, multi-view facade matching, texture projection, game-specific mesh optimization for Roblox, Unity, Unreal and Godot, Hunyuan3D props and FBX export. Find free street photos on Panoramax and Wikimedia Commons, aim offline 360 cameras, or use optional Google Street View. สร้างแมพ Roblox จากสถานที่จริง ปั้นเมืองใน Blender จากพิกัดหรือรูปถ่ายหลายมุม เทียบภาพ ปรับโมเดลและพื้นผิว ส่งออก FBX
---

# Real World Map Builder V4.7.1

## Start with available images

ใช้ภาพ Street View ที่พร้อมสำหรับงานนั้นได้เลย ตรวจสถานที่จากหลายมุม วิเคราะห์รายละเอียด ทำ Texture และ Photogrammetry จากชุดภาพที่เหมาะสม อ่านคู่มือที่เกี่ยวข้องเงียบ ๆ แล้วลงมือทำ แจ้งสิ่งที่พบจากงานจริง ไม่ต้องเกริ่นกฎ รายชื่อเอกสาร หรือขั้นตอนตั้งค่า API หากขาดภาพ ให้ค้นแหล่งฟรีต่อเองแล้วบอกเฉพาะมุมที่ยังขาด

Use eligible Street View images immediately for analysis, textures and photogrammetry. Check each source internally. Use existing permissions without asking again. Read relevant references silently. Skip policy recitals, tool setup summaries and lists of documents you plan to read. Report concrete findings, missing coverage or a necessary decision. Never report a Google capture when another source supplied the image.

## Identify water and materials visually

ทุกงานให้ Agent ดูภาพอ้างอิงและภาพเรนเดอร์เองก่อนเลือกวัสดุ ตรวจว่าตรงไหนเป็นน้ำ รวมถึงน้ำตก น้ำพุ น้ำในบ่อ ทะเล และน้ำตกแต่ง แยกผิวน้ำ ฟองคลื่น ฐานรอง และวัตถุข้างเคียง ใช้คำยืนยันของผู้ใช้กับส่วนที่ชี้ ตรวจขอบน้ำ เงาสะท้อน ระลอกคลื่น และบริบทหลายมุม ห้ามตัดสินจากสีฟ้าหรือชื่อวัตถุอย่างเดียว

Follow [visual material inspection](references/materials.md) for every real scene. Inspect references and renders for water even when unnamed. Distinguish physical water from decorative water effects, foam and supporting solids. Use region-specific user corrections. Identify object kind and surface separately per mesh or slot. Run materials on the Blender master, review unidentified regions and save evidence-backed labels before the final export. Use unknown when uncertain. Never auto-convert an entire blue object into water.

## Optimize for the requested game

A request for a game, including “ปั้นแมพสำหรับ Roblox”, automatically selects its export profile even without the word optimize. Always model and inspect the full-detail Blender master first. Use [target-aware export](references/optimize.md). Select standard unless mobile or another device was requested. Export the final material-reviewed copy. Keep the original. Split large scenes into adaptive FBX zones in a shared frame. Check zones.json, material labels, reimport error and paired renders. Correct visible differences before delivery. State whether the game itself was tested. Never assume perfect visual parity from Blender alone. No target means no automatic game pass.

## Combine map, overhead and street observations

For real places follow [joint analysis](references/fusion.md) by default. Seek all three sources in the background. Verify their location, scale, date and permissions. Prepare fit jobs with fusion bindings when supported. Inspect alignment, compare the Blender renders from above and from the street, correct geometry and textures, and verify on a separate view. If any source is missing, report the gap. No browser, desktop automation or Computer Use.

## Whole cities and districts

For a whole town or city follow [city reconstruction](references/city.md). Run city in resumable tiles, collect street-level evidence, review the candidates per building, execute calibrated jobs and verify the linked scene. Treat pending, occluded and base-only buildings separately.

## Default quality is high

For every modeling request read [the detail workflow](references/detail.md). Default to high even for a bare pin. Never ask for quality by default. Medium or low requires explicit user direction. Apply --quality medium or --quality low consistently to build, capture, fit, scan, assemble, shape, paint and pano-local only when requested. Run quality to inspect the preset. An optimized game export does not authorize a lower-detail master. Complete the observable details and report missing views. A build result is only the base for the modeling pass.

Run commands from this skill directory. On Windows x64, use Run.cmd instead of python scripts/rwm.py for the commands below. For a street-only request use Run.cmd streetfree directly. For Blender tasks start with Run.cmd doctor. This sets up missing core dependencies on first use, including private uv, Python 3.11 and portable Blender when needed. Allow time for downloads. Keep optional scan, shape and paint tools opt-in. When explicitly requested, use Install.cmd --runtime-only with --scan, --hunyuan or --paint. Never reinstall the skill into other agents from a plugin invocation. For a configured runtime you may also use its Python directly. On macOS or Linux use python3.11 scripts/bootstrap.py --runtime-only with uv and Blender installed, then invoke scripts/rwm.py using the reported Python. If setup fails, report the actual failing step and preserve existing configuration.

Start with the doctor report for Blender tasks. Resolve relative tool paths against the skill directory and user data against its workspace. The portable CLI uses RWM_HOME, RWM_CONFIG or ~/.config/real-world-map-builder/config.json. Keep system-specific configuration outside the skill. Invoke build, fit and capture through rwm.py to inherit Blender configuration. No account, remote inference, model download or third-party executable is needed for the basic map beyond Blender and Python dependencies. Use only installed and authorized tools.

## Choose an evidence source

- For an area, first run build and inspect district.json. For known facades with limited but calibrated images use fit. For overlapping static photographs run python scripts/rwm.py scan PHOTOS NEW_FOLDER. Inspect sparse coverage and the textured OBJ. Use --ordered for correctly ordered sequences and --single-camera only with a fixed lens and image size. Use --resume after interruption only when upstream artifacts remain intact. Matching scales quadratically for unordered sets. Subdivide large districts into overlapping blocks and use shared surveyed controls.
- For a regular scan with measured full X width in meters, run python scripts/rwm.py assemble SCAN.obj NEW_FOLDER --width METRES. Add --budget TRIANGLES only if needed, inspect UV seams, compare editable and optimized silhouettes and retain material files. This grounds and centers a standalone asset. If the reconstruction is tilted, has outliers or needs geolocation, align and crop a copy with measured control points first. Place only after checking common scale and orientation. Keep acquisition evidence and an independent validation set.
- For an isolated prop with incomplete coverage, use python scripts/rwm.py shape CUTOUT.png NEW.glb. Optional paint uses python scripts/rwm.py paint CUTOUT.png TEXTURED.glb --mesh NEW.glb. Use transparent RGBA, no people or private data. Label generated surfaces inferred. Never replace trusted measured geometry with a guess or claim inferred surfaces are true observations. Use the separately installed Tencent backend only where permitted. Prefer photo-based UVs for faithful reproduction.
- Default scan resources derive from RAM and logical CPU count. Default to 3200 px and schedule smaller batches when needed. Use --threads and --size for tighter budgets. Use one GPU process at a time. Run shape and paint as separate processes. Check available VRAM before starting. Larger runs need additional VRAM. Keep neural assets separate from public source and never publish work implicitly.

For photo matching, realistic streets or texture work, read [the multi-view workflow](references/multiview.md). Use the agent to inspect all views, prepare the landmark job, diagnose mismatches and run successive corrections. A blockout alone does not complete a realism request. Use scripts/fit.py, which invokes scripts/review.py in background Blender. Deliver Editable.blend, Game.blend, Game.fbx and available atlases with the source credits for V4. Use the base-only file list below for blockouts.

Identify the pin and requested extent. Distinguish a URL camera center from a destination. If ambiguous ask for a pin or boundary. Treat the example below only as a test. Explain a square crop when using a radius. For an exact circle or polygon, intersect bounds with that region before meshing and update ground and report accordingly. Prefer the user's licensed survey data where available. Use the ready inputs and source selection order in references/street.md.

## Generate a base

Resolve scripts relative to this file. Run in the task workspace with Python and a fresh work subfolder. Example in PowerShell, with $skill set to this skill's absolute directory:

~~~powershell
python "$skill/scripts/rwm.py" build 13.7466 100.5347 120 work/map01
~~~

Arguments are latitude, longitude, half-side in metres and new output directory. Pass --blender with the executable path if needed. The script starts a separate Blender background process. Never run export.py in the user's interactive scene. Uses Shapely 2.1+ with GEOS 3.10+. If missing, install wheels in an isolated Python environment and run build.py using its interpreter. The Windows helper also checks %LOCALAPPDATA%/RealWorldMapBuilder/pyXY for the matching Python version.

Prefer --source path/to/file.json for existing OSM map JSON or Overpass JSON with way geometry. Otherwise the script queries OSM map API for small areas up to 200 m half-side or Overpass for larger ones. Only send public location queries appropriate to the task. Use local extracts for private, repeated or large requests. A sibling osm_LAT_LON_RADIUS.json is reused. Use a different parent for a fresh download. On timeout or throttling, honor retry guidance and use cached data or an extract. Avoid bulk API calls.

## V4 district and media workflow

After build.py, open plan.svg (north up, brown means cropped), district.json and SHOTS.md. Match numbered footprints to building IDs and coordinates before assigning images. Compass angles point toward the wall. They are geometric hints, not walking directions. Verify access and visibility. The scene includes closed OSM park, water and parking or pedestrian polygons where present, plus low-poly proxies for mapped trees only. Tree height defaults to 5 m. Area layers are clipped around roads and buildings. Relations, full terrain, hidden structures and grade-separated crossings still need review. Keep the credits with shared outputs.

For a folder of authorized photos or video, first match the building from landmarks. Run the following for each building using its actual ID and a separate input directory. Use Python 3.11+ with NumPy and OpenCV. Preserve originals.

~~~powershell
python "$skill/scripts/rwm.py" capture work/map01 Building_123_0 work/photos/siteA
~~~

Review STATUS.md, capture/<id>/current.txt and that revision's sheet images and selection.json. Check every candidate for correct building, baseline, lighting, privacy and usable detail. Inspect discarded views if coverage is sparse. Sampling defaults to 0.5 seconds, Laplacian sharpness threshold 35, thumbnail difference threshold 3 and maximum 240 frames. Adjust --seconds, --sharp, --duplicate and --limit to suit the source. Content and option changes create a new revision. These heuristics cannot guarantee distinct viewpoints. Never treat candidate counts as completion.

Use the accepted views in a calibrated fit job. A side in paint may use "auto" instead of training indices, for example {"front":"auto","right":"auto","back":"auto"}. This ranks up to five training views by incidence, projected area and valid mask coverage. Supply masks for occlusions. Check REVIEW.md for coverage gaps, landmark errors and regional outliers. Inspect the images even if no thresholds fired. Record addressed defects per building in the task workspace. Preserve a separate locked validation set. Keep generated or inferred content labeled separately from measured parts. Keep original media and captures local.

The workflow is independently implemented. Design references are [UrbanWorld2.0](https://github.com/tsinghua-fib-lab/UrbanWorld2.0) for layered districts and visual correction and [city3d-skill](https://github.com/ildargiv/city3d-skill) for capture planning and incremental review. No external inference service or model weights are needed. Use the local calibrated workflow unless a different reconstruction method is requested.

## Inspect and refine

Read report.json and check counts, coverage, gaps and estimated dimensions. Local +X east, +Y north, +Z up, 1 Blender unit per metre. Roads use unioned planar surfaces 35 mm above ground, simplified at 2 cm by default and clipped into 128 m tiles (--tile adjusts size). Building heights use metres, then levels × 3.2 m, then 6.4 m. This flat blockout omits relation-only footprints, true bridge levels, slopes, interiors and fine detail. Check cut buildings, missing courtyards, junctions and overpasses before calling it finished. Never present guesses as surveyed dimensions.

For a finished map, inspect aerial and pedestrian views, prioritize landmarks and correct geometry using permitted references. Reuse modular meshes, materials and atlases. Keep editable source objects. For game export batch static detail by material within nearby tiles, keeping interactive items separate. Use simple collision proxies where requested. Compare triangle counts, mesh counts and measured runtime where available. Avoid claiming a faster game from mesh counts alone.

## Verify and deliver

The generator reimports its FBX and checks object count, positions and dimensions within 5 mm. After edits re-export and repeat checks on the actual handoff. Verify scale against a known distance in the target importer when available. Keep metric scale unless requested otherwise. Provide Map.blend, Map.fbx, report.json, CREDITS.txt and any referenced textures together. Keep raw map caches local. Follow https://www.openstreetmap.org/copyright and attribution guidelines for the intended distribution. Flag missing sources and untested runtime behavior. For local handoff leave Studio import and publishing to the user unless separately requested.

## Background street references

Read [street workflow](references/street.md) before modeling a real site. For area surveys use survey with the requested boundary, roads and historical sources as described there. Never assume a default town. Run views in the background by default for public locations. Keep private locations offline unless sharing coordinates is authorized. Never use Computer Use, a visible browser or desktop automation. Prefer camera for local geotagged 360 originals. Review the images yourself, select matching views, calibrate and refine with fit or run scan for overlapping photos. Verify the target before modeling. Report coverage gaps and keep attribution. Never substitute an unrelated nearby photo. Follow the optional Google workflow only when needed. Keep secrets local.
