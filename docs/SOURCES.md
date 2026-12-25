# Sources

Read on 24 and 25 December 2026. "Measured" means someone ran it and published the number.

## GPUs and prices

| Claim | Source | Kind |
|---|---|---|
| Colab free-tier bans, 12 h limit, no published GPU list | [Colab FAQ](https://research.google.com/colaboratory/faq.html) | Official |
| Colab units per hour (L4 1.54 to 1.94, A100 80 GB 6.77 to 8.88), $9.99 per 100 | [Fastero](https://fastero.com/blog/colab-compute-units) | User measurements; Google publishes none |
| Colab RAM: 12.7 GB free, ~53 GB L4 | [Fastero](https://fastero.com/blog/colab-ram) | User measurements |
| Kaggle: T4 x2, ~30 h a week, 12 h runs, phone check, P100 retired, queues | [Fastero](https://fastero.com/blog/kaggle-gpu) | Second-hand; Kaggle's own page would not load |
| Kaggle RAM ~30 GB, 20 GB working disk | [Fastero](https://fastero.com/blog/kaggle-vs-colab) | Second-hand |
| Kaggle command line: push, status, output | [Kaggle CLI docs](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md) | Official |
| Hugging Face Jobs prices | [HF docs](https://huggingface.co/docs/hub/jobs-pricing) | Official |
| Modal prices, $30 monthly credit | [Modal pricing](https://modal.com/pricing) | Official |
| Modal needs a payment method; spend limits | [Billing](https://modal.com/docs/guide/billing), [Budgets](https://modal.com/docs/guide/budgets) | Official |

Fastero sells GPU time, so it has a stake in these comparisons.

## Models

| Claim | Source | Kind |
|---|---|---|
| TRELLIS.2 is native in ComfyUI, without nvdiffrast | [Comfy blog](https://blog.comfy.org/p/trellis2-and-pixal3d-are-now-native), ComfyUI source at `d4cc7af` | Official, code read |
| Sampler settings in notebook 01 | [Official template](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/3d_pixal3d_trellis2_image_to_model.json) | Official |
| TRELLIS.2 uses 21 to 25 GB RAM; 512 works on an 8 GB laptop GPU | [Glaise3D hardware](https://github.com/Acrend/Glaise3D/blob/main/docs/src/content/docs/guide/hardware.md), [ADR 0052](https://github.com/Acrend/Glaise3D/tree/main/docs/src/content/docs/decisions) | Measured, in their own loader |
| TRELLIS.2 textures existing meshes and keeps UVs | [`trellis2_texturing.py`](https://github.com/microsoft/TRELLIS.2/blob/main/trellis2/pipelines/trellis2_texturing.py) at `75fbf01` | Code read, not run |
| Tatami maps, licence, DirectX normals | [Comfy blog](https://blog.comfy.org/p/comfy-tatami-open-weight-pbr-material) | Official |
| UltraTex code, 4B support | [UltraTex](https://github.com/yiboz2001/UltraTex) at `a726678` | Code read |
| UltraTex compute: 64 H200, 1 + 8 + 9 days | [Paper](https://arxiv.org/pdf/2609.23169) | Authors |
| No official 4B weights | [Issue 9](https://github.com/yiboz2001/UltraTex/issues/9) | Open request, no reply when read |
| Why Glaise3D rejected 4B training; archive size | [ADR 0061](https://github.com/Acrend/Glaise3D/tree/main/docs/src/content/docs/decisions) | Their estimate, not measured |
| 15,000-step UltraTex port | [Model card](https://huggingface.co/sekkit/UltraTex-Qwen-Image-2.1) | Author; hours and GPU not published |
| TRELLIS.2 style training: 188 shoes, 11.8 h | [Guide](https://huggingface.co/blog/3d-lora-finetuning), [code](https://github.com/suvadityamuk/trellis2-finetuning) | Measured by the authors |

## Better props (phase 1b)

Two rounds of research: five researchers with briefed topics, then 14 with neutral questions and no hint of what we expected. These are the claims the plan leans on. Each page was opened and checked again, except Epic's.

| Claim | Source | Kind |
|---|---|---|
| 16 vision models: 91.6% right on normal counts, 49.5% on unusual ones; people 97.5% | [CounterCount](https://arxiv.org/html/2605.17826) | Measured by the authors |
| AI judges find 3D faults less well than an expert: 0.403 against 0.519 on shape | [3D-DefectBench](https://arxiv.org/html/2607.10826v1) | Measured by the authors |
| TRELLIS.2 leaves gaps where two surfaces almost touch | [Cinevva](https://app.cinevva.com/blog/2026-09-24-where-the-holes-in-generated-meshes-come-from) | Measured; the company sells a similar tool |
| Holes in a TRELLIS.2 fridge came from the export remesh | [Issue 191](https://github.com/Babon-Innovations-b-v/score/issues/191) | Measured by one developer |
| Remesh settings: smoothing 0 by default, 2 to 3 cleans the steps, band is the gap size it bridges | [ComfyUI docs](https://docs.comfy.org/built-in-nodes/RemeshMesh.md) | Official |
| Gray shapes, then light and dark, then flat colors, then materials | [Video on a Naughty Dog talk](https://www.youtube.com/watch?v=2OBTIFS0PdE) | A teacher's account, about whole scenes. Using it for props is our idea |
| Code Any Shape: Apache-2.0, 16 GB GPU, weak on photos | [Repo](https://github.com/dyfcalid/code-any-shape), [weights](https://huggingface.co/Dyfcalid/code-any-shape-4b) | Authors, and one user's report |
| Collision names, turning point at the scene origin | [Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine) | Official, read by a researcher |
| More than half of AI agents' searches start from their own guesses | [LiveBrowseComp](https://arxiv.org/html/2605.28721v1) | Measured by the authors; why round two used neutral questions |
| Our own measurements | The nine test props, on the owner's PC, 25 December 2026 | Measured |

## Storage

| Claim | Source |
|---|---|
| GitHub: 100 MiB per file, repo ideally under 1 GB | [Large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| GitHub Free: private repo features, 2,000 Actions minutes | [Plans](https://docs.github.com/en/get-started/learning-about-github/githubs-plans) |
| Hugging Face free: 100 GB private, public is best-effort | [Storage limits](https://huggingface.co/docs/hub/storage-limits) |

## Data

| Claim | Source |
|---|---|
| MatSynth columns, classes, 433 GB, licences | [Dataset card](https://huggingface.co/datasets/gvecchio/MatSynth), [paper](https://arxiv.org/abs/2401.06056) |
| TexVerse licence counts | [Dataset card](https://huggingface.co/datasets/YiboZhang2001/TexVerse) |
| G-buffer TexVerse: 351,847 assets in 256 archives | [Dataset card](https://huggingface.co/datasets/YiboZhang2001/G-buffer-TexVerse) |

## Practice props and side pictures

| Claim | Source |
|---|---|
| Poly Haven: 522 models, CC0, open listing | [API](https://api.polyhaven.com), [licence](https://polyhaven.com/license), counted on 25 December 2026 |
| Google Scanned Objects: 1,030 items, CC BY 4.0 | [Hugging Face copy](https://huggingface.co/datasets/hugging-3d/google-scanned-objects) (21.9 GB, no login) |
| Megascans free again, AI training allowed | [Quixel, 5 November 2026](https://quixel.com/news/update-megascans-are-going-free-again) |
| Fab licence: not tied to Unreal, no passing on, NoAI rule | [Fab licence](https://www.fab.com/eula), read on 25 December 2026 |
| 4, 6, 8 and 14 sides: overlap 0.747, 0.766, 0.769, 0.778 | [Study, table 6](https://arxiv.org/abs/2411.10947) |
| Pixal3D: four sides, 20 degree camera, MIT | [Repo](https://github.com/TencentARC/Pixal3D), and ComfyUI's code at the commit pinned in notebook 01 |
| Kaggle: 200 GB per dataset and for all private ones, 20 GB of output, no Drive connector among its listed sources | [Datasets](https://www.kaggle.com/docs/datasets), [notebooks](https://www.kaggle.com/docs/notebooks) |
| Score sheet results | Our own runs of `tools/score_prop.py`, 25 December 2026 |

## Unreal

| Claim | Source |
|---|---|
| Small bodies get extra inertia: on by default, distance 20 cm measured from the center, can be set per body | Unreal 5.9.0 source, installed with the engine: `Chaos/MassConditioning.cpp`, `PBDRigidsEvolutionGBF.cpp`, `BodyInstance.h` |
| Rolling distances, sizes, triangle counts | Our own runs of `tools/unreal_roll_test.py` and `tools/unreal_import.py`, 25 December 2026 |

## Licences

[nvdiffrast](https://raw.githubusercontent.com/NVlabs/nvdiffrast/main/LICENSE.txt) · [Hunyuan3D 2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE) · [DINOv3](https://ai.meta.com/resources/models-and-libraries/dinov3-license) · [FLUX.2 klein](https://bfl.ai/blog/flux2-klein-towards-interactive-visual-intelligence) · [Qwen-Image-Edit-2509](https://huggingface.co/Qwen/Qwen-Image-Edit-2509) · [Qwen-Image 2.1](https://latenode.com/ai-trends/qwen-image-2-1-commercial-licence) (second-hand) · [CHORD](https://huggingface.co/Ubisoft/ubisoft-laforge-chord/blob/main/README.md) · [3DGenStudio](https://raw.githubusercontent.com/visualbruno/3DGenStudio/main/LICENSE)
