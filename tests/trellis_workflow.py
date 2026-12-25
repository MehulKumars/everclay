"""Builds the TRELLIS.2 image-to-3D graph in ComfyUI API format.

Sampler settings and wiring follow Comfy-Org's own template
`3d_pixal3d_trellis2_image_to_model.json`, with the Pixal3D branch removed.
notebooks/01_image_to_3d.ipynb carries a copy of `build_workflow`, because a
notebook cannot import from a private repo; tests/test_repo.py keeps them equal.
"""


def build_workflow(image_name, grid=512, faces=20000, texture_size=2048, seed=42, prefix="asset"):
    """grid: 512 (draft, light) or 1024 (cascade, heavier)."""
    assert grid in (512, 1024), "grid must be 512 or 1024"
    g = {}

    def node(key, cls, **inputs):
        g[key] = {"class_type": cls, "inputs": inputs}
        return lambda slot=0: [key, slot]

    # models
    unet = node("unet", "UNETLoader", unet_name="trellis_2_int8_convrot.safetensors", weight_dtype="default")
    shape_vae = node("shape_vae", "VAELoader", vae_name="trellis_2_shape_vae_bf16.safetensors")
    tex_vae = node("tex_vae", "VAELoader", vae_name="trellis_2_texture_vae_bf16.safetensors")
    dino = node("dino", "CLIPVisionLoader", clip_name="dino_v3_vit_l.safetensors")
    birefnet = node("birefnet", "LoadBackgroundRemovalModel", bg_removal_name="birefnet.safetensors")

    # picture -> conditioning
    image = node("image", "LoadImage", image=image_name)
    mask = node("mask", "RemoveBackground", bg_removal_model=birefnet(), image=image())
    crop = node("crop", "ImageCropToMask", images=image(), masks=mask(), width=1024, height=1024,
                pad_factor=1.0, grow_mask=0, background="#000000")
    cond = node("cond", "Trellis2Conditioning", clip_vision_model=dino(), image=crop())

    # guidance settings from the official template
    s1 = node("structure_cfg", "CFGOverride", model=unet(), cfg=1.0, start_percent=0.667, end_percent=1.0)
    s2 = node("structure_rescale", "RescaleCFG", model=s1(), multiplier=0.7)
    structure_model = node("structure_model", "ModelSamplingSD3", model=s2(), shift=5.0)
    h1 = node("shape_cfg", "CFGOverride", model=unet(), cfg=1.0, start_percent=0.769, end_percent=1.0)
    shape_model = node("shape_model", "RescaleCFG", model=h1(), multiplier=0.5)

    def sample(key, model, pos, neg, latent, steps, cfg, scheduler, seed_offset=0):
        return node(key, "KSampler", model=model, positive=pos, negative=neg, latent_image=latent,
                    seed=seed + seed_offset, steps=steps, cfg=cfg, sampler_name="euler",
                    scheduler=scheduler, denoise=1.0)

    # 1. rough structure
    empty = node("empty", "EmptyTrellis2LatentStructure", batch_size=1)
    structure = sample("structure", structure_model(), cond(0), cond(1), empty(), 12, 7.5, "normal")
    voxel = node("voxel", "VaeDecodeStructureTrellis2", samples=structure(), vae=shape_vae(), resolution="32")

    # 2. detailed shape
    stage = node("shape_stage", "Trellis2ShapeStage", positive=cond(0), negative=cond(1), voxel=voxel())
    shape = sample("shape", shape_model(), stage(0), stage(1), stage(2), 20, 7.5, "normal")
    if grid > 512:
        stage = node("upsample", "Trellis2UpsampleStage", positive=stage(0), negative=stage(1),
                     shape_latent=shape(), vae=shape_vae(), target_resolution=grid)
        shape = sample("shape_hi", shape_model(), stage(0), stage(1), stage(2), 12, 7.5, "simple")
    dense = node("dense", "VaeDecodeShapeTrellis", samples=shape(), vae=shape_vae())

    # 3. base colour, metallic, roughness
    tstage = node("texture_stage", "Trellis2TextureStage", positive=stage(0), negative=stage(1), shape_latent=shape())
    texture = sample("texture", unet(), tstage(0), tstage(1), tstage(2), 12, 1.0, "normal", 1)
    colors = node("colors", "VaeDecodeTextureTrellis", samples=texture(), vae=tex_vae(), shape_subdivides=dense(1))

    # 4. game-ready mesh: clean, reduce, unwrap
    remesh = node("remesh", "RemeshMesh", **{
        "mesh": dense(0), "resolution": 512, "sign_mode": "solid", "sign_mode.fill": 20.0, "sign_mode.qef": False,
        "band": 1.0, "project_back": 0.0, "fix_poles": False, "smooth_iters": 20,
        "drop_small_components": 0.01, "precluster_max_verts": 20000000})
    low = node("low", "DecimateMesh", mesh=remesh(), target_face_count=faces, placement_mode="midpoint")
    smooth = node("smooth", "MeshSmoothNormals", mesh=low(), crease_angle=180.0)
    uv = node("uv", "UnwrapMesh", mesh=smooth(), segmenter="pec", resolution=texture_size, padding=2, weld_distance=0.0002)

    # 5. bake maps and save
    pbr = node("pbr", "BakeTextureFromVoxel", mesh=uv(), voxel_colors=colors(), texture_size=texture_size, reference_mesh=dense(0))
    normal = node("normal", "BakeNormalMapFromMesh", low_poly=uv(), high_poly=remesh(), resolution=texture_size,
                  cage_distance=0.05, ignore_backfaces=True)
    ao = node("ao", "BakeAmbientOcclusion", low_poly=uv(), high_poly=remesh(), resolution=1024, samples=64,
              max_distance=0.71, strength=1.0, bias=0.01)
    final = node("final", "ApplyTextureToMesh", mesh=uv(), base_color=pbr(0), metallic=pbr(1), roughness=pbr(2),
                 occlusion=ao(), normal_map=normal())
    node("save_glb", "SaveGLB", mesh=final(), filename_prefix=f"3d/{prefix}")
    mask_image = node("mask_image", "MaskToImage", mask=mask())      # for matching the colors to the picture
    node("save_mask", "SaveImage", images=mask_image(), filename_prefix=f"3d/{prefix}_mask")
    for name, src in [("basecolor", pbr(0)), ("metallic", pbr(1)), ("roughness", pbr(2)), ("normal", normal()), ("ao", ao())]:
        node(f"save_{name}", "SaveImage", images=src, filename_prefix=f"3d/{prefix}_{name}")
    return g


def ready_picture(graph, picture):
    """Use a picture that is already cut out and cropped, so the background remover is not needed."""
    for key in ("mask", "crop", "birefnet", "mask_image", "save_mask"):
        del graph[key]
    graph["image"]["inputs"]["image"] = picture
    graph["cond"]["inputs"]["image"] = ["image", 0]
    return graph


def with_sides(graph, sides, fov=20.0):
    """Swap TRELLIS.2 for Pixal3D, which takes up to four matching sides. sides: {"front": file, "left": file, ...}"""
    ready_picture(graph, "")
    del graph["image"]
    graph["unet"]["inputs"]["unet_name"] = "pixal3d_multiview_int8_convrot.safetensors"
    graph["dino"]["inputs"]["clip_name"] = "dino_v3_L_naf_fp32.safetensors"
    graph["cond"] = {"class_type": "Pixal3DMultiViewConditioning", "inputs": {"clip_vision_model": ["dino", 0], "fov": fov}}
    for side, picture in sides.items():
        assert side in ("front", "left", "back", "right"), f"Pixal3D has no place for a {side} picture"
        graph[side] = {"class_type": "LoadImage", "inputs": {"image": picture}}
        graph["cond"]["inputs"][side] = [side, 0]
    return graph
