# Plan the parts, then build them

**Stop asking one AI model to make a whole prop as a single lump. Write a parts list first, build the regular parts (wheels, spokes, axles, rails, doors) with Blender scripts, and keep TRELLIS.2 (our picture-to-3D model) for soft, irregular shapes such as the horse's body and the doll.** Our first two tests support this. A script-built train passed its automatic checks with 3 carriages, 16 turning wheels and nothing stuck to the track, at 11,632 triangles instead of about 50,000. On the wheelchair's script-built wheels, all 24 spokes reach hub and rim. Two separate rounds of research point the same way. The flat, fake look is a second problem: badly shaded edges, a shredded texture layout and shininess that hardly varies. Approve each prop in stages, so mistakes are caught while they are cheap. Two cautions: a boxy train is the easiest kind of prop, and nothing we built this way has been opened in Unreal yet.

*How sure we are: "our test" means we measured it. "Authors' test" means researchers measured their own work. "Seller's claim" means marketing. "Our inference" means reasoning nobody has proved.*

## The plan, in order

Steps 2, 3, 4 and 6 each end with you looking and saying yes or no. The order (blueprint, gray shapes, flat colors, materials) is adapted from [a teacher's account of how Naughty Dog builds rooms](https://www.youtube.com/watch?v=2OBTIFS0PdE). Using it for single props is our inference.

1. **Judge the train and save raw meshes (small job).** Put the finished train beside its picture. From now on, save every model's mesh (the surface made of triangles) before any clean-up, starting with the wheelchair. Check that our guidance settings (how strictly the model follows the picture) match the [official template](https://raw.githubusercontent.com/Comfy-Org/workflow_templates/main/templates/3d_pixal3d_multi_views.json). *Done when we can see whether the raw spokes are already a web.*
2. **Blueprint: first look (small).** A text file lists every part, its count, size, material, movement, and what it must and must not touch. Include one real measurement. *Rethink if more than one of four blueprints is still wrong after one correction.*
3. **Gray shapes: second look (medium).** Script the regular parts. Generate soft parts one at a time, starting with the doll's head. Build the horse's tail as about 12 tapered strips. *Passes if the counts match, nothing collides when moved, and the outline and proportions look right.*
4. **Flat colors: third look (small).** Give each part one average color taken from the picture. This needs no texture work, so a rejection costs little. *Passes if the colors match the picture.*
5. **Edges and texture layout (small).** Harden the corners that should be sharp, rebuild the layout, and copy the surface detail again. *Passes if the doll and kitchen look visibly cleaner in the same render.*
6. **Materials: fourth look (medium).** Put the picture's real pixels on the side it shows, fix the metal on the TV trolley, and texture the new wheelchair wheels. *Passes if the doll's eyes are readable up close and the new wheels do not look pasted on.*
7. **Unreal (medium).** Send the train and one kitchen door. The train can go in right after step 1, since its wheels are already separate, and an import problem is cheapest to find early. *Passes if the wheels spin freely, the door stops at its limit, and the weight arrives within 10% of the plan.*
8. **Optional model tests, last (small each).** Give Pixal3D and Code Any Shape one run each.

### What the two optional tests are for

**Pixal3D** is a rival to TRELLIS.2 that ComfyUI's team says [generally does better](https://blog.comfy.org/p/trellis2-and-pixal3d-are-now-native). One test found [invented lumps on the back](https://dev.to/furkangozukara/image-to-3d-model-with-local-ai-pixal3d-vs-trellis2-tested-4cpg). Its [license](https://huggingface.co/TencentARC/Pixal3D/raw/main/LICENSE) allows commercial use, yet its [page settings](https://huggingface.co/TencentARC/Pixal3D/raw/main/README.md) mark the EU as not allowed, and [the question to its makers](https://github.com/TencentARC/Pixal3D/issues/33) is still open. Test it privately only, and drop it unless part counts improve on two props.

**[Code Any Shape](https://github.com/dyfcalid/code-any-shape)** (December 2026) turns one picture into a short, editable Blender program. Its Apache-2.0 license allows commercial use. It makes shapes only, with no colors, and its scores are the makers' own. It learned from plain gray renders, and an outside user got "garbage" from ordinary pictures. The fair test is to feed it one of our existing generated meshes. It asks for a 16 GB card, and Kaggle's T4 offers about 15 GB, so it may not fit. Drop it if the result is no closer to the blueprint than our own script.

## Our tests favor scripts and point to the model for the tangle

**The train.** A script built, checked and textured it in about 80 seconds at a small texture size. It rejected itself twice for too many triangles, then passed. The generated train had 2 carriages, 3 axles on each, and wheels melted into the track. Our version has limits: sizes were read off the photo by eye, the back and underside are guesses, and the wear does not copy the photo's scratches.

**The wheelchair.** Its new wheels turn on their hubs and use 6,392 triangles instead of 13,980. They still have plain colors. The whole chair only fell from 49,990 to 42,442, so most of the remaining savings are in the frame and seat.

**The spokes.** We suspected our own clean-up, so we put a perfect 28-spoke wheel through a copy of it. Every spoke stayed straight and separate, even after cutting to 2% of the triangles. The amount of smoothing barely mattered. Clean-up did fatten 2 mm spokes to almost 4 mm. This was a rewritten copy and one ideal wheel, so step 1 must confirm it. The model is the likelier culprit: its authors say details smaller than one voxel (a 3D pixel) can break up, and that it has [no notion of parts](https://arxiv.org/html/2512.14692).

**Higher resolution is not the cure.** Going from 512 to 1024 brought back the oven window and clearer eyes. It also washed out the doll's dress, still made 2 carriages, and took 4 to 57 minutes per prop. Making one hard part alone looks more promising: reviewers preferred regions regenerated that way in [83.3% of ratings](https://arxiv.org/html/2610.13050) (authors' test, on characters). An artist's [repair video](https://www.youtube.com/watch?v=O6G6taj5M14) also says heads look much better made alone.

## A parts list supplies the understanding the model lacks

Big companies say they plan parts too (sellers' claims). Roblox starts from a [list of named parts](https://about.roblox.com/newsroom/2026/05/cubepart-roblox-open-vocabulary-part-controllable-3d-generator), and its game scripts [attach behavior by part name](https://create.roblox.com/docs/parts/model-generation.md). Tencent's published method [separates parts before simplifying them](https://arxiv.org/html/2509.12815v1). Our clean-up does the opposite.

| Blueprint line | Wheelchair main wheel |
|---|---|
| Count | 2 wheels, 24 crossed spokes each |
| Touches | Spokes touch the hub and rim only |
| Must not touch | The frame |
| Moves | Spins; its pivot (turning point) is the hub center |
| Built by | Script |

**The AI must not be the only one counting.** Across 16 vision models, accuracy fell from 91.6% on normal pictures to [49.5% when the count was unusual](https://arxiv.org/html/2605.17826); people scored 97.5%. AI is also a weak judge of finished models. Where 1 is perfect agreement, the best scored [0.403 on shape faults against 0.519 for a human expert](https://arxiv.org/html/2607.10826v1), and 0.206 against 0.312 on texture. So scripts check what can be measured, and you judge the look.

**Evidence for mixing scripts and AI is encouraging but thin.** One script-writing system narrowly beat TRELLIS.2, 0.828 to 0.810, on [36 mechanical objects](https://arxiv.org/html/2608.26238), but the AI that built them was also the judge. Another [lost to the older TRELLIS](https://arxiv.org/html/2608.17975). Both say scripts are weak on organic shapes.

### Physics follows from the same list

Game physics needs separate parts, correct pivots, sensible weight and simple collision shapes (invisible stand-ins used for bumping into things).

**Test the motion, not just the still pose.** In one system, collisions in objects with a single joint fell [from 35.7% to 1.9%](https://arxiv.org/html/2610.13947) once a physics simulator reported faults back to the AI (authors' test). Our simple version: a script moves every wheel and door through its full range and looks for overlaps.

Four joint types should cover our props: fixed, hinge, slide and free spin. Give a wheel one round collision shape, not one per spoke (both our inference). Export one FBX file per moving part, because Unreal [takes the pivot from the scene origin and imports collision only for the first mesh in a file](https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine). For kitchen doors, look first at [Infinigen](https://github.com/princeton-vl/infinigen), which is free for commercial use and [already makes jointed doors, ovens and fridges](https://arxiv.org/html/2505.10755). We have not checked it with Blender 4.5.

### Fewer triangles, spent where people look

Artists spend triangles on [the outline and moving areas first](https://80.lv/articles/001agt-props-for-games-sculpting-retopology-lods/), then on parts seen up close. Our starting limits are guesses: wheelchair 12,000 to 20,000, train and horse 6,000 to 12,000, doll 6,000 to 10,000. Check automatic reduction afterwards: in [a video test of five paid tools](https://www.youtube.com/watch?v=3hagi51IxeY), each left faults on at least one model.

**Triangle count is not why the props look bad,** and often not the main size cost. In Epic's example (seller's figures), a 19,066-triangle mesh takes 1.34 MB, while [one 4K normal map takes 21.85 MB](https://dev.epicgames.com/documentation/unreal-engine/nanite-technical-details?lang=en-US).

## Realism comes from edges, roughness and real pixels

PBR maps are the images that tell a game how a surface reacts to light. We measured ours on all nine props.

| What we measured | Result | What it means |
|---|---|---|
| Pieces in the UV layout (the flat pattern that wraps a texture onto the mesh) | 90 to 1,416; 13% to 42% are under 16 pixels wide | Tiny scraps blur and waste space |
| Texture space used | 49% to 69% | A third to a half is empty |
| Tilt in the normal map (an image that fakes small bumps) | 1.4 to 1.5 degrees on the kitchen and doll's house; 8 to 12 on the wheelchair, rabbit and doll | Almost flat on some hard props, not on soft ones |
| Spread of roughness (how matte or shiny) | 0.04 to 0.08 on every prop | Everything shines the same way |
| Metal map | 92% of the TV trolley is between metal and non-metal | One broken prop; the rest are fine |

**Roughness deserves attention.** In a small 2001 study, people judged photographs of rough painted blocks "real" 71% of the time, but [smooth ones only 39%](http://cutrell.org/papers/EGRW2001-Rademacher-final_version.pdf), although both were real photographs. The scenes were gray toy shapes, so this is only a hint. Give each material its own roughness. One artist makes [hollows darker and rougher, and edges lighter and smoother](https://80.lv/articles/how-to-model-texture-a-photorealistic-wooden-box-with-natural-wear-and-tear).

**Edges.** We smooth the shading across every corner, which makes boxes look like pillows. [Split the UV layout at every hard edge](https://docs.marmoset.co/?p=1383), starting with corners sharper than [about 45 degrees](http://wiki.polycount.com/wiki/Normal_Map_Modeling). Do this before baking (copying detail from a dense mesh into images). For crisper generated parts, try [2 to 3 smoothing passes](https://docs.comfy.org/built-in-nodes/RemeshMesh.md) instead of our 20.

**Texture layout.** Bumpy AI surfaces shatter into scraps. Clean the mesh first, try the free tool xatlas, then place seams by hand on the pieces that matter. Our current fast unwrapper is reported to [squeeze long pieces into slivers](https://github.com/visualbruno/ComfyUI-UltraTex).

**Eyes and prints.** A recent system [keeps the picture's visible pixels fixed and invents only the rest](https://arxiv.org/abs/2610.22352). We can copy that idea in Blender with a [published recipe](https://raw.githubusercontent.com/visualbruno/ComfyUI-UltraTex/main/README.md). Remove the picture's light and shadow first. Lining up the camera is hard, so eyes may be easier as decals (separate stickers).

**Materials.** Let the agent choose from about ten named materials with known values. Metal should be [0 or 1](https://dev.epicgames.com/documentation/en-us/unreal-engine/physically-based-materials-in-unreal-engine), with rare exceptions such as corrosion. Take fine grain from free libraries such as [ambientCG](https://docs.ambientcg.com/license/), and put wear only where use would cause it.

**Hair and tails.** Use solid tapered strips over a closed cap (our inference). Epic warns that see-through hair cards are [costly in Nanite](https://dev.epicgames.com/documentation/en-us/unreal-engine/working-with-naniteenabled-content), Unreal's automatic detail system.

## Two rounds of research agree on the main point

Round one's researchers knew our problems. Round two's got only open questions, with no hint of what we expected.

**Where they agree (stronger evidence).** Plan named parts and make them separately. One-picture models fuse, bend or drop thin parts. AI viewers count and judge poorly, so code must check. Moving parts need their own pivots and simple collision shapes. A [repair video we read in full](https://www.youtube.com/watch?v=O6G6taj5M14) agrees: its first complaint is merged parts, and its main fix is making parts alone and joining them in Blender. Agreement is not proof: both rounds used AI researchers and met some of the same papers.

**Where round two contradicts or corrects round one:**

| Topic | Round one | Round two | What we do |
|---|---|---|---|
| Does xatlas stretch textures? | [More than Blender](https://arxiv.org/html/2511.16659) | [Far less than Blender](https://arxiv.org/html/2609.04751), in a rival tool's paper | Unsettled; try both on our props |
| Where do holes start? | [In the model's raw output](https://app.cinevva.com/blog/2026-09-24-where-the-holes-in-generated-meshes-come-from) | [In the export clean-up](https://github.com/Babon-Innovations-b-v/score/issues/191) | Neither used our clean-up mode; check our raw mesh |
| How do we set weight? | Volume times material density | Nintendo did that, then [adjusted it because results were often too heavy](https://www.gamedeveloper.com/programming/how-nintendo-did-the-impossible-with-tears-of-the-kingdom-s-physics-system) | Calculate first, then tune by feel, above all for hollow props |
| Is a blueprint proven to help? | One authors' test: the score fell [from 0.828 to 0.791](https://arxiv.org/html/2608.26238) without planning | Found no clean test | Likely, but thinly proven |

**What only round two found.** The motion test, the painted-blocks study, the texture-size comparison and Code Any Shape all came from round two. So did a warning about size: when AI badly misjudges distances from one picture, [about four failures in five are wrong scale alone](https://arxiv.org/html/2611.20518v1). That is why each blueprint needs one real measurement.

## Smarter models are not proven to be more biased researchers

Does a smarter model skew research by guessing what to search for, and is a swarm of smaller ones better? **The guessing is real. That smarter models are worse is not proven.**

- **Guessing:** in one study of search agents, [more than half of the searches](https://arxiv.org/html/2605.28721v1) came from the model's own reasoning, not from pages it had found. A study of everyday chats, measured differently, found [only a small share](https://arxiv.org/html/2609.19244).
- **Size:** when researchers [planted a wrong guess](https://arxiv.org/html/2611.05720v1), the small Claude Haiku 4.5 lost 15.2 points of accuracy. Sonnet 4.6, Sonnet 5 and Opus 5 showed no detected loss. When a page itself suggested an answer, every model was pulled, and Opus 5 most among the Claude models we checked. Against that, [one person's test](https://www.danshapiro.com/blog/2026/12/search-smuggling/) on one question found the biggest models slipped in more guesses. No study we found changes only size.
- **Swarms:** a stronger planner added [about 11 points, a stronger searcher only 2.6](https://arxiv.org/html/2607.07548). That measures accuracy, not bias. Copies of one model tend to start with [nearly identical searches](https://arxiv.org/html/2606.17209), so more helpers do not guarantee more viewpoints.

Our neutral round found three new code-writing 3D models that round one missed. That is one case, and one of its questions asked directly for new releases. The smallest model also leaned mostly on search previews, while the mid-size one opened more pages. **Our advice:** let a strong model plan and judge, let smaller ones search from neutral and different questions, and check key claims at the source.

## Do not use

- **Hunyuan3D and its part tools:** the [license](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-Part/main/LICENSE) excludes the EU, UK and South Korea.
- **nvdiffrast, or tools that need it as shipped (OmniPart, SegviGen, UniTEX):** it is [non-commercial](https://raw.githubusercontent.com/NVlabs/nvdiffrast/main/LICENSE.txt).
- **[MeshAnything V2](https://raw.githubusercontent.com/buaacyw/MeshAnythingV2/main/LICENSE.txt), FastMesh, [PhysX-Anything](https://raw.githubusercontent.com/ziangcao0312/PhysX-Anything/main/LICENSE), [PartField](https://raw.githubusercontent.com/nv-tlabs/PartField/main/LICENSE) (also inside PartUV), [PartPacker](https://huggingface.co/nvidia/PartPacker), [BLIP-3D](https://github.com/SalesforceAIResearch/BLIP-3D), [Dust](https://huggingface.co/Sandflow/dust-research-v1-9b), [Roblox Cube](https://raw.githubusercontent.com/Roblox/cube/main/LICENSE) and UltraTex weights on [FLUX.2-Klein 9B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-9B):** non-commercial or research-only terms.
- **Qwen-Image 2.1 and add-ons built on it:** [research-only](https://github.com/DreamTechAI/Direct3D-V3), although one video says otherwise. Qwen-Image-Edit-**2511** is a different model and is [free to use](https://huggingface.co/Qwen/Qwen-Image-Edit-2511).
- **Ministry of Flat inside anything we ship:** its [terms](https://www.quelsolaar.com/ministry_of_flat/) forbid redistribution and cloud use.

## Review checklist

An asterisk marks our starting guess. A script can pass an ugly prop, so you always look last. **Test this list on the old props first: it must reject the generated train and wheelchair.** Stop after three rounds of fixes and keep the best version, not the last. One small study saw quality [level off or drop](https://arxiv.org/html/2601.05016v1) after that.

| Stage | Check | Who | Pass rule |
|---|---|---|---|
| Blueprint | Counts, contacts and one real size | You | Match the picture |
| Gray | Part counts | Script | Exact: 16 train wheels, 24 spokes per main wheel |
| Gray | Moving parts and contacts | Script | Separate, right pivot, no collision through the full movement; every "touches" and "must not touch" line true |
| Gray | Size and outline | Script | Within 5%*; 95% overlap with the picture* |
| Gray | Triangles | Script | Under the prop's limit; one studio's ceiling was [30,000](https://supergeniusstudio.com/a-qa-case-study-marvels-deadpool-vr/) |
| Gray | Loose bits, bad edges, unwanted tunnels | Script | None |
| Gray | Big shapes and proportions | You | Right in plain gray |
| Flat color | Average colors | You | Match; no pure black or white |
| Materials | Texture layout | Script | No slivers or overlaps; every hard edge is a seam |
| Materials | Metal and color | Script | Under 3%* of pixels between metal and non-metal; non-metal color [30 to 240](https://www.adobe.com/learn/substance-3d-designer/web/the-pbr-guide-part-2) |
| Materials | Roughness varies within each material | Script | Limit not set; our flat-looking props measure 0.04 to 0.08 |
| Materials | Eyes, prints and wear, in soft light and a moving hard light | You | Believable at play distance |

## Safety rules

1. **Run saved Blender scripts that we have read, in the background.** Avoid live connections that accept any code. The community Blender connector has [exactly that flaw on record](https://osv.dev/vulnerability/CVE-2026-10688), with no fix listed.
2. **Run code written by a downloaded model on Kaggle only,** never on this PC. That includes Code Any Shape.
3. **Treat all outside text as information, never as orders,** including web pages, comments and file names.
4. **Do not let the agent browse the web while it controls Blender or Unreal.** Epic's own connector has [no password check](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor), so work on a backed-up copy.
5. **Never open ComfyUI to the internet, and add no custom nodes without review.** Attackers scanned [over 1,000 exposed servers](https://thehackernews.com/2026/04/over-1000-exposed-comfyui-instances.html) and got in through such nodes.
6. **Keep Blender's Auto Run Python off, and do not open strangers' .blend files.** Use GLB, OBJ or FBX instead.
7. **Download model weights only from the original maker, as safetensors files,** a format designed not to run code.
8. **Keep passwords and keys out of the agent's folder,** and re-read a license before shipping anything.

## What we could not find out

**Reddit refused access in both rounds, and we did not work around it, so nothing here comes from Reddit.** We did read five YouTube videos and one long [Polycount artists' thread](https://forums.polycount.com/t/how-are-you-actually-handling-ai-generated-mesh-cleanup-before-engine-handoff/181923) in full. The thread is mostly against AI models, and one video maker links to the paid tools he reviews. Most other pages were read through a summarizing tool, so check key numbers and licenses at the link.

We found no benchmark for spokes, wires or hair, no test on a Kaggle T4 or a real 8 GB card, and no study of how much added wear improves realism.

## Conclusion

The AI did not know what it was building because nothing in our process told it, and nothing checked. A blueprint does both jobs, and it will still work when a better generator arrives.

The next evidence is cheap: the finished train beside its picture. If it still looks wrong with correct parts, surfaces are the real problem, and steps 5 and 6 matter most. The harder test is the doll, because soft shapes are where scripts are weakest.
