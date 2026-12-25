"""Score a made prop against the real one.

    python tools/score_prop.py truth.glb made.glb [report.json]

Lines the two up first (size, position and turn do not cost points), then compares:
shape     how much of the real surface was made, and how much of what was made is real, at three strictness levels
surface   whether it faces the right way there: lumps and wobbles cost points even when the shape is nearly right
outline   how well the silhouettes from the front, the side and the top overlap
color     how far the base color is from the real one, where the shapes agree
material  the same for roughness and metal
It also says where the biggest missing and invented pieces are, because that is what to fix next. A whole lost carriage only
costs about 10 points, so read whole_piece_missing before the total.
The 0 to 100 total uses weights we chose: shape 35, surface 15, outline 20, color 20, material 10. They have not been
checked against a person's eye yet, so use the total to compare two tries at the SAME prop, and always look as well.
"""
import json, sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy.ndimage import label
from scipy.spatial import cKDTree

NEAR = (.005, .01, .02)          # a point counts as right within 0.5%, 1% and 2% of the prop's diagonal; shape is the average of the three
WEIGHTS = dict(shape=35, surface=15, outline=20, color=20, material=10)


def to_lab(c):
    c = np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
    xyz = c @ np.array([[.4339, .2126, .0177], [.3762, .7152, .1095], [.1899, .0722, .8728]]); f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def look_up(image, uv, mode):
    a = np.asarray(image.convert(mode), dtype=np.float32) / 255; h, w = a.shape[:2]
    return a[np.floor((1 - uv[:, 1]) % 1 * h).astype(int).clip(0, h - 1), np.floor(uv[:, 0] % 1 * w).astype(int).clip(0, w - 1)]


def load(path, count, seed=0):
    """Points spread evenly over the surface, with color, roughness and metal, and facing, plus all triangles."""
    scene = trimesh.load(path, force='scene'); parts = [g for g in scene.dump() if isinstance(g, trimesh.Trimesh) and len(g.faces)]
    area = np.array([g.area for g in parts]); P, C, M, N, T = [], [], [], [], []
    for g, n in zip(parts, np.maximum((count * area / area.sum()).astype(int), 1)):
        p, face = trimesh.sample.sample_surface(g, n, seed=seed); P.append(p); N.append(g.face_normals[face]); T.append(g.triangles); mat = getattr(g.visual, 'material', None); uv = getattr(g.visual, 'uv', None)
        base = getattr(mat, 'baseColorFactor', None); base = np.ones(3) if base is None else np.asarray(base, float)[:3] / (255 if np.max(base) > 1 else 1)
        rough = 1. if getattr(mat, 'roughnessFactor', None) is None else mat.roughnessFactor; metal = 1. if getattr(mat, 'metallicFactor', None) is None else mat.metallicFactor
        col = np.tile(base, (n, 1)); rm = np.tile([rough, metal], (n, 1)).astype(float)
        if uv is not None:
            t = trimesh.triangles.points_to_barycentric(g.triangles[face], p); at = (np.asarray(uv)[g.faces[face]] * t[..., None]).sum(1)
            if getattr(mat, 'baseColorTexture', None) is not None: col = look_up(mat.baseColorTexture, at, 'RGB') * base
            if getattr(mat, 'metallicRoughnessTexture', None) is not None: rm = look_up(mat.metallicRoughnessTexture, at, 'RGB')[:, 1:] * [rough, metal]
        C.append(col); M.append(rm)
    return tuple(np.concatenate(x) for x in (P, C, M, N, T))


def turn(deg):
    a = np.radians(deg); return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])     # glTF: y is up


def fit(src, dst):
    """Best size, turn and move from matched points (Umeyama)."""
    a, b = src.mean(0), dst.mean(0); s, d = src - a, dst - b; U, D, V = np.linalg.svd(d.T @ s / len(s)); S = np.eye(3); S[2, 2] = np.sign(np.linalg.det(U @ V))
    R = U @ S @ V; k = np.trace(np.diag(D) @ S) / (s ** 2).sum(1).mean(); return k, R, b - k * R @ a


