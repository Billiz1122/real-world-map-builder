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

**V4.3 defaults to high detail.** Ask the agent to model a location. Only request medium or low when desired. The build command creates a base map. The agent follows the [detail workflow](real-world-map-builder/references/detail.md) to refine visible features and report evidence gaps.

| Quality | Scan px | Texture px/m | Auto views per face | Texture corrections |
|---|---:|---:|---:|---:|
| **high** | 3200 | 128 | 5 | ≤ 5 |
| --quality medium | 2000 | 64 | 3 | ≤ 2 |
| --quality low | 1280 | 32 | 2 | ≤ 1 |

## Bang Saen welcome sign · V4.3

[SSC Thailand photograph](https://sscthailand.org/assets/sscprogram/sssc/img/2022/main07.jpg) · [Front in Street View](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.28394%2C100.915847&heading=232&pitch=5&fov=65) · [Rear in Street View](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=13.283678%2C100.915531&heading=57&pitch=4&fov=32) · [Roundabout on OpenStreetMap](https://www.openstreetmap.org/node/6283064564)

This custom Blender model shows how the agent refined the previous sign. Compare the white and gold scroll edges, panel seams and steps in the front view, then check the ship’s wheel emblem on the back.

| Previous model | V4.3 High |
|:---:|:---:|
| <img src="docs/images/sign43/Old-Front.webp" width="460" alt="Previous model · Front"> | <img src="docs/images/sign43/V43-Front.webp" width="460" alt="V4.3 · Front"> |
| <img src="docs/images/sign43/Old-Rear.webp" width="460" alt="Previous model · Rear"> | <img src="docs/images/sign43/V43-Rear.webp" width="460" alt="V4.3 · Rear"> |

**[View all 11 matched pairs, including close-ups](docs/bang-saen-sign.md)**

Both columns show Blender renders with matching cameras and lighting. The linked street views helped confirm the location. Dimensions, lettering, ornament and hidden surfaces are approximate. The gallery shows a custom build. The map command alone produces a base layout.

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

## Bang Saen, Thailand · Before and after

| BEFORE · Real photographs | AFTER · Blender renders |
|:---:|:---:|
| <img src="docs/images/BangSaen-Photo.jpg" alt="Bang Saen beach umbrellas, real photo" width="460"> | <img src="docs/images/Beach-After.png" alt="Bang Saen umbrellas, Blender render" width="460"> |
| <img src="docs/images/Walk-Photo.jpg" alt="Bang Saen palm promenade, real photo" width="460"> | <img src="docs/images/Walk-After.png" alt="Bang Saen promenade, Blender render" width="460"> |

The photos show the real location for comparison. The Blender scene was built independently using OpenStreetMap and procedural geometry. Camera positions, colors and umbrella counts differ.

[Slyronit](https://commons.wikimedia.org/wiki/File:Bang_Saen_Beach_03.jpg) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) &nbsp; / &nbsp; [CHAMRAT CHAROENKHET](https://commons.wikimedia.org/wiki/File:View_Bang_Saen_-_panoramio.jpg) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

![Bang Saen Beach Blender study with palm trees, striped parasols and beach road](docs/images/BangSaen.png)

**Bang Saen Beach, Thailand** · 236 m of shoreline · 37 meshes · 56,004 triangles

<sub>Stylized scene built with the <a href="examples/bang_saen.py">included Blender script</a>. Map data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>.</sub>



Use this [Agent Skill](real-world-map-builder/SKILL.md) or the Python CLI to turn OpenStreetMap data, overlapping photos and video frames into editable 3D assets. Keep the original geometry in Blender and export a lighter FBX for a game editor such as Roblox Studio.

The beach example follows the approximate shoreline, promenade and road alignment. The buildings, palms, kiosks, colors and seating are illustrative. For a closer match to a specific site, supply calibrated photos and measured dimensions.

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

![Street-level render of the promenade and umbrellas](docs/images/Promenade.png)

Run this standalone Blender example from the repository root. It uses a fixed, simplified layout derived from OpenStreetMap and a seeded prop generator. It runs offline. The generic build command produces the base map only.

~~~powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/bang_saen.py -- work/bang-saen
~~~

Use a new output directory. Open `BangSaen.blend` or `BangSaen.fbx` and inspect the two PNG renders and `report.json`. Local X follows the shore toward the southeast. Y points inland. The file separates map features, decorative props and inferred buildings into collections.

### Build a Barcelona district

![Blender render of a Barcelona district with tree-lined streets, courtyards and extruded buildings](docs/images/district.png)

**Barcelona, Spain** · 240 × 240 m · 50 building meshes · 106 mapped trees · 7,820 triangles

<sub>Blender presentation render with custom lighting and materials. Map data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>.</sub>

The builder inferred 39 heights from floor counts and used a default height for 11 others.


~~~powershell
& $py $cli build 41.3919 2.1650 120 work/barcelona --blender $blender
~~~

The third argument is **half the side length in metres**. Open `Map.blend` and use `plan.svg` and `SHOTS.md` to plan facade photos. Live map data can change. This command sends a bounding box to a map service. To work offline, add `--source path/to/local-osm.json` with an OSM map JSON or Overpass geometry export.

### Check a facade from a new angle

| Synthetic reference | Blender render after fitting |
|:---:|:---:|
| ![Synthetic building reference](real-world-map-builder/references/ref0.png) | ![Rendered two-storey facade with fitted texture](docs/images/facade.png) |

The demo uses two cameras for fitting and reserves a third for validation. Below, the reference, unlit render and error map share the same viewpoint. Brighter edges show where the projection still differs.

![Held-out camera view, fitted result and pixel difference heatmap](docs/images/validation.png)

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
