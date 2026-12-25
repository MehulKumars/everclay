# Everclay: the plan

Researched on 24 and 25 December 2026. Sources are in [docs/SOURCES.md](docs/SOURCES.md).

## The short version

- **Plan the parts, then build them.** One picture-to-3D run makes a good-looking shell that does not know what its parts are. From now on a prop starts as a parts list. Code builds the regular parts, such as wheels, spokes and boxes. TRELLIS.2 makes the free-form ones. See [phase 1b](#phase-1b--make-the-props-good-enough).
- **You do not need to train anything to get a useful tool.** Open models already cover image to 3D, and PBR texturing of existing meshes.
- **Use Kaggle first, not Colab.** Both have free T4 GPUs, but free Colab has about 12.7 GB of system RAM and Kaggle about 30 GB. Another project measured TRELLIS.2 using 21 GB or more.
- **Colab is best for cheap paid hours.** $9.99 buys 100 units, which is roughly 52 to 65 hours on a 24 GB L4.
- **Training comes third, and starts small:** a metallic-map model that should fit a free T4.
- **Do not train a 3D generator from scratch.** UltraTex, one recent texturing model, used 64 H200 GPUs for about 18 days. At $5 per GPU-hour that is about $138,000.

## What we are building

An MCP server that an AI agent calls to make, texture, find and import assets. The GPU work runs on a remote worker.

```
Claude Code ──MCP──> server on your PC ──> job folder ──> worker (Kaggle now, others later)
                          │                                   │
                          ├── asset library (SQLite)  <── GLB + PBR maps
                          └── Blender / Unreal import
```

**Why build it when others exist?** 3DGenStudio has a node graph and MCP, but its licence bars selling or hosting it. Glaise3D (Apache-2.0) is a strong local studio, but it needs your own NVIDIA GPU, and I found no MCP server or Unreal bridge in its docs. The open space is **agent-first, no GPU needed, Blender and Unreal included**. Read Glaise3D's decision records before big choices: they contain real measurements.

## Where the GPU comes from

| Option | GPU | System RAM | Cost | Use it for |
|---|---|---|---|---|
| **Kaggle** | 2x T4, 16 GB each | ~30 GB | Free, about 30 h a week, 12 h a run | Default for everything |
| Colab free | T4, 16 GB | ~12.7 GB | Free, no published quota | Training notebook 02 |
| **Colab pay-as-you-go** | L4, 24 GB | ~53 GB | ~$0.15 to $0.19/h | Anything too big for a T4 |
| Colab pay-as-you-go | A100, 80 GB | up to ~167 GB | ~$0.68 to $0.89/h | Fine-tuning |
| Modal | L4, 24 GB | set per job | ~$0.74/h, $30 free compute a month | On-demand worker in phase 5 |
| Hugging Face Jobs | L4 / A100 80 GB | 30 / 142 GB | $0.80/h / $2.50/h | Ready-made training containers |

Know before you rely on them:
- **Colab free forbids** using it mainly through a web UI, remote control such as SSH, and running distributed workers. So no ComfyUI web page there. Notebook 01 runs ComfyUI hidden and drives it from the notebook, on every platform.
- **Colab does not publish** GPU rates or quotas. These are user measurements, and they rose during 2026.
- **Kaggle** needs a phone-verified account. In December, users reported long GPU queues.
- **Modal's docs require a payment method.** Set a spend limit before the first run.
- Prices are in US dollars. I could not confirm Colab's price in India.

Your laptop might also do it: Glaise3D made 512 models on an 8 GB RTX 5060 laptop. Run `nvidia-smi` and `free -h` to see what you have. RAM is likely to be the limit.

## Where files live

| What | Where | Why |
|---|---|---|
| Code, docs, notebooks, workflows | This GitHub repo | Small text files, full history |
| Training data and checkpoints | Google Drive (5 TB) | Colab can open it directly. Notebook 02 already saves there on Colab |
| Practice props and trial results | Kaggle: a notebook's output (20 GB), or a private dataset (200 GB in total) | Next to the GPU. Kaggle has no built-in Drive folder, so data comes straight from the source and never passes through the PC |
| A second copy of the practice set, if wanted | Google Drive | Run notebook 03 in Colab. It saves there after the owner allows it |
| Finished model weights | Hugging Face | Made for large files, and where people look for models |
| Base models such as TRELLIS.2 | Nowhere: download each run | About 8 GB from Hugging Face, always the right version |

**GitHub Free limits:** 100 MB per file, and keep the repo under 1 GB. `.gitignore` already blocks weights and generated assets. Actions has 2,000 free minutes a month for private repos. Branch protection and GitHub Pages need a public repo or a paid plan.

## Phases

Each phase ends with a check. If it fails, stop and fix that before moving on.

### Phase 1 · Prove it on a free GPU
Run notebook 01 on Kaggle at `GRID = 512`: first with the sample, then with five different props in one run. Attach the five pictures as a private Kaggle dataset, and the notebook finds them.

| Prop | Seconds | Peak VRAM | Peak RAM | Usable in Unreal? |
|---|---|---|---|---|
| Sample axe (512, Kaggle T4) | 115, twice | 8.0 to 8.6 GB | 10.6 to 10.8 GB | Not imported yet. 20,000 triangles, watertight, complete from all four sides |
| Nine own props (512, 50,000 triangles, Kaggle T4) | 88 to 289 | 8.1 to 10.1 GB | 10.8 to 11.1 GB | Not imported yet. 9 of 9 finished, 6 watertight. Two are wrong: the toy train has one carriage too few, and the play kitchen lost its oven window |
| The same props at `GRID = 1024` | 231 to 3,387 | 11.0 to 13.3 GB (first four) | 11.5 to 12.2 GB (first four) | Mixed. It brought back the oven window and clearer eyes, but washed out other colors, and the train still had one carriage too few. **Keep 512 as the default** |

- **Pass:** at least 3 of 5 are usable in Unreal after no more than small fixes.
- **If the T4 fails:** buy 100 Colab units and use an L4.
- **T4 risk: cleared for 512** on 25 December 2026. Kaggle's PyTorch could not run one UV solve on a T4, so notebook 01 now does that step on the CPU. A run from scratch, installs and downloads included, took 4 min 16 s.
- **Colors:** TRELLIS.2 painted most of the nine props too dark, a [known limit](https://github.com/microsoft/TRELLIS.2/issues/43). `tools/match_colours.py` corrects the base color against the input picture on the CPU, in about 40 s a prop on a desktop PC. On parts of the picture held back from learning, the typical color error fell from 15.5 to 7.2 (CIELAB distance, average of nine props). It cannot bring back lost detail, such as a smudged face.

### Phase 1b · Make the props good enough
**Do this before phase 2.** The owner looked at the nine props and rejected them: tangled wheelchair spokes, a rocking-horse tail like a stick, train wheels melted into the track, weak materials. Automating that would only make bad props faster.

**What we measured** (25 December 2026, the owner's PC)

| Fault | What we found |
|---|---|
| Tangled spokes | Probably the model, not our clean-up. A perfect test wheel kept every spoke through a copy of our clean-up maths, only thicker (2 mm became 3.6 to 3.9 mm). One saved raw mesh would settle it |
| UVs | 90 to 1,416 separate pieces per prop, and 13% to 42% of them under 16 pixels wide |
| Roughness | Almost the same value everywhere on all nine props, so every surface shines alike |
| Metallic | Wrong on one prop: 92% of the TV trolley is neither metal nor non-metal |

**What we tried**

| Test | Before | After | Still wrong |
|---|---|---|---|
| Wheelchair: both big wheels replaced by code-built ones | Web of spokes, 49,990 triangles | 24 of 24 spokes reach hub and rim, wheels turn, 42,442 triangles | Position and spoke count measured by hand. New wheels have plain colors |
| Wooden train: whole prop built from [a blueprint](blueprints/wooden_train.json) | 2 carriages, wheels melted into the track, about 50,000 triangles | 3 carriages, 16 separate wheels that turn, 11,632 triangles | Sizes read off the photo by eye. Wear follows rules, not the photo's own scratches. A boxy toy is the easiest case |

**The order for every prop.** Someone looks at each stage before the next one starts. Finding a wrong shape in gray costs minutes; finding it after texturing costs the whole prop.

1. **Blueprint:** a JSON list of parts with count, size, material, what it touches, what moves and around which point, and what must be true.
2. **Gray shapes:** `tools/build_blueprint.py` for regular parts, TRELLIS.2 for free-form parts, one part at a time. Counts, gaps, overlaps and triangles are checked by code.
3. **Flat colors:** one average color per part, compared with the picture.
4. **Materials:** a different roughness for each material, wear only where something would rub or knock, then bake.
5. **Unreal:** real size, turning points on the real axle or hinge, simple collision shapes.

**Build next, in this order**

1. Save the raw TRELLIS.2 mesh from one wheelchair run, to settle where the spokes go wrong. Two other projects found holes in TRELLIS.2 props this way, and disagree about the cause.
2. ~~Put the wooden train in Unreal~~ **Done on 25 December 2026**, see below. Next, one door with a hinge and a stop.
3. Add a spoked wheel to the blueprint builder, and rebuild the wheelchair from a blueprint plus the generated frame.
4. Take real surface pictures (CC0) into the bake, so wood and paint stop looking computer-made.
5. Try the hard cases, the rag doll and the rocking horse's tail. We found no proven recipe for soft things.
6. Optional: one Kaggle test of Code Any Shape, a new Apache-2.0 model that writes a short Blender program for a shape. It learned from plain gray renders only, and an early user got bad results from photos. It asks for a 16 GB card, so it may not fit on a T4. Give it gray renders of our own meshes, in a sandbox.

**The train in Unreal 5.9.0** (empty test project, `tools/unreal_roll_test.py`)

| Check | Result |
|---|---|
| Size, triangles, collision shapes of the 7 different parts | All as planned |
| 1.5 s standing on its own track | Moves up to 0.6 mm, then stays |
| 1.5 s on a 4 degree slope | Rolls 50.3 to 51.7 cm, 71 to 74% of a perfect roll |
| Rolling or sliding | Distance and wheel turning agree within 1% |
| Wheels on their axles | Within 0.01 mm |
| Control: same train, axles locked | Moves 0.05 mm, so the wheels really do the work |
| Control: a plain ball | 53.0 cm, and school physics says 54.9 |

With Unreal's normal settings the train covered only 24 to 27% of the perfect distance, and so did not pass. The plain ball was slow too (9.8 cm), so the cause was not the train: Unreal makes small things harder to spin. Turning that off on the moving parts fixed it. The pass mark, half the distance of a frictionless slide, was set before the first run. The train would miss a stricter 80% mark.

Not covered: the carriages are not hooked together, nobody has pushed or dropped the train, and the owner has not judged how it looks in Unreal.

- **Pass:** at least 7 of the nine props accepted by the owner, seen side by side with the input picture, and at least 3 of them working in Unreal. I chose that bar.
- **If it fails:** ship only the kinds of props that pass, and say so openly.

### Phase 1c · Practice where the answer is known
**Why:** without a real model to compare with, "better" is a feeling. Here code scores every try.

1. **Practice set** (`practice/set_01.json`): ten CC0 props from Poly Haven, 57 MB in total. Six to learn from, four hidden for the exam. Each kind of prop is in both groups.
2. **Pictures** (`tools/six_sides.py`): six matching sides and one normal photo angle of each.
3. **Score** (`tools/score_prop.py`): lines the made prop up with the real one, then gives marks for shape, surface, outline, color and material, and says what is missing or invented.
4. **Rule:** change one thing at a time. Keep it only if most of the six get better by more than a second random seed moves the score, then confirm on the hidden four.

**First question: do more pictures help?** Notebook 04 makes each prop in six ways: one photo with TRELLIS.2, then Pixal3D with the front only, four matching sides, the same four with another seed, left and right swapped, and sides that do not match in size and light.

What others found:
- With perfectly matching pictures, going from 4 to 6 sides raised shape overlap from 0.747 to 0.766, and 14 sides gave 0.778 ([study](https://arxiv.org/abs/2411.10947)). So four gives most of the gain.
- Tripo and Pixal3D take front, left, back and right only. There is no slot for top or bottom.
- "Left" means the prop's own left. Our first version had this backwards.
- Mismatched pictures do harm, according to several teams. We found no controlled test of one real picture against the same picture plus invented sides.

**The score, tested on our own train**

| Copy | Score |
|---|---|
| Exact copy; also turned, moved and 3.7 times bigger | 99.1 |
| One carriage removed | 90.0, and `whole_piece_missing` is raised |
| Colors removed | 81.8 |
| Crumpled surface | 81.7 |
| Our first AI-made train | 70.2 |
| A plain box | 36.6 |
| A toy rabbit | 16.2 |

The weights are our choice and have not been compared with the owner's eye. Use the total to compare tries at the same prop only.

- **Pass:** the trial runs on a T4, and four matching sides beat one photo on at least 5 of the 6 learning props by more than the seed noise. I chose that bar.
- **If it fails:** stay with one photo, and put the effort into blueprints.
- **Memory:** four pictures need roughly 11 to 13 GB of extra system RAM by our reading of the code. Not measured yet.

### Phase 2 · The tool your agent can call
- MCP server with `build_prop`, `generate_3d`, `job_status`, `search_library` and `import_to_unreal`.
- Kaggle worker using Kaggle's official command-line tool: `kernels push` starts a GPU run, `kernels status` checks it, `kernels output` downloads the result.
- Library in SQLite with thumbnails. Plain text search first; add AI search only when it falls short.
- **Pass:** you ask Claude Code for "a rusty oil barrel", and it appears in Unreal with correct materials and no manual steps.
- **Expect waiting:** every Kaggle run installs and loads the models again, so send several assets per run.

### Phase 3 · Texture meshes you already have
This is Marso's core feature, and **it needs no training**. TRELLIS.2 ships a texturing pipeline that takes a mesh and a picture, returns base color, metallic, roughness and opacity, and keeps the mesh's UVs. Its weights and code are MIT.

- **The catch:** it uses nvdiffrast, which is non-commercial, to draw the UV layout (`trellis2_texturing.py`, `postprocess_mesh`). Replace that step with our own UV rasteriser. The `o_voxel` package also imports nvdiffrast as soon as it loads (`o_voxel/postprocess.py`), so we need a patched copy without that module.
- ComfyUI does not have this feature yet: its TRELLIS.2 code has decoders but no shape encoder.
- **Pass:** five Blender props textured, UVs unchanged, nvdiffrast not installed.

### Phase 4 · First training run: metallic maps
Run notebook 02. Comfy Tatami (Apache-2.0) makes five maps from a flat texture but not metallic; this adds it.

- **Data:** MatSynth, filtered to CC0 and CC-BY.
- **Pass:** on test materials, the network's balanced error is at least 30% lower than the simple pixel rule's. I chose that bar, so change it if you have a better reason.
- **If it fails:** look at the worst cases before training longer. Color alone often cannot tell grey paint from steel.
- **Then:** publish the weights with `ATTRIBUTION.csv`. A small, useful, honestly measured model is a good first open-source release.

### Phase 5 · Partial retexturing, and a faster worker
- "Make only the lid metal": render views, mask the part, repaint inside the mask, bake back. This is the hardest feature. StableGen (GPL-3.0) already does a version in Blender, so study it first.
- Add a Modal worker for quick single jobs.

### Phase 6 · Optional: a sharper texture model
UltraTex paints at up to 2K per view, and Glaise3D's owner rated it well above the commercial-safe painter they tested. But its weights sit on a non-commercial model. Its **training code is MIT and already supports FLUX.2 klein 4B, which is Apache-2.0**. I found no published 4B weights, and a user has asked the authors for them.

This is a real gap, and a real gamble. Glaise3D looked at the same idea on 9 December and **rejected** it: the cost, no evidence that 4B matches 9B, and a benefit only to people who sell their work. If phase 3 is good enough, skip this.

If you try it, go in this order:
1. **Benchmark, about one hour:** 50 steps on the four objects bundled with UltraTex, on a paid A100. Write down seconds per step.
2. **Work out the cost.** A port to another model used 15,000 steps for color alone. On a Colab A100 80 GB:

   | Measured speed | Time for 15,000 steps | Cost |
   |---|---|---|
   | 2 s/step | 8 h | $6 to $7 |
   | 5 s/step | 21 h | $14 to $19 |
   | 10 s/step | 42 h | $28 to $37 |

   These rows are arithmetic, not predictions. Metallic and roughness need a second run.
3. **Get data:** one archive of G-buffer TexVerse is about 15.6 GB and holds roughly 1,400 objects, already rendered. Keep only CC0 and CC-BY objects, using the licence field in TexVerse's `metadata.json`.
4. **Compare** with phase 3 on the same ten props before spending more.

### Also possible · Sketch the prop in 3D first
[Mule Create](https://github.com/felixbfx/MuleCreate) (GPL-3.0, alpha) lets you draw a prop with lines in 3D and save pictures of it. An image model can turn such a picture into a finished-looking one, and that picture can go into notebook 01. It gives you control over shape that a text prompt does not. **Not tried yet.** Its picture recipe calls a paid service, or you can do that step by hand in a chat app. Keep it as a separate program: its code must not go into this repo.

### Also possible · Teach TRELLIS.2 your art style
There is ready-made code for this. One project used 188 shoe models and 11.8 hours on an A100 80 GB: about $30 on Hugging Face Jobs, or roughly $8 to $10 of Colab units. It changes **shapes only**, not textures, and you need your own 3D models to teach it with.

## First week

1. Create a Kaggle account and verify the phone number.
2. Run notebook 01 with the sample picture, then with five of your own.
3. Fill in the phase 1 table.
4. Run notebook 02 with `SOURCE = "synthetic"`, then with the real data overnight.
5. Decide on phase 2 with real numbers in hand.

## What I could not verify

- How anything except the wooden train behaves in Unreal. Doors, soft props and AI-made props have not been imported.
- Peak RAM so far is 12.2 GB; the 21 GB figure above is from Glaise3D's own loader.
- The blueprint method on anything but one boxy toy and one pair of wheels. An AI agent wrote that blueprint from the photo, with sizes judged by eye.
- What people say on Reddit: it refused our tools, so it is missing from the research.
- The color matching inside a real Kaggle run. It was rehearsed on a PC with saved results, only with pictures on plain white backgrounds.
- Notebook 02 on a real GPU with the real dataset.
- Pixal3D in our setup. Notebook 04 was rehearsed on a PC with stand-in models only.
- Kaggle's terms on commercial use. The page would not load, so read it before selling anything made there.
- How good TRELLIS.2 texturing is on Blender models with hard edges.
