# Everclay: handover for the coding agent

This replaces the earlier Gemini handover, where the project was called OpenMarso. Read [PLAN.md](PLAN.md) first: it has the phases and pass checks. Work on one phase at a time. **The current phase is 1b:** the owner rejected the first nine props, so quality comes before the MCP server.

## What changed from the Gemini version

| Gemini said | Now | Why |
|---|---|---|
| Hunyuan3D 2.1 or TRELLIS.2 | TRELLIS.2 only | Hunyuan's licence excludes the EU, UK and South Korea, and bans using outputs to improve other models |
| Bake with nvdiffrast | ComfyUI's own baking nodes, or Blender | nvdiffrast is for non-commercial research and evaluation only |
| ComfyUI-3D-Pack | Nodes built into ComfyUI 0.50.0 | TRELLIS.2, UV unwrap, remesh and baking are now native |
| Detect the local GPU and pick a tier | Remote worker first | The owner's laptop has an 8 GB RTX 5050. TRELLIS.2 has not been tried on it. Blender work runs there fine |
| One picture in, one finished mesh out | Parts list first, then code-built and generated parts | The model fuses parts, miscounts them and tangles thin ones |
| `generate_3d` returns the asset | It returns a job ID | Remote runs take minutes and may queue |
| CLIP/SigLIP search | SQLite text search first | Simpler; add embeddings when search actually fails |
| Custom web canvas | Not planned | ComfyUI already has one |

## Rules

