"""Build the graph and refresh the self-contained HTML from the same records."""

import base64
import csv
import json
import math
import struct
from pathlib import Path

import markdown
from rdflib import Graph, Literal
from rdflib.namespace import RDF, RDFS

from .ontology import CLASSES, DATA, REGION_PARENTS, H, blueprint
from .queries import export_catalogue

ROOT = Path(__file__).resolve().parents[1]
VIEWER_FILES = (
    "methodology.md",
    "ReadMe.md",
    "Requirements.md",
    "human_body/ontology.py",
    "human_body/populate.py",
    "human_body/queries.py",
)
# A vertex is stored as three signed 16-bit integers at 0.02 mm per unit.
VERTEX_BYTES = 6
FACE_BYTES   = 6   # A triangle uses three unsigned 16-bit indices.
UNITS_PER_MM = 50


def require(test, message):
    if not test:
        raise ValueError(message)


def numbers(value, size):
    values = list(map(float, value.split()))
    require(len(values) == size and all(map(math.isfinite, values)), value)
    return values


def add_literal(graph, node, key, value):
    graph.add((node, H[key], Literal(value, datatype=DATA[key][1])))


def add_vector(graph, node, keys, values):
    for key, value in zip(keys.split(), values, strict=True):
        add_literal(graph, node, key, value)


def add_regions(graph, rows):
    """Check that every region has a finite path to the same root."""
    regions = {row["id"]: row for row in rows if row["kind"] == "region"}
    require("R_HumanBody" in regions and not regions["R_HumanBody"]["directPartOf"], "Missing root")
    for key, row in regions.items():
        name = row["regionClass"]
        require(name in REGION_PARENTS and key == "R_" + name, key)
        node = H[key]
        graph.add((node, RDF.type, H[name]))
        graph.add((node, RDF.type, H.AnatomicalRegion))
        parent = row["directPartOf"]
        if parent:
            graph.add((node, H.directPartOf, H[parent]))
        seen = set()
        current = key
        while current != "R_HumanBody":
            require(current in regions and current not in seen, "Invalid region path for " + key)
            seen.add(current)
            current = regions[current]["directPartOf"]

    return regions


def add_geometry(graph, row, bone, surfaces):
    """Validate the binary surface before accepting any connection points."""
    key = row["id"]
    if not row["meshBase64"]:
        require(
            not any(row[k] for k in ("vertices", "sourceMesh", "positionXYZ", "quaternionXYZW")),
            key,
        )
        return

    pose = H[key + "_pose"]
    mesh = H[key + "_mesh"]

    graph.add((bone, H.hasPose, pose))
    graph.add((pose, RDF.type, H.Pose))
    add_vector(graph, pose, "xMm yMm zMm", numbers(row["positionXYZ"], 3))
    quaternion = numbers(row["quaternionXYZW"], 4)
    require(abs(math.hypot(*quaternion) - 1) < 1e-6, key)
    add_vector(graph, pose, "qX qY qZ qW", quaternion)

    vertex_count = int(row["vertices"])
    mesh_bytes   = base64.b64decode(row["meshBase64"], validate=True)
    offset       = vertex_count * VERTEX_BYTES
    require(0 < offset < len(mesh_bytes) and (len(mesh_bytes) - offset) % FACE_BYTES == 0, key)
    require(
        all(
            i < vertex_count
            for (i,) in struct.iter_unpack("<H", mesh_bytes[offset:])
        ),
        key,
    )
    surfaces[key] = set(struct.iter_unpack("<hhh", mesh_bytes[:offset]))

    graph.add((bone, H.hasMesh, mesh))
    graph.add((mesh, RDF.type, H.Mesh))
    add_literal(graph, mesh, "csvKey", key)
    add_literal(graph, mesh, "sourceMesh", row["sourceMesh"])
    add_literal(graph, mesh, "vertexCount", vertex_count)


