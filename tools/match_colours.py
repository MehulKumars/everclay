"""Match a model's base color to the picture it was made from. Needs numpy, scipy, pillow and trimesh; no GPU.

    python tools/match_colours.py model.glb picture.png fixed.glb

TRELLIS.2 often paints props too dark (github.com/microsoft/TRELLIS.2/issues/43). This finds the angle the picture
was taken from, compares the same spots on the model and in the picture, and scales each group of colors to fit.
If the outlines do not line up, or the colors would not get closer, the model is left as it was.
notebooks/01_image_to_3d.ipynb carries a copy of everything above the last block, because it runs without this repo.
"""
import io, json, struct
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageOps
from scipy.cluster.vq import kmeans2
from scipy.ndimage import binary_erosion, gaussian_filter
from scipy.optimize import minimize

MIN_MATCH = 0.955       # the nine test props scored 0.97 to 1.22 with their own picture; 43 of 45 wrong pictures scored less than this


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)

def to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)

def to_lab(c):
    """CIELAB, where equal distances look about equally different."""
    xyz = to_linear(np.clip(c, 0, 1)) @ np.array([[0.4339, 0.2126, 0.0177], [0.3762, 0.7152, 0.1095], [0.1899, 0.0722, 0.8728]])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def read_glb(path):
    data = Path(path).read_bytes()
    size = struct.unpack("<I", data[12:16])[0]
    info, blob = json.loads(data[20:20 + size]), data[28 + size:]
    texture = info["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    image = info["images"][info["textures"][texture]["source"]]
    parts = [blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in info["bufferViews"]]
    return info, parts, image, Image.open(io.BytesIO(parts[image["bufferView"]])).convert("RGB")

def write_glb(path, info, parts, image, picture):
    png = io.BytesIO(); picture.save(png, "PNG")
    parts[image["bufferView"]], image["mimeType"] = png.getvalue(), "image/png"
    blob = b""
    for view, part in zip(info["bufferViews"], parts):
        view["byteOffset"], view["byteLength"] = len(blob), len(part)
        blob += part + b"\0" * (-len(part) % 4)
    info["buffers"][0]["byteLength"] = len(blob)
    text = json.dumps(info, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text
                           + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def surface(glb, texture, count=900_000):
    """Random points on the model: position, normal and base color."""
    mesh = trimesh.load(glb, force="mesh")
    p, face = trimesh.sample.sample_surface(mesh, count, seed=1)
    corner = mesh.faces[face]
    bary = trimesh.triangles.points_to_barycentric(mesh.triangles[face], p)[..., None]
    uv, normal = (bary * mesh.visual.uv[corner]).sum(1), (bary * mesh.vertex_normals[corner]).sum(1)
    skin = np.asarray(texture) / 255
    h, w = skin.shape[:2]
    color = skin[((1 - uv[:, 1]) * h).astype(int).clip(0, h - 1), (uv[:, 0] * w).astype(int).clip(0, w - 1)]
    p = p - mesh.bounds.mean(0)
    return p / np.linalg.norm(p, axis=1).max(), normal, color

def load_picture(path, mask_path, size):
    """The picture on a white square, and where the object is: from the mask, the transparency, or a plain background."""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    white = Image.new("RGBA", im.size, "white"); white.alpha_composite(im)
    alpha, rgb = im.getchannel("A"), white.convert("RGB")
    if mask_path:
        alpha = Image.open(mask_path).convert("L").resize(im.size)
    elif alpha.getextrema()[0] > 250:
        a = np.asarray(rgb) / 255.0
        edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
        alpha = Image.fromarray(((np.abs(a - np.median(edge, 0)).max(-1) > 0.12) * 255).astype(np.uint8))
    scale = size / max(im.size)
    small = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
    at = ((size - small[0]) // 2, (size - small[1]) // 2)
    square, mask = Image.new("RGB", (size, size), "white"), Image.new("L", (size, size))
    square.paste(rgb.resize(small, Image.LANCZOS), at); mask.paste(alpha.resize(small, Image.BOX), at)
    return np.asarray(square) / 255.0, np.asarray(mask) > 127


def project(p, az, el, roll, fov):
    ca, sa, ce, se, cr, sr = np.cos(az), np.sin(az), np.cos(el), np.sin(el), np.cos(roll), np.sin(roll)
    x, z = p[:, 0] * ca - p[:, 2] * sa, p[:, 0] * sa + p[:, 2] * ca
    y, z = p[:, 1] * ce - z * se, p[:, 1] * se + z * ce
    far = 1 / np.sin(fov / 2)
    x, y = x * far / (far - z), y * far / (far - z)
    return np.stack([x * cr - y * sr, -(x * sr + y * cr)], 1), z

def splat(q, z, size):
    """Draw the points; returns the outline and, for each pixel, the nearest point."""
    ij = np.floor(q).astype(int)
    order = np.flatnonzero(((ij >= 0) & (ij < size)).all(1))
    order = order[np.argsort(z[order])]
    nearest = np.full((size, size), -1)
    nearest[ij[order, 1], ij[order, 0]] = order
    return nearest >= 0, nearest

def blur(image, mask, sigma):
    weight = np.maximum(gaussian_filter(mask.astype(float), sigma), 1e-6)[..., None]
    return gaussian_filter(np.where(mask[..., None], image, 0), (sigma, sigma, 0)) / weight

def overlap(a, b):
    return np.minimum(a, b).sum() / max(np.maximum(a, b).sum(), 1e-6)

def pose_score(p, color, picture, mask, soft_mask, pose, scale, shift):
    """Outline overlap, plus how well light, dark and hue sit in the same places (tells front from back)."""
    size = len(mask); sigma = 1.5 * size / 128
    q, z = project(p, *pose)
    outline, nearest = splat(q * scale + shift, z, size)
    both = outline & mask
    if both.sum() < 50:
        return 0.0
    score = overlap(gaussian_filter(outline.astype(float), sigma).clip(0, 0.5), soft_mask)
    ours, theirs = blur(color[nearest], outline, sigma)[both], blur(picture, mask, sigma)[both]
    for axis, weight in (((0.33, 0.33, 0.33), 0.163), ((1, -1, 0), 0.093), ((0.5, 0.5, -1), 0.093)):
        u, v = ours @ axis, theirs @ axis
        u, v = u - u.mean(), v - v.mean()
        score += weight * (u * v).mean() / np.sqrt((u * u).mean() * (v * v).mean() + 1e-4)
    return score

def find_camera(p, color, path, mask_path):
    """Try 360 angles on a small picture, then polish the best three on a bigger one."""
    def prepare(size, count):
        picture, mask = load_picture(path, mask_path, size)
        return p[:count], color[:count], picture, mask, gaussian_filter(mask.astype(float), 1.5 * size / 128).clip(0, 0.5)
    small, big = prepare(96, 25_000), prepare(192, 80_000)
    if small[3].sum() < 50:
        raise ValueError("no object found in the picture")
    y, x = np.nonzero(small[3])
    lo, hi = np.array([x.min(), y.min()]), np.array([x.max(), y.max()]) + 1.0
    tries = []
    for fov in np.radians([20, 40]):
        for el in np.radians([-5, 5, 15, 25, 40]):
            for az in np.radians(np.arange(0, 360, 10)):
                q, _ = project(small[0], az, el, 0, fov)
                scale = np.sqrt(np.prod(hi - lo) / np.prod(np.ptp(q, 0)))
                shift = (lo + hi) / 2 - scale * (q.min(0) + q.max(0)) / 2
                tries.append((pose_score(*small, (az, el, 0, fov), scale, shift), az, el, 0, fov, np.log(scale * 2), *(shift * 2)))
    tries.sort(reverse=True)
    starts = []
    for t in tries:
        if len(starts) < 3 and all(np.cos(t[1] - s[1]) < 0.95 for s in starts):
            starts.append(t)
    unpack = lambda v: ((v[0], v[1], v[2], np.clip(v[3], 0.05, 1.4)), np.exp(v[4]), v[5:])
    step, best = np.array([0.1, 0.1, 0.03, 0.12, 0.05, 4, 4]), None
    for start in starts:
        origin, v = np.array(start[1:]), np.zeros(7)
        for _ in range(2):
            found = minimize(lambda v: -pose_score(*big, *unpack(origin + v * step)), v, method="Nelder-Mead",
                             options=dict(maxfev=260, initial_simplex=np.vstack([v, v + np.eye(7)])))
            v = found.x
        if best is None or found.fun < best[0]:
            best = found.fun, unpack(origin + v * step)
    return (-best[0], *best[1])                                # score, pose, then scale and shift for a 192-pixel picture


def learn_colors(ours, theirs, groups=16, reach=9.0, floor=0.004):
    """Group the model's colors and find how much brighter or darker each group is in the picture, per channel.
    Scaling keeps black black and keeps the grain, which shifting the colors does not."""
    lab = to_lab(ours)
    centre, member = kmeans2(lab, groups, seed=2, minit="++")
    centre = centre[np.bincount(member, minlength=groups) >= max(30, 0.002 * len(ours))]
    member = ((lab[:, None] - centre) ** 2).sum(-1).argmin(1)
    share = np.bincount(member, minlength=len(centre)) / len(ours)
    change = np.log(to_linear(theirs) + floor) - np.log(to_linear(ours) + floor)
    gain = np.array([np.median(change[member == i], 0) if share[i] else np.zeros(3) for i in range(len(centre))])
    typical = (gain * np.sqrt(share)[:, None]).sum(0).mean() / np.sqrt(share).sum()
    trust = (share / (share + 0.004))[:, None]                 # small groups lean on the typical change
    gain = (trust * gain + (1 - trust) * typical).clip(-0.7, 2.2)

    def apply(color):
        result = np.empty_like(color)
        for i in range(0, len(color), 200_000):
            c = color[i:i + 200_000]
            d = ((to_lab(c)[:, None] - centre) ** 2).sum(-1)
            w = np.exp(-(d - d.min(1, keepdims=True)) / (2 * reach ** 2)) * np.sqrt(share)
            g = (w / w.sum(1, keepdims=True)) @ gain
            result[i:i + 200_000] = to_srgb(np.maximum((to_linear(c) + floor) * np.exp(g) - floor * np.exp(g.mean(1, keepdims=True)), 0))
        return result.clip(0, 1)
    return apply


def match_colours(glb, picture, output, mask=None, size=384):
    """Writes `output` only if the colors got closer. Returns the numbers and the new base color (or None)."""
    info, parts, image, texture = read_glb(glb)
    p, normal, color = surface(glb, texture)
    score, pose, scale, shift = find_camera(p, color, picture, mask)
    target, object_mask = load_picture(picture, mask, size)
    q, z = project(p, *pose)
    outline, nearest = splat(q * scale * size / 192 + np.asarray(shift) * size / 192, z, size)
    report = dict(outline_match=round(float(overlap(outline, object_mask)), 3), colour_error_before="", colour_error_after="", colours="kept: could not line up")
    facing = project(normal, *pose[:3], 1e-3)[1][nearest] > 0.2
    same = binary_erosion(outline, iterations=3) & object_mask & facing
    if score < MIN_MATCH or same.sum() < 500:
        return report, None

    ours, theirs = blur(color[nearest], outline, 2.0)[same], blur(target, outline & object_mask, 2.0)[same]
    y, x = np.nonzero(same)
    half = (y // 32 + x // 32) % 2                             # learn on half of the squares, check on the other half
    error = lambda a, b: np.linalg.norm(to_lab(a) - to_lab(b), axis=1)
    before = np.median(error(ours, theirs))
    after = np.median(np.concatenate([error(learn_colors(ours[half == h], theirs[half == h])(ours[half != h]), theirs[half != h]) for h in (0, 1)]))
    report.update(colour_error_before=round(float(before), 1), colour_error_after=round(float(after), 1), colours="kept: already close")
    if after > 0.95 * before:
        return report, None

    pixels = np.asarray(texture)
    unique, where = np.unique(pixels.reshape(-1, 3), axis=0, return_inverse=True)
    fixed = (learn_colors(ours, theirs)(unique / 255.0) * 255 + 0.5).astype(np.uint8)[where.reshape(-1)].reshape(pixels.shape)
    fixed = Image.fromarray(fixed)
    write_glb(output, info, parts, image, fixed)
    report["colours"] = "matched"
    return report, fixed


if __name__ == "__main__":
    import sys
    if len(sys.argv) not in (4, 5):
        raise SystemExit("python tools/match_colours.py model.glb picture.png fixed.glb [mask.png]")
    print(match_colours(*sys.argv[1:4], mask=(sys.argv[4:] or [None])[0])[0])