1. **Never block an MCP call on GPU work.** Submit, return a job ID, poll.
2. **Never re-unwrap a mesh that has valid UVs** when texturing it.
3. **Color spaces:** base color is sRGB. Metallic, roughness, normal, AO, height and opacity are linear.
4. **Normal maps:** ComfyUI bakes OpenGL (+Y). Tatami outputs DirectX. Unreal expects DirectX and Blender expects OpenGL. Store the convention with every file.
5. **Licences are data.** Every asset records which models made it. Do not add a model without adding it to [docs/LICENCES.md](docs/LICENCES.md).
6. **Do not copy code** from ComfyUI (GPL-3.0), StableGen (GPL-3.0), Mule Create (GPL-3.0) or Marso's scene skills (proprietary). Calling ComfyUI over its HTTP API is how we use it.
7. **Measure, then claim.** No speed or memory figure goes in the docs without the machine it came from.
8. **Secrets stay out of the repo.** Kaggle and Modal tokens live in their own config files or environment variables.
9. **Ask before spending money** or publishing anything.
10. **No prop without a blueprint.** Write down the parts, counts, sizes, materials and moving parts before generating anything.
11. **Repeated or thin parts are built by code**, never generated: spokes, wheels, rails, slats, bolts. Build one and repeat it.
12. **Count and measure with code, not by looking.** In one 2026 test, 16 vision models counted correctly 92% of the time on normal pictures, and 50% when the count was unusual.
13. **A failed check means fixing the prop,** not raising the limit.
14. **Keep the learning page true.** `docs/learn/index.html` is how the owner learns the project. When a phase, result, file or decision changes, update it in the same piece of work, publish it to the [same link](https://claude.ai/artifact/D4qaJaabSfrtj7PPsoXwJa), and commit the copy here. Keep it private, and keep it in plain words.

## Blueprints

```bash
blender -b --factory-startup -P tools/build_blueprint.py -- blueprints/wooden_train.json out 2048
```

It builds separate named parts, checks them, unwraps them onto one sheet, bakes base color, roughness, metallic, normal and AO, and saves a GLB. If a check fails, it stops before baking with exit code 1 and lists the faults in `checks.json`.

- **Shapes so far:** `box`, `wedge`, `cylinder`, `roof`, `line_frame`, plus `holes`, `bevel`, `wheels` and `copies`. Add a shape only when a prop needs it.
- **`must_have`:** `count` (how many parts have this word in their name), `may_touch` (bodies allowed to touch others) and `max_triangles`.
- **Known gaps in the checks:** wheels are always placed on the ground line, so the ground check cannot fail yet. Nothing checks wheels against the body, and overlap uses boxes around each body, not its exact shape.
- **Tested on** the wooden train only, with Blender 4.5.14. A copy with one carriage removed was refused, as it should be.

## Showing a new generation

The owner looks at results on one page (`docs/generations/index.html`, also a private Claude artifact). It has **one section per generation, and each prop shows the picture we gave next to what came out**. The owner asked for this layout instead of comparing one run with another. **Add a section whenever props are made again.**

1. 3D files: `python tools/web_model.py new.glb docs/generations/props/<prop>-gen<number>`
2. Still picture: `blender -b --factory-startup -P tools/web_still.py -- new.glb docs/generations/props/<prop>-gen<number>-still.webp <turn>`
3. Add the generation to the `GENS` table in the page: a title, what was done, what is still wrong, and one honest line per prop.
4. Trial 4 already has its section. Its tiles say "Waiting for Kaggle" until there are results.

Known gap: the run at `GRID = 1024` is only on Kaggle (version 3 of notebook 01), so it is not on the page.

## Scoring against a real model

```bash
blender -b --factory-startup -P tools/six_sides.py -- real.glb out_folder name 1024
python tools/score_prop.py out_folder/truth.glb made.glb report.json
```

- **Read the flags before the total.** A whole missing carriage costs only 10 points, so check `whole_piece_missing` and `missing` first.
- **Never tune on the `hidden` props** in `practice/set_01.json`. Use them once, to confirm a rule.
- **Always run a second seed.** A gain smaller than the change between two seeds is luck.
- **`left` is the prop's own left** (+X, with the front facing -Y in Blender). Pixal3D means the same.
- **Every side needs the same scale.** Do not crop each side to fill its picture. `six_sides.py` uses Pixal3D's own camera: 20 degrees, 3.119 prop sizes away.
- **The score only handles upright props**, turned any way around the up axis.
- Notebooks 03 and 04 carry copies of both tools. `tests/test_repo.py` fails if they differ.

## Moving parts in Unreal

```bash
blender -b --factory-startup -P tools/export_unreal.py -- blueprints/wooden_train.json built_folder fbx_folder
UnrealEditor-Cmd.exe Project.uproject -run=pythonscript -script="tools/unreal_import.py fbx_folder" -AllowCommandletRendering
UnrealEditor.exe Project.uproject -UseFixedTimeStep -FPS=60 -ExecCmds="py tools/unreal_roll_test.py fbx_folder"
```

Use full paths, and an empty test project with the Python and Editor Scripting plugins on. The results land in the FBX folder as `unreal_check.json` and `roll_check.json`. Tested with the wooden train in Unreal 5.9.0.

**Learned by testing**

- **Small things roll too slowly by default.** Unreal raises the inertia of small bodies ("inertia conditioning", for anything under about 40 cm across, in Epic's `MassConditioning.cpp`). Turn it off per moving part: Physics > Advanced > Inertia Conditioning. Then check that the prop still stands still.
- **Wheel collision needs about 64 sides.** On the same slope, 32 sides rolled 39 cm, 64 rolled 50.5 and 128 rolled 54. At 128 the train crept 1 cm along a flat track. The test keeps Unreal from putting slow bodies to sleep, which would hide this.
- **Unreal 5.9 switches Nanite on at import,** and then reports a lower triangle count than the mesh has. The importer turns it off for these small parts.
- **Always test with a control.** A plain ball and a train with locked axles showed that the fault was in Unreal's settings, not in the train.
- **Known gap:** before the full-size textures loaded, paint colors bled onto the wheels. The same may show at low texture settings, so the bake probably needs wider padding.

**From Epic's documentation**

- One FBX per moving part. The scene origin becomes its turning point, so put the axle or hinge there.
- Name collision shapes after the mesh: `UBX_` box, `USP_` sphere, `UCP_` capsule, `UCX_` any closed convex shape. Users report that these names do not work through GLB.
- The shape you see and the shape physics uses are different things. Use simple shapes first, and [CoACD](https://github.com/SarahWeiii/CoACD) (MIT) only for free-form parts.

## Layout to build in phase 2

```
server/mcp_server.py      FastMCP tools
server/jobs.py            job folders and states
server/library.py         SQLite index and thumbnails
workers/base.py           submit(job), status(job), fetch(job)
workers/kaggle.py         first worker
bridges/blender_import.py
bridges/unreal_import.py  Unreal's built-in Python, no C++
```

A job is a folder, so any worker can run it:

```
jobs/<id>/job.json        tool, settings, seed, state, worker, timings, error
jobs/<id>/input/          picture or mesh
jobs/<id>/output/         GLB, PNG maps, runs.csv
```

States: `queued`, `running`, `done`, `failed`. A failed job always has a readable `error`.

## Tools

| Tool | Returns | Phase |
|---|---|---|
| `build_prop(blueprint, texture_size=2048)` | `job_id`, then a GLB and `checks.json`. Runs in Blender on the PC, no GPU needed | 2 |
| `generate_3d(images, faces=20000, texture_size=2048, grid=512, seed=42)` | `job_id`; takes several pictures, because each Kaggle run has a long start-up | 2 |
| `job_status(job_id)` | state, seconds, asset IDs, error | 2 |
| `search_library(query, kind="mesh", limit=5)` | asset ID, paths, thumbnail, licence notes | 2 |
| `import_to_unreal(asset_id, content_path="/Game/Everclay")` | asset paths in Unreal | 2 |
| `texture_mesh(mesh, image, texture_size=2048)` | `job_id` | 3 |
| `retexture_region(asset_id, region, material)` | `job_id` | 5 |

## Kaggle worker

Use the official `kaggle` package. For each job, write a folder with the notebook and a `kernel-metadata.json` containing `"is_private": "true"`, `"enable_gpu": "true"`, `"enable_internet": "true"` and `"machine_shape": "NvidiaTeslaT4"`. Then:

```bash
kaggle kernels push -p <folder> --timeout 3600
kaggle kernels status <user>/<slug>
kaggle kernels output <user>/<slug> -p jobs/<id>/output
```

Still to solve: getting input pictures there. Try a private Kaggle dataset per batch first, listed under `dataset_sources`. Notebook 01 already processes every picture it finds under `/kaggle/input` (up to 10) and records failures in `runs.csv`, so the worker only has to attach the dataset.

## Checking an asset

The practices behind these rules come from [Mule Create](https://github.com/felixbfx/MuleCreate) by Felix Barthel, whose notes describe long AI building runs. This is our own wording for our own pipeline.

1. **Say what counts as a fail before generating**, in terms a picture can show: "the back is flat", "the handle is missing".
2. **Use the same cameras every time:** the four sides from notebook 01, plus the angle of the input picture. Compare with the previous version from the same cameras, because a fix can break another part.
3. **The agent that made an asset does not approve it.** A fresh agent, or the owner, judges the pictures.
4. **Numbers sort, pictures decide.** Watertight and 20,000 triangles does not mean it looks right.
5. **Retry only with something new:** another picture, seed or setting. If a retry brings nothing new, stop and say so.
6. **Open the delivered file once in a fresh program** and look for missing textures before calling it done.
7. **Keep the owner's words as written** in `job.json`, next to the agent's reading of them.

`runs.csv` helps decide which props to look at first. Notebook 01 finds the angle of the input picture and records:
- `outline_match`: how much the model's outline overlaps the object in the picture, from 0 to 1. The nine test props scored 0.84 to 0.99. Thin parts such as wheel spokes lower it. It does not catch everything: the train with a missing carriage scored 0.93.
- `colour_error_before` and `colour_error_after`: how far the colors were from the picture, and after matching. Around 2 is the smallest difference most people can see side by side.
- `colours`: `matched`, or why the model was left alone.

`tools/match_colours.py` does the same for one model at a time. Judge it only against the input picture, never against another service's output.

## Sensei workflow

`UnrealSensei/sensei-environment-workflow` (MIT) builds whole scenes from one picture. It runs without Marso when `use_marso` is off, a path its README calls untested. Its docs mention Marso in many places, so do not replace names blindly. Start with a small skill that tells the agent when to use our tools, and leave `use_marso: off`.

## Before each commit

Run `python tests/test_repo.py`.
