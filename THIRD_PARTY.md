# Third-party components and data

This source package does not include the following binaries, upstream source trees, pretrained weights, OSM extracts or real-world imagery. Check each project's current license and applicable model terms before installation, production, redistribution or commercial use.

| Component | Purpose | Upstream |
|---|---|---|
| Blender | Asset generation and FBX | [Blender license](https://www.blender.org/about/license/) |
| COLMAP | Sparse reconstruction | [COLMAP repository](https://github.com/colmap/colmap) |
| OpenMVS | Dense reconstruction and texturing | [OpenMVS repository](https://github.com/cdcseacave/openMVS) |
| Tencent Hunyuan3D | Optional shape and paint inference | [Code and terms](https://github.com/Tencent-Hunyuan/Hunyuan3D-2), [Mini](https://huggingface.co/tencent/Hunyuan3D-2mini), [Paint and delight](https://huggingface.co/tencent/Hunyuan3D-2) |
| OpenStreetMap | Optional public map data | [Copyright and ODbL](https://www.openstreetmap.org/copyright) |
| PyTorch, Hugging Face and other Python packages | Local processing | See requirements files and installed package metadata |

Design inspiration for capture management and layered scene assembly came from [city3d-skill](https://github.com/ildargiv/city3d-skill) and [UrbanWorld2.0](https://github.com/tsinghua-fib-lab/UrbanWorld2.0). No bundled upstream models or external program binaries. The example images are synthetic. Treat downloaded third-party code and model files as trusted-code dependencies. Use only reviewed sources. Installation makes network requests to package registries, GitHub and Hugging Face. Map generation sends the selected bounding box to map services unless local data is supplied.
