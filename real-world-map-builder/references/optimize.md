# Target-aware optimization for static maps

Run this pass only when the user requests optimization, a matching game budget or a game-ready export. Detect the target from the request or project. For "Optimize ให้เข้ากับ Roblox" select roblox. For an explicit mobile request add --device mobile. Keep standard otherwise. Do not lower the editable master quality. If no recognizable engine is available, use measured project budgets with custom. Never invent a platform maximum.

~~~sh
python scripts/rwm.py optimize work/map/Map.blend work/roblox --target roblox --protect Sign Letter
python scripts/rwm.py optimize work/fit/Game.fbx work/mobile --target roblox --device mobile
python scripts/rwm.py optimize work/scene.glb work/other --target custom --max-triangles 12000 --ratio 0.85 --texture 2048
~~~

Use Run.cmd optimize on Windows. Run in the background with no desktop automation. Input formats are static BLEND, FBX, OBJ and GLB. Use a fresh output directory for each run. Choose a game copy with baked materials when available. Check for animated parts, interactive props or scripts that rely on names. Keep those outside this static export. The export flattens evaluated geometry and instances, renames objects and records the original names in optimization.json. Preserve linked resources or localize materials before moving the game blend file. For large cities optimize each finalized tile separately and retain its city offset. Verify boundary alignment after import.

| Profile | Triangles per mesh | Simplification target | Texture long side |
|---|---:|---:|---:|
| roblox | 18,000 | 80% | 2048 |
| unity | 60,000 | 90% | 4096 |
| unreal | 100,000 | 95% | 4096 |
| godot | 48,000 | 85% | 4096 |
| custom | supply --max-triangles | 100% | unchanged |

These are adjustable working presets. For built-in mobile profiles the default cap is 10,000 triangles per mesh, ratio 60% and texture long side 1024. Overrides apply last. Check the current [Roblox static mesh specifications](https://create.roblox.com/docs/art/modeling/specifications) and [performance guidance](https://create.roblox.com/docs/performance-optimization/improve). The Roblox profile rejects budgets over 20,000 triangles per mesh. Avatar requirements differ. Unity, Unreal and Godot settings are general FBX budgets. Check the actual game importer and device.

## Inspect and refine

- Use --protect followed by source-name substrings for lettering, railings and signature details. This skips simplification for matches. The mesh cap and texture budget still apply. Set --ratio 1 to retain geometry and split only as needed.
- The reducer attempts simplification above 1,000 triangles, rejects large local bounds or surface area changes and rejects lost UV layer counts. Large meshes are split by face centers. This can increase draw calls. Review UV seams, normals, thin geometry and material slots. A texture cap resizes direct image nodes. Bake complex shader graphs first. Pack linked textures in their own tiles before downsizing.
- Compare Game.blend and Game.fbx with the source at the same near and gameplay viewpoints. Check optimization.json for triangle counts, mesh count, imported texture dimensions and any warnings. Reimport verifies mesh list, triangles, UV presence and bounds. It cannot prove visual parity, material fidelity or frame rate. If important details are lost, protect affected names or raise the ratio and rerun in a fresh folder. Keep source credits with derivatives.
- For Roblox, review the imported size against a measured object, reuse identical mesh assets and materials, use simple collision proxies for static architecture, and keep tiny decoration out of collision. Review streaming at district boundaries. Measure draw calls, frame time, collision cost and memory on the intended device before claiming performance. No automatic Studio edits, uploads or publishing.
