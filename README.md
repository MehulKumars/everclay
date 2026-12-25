# Everclay

A free, open pipeline that turns pictures and bare meshes into game-ready assets with PBR textures. It is built for AI coding agents, Blender and Unreal, and it does not need a good GPU of your own.

[![Everclay concept demo. Click to open the full video with sound](media/everclay-demo.gif)](media/everclay-demo.mp4)

**[Watch the one-minute demo](media/everclay-demo.mp4)** (with sound). It is a concept demo of where the project is going: the props are drawn in code, not made by the AI yet, and the agent scene shows a planned feature. The video's own source is in [`video/`](video/README.md).

## Start here

1. Read [PLAN.md](PLAN.md).
2. Open [`notebooks/01_image_to_3d.ipynb`](notebooks/01_image_to_3d.ipynb) on **Kaggle**: File > Import Notebook, accelerator **GPU T4 x2**, internet **on**, then Run All.
3. Write the numbers from `runs.csv` into the phase 1 table in the plan.

**Where we are:** the pipeline runs on a free GPU, but the first nine props were not good enough. We are now in [phase 1b](PLAN.md#phase-1b--make-the-props-good-enough): plan the parts of a prop first, then build them.

Working with a coding agent? Give it [HANDOVER.md](HANDOVER.md).

## What is here

| Path | What it is | Tested so far |
|---|---|---|
| `notebooks/01_image_to_3d.ipynb` | Up to 10 pictures to GLBs with UVs and PBR maps | Graph accepted by ComfyUI 0.50.0. Mesh, UV, normal and AO steps run on CPU, including a failed picture and a crash. **Full GPU run on Kaggle's free T4 on 25 Dec 2026** with the sample axe, then nine own props at 512. 1024 works but is much slower. The color matching step has only been rehearsed on a PC |
| `tools/build_blueprint.py`, `blueprints/` | Builds a prop from a parts list in Blender: separate parts, turning wheels, PBR maps, and checks that must pass. No GPU | One toy train, Blender 4.5.14. Refused a copy with a missing carriage. Not opened in Unreal yet |
| `tools/match_colours.py` | Corrects a model's colors against the picture it came from. No GPU | Nine props closer to their pictures on held-back areas. Refused 43 of 45 wrong pictures, with the limit chosen on that same set |
| `notebooks/02_train_metallic.ipynb` | First training run: predicts metallic maps | Whole notebook run on CPU with made-up data. **Real data and GPU not run yet** |
| `workflows/*.api.json` | The same 3D graph for ComfyUI's API, at 512 and 1024 | Accepted by ComfyUI 0.50.0 |
| `video/`, `media/` | The concept demo video and the code that draws it | Rendered from this source |
| `docs/LICENCES.md` | What may be used in a free or commercial release | Read from the sources on 24 and 25 Dec 2026 |
| `docs/SOURCES.md` | Where every number comes from | |

Run `python tests/test_repo.py` after changing a notebook or workflow.
