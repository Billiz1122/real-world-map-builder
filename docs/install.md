# Real World Map Builder 4.4.0

## Windows x64

Extract the entire [GitHub ZIP](https://github.com/Billiz1122/real-world-map-builder/archive/refs/heads/main.zip) into a writable folder. Choose a short path, such as `C:\Maps\RWM`. Review the scripts before running them. Choose one entry point.

| File | Purpose |
|---|---|
| `Install-Codex.cmd` | Register this local marketplace, install the Codex plugin and prepare the core runtime. Keep the extracted directory in place. Requires Codex CLI with `codex plugin add` on PATH. |
| `Install.cmd` | Install the standalone skill for Codex and Copilot under `~/.agents/skills` and Claude Code under `~/.claude/skills`. |
| `real-world-map-builder/Run.cmd` | Use the command line directly. Prepares the core on first Blender task. The street-only commands need just Python. |

The Windows installer uses the built-in PowerShell and curl.exe. It downloads a pinned uv archive, verifies SHA-256 and unpacks uv.exe under `%LOCALAPPDATA%\RealWorldMapBuilder\installer`. It can provision Python 3.11 without modifying the permanent PATH. A new runtime defaults to `~/.config/real-world-map-builder/runtime`. The installer checks configured Blender, PATH and common installation directories before downloading and checking a portable Blender 5.2.2 archive. Allow several GB of free space and internet access for a fresh install. The included demo uses local inputs after setup.

```powershell
.\real-world-map-builder\Run.cmd doctor
.\real-world-map-builder\Run.cmd fit .\real-world-map-builder\references\example.json .\demo-01
```

## Codex via GitHub

Use this option instead of a local marketplace when you want a Git-backed source. It requires Git and Codex CLI with plugin support.

```sh
codex plugin marketplace add Billiz1122/real-world-map-builder
codex plugin add real-world-map-builder@billiz-maps
codex plugin list --marketplace billiz-maps --json
```

Start a new session and ask Real World Map Builder to check your machine and run its calibration example. First-use setup runs when the agent invokes the Windows launcher. Registering a marketplace alone does not run setup. The plugin contains a skill and scripts. It does not install a service or an MCP server. The marketplace is published by this project. [Codex plugin packaging](https://developers.openai.com/codex/plugins/build/)

For a Git marketplace, refresh with `codex plugin marketplace upgrade billiz-maps` then check the listed version. To uninstall the plugin use `codex plugin remove real-world-map-builder@billiz-maps` then `codex plugin marketplace remove billiz-maps`. These commands leave the shared runtime and user projects intact.

## Existing installations and optional features

Use `Install.cmd --agent shared` for Codex and Copilot, `--agent claude` for Claude Code, or `--runtime-only` to leave the skill folders alone. Identical copies are skipped. `--upgrade` moves a different existing skill to a uniquely named sibling backup under `rwm-backups` before installing. The installer backs up changed config files next to the original. Use `--blender "D:\Blender\blender.exe"` to select an existing executable. Custom `RWM_CONFIG` and `RWM_HOME` must agree.

Optional Windows features can be installed after reviewing the [hardware requirements and licenses](advanced.md#optional-backends). Check space, Git and NVIDIA compatibility before opting into model downloads.

```powershell
.\Install.cmd --runtime-only --scan
.\Install.cmd --runtime-only --hunyuan
.\Install.cmd --runtime-only --paint
```

The first installs COLMAP and OpenMVS. The second installs Hunyuan shape tools. Paint includes the shape tools. Missing optional entries in doctor are expected on a core installation.

## Other hosts

With Python 3.11, uv and Blender already available, run `python3.11 real-world-map-builder/scripts/bootstrap.py` for standalone skills or add `--runtime-only` when using a plugin. Select Blender with `--blender` as needed. Use the reported Python executable with `scripts/rwm.py`. Native scanner binaries require separate installation outside Windows. The Windows installer is the tested path.

## Maintainers

Edit the main skill, stage new files, then run `python tools/pack_plugin.py` and `python tools/pack_plugin.py --check`. The packaged copy must be self-contained. Bump both plugin manifests when publishing an update. Run `python -m unittest discover -s tests` from the repository root with core dependencies installed.
