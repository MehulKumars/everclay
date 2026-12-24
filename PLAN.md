# Everclay: the plan

Researched on 24 December 2026. Sources are in [docs/SOURCES.md](docs/SOURCES.md).

## The short version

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
| Kaggle run results | Kaggle's output folder (20 GB), then download | Kaggle has no built-in Drive folder |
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
| The same props at `GRID = 1024`, first four | 356 to 3,267 | 11.0 to 13.3 GB | 11.5 to 12.2 GB | Fits on a free T4, but 3 to 13 times slower. Quality not compared yet |

- **Pass:** at least 3 of 5 are usable in Unreal after no more than small fixes.
- **If the T4 fails:** buy 100 Colab units and use an L4.
- **T4 risk: cleared for 512** on 25 December 2026. Kaggle's PyTorch could not run one UV solve on a T4, so notebook 01 now does that step on the CPU. A run from scratch, installs and downloads included, took 4 min 16 s.
- **Colors:** TRELLIS.2 painted most of the nine props too dark, a [known limit](https://github.com/microsoft/TRELLIS.2/issues/43). `tools/match_colours.py` corrects the base color against the input picture on the CPU, in about 40 s a prop on a desktop PC. On parts of the picture held back from learning, the typical color error fell from 15.5 to 7.2 (CIELAB distance, average of nine props). It cannot bring back lost detail, such as a smudged face.

### Phase 2 · The tool your agent can call
- MCP server with `generate_3d`, `job_status`, `search_library` and `import_to_unreal`.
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

- How the props look in Unreal, and whether `GRID = 1024` is worth its extra time. Peak RAM so far is 12.2 GB; the 21 GB figure above is from Glaise3D's own loader.
- The color matching inside a real Kaggle run. It was rehearsed on a PC with saved results, only with pictures on plain white backgrounds.
- Notebook 02 on a real GPU with the real dataset.
- Kaggle's terms on commercial use. The page would not load, so read it before selling anything made there.
- How good TRELLIS.2 texturing is on Blender models with hard edges.
