<div align="center">

# Real World Map Builder · Blender & Roblox 3D Maps

**An AI Agent Skill and Codex plugin for turning OpenStreetMap data and licensed photos into editable Blender scenes and Roblox Studio FBX assets.**

[Quick start](#quick-start) · [Install for AI agents](#install-for-ai-agents) · [Examples](#examples) · [CLI & benchmarks](docs/advanced.md) · [ภาษาไทย](README.th.md)

</div>

**Install the skill with the Skills CLI for Codex, Claude Code or GitHub Copilot**

~~~sh
npx skills add Billiz1122/real-world-map-builder --skill real-world-map-builder
~~~

[Codex plugin](docs/install.md#codex-via-github) · [SKILL.md](real-world-map-builder/SKILL.md) · [Agent guide](llms.txt)

**V4.7 defaults to high detail.** Ask the agent to model a location. Only request medium or low when desired. The build command creates a base map. The agent follows the [detail workflow](real-world-map-builder/references/detail.md) to refine visible features and report evidence gaps.

### V4.7 · Blender first, game profiles and water review

Asking for a Roblox map selects the Roblox profile automatically. The agent checks [water and surface materials](real-world-map-builder/references/materials.md) by region. Large exports use [adaptive FBX zones](real-world-map-builder/references/optimize.md#v47-adaptive-zones) with shared coordinates, a placement manifest and Blender reimport previews. Studio appearance and performance require separate verification.

### V4.6 · Optimize for a game

Ask the agent to optimize a static scene for Roblox, Unity, Unreal, Godot or a custom budget. It preserves the original and exports Game.blend, Game.fbx and optimization.json. Use --device mobile for the mobile preset. [Profiles, limits and validation](real-world-map-builder/references/optimize.md)

~~~sh
python real-world-map-builder/scripts/rwm.py optimize work/map/Map.blend work/roblox --target roblox
~~~

### V4.5 · Map, satellite and street views

The [joint fitting workflow](real-world-map-builder/references/fusion.md) combines 2D footprints, orthorectified roof imagery and calibrated street photos. Blender renders overhead and perspective views, compares the result and keeps the best training round. The agent prepares aligned sources and building correspondences. Real coverage varies. The included demo uses synthetic images.

~~~sh
python real-world-map-builder/scripts/rwm.py fit real-world-map-builder/references/example45.json work/fusion45
~~~

**V4.7 · Street photography** — The agent searches Panoramax and Wikimedia Commons in the background, reviews candidates and selects distinct views. The offline camera aims your own geotagged 360° photos at a target without any network calls. Calibrated views support iterative geometry and texture fitting. Overlapping images can go to COLMAP and OpenMVS.

[Photo workflow](real-world-map-builder/references/street.md) · Open searches need internet and no key. Google Street View is optional and separate. A Maps URL alone supplies no image files. Coverage and reuse rights vary by location.

~~~sh
python real-world-map-builder/scripts/rwm.py views 13.2837971 100.9156841 work/photos --radius 200
~~~

Survey any requested center and radius. Each available open panorama produces up to 24 perspectives with dated CSV records. The Google Maps plan lists unverified links.

~~~sh
python real-world-map-builder/scripts/rwm.py survey LAT LON work/survey --radius 200 --osm --open-panos
~~~

### City-scale Blender scenes

[City workflow](real-world-map-builder/references/city.md) · Split a city extract into resumable tiles on one metric grid. City.blend links each tile and replaces base buildings with calibrated fits. Each building has a photo review queue. Imagery availability, calibration and visual review determine the final detail.

~~~sh
python real-world-map-builder/scripts/rwm.py city LAT LON work/city --source work/area.json --cols 10 --rows 8 --half 150 --limit 4 --open-panos
~~~

| Quality | Scan px | Texture px/m | Auto views per face | Texture corrections |
|---|---:|---:|---:|---:|
| **high** | 3200 | 128 | 5 | ≤ 5 |
| --quality medium | 2000 | 64 | 3 | ≤ 2 |
| --quality low | 1280 | 32 | 2 | ≤ 1 |

## Bang Saen welcome sign · V4.3

![Bang Saen welcome sign with gold Thai lettering and rolled edges](docs/images/sign43/V43-Angle.webp)

| Front | Rear |
|:---:|:---:|
| ![Front](docs/images/sign43/V43-Front.webp) | ![Rear](docs/images/sign43/V43-Rear.webp) |

**[Explore all 11 renders](docs/bang-saen-sign.md)** · [SSC Thailand photograph](https://sscthailand.org/assets/sscprogram/sssc/img/2022/main07.jpg) · [Front in Street View](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.28394%2C100.915847&heading=232&pitch=5&fov=65) · [Rear in Street View](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.283678%2C100.915531&heading=57&pitch=4&fov=32) · [Roundabout on OpenStreetMap](https://www.openstreetmap.org/node/6283064564)

The agent modeled the lettering, rolled edges and ship’s wheel emblem in Blender after checking the location from the front and rear. The base map command generates the layout. Dimensions and hidden details are estimates.

**FBX check in Blender** · The full model has 186,530 triangles across 66 meshes. The Roblox export has 148,592 triangles and an embedded 2048 × 2048 color atlas. Both files were reimported into Blender. Roblox Studio performance remains untested.

<details>
<summary>Find nearby photos and generate a Street View link</summary>

**Free background worker** · [StreetFree instructions](real-world-map-builder/references/street.md) · Search Panoramax, save an open photo with credit, or render your own 360° views. Google Maps links are generated locally. No browser automation.

~~~bash
python real-world-map-builder/scripts/rwm.py streetfree 13.28394 100.915847 --heading 232 --radius 200
~~~

Generate a Google Maps link locally without downloading imagery.

~~~bash
python real-world-map-builder/scripts/streetview.py 13.28394 100.915847 --heading 232 --pitch 5 --fov 65
~~~

</details>

## Quick start

**Windows x64** · [Download ZIP](https://github.com/Billiz1122/real-world-map-builder/archive/refs/heads/main.zip) · [Installation guide](docs/install.md)

Extract the complete archive. Pick **one** installer and keep the folder in place.

| You use | Double-click |
|---|---|
| Codex CLI with plugin support | **Install-Codex.cmd** registers the Billiz Maps marketplace and installs the plugin |
| Standalone Agent Skills for Codex, Claude Code or Copilot | **Install.cmd** installs the skill for the current user |

Both check for existing tools, provision a private Python runtime and download a verified portable Blender if missing. Optional scanners and AI weights are separate. Start a new chat and ask the agent to run the calibration demo.

### Codex plugin via GitHub

~~~sh
codex plugin marketplace add Billiz1122/real-world-map-builder
codex plugin add real-world-map-builder@billiz-maps
~~~

The Windows launcher prepares the runtime on first use when installed through GitHub. This is a community marketplace. See [plugin source](plugins/real-world-map-builder) and [first-run details](docs/install.md).

### Manual environment setup

**Windows PowerShell** · Install [Python 3.11](https://www.python.org/downloads/), [uv](https://docs.astral.sh/uv/), [Git](https://git-scm.com/downloads), curl and [Blender](https://www.blender.org/download/). Make Blender available on PATH or replace the Blender assignment below with the full path to your executable.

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

Open [the example inputs](real-world-map-builder/references/example.json) to see the camera settings. The demo runs locally with the included synthetic images and needs no GPU model or API key. Choose a fresh output folder for each run.

| Open in `work/demo` | What to look for |
|---|---|
| `Editable.blend` | Individual parts and UVs |
| `Game.blend` and `Game.fbx` | Batched scene and exported mesh |
| `Atlas.png` | Projected facade textures |
| `compare2.png` and `REVIEW.md` | Independent camera comparison and areas to inspect |

## Install for AI agents

For a manual project-only installation, install the runtime above once. Then copy **only the inner** `real-world-map-builder` folder, including its scripts and references, into your target project. Choose one destination per project.

| Client | Project directory | How to start |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | `$real-world-map-builder` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `/real-world-map-builder` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `.github/skills/` | Ask the agent to use the real-world-map-builder skill |
| Other local agents | Any readable folder | Read `SKILL.md` and invoke `scripts/rwm.py` with the runtime Python |

From the cloned repository, set your project path and choose the directory from the table.

~~~powershell
$project = "C:/path/to/your-project"
$skills = Join-Path $project ".agents/skills"
$target = Join-Path $skills "real-world-map-builder"
if (Test-Path $target) { throw "A skill already exists at $target" }
New-Item -ItemType Directory -Force $skills | Out-Null
Copy-Item -Recurse ./real-world-map-builder $target

# Launch the agent from this shell to inherit the runtime location.
$env:Path = "$(Split-Path $py);$(Split-Path $blender);$env:Path"
Set-Location $project
& $py "$target/scripts/rwm.py" doctor
~~~

For GUI agents, set `RWM_HOME` and PATH in the agent environment or use [local configuration](docs/advanced.md#optional-backends). Tell the agent to invoke the Python executable reported by `doctor`. Start a new session after installation. The agent needs local shell and file access. Visual review also needs image inspection. A hosted agent needs its own environment with the tools installed.

**Try this prompt**

> Use real-world-map-builder to create a 240 m square around 41.3919, 2.1650. Run doctor first, build a Blender blockout, and list buildings with estimated heights. Keep the credits and export FBX locally.

## Examples

### Rebuild Bang Saen Beach

Run this standalone Blender example from the repository root. It uses a fixed, simplified layout derived from OpenStreetMap and a seeded prop generator. It runs offline. The generic build command produces the base map only.

~~~powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/bang_saen.py -- work/bang-saen
~~~

Use a new output directory. Open `BangSaen.blend` or `BangSaen.fbx` and inspect the two PNG renders and `report.json`. Local X follows the shore toward the southeast. Y points inland. The file separates map features, decorative props and inferred buildings into collections.

### Build a Barcelona district

**Barcelona, Spain** · 240 × 240 m · 50 building meshes · 106 mapped trees · 7,820 triangles

<sub>Map data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>.</sub>

The builder inferred 39 heights from floor counts and used a default height for 11 others.


~~~powershell
& $py $cli build 41.3919 2.1650 120 work/barcelona --blender $blender
~~~

The third argument is **half the side length in metres**. Open `Map.blend` and use `plan.svg` and `SHOTS.md` to plan facade photos. Live map data can change. This command sends a bounding box to a map service. To work offline, add `--source path/to/local-osm.json` with an OSM map JSON or Overpass geometry export.

### Check a facade from a new angle

The demo fits the facade using two camera views. A third view checks the result against a reference. Bright edges in the error map show where the projection differs.

[Camera and landmark guide](real-world-map-builder/references/multiview.md) · [Example JSON](real-world-map-builder/references/example.json)

### Choose a workflow

| Input | Commands | Output |
|---|---|---|
| Coordinates or local OSM data | `build` | Metric blockout, capture plan, FBX |
| Local video or stills | `capture` | Selected frames and contact sheets |
| Calibrated photos | `fit` | Editable geometry, UV atlas, visual checks |
| Overlapping photos | `scan` → `assemble` | Textured OBJ, scaled Blender asset, FBX |
| Transparent object cutout | `shape` → `paint` | AI-generated GLB with inferred surfaces |

<details>
<summary><strong>Optional installs and hardware</strong></summary>

Run these from the cloned repository. Choose the components you need.

~~~powershell
# Windows x64 CPU photogrammetry
python setup.py $env:RWM_HOME --scan

# Optional NVIDIA inference after reviewing Tencent model terms
python setup.py $env:RWM_HOME --hunyuan --paint
~~~

Tested on Windows with Blender 5.2.2, a Ryzen 5 2600X, 32 GB RAM and GTX 1080 Ti. A synthetic 14-view scan registered all 14 cameras and produced 97,364 triangles. The Blender export test reduced this to 25,000. Check scale against a measured span and inspect silhouettes before using the asset in a game.

[Full commands, hardware notes and test reproduction](docs/advanced.md)

</details>

## License and data

[MIT](LICENSE) covers the original source and synthetic examples. [External tools and models](THIRD_PARTY.md) have their own terms. Keep [OpenStreetMap attribution](https://www.openstreetmap.org/copyright) with shared maps. Use imagery you have permission to process. Keep source photos, credentials, machine configuration and model weights outside version control.
