# Target-aware optimization for static maps

Naming a target game for the map automatically requests this pass. Always finish the Blender master first. When further edits are needed, run optimize on the final reviewed copy. Detect the target from the request or project. For "Optimize ให้เข้ากับ Roblox" select roblox. For an explicit mobile request add --device mobile. Keep standard otherwise. Do not lower the editable master quality. If no recognizable engine is available, use measured project budgets with custom. Never invent a platform maximum.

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

## V4.7 adaptive zones

Use --target roblox on build, city or fit for a background game copy after a successful Blender build. A partial city is not auto-exported. If further refinement is required, run optimize again on Classified.blend or the final master. Use the latest complete folder. Fresh versions do not overwrite previous outputs.

~~~sh
python scripts/rwm.py city LAT LON work/city --source work/area.json --cols 4 --rows 3 --target roblox
python scripts/rwm.py optimize work/reviewed/Classified.blend work/game --target roblox --zone-triangles 300000 --zone-meshes 180 --zone-span 280
~~~

The export partitions optimized mesh centers along the wider XY axis, balancing triangle load, object count and gaps. Default budgets are 300000 triangles, 180 meshes and 280 m of center spread per file. Mobile uses 150000, 100 and 180 m. These are software defaults. A zone can extend beyond its center spread. Large single meshes split at face boundaries for the mesh cap. Road and ground proxies retain seam geometry. Overlapping tile artifacts in source data still need review. Processing and checking a linked city requires memory for the scene and its exports. Use smaller districts if necessary.

Single outputs use Game.fbx. Multiple files use Zone_*.fbx. Import every file once using identical scale and axes. Every position already includes its world offset. Never apply city offsets twice. Enable Insert Using Scene Position and Set Pivot to Scene Origin in the [Roblox importer](https://create.roblox.com/docs/studio/importer). Match the Scale Unit to the metric export and verify one known distance. Test a street crossing a zone boundary.

Check zones.json for file names, bounds, object IDs and maximum bidirectional vertex deviation after Blender reimport. Geometry errors over 5 mm fail the export. Roblox emits Master and Reimport previews from two identical cameras under neutral lighting. Compare silhouette and color, especially lettering, water and thin props. Correct flagged differences with protected names, increased ratio, baked textures or manual edits. A clean overview cannot establish every detail. Validate close-ups and runtime lighting in Studio separately. Keep all credits.