def line_up(real, made, real_color, made_color):
    """Try every turn around the up axis and a few sizes, then refine the best ones. Color settles it when a prop looks the same
    from several sides. Only upright props are handled."""
    rng = np.random.default_rng(1); ia, ib = rng.choice(len(real), 4000), rng.choice(len(made), 4000); a, b = real[ia], made[ib]; ca, cb = to_lab(real_color[ia]), to_lab(made_color[ib]); tree = cKDTree(a); tries = []
    ext = lambda p: np.ptp(p, 0); mid = lambda p: (p.max(0) + p.min(0)) / 2; diag = np.linalg.norm(ext(real))
    both = lambda q: np.minimum(tree.query(q)[0], .1 * diag).mean() + np.minimum(cKDTree(q).query(a)[0], .1 * diag).mean()
    for deg in range(0, 360, 10):
        r = made @ turn(deg).T; rb = b @ turn(deg).T
        for k in {round(float(x), 6) for x in (diag / np.linalg.norm(ext(r)), *(ext(real) / ext(r)))}:
            q = (rb - mid(r)) * k + mid(real); tries.append((both(q), k, turn(deg), mid(real) - k * mid(r)))
    best = None
    for cost, k, R, t in sorted(tries, key=lambda x: x[0])[:10]:
        for step in range(40):
            q = k * b @ R.T + t; d, i = tree.query(q); d2, j = cKDTree(q).query(a); keep, keep2 = d <= np.quantile(d, .85), d2 <= np.quantile(d2, .85)
            k, R, t = fit(np.concatenate([b[keep], b[j[keep2]]]), np.concatenate([a[i[keep]], a[keep2]]))
        q = k * b @ R.T + t; cost = both(q) * (1 + np.median(np.linalg.norm(ca - cb[cKDTree(q).query(a)[1]], axis=1)) / 100)
        if best is None or cost < best[0]: best = (cost, k, R, t)
    return best[1:]


def outline(tris, axes, low, high, size=320):
    im = Image.new('1', (size, size)); draw = ImageDraw.Draw(im); xy = (tris[:, :, axes] - low[axes]) / (high - low).max() * (size - 21) + 10
    for t in xy: draw.polygon([tuple(p) for p in t], fill=1)
    return np.asarray(im)


def places(points, bad, low, high, k=3):
    """The biggest clumps of wrong surface, in words."""
    if not bad.any(): return []
    cell = np.linalg.norm(high - low) / 24; ij = ((points - low) / cell).astype(int).clip(0); grid = np.zeros(ij.max(0) + 1, int); np.add.at(grid, tuple(ij[bad].T), 1)
    names, n = label(grid > 0, np.ones((3, 3, 3))); which = names[tuple(ij[bad].T)]; out = []
    for c in np.argsort(-np.bincount(which, minlength=n + 1)[1:])[:k] + 1:
        p = points[bad][which == c]; share = len(p) / len(points); m = (p.mean(0) - low) / np.maximum(high - low, 1e-9)
        if share < .01: continue
        w = lambda v, a, b, mid: a if v < .36 else b if v > .64 else mid
        out.append(dict(share_of_surface=round(share, 3), where=', '.join(x for x in (w(m[1], 'low', 'high', 'middle height'), w(m[2], 'back', 'front', ''), w(m[0], 'left', 'right', '')) if x)))
    return out


def compare(P, N, p, n, diag):
    to_made, near = cKDTree(p).query(P); to_real, back = cKDTree(P).query(p); f = []
    for limit in NEAR: r, q = (to_made < limit * diag).mean(), (to_real < limit * diag).mean(); f.append(2 * r * q / max(r + q, 1e-9))
    facing = np.concatenate([np.abs((N * n[near]).sum(1)) * (to_made < NEAR[-1] * diag), np.abs((n * N[back]).sum(1)) * (to_real < NEAR[-1] * diag)])
    return np.array(f), float((facing > .9).mean()), to_made, near, to_real


