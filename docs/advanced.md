# CLI reference and benchmarks

[Back to installation](../README.md) · Run commands from the repository root with the PowerShell variables set in the quick start.

## Optional backends

- Windows x64 scanner: run `python setup.py $env:RWM_HOME --scan`. This downloads checksum-pinned CPU archives of COLMAP 4.2.1 and OpenMVS 2.4.0. On other platforms provide compatible binaries on PATH. The CLI uses COLMAP 4 command flags.
- NVIDIA shape generation: after reviewing Tencent's terms run `python setup.py $env:RWM_HOME --hunyuan`. Add `--paint` to also install Paint Turbo and the delight model. Allow up to 40 GB of free space for the environment, downloads and caches. Repository, weights and tools are fetched separately. The default PyTorch 2.6 CUDA 12.4 build targets older compatible NVIDIA cards. Do not assume support for every GPU. Select a compatible index with --torch-index or provision a separate interpreter.
- Optional configuration lives in ~/.config/real-world-map-builder/config.json or RWM_CONFIG. Set home, python, blender, colmap, InterfaceCOLMAP, DensifyPointCloud, ReconstructMesh and TextureMesh to absolute paths as needed. RWM_HOME overrides home. Run doctor and confirm all required paths before generating assets. Configure only trusted executables.

## Usage

~~~powershell
& $py $cli build 13.7466 100.5347 120 work/district
& $py $cli capture work/district Building_123_0 inputs/building
& $py $cli scan inputs/overlap work/scan --single-camera
& $py $cli assemble work/scan/scan.obj work/asset --width 8 --budget 25000
& $py $cli shape inputs/cutout.png work/detail.glb --resolution 192
& $py $cli paint inputs/cutout.png work/painted.glb --mesh work/detail.glb --resolution 1024
~~~

Replace the example building ID and measured width. For scan, use a clean flat directory of overlapping still photos. Keep contact sheets and masks separate. Use --ordered only for filenames in capture order, --single-camera only with fixed intrinsics. Preserve scan.obj, MTL and material images together. Confirm registration counts and verify actual coverage. The asset assembler centers the imported object and grounds it. Only use --width after verifying that full X extent is a known physical dimension. It does not recover orientation or survey scale. Retain the unmodified scan. Review geometry and textures after optional decimation.

See [agent workflow](../real-world-map-builder/SKILL.md) and [calibration guide](../real-world-map-builder/references/multiview.md) for evidence collection, reconstruction, validation and limits. For isolated assets use a transparent RGBA cutout. Generated unseen surfaces are estimates. Test small assets before increasing resolution. Run GPU stages sequentially. Troubleshoot errors in scan.log and per-stage logs. A failed stage can be retried with identical options and --resume when inputs and prior output files are intact.

## Distribution

The MIT license covers this repository's original code and included synthetic fixtures. It does not grant rights to any third-party software, generated output, model weights, photos or map data. See [third-party notes](../THIRD_PARTY.md). Do not commit downloaded models, local configuration, caches, scans, credentials or private footage. This project is independent of the referenced vendors.

## Reproduce the offline checks

Run `python -B tests/test_portable.py` for the standard-library checks. The following additional integration test needs OpenCV, COLMAP, OpenMVS and Blender.

~~~powershell
& $py tests/synthetic_views.py work/views
& $py $cli scan work/views work/scan-test --single-camera --threads 8 --size 1000
& $py $cli assemble work/scan-test/scan.obj work/mesh-test --width 8 --budget 25000
~~~

The deterministic fixture contains four textured planes observed from 14 synthetic viewpoints. The width in this example is an export check. It is not a survey measurement. Check the registered camera count, scan material image, and mesh-test/asset.json. Performance and reconstruction content can vary by platform and version. A scan can be partial even when every camera registered.
For slow mechanical disks, set prefetch to true in local config to read and verify checkpoints sequentially before each stage. This can add time on an SSD or a warm cache. Set RWM_PREFETCH=0 to disable optional prefetch. The two Paint .bin checkpoints are always verified before loading.

## Tested configuration and limits

Windows x64, Ryzen 5 2600X, 32 GB RAM, GTX 1080 Ti 11 GB, PyTorch 2.6.0+cu124, Blender 5.2.2. Only the 14-view synthetic test was used for complete photogrammetry. The scan registered all 14 cameras, generated 97,364 triangles and a 2048 px atlas. The Blender budget test produced 25,000 triangles. These counts are fixture-specific.

Shape and Paint were tested separately. Mini Turbo at resolution 96 used 4,244 MiB peak allocated by PyTorch. Paint Turbo at 512 on a separate 12-triangle UV test cube used 5,691 MiB and generated a nonempty embedded texture. The Paint adapter uses a CPU rasterizer and staged loading. The pinned U-Net loader ignores exactly 36 unused adapter keys and keeps the remaining state dictionary strict. Upstream Diffusers may warn about the custom timestep schedule. Inspect output colors and seams, especially at low resolutions. This test showed hue drift. Use measured images for fidelity-critical work. Loading the checkpoints from a mechanical drive can take several minutes. No live game FPS or cross-platform performance claim is intended.
