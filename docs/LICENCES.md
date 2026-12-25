# Licences

Checked on 24 and 25 December 2026. This is a working summary, not legal advice. Read the licence itself before a commercial release.

## Safe to build on

| Part | Used for | Licence | Remember |
|---|---|---|---|
| TRELLIS.2 code and weights | Image to 3D, texturing meshes | MIT | Its original code also needs nvdiffrast and nvdiffrec, which are not free for commercial use |
| DINOv3 (inside TRELLIS.2) | Reading the picture | Meta's DINOv3 licence | You must show "Built with DINOv3" and pass the licence on. Military and some other uses are banned |
| ComfyUI | Running the models | GPL-3.0 | Call it over HTTP; do not copy its code into this repo |
| Mule Create | Optional: sketching a prop in 3D first | GPL-3.0 | Use it as a separate program; do not copy its code, prompts or recipe files into this repo. Its name and logo are reserved. Its two example scenes are CC BY 4.0 |
| Comfy Tatami | Flat texture to PBR maps | Apache-2.0 | No metallic map |
| FLUX.2 klein **4B** | Reference pictures, phase 6 | Apache-2.0 | Only the 4B. The 9B is non-commercial |
| Qwen-Image-Edit-2509 | Base model for Tatami | Apache-2.0 | |
| UltraTex **code** | Phase 6 | MIT | The released weights are for non-commercial base models |
| BiRefNet | Background removal | MIT | |
| CuMesh, FlexGEMM | TRELLIS.2 helpers | MIT | |
| Sensei environment workflow | Scene building | MIT | Marso's skills and plugins are separate |
| Poly Haven, ambientCG | Surface pictures for baking. Poly Haven's models are our practice set | CC0 | No credit needed |
| Google Scanned Objects | Possible bigger practice set | CC BY 4.0 | Credit Google. Color only, no roughness or metal |
| Megascans, from Fab | Surfaces and nature scans | Fab Standard Licence | Usable outside Unreal and in sold projects. Do not pass the raw files on, so never in a public repo or dataset. Anything tagged NoAI may not be used to train or feed generative AI. Quixel says its own assets may be used for AI training |
| CoACD | Collision shapes for free-form parts | MIT | |
| Khronos glTF Asset Auditor | Checking UVs and textures | Apache-2.0 | Not tried yet |
| Code Any Shape code and weights | Optional test in phase 1b | Apache-2.0 | It writes programs: run them in a sandbox only |
| Blender | Building and baking props | GPL-3.0 | Scripts that use its Python API should have a GPL-compatible licence when we publish them. Apache-2.0 is compatible with GPL-3.0. Its licence page would not load on 25 December, so check it before release |
| MatSynth | Training data | CC0 and CC-BY, per material | Credit CC-BY authors: notebook 02 writes `ATTRIBUTION.csv` |

## Not for a free or commercial release

| Part | Problem |
|---|---|
| nvdiffrast | Research or evaluation only |
| Hunyuan3D 2.1 | Excludes the EU, UK and South Korea. Outputs may not improve other AI models. Over 1 million monthly users needs permission |
| UltraTex weights | Built on FLUX.2 klein 9B and FLUX.1-dev, both non-commercial |
| UltraTex port to Qwen-Image 2.1 | The port is MIT, but Qwen-Image **2.1** is non-commercial |
| CHORD (Ubisoft) | Research only |
| Amazon Berkeley Objects | CC BY-NC 4.0 |
| Digital Twin Catalog (Meta) | Its licence was changed to rule out selling |
| Dust 9B | CC BY-NC 4.0 |

## Check each item

- **Pixal3D:** private tests only for now. Its licence is plain MIT, and its NOTICE file says that covers the model weights. But its model page still blocks EU users, and a question about that and about selling results is unanswered ([issue 33](https://github.com/TencentARC/Pixal3D/issues/33), checked again on 25 December 2026). Do not ship it until that is settled.
- **Ministry of Flat (UV tool):** free for commercial meshes, but our notes say it may not run in a cloud service or be shipped with a product. Read its licence before using it.
- **TexVerse:** each object has its own licence. About 82% are CC-BY or CC0; about 15% are non-commercial. Filter with `metadata.json`.
- **G-buffer TexVerse:** its card says CC0, but it was rendered from TexVerse objects that mostly are not. Filter by the original object's licence.
- **Objaverse-XL:** each object has its own licence.

## This repo

No licence chosen yet, which is fine while it is private. Apache-2.0 fits the plan. Choose before going public.