def score(truth, made, points=80000):
    P, C, M, N, T = load(truth, points); p, c, m, n, t = load(made, points, 1); low, high = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); diag = np.linalg.norm(high - low)
    k, R, move = line_up(P, p, C, c); p = k * p @ R.T + move; n = n @ R.T; t = k * t @ R.T + move
    twin = load(truth, points, 2); best_f, best_facing = compare(P, N, twin[0], twin[3], diag)[:2]          # what a perfect copy would get
    f, facing, to_made, near, to_real = compare(P, N, p, n, diag); f = np.minimum(f / best_f, 1); facing = min(facing / best_facing, 1); found, true = to_made < NEAR[-1] * diag, to_real < NEAR[-1] * diag; recall = found.mean()
    lo, hi = np.minimum(low, t.reshape(-1, 3).min(0)), np.maximum(high, t.reshape(-1, 3).max(0)); iou = {}
    for side, axes in dict(front=[0, 1], side=[2, 1], top=[0, 2]).items(): A, B = outline(T, axes, lo, hi), outline(t, axes, lo, hi); iou[side] = round(float((A & B).sum() / max((A | B).sum(), 1)), 3)
    dE = np.linalg.norm(to_lab(C[found]) - to_lab(c[near[found]]), axis=1) if found.any() else np.array([100.]); mat = np.abs(M[found] - m[near[found]]).mean(0) if found.any() else np.ones(2)
    marks = dict(shape=f.mean(), surface=facing, outline=np.mean(list(iou.values())), color=np.clip(1 - np.median(dE) / 40, 0, 1) * recall, material=np.clip(1 - mat.mean() * 2, 0, 1) * recall)
    return dict(total=round(float(sum(WEIGHTS[x] * v for x, v in marks.items())), 1), marks={x: round(float(v), 3) for x, v in marks.items()},
                shape_at={f'{x:.1%}': round(float(v), 3) for x, v in zip(NEAR, f)}, real_surface_made=round(float(recall), 3), made_surface_real=round(float(true.mean()), 3), average_gap_pct=round(float((to_made.mean() + to_real.mean()) / 2 / diag * 100), 2),
                outline=iou, color_error=round(float(np.median(dE)), 1), roughness_error=round(float(mat[0]), 3), metal_error=round(float(mat[1]), 3), whole_piece_missing=any(x['share_of_surface'] >= .05 for x in places(P, ~found, low, high)), missing=places(P, ~found, low, high), invented=places(p, ~true, lo, hi),
                triangles=dict(real=len(T), made=len(t)), fit=dict(size=float(k), turn=R.tolist(), move=move.tolist()))


def draw(path, fit=None, size=420, points=700000, angle=-35, tilt=18):
    """A quick picture of a model from one angle. With the fit from its score, it lands exactly where the real one is."""
    p, c, _, n, _ = load(path, points)
    if fit: R = np.array(fit['turn']); p = fit['size'] * p @ R.T + np.array(fit['move']); n = n @ R.T
    a, e = np.radians(-angle), np.radians(tilt); view = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]]) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    return p @ view.T, n @ view.T, c, size


def picture(shot, mid=None, reach=None):
    p, n, c, size = shot; mid = (p.max(0) + p.min(0)) / 2 if mid is None else mid; reach = np.linalg.norm(p - mid, axis=1).max() if reach is None else reach
    sun = np.array([.4, .6, .7]); light = .35 + .75 * np.abs(n @ (sun / np.linalg.norm(sun))); q = (p - mid) / reach * size * .48; order = np.argsort(q[:, 2]); im = np.ones((size, size, 3))
    row, col = (size / 2 - q[order, 1]).astype(int).clip(0, size - 1), (size / 2 + q[order, 0]).astype(int).clip(0, size - 1); im[row, col] = np.clip(c[order] * light[order, None], 0, 1)
    return Image.fromarray((im * 255).astype(np.uint8)), mid, reach


if __name__ == '__main__':
    report = score(sys.argv[1], sys.argv[2]); text = json.dumps(report, indent=1); print(text)
    if len(sys.argv) > 3: Path(sys.argv[3]).write_text(text)
