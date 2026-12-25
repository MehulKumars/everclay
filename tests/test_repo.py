"""Offline checks: python tests/test_repo.py   (add --write to regenerate workflows/)"""
import ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from trellis_workflow import build_workflow


def cells(name):
    nb = json.loads((ROOT / "notebooks" / name).read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def main():
    # every notebook cell is valid Python (notebook % commands aside)
    for nb in (ROOT / "notebooks").glob("*.ipynb"):
        for src in cells(nb.name):
            ast.parse(re.sub(r"^%.*$", "", src, flags=re.M))

    # the notebook's copy of build_workflow gives the same graph as the module
    copy = {}
    exec(next(s for s in cells("01_image_to_3d.ipynb") if s.startswith("def build_workflow")), copy)
    for grid in (512, 1024):
        graph = build_workflow("input.png", grid)
        assert copy["build_workflow"]("input.png", grid) == graph, "notebook 01 and trellis_workflow.py differ"
        for key, node in graph.items():                       # every link points at a real node
            for value in node["inputs"].values():
                if isinstance(value, list):
                    assert value[0] in graph, f"{key} links to missing node {value[0]}"
        path = ROOT / "workflows" / f"trellis2_{grid}.api.json"
        if "--write" in sys.argv:
            path.write_text(json.dumps(graph, indent=1) + "\n")
        assert json.loads(path.read_text()) == graph, f"{path.name} is out of date: run with --write"

    # the notebook's copy of the color matching is the same as the tool
    tool = (ROOT / "tools" / "match_colours.py").read_text(encoding="utf-8")
    body = tool.split('\n"""\n', 1)[1].split('\n\nif __name__ == "__main__":')[0].rstrip()
    assert body in cells("01_image_to_3d.ipynb"), "notebook 01 and tools/match_colours.py differ"

    # every blueprint only uses materials it defines, and says what must be true
    for path in (ROOT / "blueprints").glob("*.json"):
        plan = json.loads(path.read_text(encoding="utf-8"))
        assert plan["must_have"]["count"] and plan["must_have"]["max_triangles"], f"{path.name}: must_have is incomplete"
        for group in plan["groups"]:
            for copy_ in group.get("copies", [{}]):
                for part in group["parts"]:
                    name = copy_.get(part["material"], part["material"])
                    assert name in plan["materials"], f"{path.name}: unknown material {name}"

    # links between the docs work
    for doc in ROOT.rglob("*.md"):
        if "node_modules" in doc.parts:
            continue
        for link in re.findall(r"\]\((?!https?:)([^)#]+)\)", doc.read_text(encoding="utf-8")):
            assert (doc.parent / link).exists(), f"{doc.name}: broken link {link}"
    print("All checks passed")


main()