def add_bones(graph, rows, regions):
    """Label every record and register the bones and their local geometry."""
    bones = {}
    surfaces = {}
    for row in rows:
        key = row["id"]
        require(row["kind"] in ("bone", "joint", "region") and row["name"], key)
        graph.add((H[key], RDFS.label, Literal(row["name"], lang="en")))
        if row["kind"] != "bone":
            continue
        bone = bones[key] = H[key]
        require(row["division"] in ("Axial", "Appendicular"), key)
        graph.add((H.reference, H.hasBone, bone))
        graph.add((bone, RDF.type, H.Bone))
        graph.add((bone, RDF.type, H[row["division"] + "Bone"]))
        for field in ("region", "side", "latin"):
            require(row[field], key)
            add_literal(graph, bone, "latinName" if field == "latin" else field, row[field])
        for region in row["memberOfRegion"].split("|"):
            require(region in regions, "Invalid region for " + key)
            require(
                not regions[region]["side"] or row["side"] in (regions[region]["side"], "Midline"),
                key,
            )
            graph.add((bone, H.memberOfRegion, H[region]))
        for field in ("anatomicalDescription", "functionalDescription"):
            value = row[field].strip()
            require(value and value.endswith("."), key + " " + field)
            graph.add((bone, H[field], Literal(value, lang="en")))
        add_geometry(graph, row, bone, surfaces)
    return bones, surfaces


def add_joints(graph, rows, bones, surfaces):
    """Each point must be a vertex of the bone that owns it."""
    for row in rows:
        if row["kind"] != "joint":
            continue
        key = row["id"]
        graph.add((H[key], RDF.type, H.Joint))
        require(row["boneA"] != row["boneB"], key)
        for end in "AB":
            bone_id = row["bone" + end]
            graph.add((H[key], H.connectsBone, bones[bone_id]))
            if row["local" + end]:
                coordinates = numbers(row["local" + end], 3)
                quantized = tuple(round(v * UNITS_PER_MM) for v in coordinates)
                require(
                    quantized in surfaces[bone_id]
                    and [i / UNITS_PER_MM for i in quantized] == coordinates,
                    key,
                )
                point = H[key + "_" + end]
                graph.add((H[key], H.hasPoint, point))
                graph.add((point, RDF.type, H.EstimatedPoint))
                graph.add((point, RDF.type, H.ConnectionPoint))
                graph.add((point, H.onBone, bones[bone_id]))
                add_vector(graph, point, "localXMm localYMm localZMm", coordinates)


def populate(rows):
    require(len({row["id"] for row in rows}) == len(rows), "Duplicate key")
    graph = blueprint()
    graph.add((H.reference, RDF.type, H.Skeleton))

    regions         = add_regions(graph, rows)
    bones, surfaces = add_bones(graph, rows, regions)
    add_joints(graph, rows, bones, surfaces)

    require(
        len(bones) == 206 and len(set(graph.subjects(RDF.type, H.AxialBone))) == 80,
        "Expected the reference inventory of 80 + 126",
    )
    return graph


def build():
    """Read the source, round-trip the graph, then refresh only the viewer snapshot."""
    with (ROOT / "source.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))

    graph  = populate(rows)
    ttl    = graph.serialize(format="turtle")
    parsed = Graph().parse(data=ttl, format="turtle")
    require(len(parsed) == len(graph), "Unexpected change in triple count")

    catalogue = export_catalogue(parsed)

    html = ROOT / "visualization.html"
    template = html.read_text(encoding="utf8")
    start = '<script id="snapshot" type="application/json">'
    before, rest = template.split(start, 1)
    after = rest.split("</script>", 1)[1]
    doc = (ROOT / "methodology.md").read_text(encoding="utf8")
    classes = {
        k: [str(graph.value(H[k], RDFS.subClassOf) or "—").split("#")[-1], v]
        for k, v in CLASSES.items()
    }
    files = {name: (ROOT / name).read_text(encoding="utf8") for name in VIEWER_FILES}

    data = dict(
        files    = files,
        classes  = classes,
        records  = rows,
        **catalogue,
        triples  = len(parsed),
        ttl      = ttl,
        schema   = blueprint().serialize(format="turtle"),
        document = markdown.markdown(doc, extensions=["tables"]),
    )
    snapshot = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    (ROOT / "human_body.ttl").write_text(ttl, encoding="utf8")
    html.write_text(before + start + snapshot + "</script>" + after, encoding="utf8")
    print(
        len(parsed), "triples. Query row counts:", [len(a["rows"]) for a in catalogue["questions"]]
    )


if __name__ == "__main__":
    build()
