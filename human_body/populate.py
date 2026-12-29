"""Build the graph and refresh the self-contained HTML from the same records."""

import base64
import csv
import json
import math
import struct
from itertools import pairwise
from pathlib import Path

import markdown
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import RDF, RDFS

from .ontology import CLASSES, DATA, REGION_PARENTS, VERSION, H, blueprint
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
        require(row["kind"] in ("bone", "muscleEntry", "movement", "policy", "loadcase", "hinge", "skin", "muscle", "ligament", "joint", "region", "complex", "profile", "benchmark") and row["name"], key)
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


def reference_point(bone, local):
    """Apply the same normalized XYZW quaternion and translation as the viewer."""
    values = numbers(bone["quaternionXYZW"], 4)
    x, y, z, w = (v / math.hypot(*values) for v in values)
    a, b, c = local
    tx = 2 * (y*c - z*b)
    ty = 2 * (z*a - x*c)
    tz = 2 * (x*b - y*a)
    rotated = (a + w*tx + y*tz - z*ty,
               b + w*ty + z*tx - x*tz,
               c + w*tz + x*ty - y*tx)
    return [round(t + v, 6) for t, v in zip(numbers(bone["positionXYZ"], 3), rotated)]


def add_joint_layer(graph, rows):
    """Keep anatomy, measured geometry and motion evidence separate."""
    indexed = {row["id"]: row for row in rows}
    groups  = {row["id"]: row for row in rows if row["kind"] == "complex"}
    sources = {
        "Reviewed":  "Checked against a cited general anatomical source.",
        "Estimated": "Nearest sampled vertex pair from the reference meshes.",
        "Unknown":   "No reviewed value is recorded for this claim.",
    }

    for status, meaning in sources.items():
        graph.add((H[status], RDF.type, H.EvidenceStatus))
        graph.add((H[status], RDFS.comment, Literal(meaning, lang="en")))

    for row in rows:
        kind = row["kind"]
        node = H[row["id"]]
        source = row["sourceURL"]
        if source:
            require(source.startswith("https://"), row["id"])
            graph.add((node, RDFS.seeAlso, URIRef(source)))

        if kind == "complex":
            graph.add((node, RDF.type, H.JointComplex))
            graph.add((H.reference, H.hasComplex, node))
            if row["functionalDescription"]:
                graph.add((node, RDFS.comment, Literal(row["functionalDescription"], lang="en")))

        if kind == "benchmark":
            require(source and row["cohort"] and row["benchmark"], row["id"])
            require(math.isfinite(float(row["degrees"])), row["id"])
            graph.add((node, RDF.type, H.MotionBenchmark))
            add_literal(graph, node, "cohort", row["cohort"])
            add_literal(graph, node, "movement", row["motion"])
            add_literal(graph, node, "meanDegrees", row["degrees"])
            for key, group in groups.items():
                if group["benchmark"] == row["benchmark"]:
                    graph.add((H[key], H.hasBenchmark, node))

        if kind == "profile":
            require(row["review"] in ("Unknown", "Reviewed"), row["id"])
            require(bool(row["motion"]) == bool(source) == (row["review"] == "Reviewed"), row["id"])
            graph.add((node, RDF.type, H.MotionConstraint))
            graph.add((node, H.motionEvidence, H[row["review"]]))
            add_literal(graph, node, "motionFamily", row["mode"])
            for motion in filter(None, row["motion"].split("|")):
                add_literal(graph, node, "principalMotion", motion)

        if kind != "joint":
            continue

        key     = row["id"]
        group   = row["complexID"]
        profile = row["motionID"]
        require(group in groups and indexed.get(profile, {}).get("kind") == "profile", key)
        require(row["review"] in ("Unknown", "Reviewed"), key)
        require(bool(source) == (row["review"] == "Reviewed"), key)
        require(bool(row["localA"]) == bool(row["localB"]), key)
        placement = H.Estimated if row["localA"] else H.Unknown

        graph.add((H[group], H.hasComponent, node))
        graph.add((node, H.motionConstraint, H[profile]))
        graph.add((node, H.componentEvidence, H[row["review"]]))
        graph.add((node, H.placementEvidence, placement))
        graph.add((node, H.axisEvidence, H.Unknown))
        graph.add((node, H.limitEvidence, H.Unknown))

        for end in "AB":
            bone = indexed[row["bone" + end]]
            require(groups[group]["side"] in ("Midline", bone["side"]) or bone["side"] == "Midline", key)
            graph.add((H[group], H.participatingBone, H[bone["id"]]))
            if row["local" + end]:
                point = H[key + "_" + end]
                local = numbers(row["local" + end], 3)
                world = reference_point(bone, local)
                add_vector(graph, point, "referenceXMm referenceYMm referenceZMm",
                           [f"{value:.6f}" for value in world])
            if row["landmark" + end]:
                require(source, key)
                target = H[key + "_target" + end]
                graph.add((node, H.hasLandmarkTarget, target))
                graph.add((target, RDF.type, H.LandmarkTarget))
                graph.add((target, RDFS.label, Literal(row["landmark" + end], lang="en")))
                graph.add((target, H.targetBone, H[bone["id"]]))
                graph.add((target, H.landmarkPosition, H.Unknown))

    for key in groups:
        require((H[key], H.hasComponent, None) in graph, "Empty joint group " + key)


def crosses_triangle(start, end, a, b, c):
    """Möller–Trumbore test restricted to the open interior of the path segment."""
    def difference(p, q):
        return p[0] - q[0], p[1] - q[1], p[2] - q[2]

    def dot(p, q):
        return p[0]*q[0] + p[1]*q[1] + p[2]*q[2]

    def cross(p, q):
        return p[1]*q[2] - p[2]*q[1], p[2]*q[0] - p[0]*q[2], p[0]*q[1] - p[1]*q[0]

    direction = difference(end, start)
    edge1 = difference(b, a)
    edge2 = difference(c, a)
    normal = cross(direction, edge2)
    determinant = dot(edge1, normal)
    if abs(determinant) < 1e-10:
        return False
    offset = difference(start, a)
    u = dot(offset, normal) / determinant
    if not 0 <= u <= 1:
        return False
    perpendicular = cross(offset, edge1)
    v = dot(direction, perpendicular) / determinant
    if v < 0 or u + v > 1:
        return False
    fraction = dot(edge2, perpendicular) / determinant
    return 1e-5 < fraction < 1 - 1e-5


def verify_regional_routes(rows, routes):
    """Use the indexed faces, independently of the attachment vertex membership check."""
    for bone in rows:
        if bone["kind"] != "bone" or not bone["vertices"]:
            continue
        data = base64.b64decode(bone["meshBase64"])
        offset = int(bone["vertices"]) * VERTEX_BYTES
        points = [
            reference_point(bone, [v / UNITS_PER_MM for v in point])
            for point in struct.iter_unpack("<hhh", data[:offset])
        ]
        bounds = [(min(axis), max(axis)) for axis in zip(*points)]
        faces = list(struct.iter_unpack("<HHH", data[offset:]))
        for key, route in routes.items():
            for start, end in pairwise(route):
                if any(max(a, b) < low or min(a, b) > high
                       for a, b, (low, high) in zip(start, end, bounds)):
                    continue
                require(not any(crosses_triangle(start, end, points[i], points[j], points[k])
                                for i, j, k in faces), f"{key} crosses {bone['id']}")


def add_tissues(graph, rows, surfaces):
    """The first and last points are on meshes. Routing guides may be off the surface."""
    indexed = {row["id"]: row for row in rows}
    graph.add((H.Illustrative, RDF.type, H.EvidenceStatus))
    graph.add((H.Illustrative, RDFS.comment, Literal(
        "An author-selected geometric model with no subject-specific measurement.", lang="en"
    )))
    regional_routes = {}
    tissue_types = {"ligament": H.Ligament, "muscle": H.MusclePath}
    for row in rows:
        kind = row["kind"]
        if kind not in tissue_types:
            continue
        key = row["id"]
        tissue = H[key]
        require(row["review"] == "Illustrative" and row["sourceURL"].startswith("https://"), key)
        require(row["functionalDescription"] and 0 < float(row["radiusMm"]) < 50, key)
        graph.add((tissue, RDF.type, H.TissuePath))
        graph.add((tissue, RDF.type, tissue_types[kind]))
        graph.add((tissue, H.pathEvidence, H.Illustrative))
        add_literal(graph, tissue, "actionText", row["functionalDescription"])
        add_literal(graph, tissue, "displayRadiusMm", row["radiusMm"])
        regional = row["mode"] == "Regional"
        if regional:
            require(kind == "muscle" and not row["complexID"], key)
            graph.add((tissue, RDF.type, H.RegionalMusclePath))
        else:
            require(row["complexID"], key)
        for group in filter(None, row["complexID"].split("|")):
            require(indexed[group]["kind"] == "complex" and indexed[group]["side"] == row["side"], key)
            graph.add((tissue, H.spansGroup, H[group]))

        path = [(row["boneA"], row["localA"], row["landmarkA"])]
        for guide in filter(None, row["via"].split("|")):
            frame, offset = guide.split(" ", 1)
            path.append((frame, offset, ""))
        path.append((row["boneB"], row["localB"], row["landmarkB"]))
        positions = []
        for order, (frame, offset, label) in enumerate(path, 1):
            require(frame in surfaces, key)
            same_side = indexed[frame]["side"] == row["side"]
            require(same_side or (regional and indexed[frame]["side"] == "Midline"), key)
            local = numbers(offset, 3)
            endpoint = order in (1, len(path))
            if endpoint:
                vertex = tuple(round(v * UNITS_PER_MM) for v in local)
                require(label and vertex in surfaces[frame], key)
                require(local == [v / UNITS_PER_MM for v in vertex], key)
            point = H[f"{key}_P{order}"]
            graph.add((tissue, H.hasPathPoint, point))
            graph.add((point, RDF.type, H.PathPoint))
            graph.add((point, RDF.type, H.Attachment if endpoint else H.RoutingPoint))
            graph.add((point, H.pathFrame, H[frame]))
            graph.add((point, RDFS.label, Literal(label or "Path guide", lang="en")))
            add_literal(graph, point, "pathOrder", order)
            add_vector(graph, point, "pathLocalXMm pathLocalYMm pathLocalZMm", local)
            positions.append(reference_point(indexed[frame], local))
        if kind == "muscle":
            fraction = row["tendonFraction"]
            require(0 < float(fraction) < 1, key)
            tendon = H[key + "_terminal"]
            graph.add((tissue, H.terminalTendon, tendon))
            graph.add((tendon, RDF.type, H.TendonSegment))
            graph.add((tendon, H.tendonEndpoint, H[f"{key}_P{len(path)}"]))
            add_literal(graph, tendon, "terminalFraction", fraction)
        if regional:
            regional_routes[key] = positions
        lengths = [math.dist(a, b) for a, b in pairwise(positions)]
        require(min(lengths) > 0 and sum(lengths) < 1000, key)
        add_literal(graph, tissue, "pathLengthMm", round(sum(lengths), 3))

    verify_regional_routes(rows, regional_routes)


def skin_patches(payload, count):
    """Segment this reference surface by connectivity, independently of its frame assignments."""
    positions = list(struct.iter_unpack("<hhh", payload[:6 * count]))
    below = {i for i, (_, y, _) in enumerate(positions) if y < 220 * 20}
    neighbours = {i: set() for i in below}
    for face in struct.iter_unpack("<HHH", payload[9 * count:]):
        members = below.intersection(face)
        for i in members:
            neighbours[i].update(members)
    patches = {}
    while below:
        pending = [below.pop()]
        patch = set(pending)
        while pending:
            found = neighbours[pending.pop()] & below
            below.difference_update(found)
            patch.update(found)
            pending.extend(found)
        xs = [positions[i][0] for i in patch]
        name = "LeftArm" if min(xs) > 0 else "RightArm" if max(xs) < 0 else "Central"
        require(name not in patches, "Unexpected skin island")
        patches[name] = patch
    require(set(patches) == {"LeftArm", "RightArm", "Central"}, "Reference cut needs review")
    return patches


def verify_skin_patches(graph, node, payload, count):
    """Check all guides, including half-angle followers, against the independently cut patches."""
    bindings = list(struct.iter_unpack("BBB", payload[6 * count:9 * count]))
    for name, vertices in skin_patches(payload, count).items():
        patch = H["Patch_" + name]
        frames = {H[f"B{key:03}"] for i in vertices for key in bindings[i][:2] if key}
        if name != "Central":
            require(all(bindings[i][0] and bindings[i][1] or
                        (bindings[i][2] == 0 and bindings[i][1]) for i in vertices),
                    "Stationary binding on " + name)
            shoulder = H["H_" + name.removesuffix("Arm") + "Shoulder"]
            require(frames <= set(graph.objects(shoulder, H.drivesBone)), name)
        for side in ("Left", "Right"):
            for group in ("Shoulder", "Elbow", "Wrist", "Hip", "Knee", "Ankle"):
                guide = H["H_" + side + group]
                moving = set(graph.objects(guide, H.drivesBone)) | set(graph.objects(guide, H.halfAngleBone))
                require(moving, guide)
                expected = side + "Arm" if group in ("Shoulder", "Elbow", "Wrist") else "Central"
                require(bool(moving & frames) == (expected == name), f"{guide} affects wrong patch {name}")
        graph.add((node, H.hasSkinPatch, patch))
        graph.add((patch, RDF.type, H.SkinPatch))
        add_literal(graph, patch, "cutHeightMm", 220)
        add_literal(graph, patch, "patchVertices", len(vertices))
        for frame in sorted(frames):
            graph.add((patch, H.patchDriver, frame))


def add_cover(graph, rows, bones):
    """Validate a closed triangulation and the two frame weights per vertex."""
    cover, = (r for r in rows if r["kind"] == "skin")
    node = H[cover["id"]]
    require(cover["review"] == "Illustrative" and cover["memberOfRegion"] == "R_HumanBody", node)
    count = int(cover["vertices"])
    payload = base64.b64decode(cover["meshBase64"], validate=True)
    require(0 < count < 65536 and len(payload) > 9 * count, node)
    require((len(payload) - 9 * count) % FACE_BYTES == 0, node)
    graph.add((node, RDF.type, H.SkinEnvelope))
    graph.add((node, H.coversRegion, H.R_HumanBody))
    graph.add((node, H.coverEvidence, H.Illustrative))
    add_literal(graph, node, "shellSource", cover["sourceMesh"])
    add_literal(graph, node, "shellVertices", count)
    add_literal(graph, node, "shellTriangles", (len(payload) - 9 * count) // FACE_BYTES)
    drivers = set()
    for a, b, weight in struct.iter_unpack("BBB", payload[6 * count:9 * count]):
        require(weight <= 128 and (weight > 0 or a == 0), "Invalid skin weight")
        drivers.update([a, b])
    for key in sorted(drivers - {0}):
        bone = bones[f"B{key:03}"]
        require((bone, H.hasPose, None) in graph, bone)
        graph.add((node, H.skinDriver, bone))
    edges = set()
    used = set()
    for a, b, c in struct.iter_unpack("<HHH", payload[9 * count:]):
        require(max(a, b, c) < count and len({a, b, c}) == 3, "Invalid skin face")
        used.update([a, b, c])
        for edge in ((a, b), (b, c), (c, a)):
            require(edge not in edges, "Duplicate directed edge")
            edges.add(edge)
    require(len(used) == count and all((b, a) in edges for a, b in edges), "Open cover")
    verify_skin_patches(graph, node, payload, count)


def add_hinges(graph, rows):
    """Keep simulation assumptions separate from the unknown joint axes of the subject."""
    indexed = {row["id"]: row for row in rows}
    groups = set()
    for row in rows:
        if row["kind"] != "hinge":
            continue
        key = row["id"]
        guide = H[key]
        group = row["complexID"]
        require(group not in groups and group == "C_" + key[2:], key)
        groups.add(group)
        require(indexed[group]["kind"] == "complex" and indexed[group]["side"] == row["side"], key)
        require(row["review"] == "Illustrative" and 0 < float(row["degrees"]) < 180, key)
        pivot = numbers(row["positionXYZ"], 3)
        axis = numbers(row["axisXYZ"], 3)
        require(abs(math.hypot(*axis) - 1) < 1e-8, key)
        graph.add((guide, RDF.type, H.HingeGuide))
        graph.add((guide, H.guidesGroup, H[group]))
        graph.add((guide, H.guideEvidence, H.Illustrative))
        add_vector(graph, guide, "pivotXMm pivotYMm pivotZMm", pivot)
        add_vector(graph, guide, "axisX axisY axisZ", axis)
        add_literal(graph, guide, "demoMotion", row["motion"])
        add_literal(graph, guide, "excursionDeg", row["degrees"])
        moving = row["movingBones"].split("|")
        require(len(moving) == len(set(moving)) and row["follower"] not in moving, key)
        for bone in moving + list(filter(None, [row["follower"]])):
            require(indexed[bone]["side"] == row["side"] and (H[bone], H.hasPose, None) in graph, key)
            predicate = H.halfAngleBone if bone == row["follower"] else H.drivesBone
            graph.add((guide, predicate, H[bone]))
    require(groups == {r["complexID"] for r in rows if r["kind"] == "ligament"}, "Guide coverage")


def add_load_models(graph, rows):
    """These values are simulation inputs chosen for the demonstration."""
    policy, = (r for r in rows if r["kind"] == "policy")
    require(policy["id"] == "DemoPolicy" and policy["review"] == "Illustrative", "Force policy")
    graph.add((H.DemoPolicy, RDF.type, H.ForcePolicy))
    for name in ("gravity", "stiffness", "slackRatio", "strainCutoff", "muscleArea",
                 "ligamentArea", "tendonArea", "forceCeiling", "minimumLever"):
        value = float(policy[name])
        require(math.isfinite(value) and value > 0, name)
        add_literal(graph, H.DemoPolicy, name, value)
    require(float(policy["slackRatio"]) >= 1, "Negative slack allowance")
    guides = set(graph.subjects(RDF.type, H.HingeGuide))
    for row in rows:
        if row["kind"] != "loadcase":
            continue
        model, guide = H[row["id"]], H[row["motionID"]]
        require(guide in guides and row["review"] == "Illustrative", model)
        guides.remove(guide)
        graph.add((model, RDF.type, H.LoadModel))
        graph.add((model, H.usesPolicy, H.DemoPolicy))
        graph.add((model, H.loadGuide, guide))
        graph.add((model, H.loadEvidence, H.Illustrative))
        require(0 < float(row["massKg"]) < 100, model)
        add_literal(graph, model, "massKg", row["massKg"])
        for kind in ("center", "payload"):
            vector = numbers(row[kind + "Offset"], 3)
            require(0 < math.hypot(*vector) < 1500, model)
            keys = " ".join(kind + axis + "Mm" for axis in "XYZ")
            add_vector(graph, model, keys, vector)
    require(not guides, "Missing load model")


def rotated_offset(vector, axis, radians):
    """Rotate about the signed reference X axis used by this release's guides."""
    require(axis in (-1, 1), "Expected a signed X axis")
    x, y, z = vector
    sine, cosine = math.sin(axis * radians), math.cos(radians)
    return x, y * cosine - z * sine, y * sine + z * cosine


def path_at_angle(points, axis, radians):
    positions = [rotated_offset(offset, axis, scale * radians) for offset, scale in points]
    return sum(math.dist(a, b) for a, b in pairwise(positions))


def share_demand(estimates, remaining, policy):
    """Minimize squared effort with an equal force ceiling and nonnegative tensions."""
    ceiling = float(policy["forceCeiling"])
    usable = [e for e in estimates if e["muscle"] and e["leverMm"] * remaining > 0
              and abs(e["leverMm"]) >= float(policy["minimumLever"])]
    while usable:
        factor = 1000 * remaining / sum(e["leverMm"] ** 2 for e in usable)
        saturated = [e for e in usable if factor * e["leverMm"] > ceiling]
        if not saturated:
            for estimate in usable:
                estimate["tensionN"] = factor * estimate["leverMm"]
            return 0.0
        for estimate in saturated:
            estimate["tensionN"] = ceiling
            remaining -= ceiling * estimate["leverMm"] / 1000
            usable.remove(estimate)
    return remaining


def solve_sample(paths, guide, load, policy, payload, angle, alpha):
    """Independent sample calculation. Use central differences to check the viewer's derivatives."""
    axis, y_axis, z_axis = numbers(guide["axisXYZ"], 3)
    require(y_axis == z_axis == 0, "Library supports X-axis guides")
    inertia = gravity = 0.0
    for mass, field in ((float(load["massKg"]), "centerOffset"), (payload, "payloadOffset")):
        _, y, z = rotated_offset(numbers(load[field], 3), axis, angle)
        inertia += mass * (y*y + z*z) / 1e6
        gravity += mass * axis * z * float(policy["gravity"]) / 1000

    required = inertia * alpha - gravity
    remaining = required
    estimates = []
    step = 1e-5
    for key, muscle, points in paths:
        length = path_at_angle(points, axis, angle)
        lever = (path_at_angle(points, axis, angle-step) - path_at_angle(points, axis, angle+step)) / (2*step)
        result = {"key": key, "muscle": muscle, "leverMm": lever, "sampleLengthMm": length,
                      "estimateStatus": "Illustrative", "tensionN": 0.0}
        estimates.append(result)
        if not muscle:
            slack = path_at_angle(points, axis, 0) * float(policy["slackRatio"])
            extension = max(0, length-slack)
            if extension / slack > float(policy["strainCutoff"]):
                result["estimateStatus"] = "Outside spring range"
                del result["tensionN"]
            else:
                result["tensionN"] = extension * float(policy["stiffness"])
                remaining -= result["tensionN"] * lever / 1000

    residual = share_demand(estimates, remaining, policy)
    total = residual
    for result in estimates:
        if "tensionN" not in result:
            continue
        force = result["tensionN"]
        total += force * result["leverMm"] / 1000
        area = policy["muscleArea" if result["muscle"] else "ligamentArea"]
        result["stressMPa"] = force / float(area)
        if result["muscle"]:
            result["effortFraction"] = force / float(policy["forceCeiling"])
            result["tendonStressMPa"] = force / float(policy["tendonArea"])
            require(0 <= result["effortFraction"] <= 1, result["key"])
    require(abs(total-required) < 1e-7, "Unbalanced sample")
    return required, residual, estimates


def library_paths(graph, indexed, guide):
    """Derive paths from the populated graph so each sample retains its anatomical identities."""
    pivot = numbers(guide["positionXYZ"], 3)
    moving = set(guide["movingBones"].split("|"))
    paths = []
    for path in sorted(graph.subjects(H.spansGroup, H[guide["complexID"]])):
        def point_order(point):
            return int(graph.value(point, H.pathOrder))
        points = []
        for point in sorted(graph.objects(path, H.hasPathPoint), key=point_order):
            bone = str(graph.value(point, H.pathFrame)).split("#")[-1]
            local = [float(graph.value(point, H[f"pathLocal{axis}Mm"])) for axis in "XYZ"]
            world = reference_point(indexed[bone], local)
            offset = tuple(v-p for v, p in zip(world, pivot, strict=True))
            scale = 1 if bone in moving else 0.5 if bone == guide["follower"] else 0
            points.append((offset, scale))
        paths.append((str(path).split("#")[-1], (path, RDF.type, H.MusclePath) in graph, points))
    return paths


def add_movements(graph, rows):
    indexed = {r["id"]: r for r in rows}
    policy = indexed["DemoPolicy"]
    models = {r["motionID"]: r for r in rows if r["kind"] == "loadcase"}
    conditions = set()
    for row in rows:
        if row["kind"] != "movement":
            continue
        key = row["id"]
        movement = H[key]
        guide = indexed[row["motionID"]]
        load = models[guide["id"]]
        require(guide["complexID"] == row["complexID"] and guide["side"] == row["side"], key)
        require(row["mode"] == "Cosine round trip" and row["review"] == "Illustrative", key)
        duration = float(row["durationSec"])
        mass = float(row["addedKg"])
        peak = float(row["degrees"])
        require(2 <= duration <= 8 and 0 <= mass <= 5 and 0 < peak <= float(guide["degrees"]), key)
        conditions.add((guide["id"], mass))
        graph.add((movement, RDF.type, H.Movement))
        graph.add((movement, H.followsGuide, H[guide["id"]]))
        add_literal(graph, movement, "durationSec", duration)
        add_literal(graph, movement, "addedKg", mass)
        add_literal(graph, movement, "peakDeg", peak)
        add_literal(graph, movement, "timeLaw", row["mode"])
        add_literal(graph, movement, "modelVersion", VERSION)
        paths = library_paths(graph, indexed, guide)
        require(paths, key)
        for path_id, _, _ in paths:
            graph.add((movement, H.includesPath, H[path_id]))

        for i in range(5):
            phase = math.cos(2 * math.pi * i / 4)
            angle = math.radians(peak) * (1 - phase) / 2
            alpha = math.radians(peak) * (2 * math.pi / duration) ** 2 * phase / 2
            demand, residual, results = solve_sample(paths, guide, load, policy, mass, angle, alpha)
            sample = H[f"{key}_S{i}"]
            graph.add((movement, H.hasSample, sample))
            graph.add((sample, RDF.type, H.LoadSample))
            graph.add((sample, H.underModel, H[load["id"]]))
            values = {"timeSec": i*duration/4, "angleDeg": math.degrees(angle), "externalKg": mass,
                          "accelerationRadS2": alpha, "requiredNm": demand, "unresolvedNm": residual}
            for name, value in values.items():
                require(math.isfinite(value), name)
                add_literal(graph, sample, name, round(value, 6))
            for result in results:
                path_id = result.pop("key")
                result.pop("muscle")
                estimate = H[f"{key}_S{i}_{path_id}"]
                graph.add((sample, H.hasEstimate, estimate))
                graph.add((estimate, RDF.type, H.PathEstimate))
                graph.add((estimate, H.forPath, H[path_id]))
                for name, value in result.items():
                    if name != "estimateStatus":
                        require(math.isfinite(value), name)
                        value = round(value, 6)
                    add_literal(graph, estimate, name, value)
    require(conditions == {(guide, kg) for guide in models for kg in (0, 2)}, "Missing comparison")


# Printed reference numbers outside the selected muscle inventory in TA2 part 2, 2040–2687.
# These cover regional headings, non-muscle structures, fascial compartments and a blank entry.
EXCLUDED_TERMS = """
2040 2046-2047 2049-2050 2059 2085 2127 2135-2146 2162 2171 2177-2178 2206-2224
2242-2246 2253 2255-2256 2259 2298-2299 2316-2326 2333-2335 2338-2344 2348-2350
2353-2356 2358-2362 2365-2372 2376-2381 2383-2401 2410-2411 2415 2419 2430-2450
2461 2463 2467 2470 2476-2477 2489-2490 2494-2495 2498 2501-2505 2511 2519
2536-2592 2601 2609 2611-2612 2621-2624 2626 2634 2637 2643 2646-2648 2651
2654-2655 2661-2662 2664 2669
"""


def check_muscle_entries(entries):
    """Check reference coverage before considering whether a drawable path exists."""
    expected = set(range(2040, 2688))
    for interval in EXCLUDED_TERMS.split():
        limits = list(map(int, interval.split("-")))
        expected.difference_update(range(limits[0], limits[-1] + 1))
    found = {int(row["termNumber"]) for row in entries.values()}
    require(len(found) == len(entries), "Duplicate muscle term number")
    require(found == expected, f"Missing muscle terms {expected - found}. Unexpected {found - expected}")
    for key, row in entries.items():
        require(key.startswith("ME_") and row["sourceURL"] and row["review"], key)
        category = row["division"]
        require(category in ("NamedMuscle", "MuscleSeries", "MuscleGroup", "MusclePart"), key)
        require(row["side"] in ("Paired", "Midline", "Unresolved", "Catalogue"), key)
        require((category in ("MusclePart", "MuscleGroup")) == (row["side"] == "Catalogue"), key)
        require(bool(row["parentEntry"]) == (category == "MusclePart"), key)
        if category == "MusclePart":
            parent = entries[row["parentEntry"]]
            require(parent["division"] in ("NamedMuscle", "MuscleSeries"), key)
            require(parent["region"] == row["region"], key)
        if row["side"] != "Catalogue":
            counts = {2532: 4, 2533: 4, 2534: 3, 2685: 4, 2686: 4, 2687: 3}
            require(int(row["memberCount"]) == counts.get(int(row["termNumber"]), 1), key)


def add_muscle_inventory(graph, rows, regions):
    """Regional records index expected anatomy. They do not assert presence in the mesh donor."""
    entries = {row["id"]: row for row in rows if row["kind"] == "muscleEntry"}
    check_muscle_entries(entries)
    inventory = {}
    for key, row in entries.items():
        entry = H[key]
        graph.add((entry, RDF.type, H.MuscleEntry))
        graph.add((entry, RDF.type, H[row["division"]]))
        add_literal(graph, entry, "termNumber", row["termNumber"])
        add_literal(graph, entry, "studyRegion", row["region"])
        add_literal(graph, entry, "termQualifier", row["review"])
        if row["alias"]:
            add_literal(graph, entry, "searchAlias", row["alias"])
        if row["parentEntry"]:
            graph.add((entry, H.partOfEntry, H[row["parentEntry"]]))
        if row["side"] == "Catalogue":
            continue
        sides = ("Left", "Right") if row["side"] == "Paired" else (row["side"],)
        count = int(row["memberCount"])
        for side in sides:
            region = row["memberOfRegion"]
            if "R_" + side + region in regions:
                region = side + region
            require("R_" + region in regions, key)
            for number in range(1, count + 1):
                suffix = str(number) if count > 1 else ""
                record_id = "MR_" + side + key.removeprefix("ME_") + suffix
                require(record_id not in inventory, record_id)
                record = H[record_id]
                label = row["name"]
                if suffix:
                    label = label.replace("Lumbricals", "Lumbrical").replace("interossei", "interosseous")
                    label += f" {number}"
                if side in ("Left", "Right"):
                    label = side + " " + label[0].lower() + label[1:]
                inventory[record_id] = (key, side)
                graph.add((record, RDF.type, H.MuscleRecord))
                graph.add((record, RDFS.label, Literal(label, lang="en")))
                graph.add((record, H.catalogueEntry, entry))
                graph.add((record, H.listedIn, H["R_" + region]))
                add_literal(graph, record, "recordSide", side)
                if suffix:
                    add_literal(graph, record, "seriesIndex", number)
    for row in rows:
        if row["kind"] != "muscle":
            continue
        record_id = row["muscleRecord"]
        require(record_id in inventory, "Unidentified muscle path " + row["id"])
        key, side = inventory[record_id]
        require(side == row["side"], row["id"])
        path = H[row["id"]]
        if row["mode"] == "Regional":
            require(entries[key]["region"] == row["region"], path)
        graph.add((path, H.representsRecord, H[record_id]))
        part = row["pathPart"]
        if part:
            require(entries[part]["parentEntry"] == key, part)
            graph.add((path, H.representsPart, H[part]))
    for record_id in inventory:
        placed = (None, H.representsRecord, H[record_id]) in graph
        add_literal(graph, H[record_id], "pathStatus", "Illustrative path" if placed else "No path")


def muscle_directory(graph):
    """Export the same regional records used by the competency questions."""
    def local(value):
        return str(value).split("#")[-1]

    directory = []
    for record in sorted(graph.subjects(RDF.type, H.MuscleRecord)):
        directory.append({
            "id": local(record),
            "name": str(graph.value(record, RDFS.label)),
            "entry": local(graph.value(record, H.catalogueEntry)),
            "region": local(graph.value(record, H.listedIn)),
            "side": str(graph.value(record, H.recordSide)),
            "paths": sorted(local(path) for path in graph.subjects(H.representsRecord, record)),
        })
    return directory


def populate(rows):
    require(len({row["id"] for row in rows}) == len(rows), "Duplicate key")
    graph = blueprint()
    graph.add((H.reference, RDF.type, H.Skeleton))

    regions         = add_regions(graph, rows)
    bones, surfaces = add_bones(graph, rows, regions)
    add_joints(graph, rows, bones, surfaces)
    add_joint_layer(graph, rows)
    add_hinges(graph, rows)
    add_load_models(graph, rows)
    add_cover(graph, rows, bones)
    add_tissues(graph, rows, surfaces)
    add_muscle_inventory(graph, rows, regions)
    add_movements(graph, rows)

    require(
        len(bones) == 206 and len(set(graph.subjects(RDF.type, H.AxialBone))) == 80,
        "Expected the reference inventory of 80 + 126",
    )
    return graph


def verify_joint_layer(graph, catalogue):
    """Regression checks for the reference release. Fail before publishing either snapshot."""
    groups = set(graph.subjects(RDF.type, H.JointComplex))
    joints = set(graph.subjects(RDF.type, H.Joint))
    points = set(graph.subjects(RDF.type, H.ConnectionPoint))
    require((len(groups), len(joints), len(points)) == (113, 309, 608), "Joint inventory")
    for group in groups:
        parts = set(graph.objects(group, H.hasComponent))
        bones = {bone for part in parts for bone in graph.objects(part, H.connectsBone)}
        require(parts <= joints and bones == set(graph.objects(group, H.participatingBone)), group)

    for joint in joints:
        require(len(set(graph.subjects(H.hasComponent, joint))) == 1, joint)
        owners = set(graph.objects(joint, H.connectsBone))
        require(len(owners) == 2, joint)
        pair = set(graph.objects(joint, H.hasPoint))
        require(len(pair) in (0, 2), joint)
        expected = H.Estimated if pair else H.Unknown
        require(graph.value(joint, H.placementEvidence) == expected, joint)
        require(graph.value(joint, H.axisEvidence) == H.Unknown, joint)
        require(graph.value(joint, H.limitEvidence) == H.Unknown, joint)
        if pair:
            require({graph.value(point, H.onBone) for point in pair} == owners, joint)
        profile = graph.value(joint, H.motionConstraint)
        require((profile, RDF.type, H.MotionConstraint) in graph, joint)

    for point in points:
        require((point, RDF.type, H.EstimatedPoint) in graph, point)
        for axis in "XYZ":
            require(math.isfinite(float(graph.value(point, H[f"reference{axis}Mm"]))), point)

    # A non-identity synthetic pose tests rotation order, direction, units and translation.
    test_pose = {"quaternionXYZW": "0 0 1 1", "positionXYZ": "1 2 3"}
    require(reference_point(test_pose, [4, 0, 0]) == [1, 6, 3], "Frame convention")

    elbow = H.C_LeftElbow
    expected_parts = {H.J148_149_1, H.J148_150_1, H.J149_150_1}
    require(set(graph.objects(elbow, H.hasComponent)) == expected_parts, "Left elbow membership")
    require(set(graph.objects(elbow, H.participatingBone)) == {H.B148, H.B149, H.B150}, elbow)
    for part in expected_parts:
        require((part, H.componentEvidence, H.Reviewed) in graph, part)
        require(len(set(graph.objects(part, H.hasLandmarkTarget))) == 2, part)

    counts = {q["number"]: len(q["rows"]) for q in catalogue["questions"]}
    expected = {222: 3, 223: 6, 224: 6, 225: 8, 226: 3, 227: 6, 228: 4, 229: 3, 230: 5}
    for number, total in expected.items():
        require(counts[number] == total, f"CQ{number} expected {total} rows")


def verify_muscle_inventory(graph, catalogue):
    """Check individual identities, the independent regional totals and the viewer answers."""
    expected = {
        "Head": 111, "Neck": 62, "Back": 85, "Chest": 24, "Abdomen": 14, "Pelvis": 26,
        "Shoulder": 12, "Arm": 10, "Forearm": 40, "Hand": 40, "Hip": 24, "Thigh": 32,
        "Leg": 26, "Foot": 44,
    }
    questions = {q["number"]: q["rows"] for q in catalogue["questions"]}
    totals = {region: int(count) for region, count, drawn in questions[252]}
    require(totals == expected, "Regional reference inventory")
    records = set(graph.subjects(RDF.type, H.MuscleRecord))
    require(len(records) == sum(expected.values()), "Muscle record total")
    missing = set()
    for record in records:
        entry = graph.value(record, H.catalogueEntry, any=False)
        region = graph.value(record, H.listedIn, any=False)
        require((entry, RDF.type, H.MuscleEntry) in graph, record)
        require((region, RDF.type, H.AnatomicalRegion) in graph, record)
        placed = (None, H.representsRecord, record) in graph
        if not placed:
            missing.add(str(record).split("#")[-1])
        status = graph.value(record, H.pathStatus, any=False)
        require(str(status) == ("Illustrative path" if placed else "No path"), record)
    require(missing == {row[0] for row in questions[250]}, "Missing path query")
    require(sum(int(row[2]) for row in questions[252]) == len(records - {H[k] for k in missing}),
            "Path coverage query")
    for path in graph.subjects(RDF.type, H.MusclePath):
        require(graph.value(path, H.representsRecord, any=False) in records, path)


def build():
    """Read the source, round-trip the graph, then refresh only the viewer snapshot."""
    csv.field_size_limit(2 * 1024 * 1024)  # Bound the encoded envelope as well as bone meshes.
    with (ROOT / "source.csv").open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))

    graph  = populate(rows)
    ttl    = graph.serialize(format="turtle")
    parsed = Graph().parse(data=ttl, format="turtle")
    require(len(parsed) == len(graph), "Unexpected change in triple count")

    catalogue = export_catalogue(parsed)
    verify_joint_layer(parsed, catalogue)
    verify_muscle_inventory(parsed, catalogue)
    require(len(set(parsed.subjects(RDF.type, H.Movement))) == 24, "Movement library")
    require(len(set(parsed.subjects(RDF.type, H.LoadSample))) == 120, "Sample count")
    for movement in parsed.subjects(RDF.type, H.Movement):
        paths = set(parsed.objects(movement, H.includesPath))
        samples = set(parsed.objects(movement, H.hasSample))
        require(len(samples) == 5, movement)
        for sample in samples:
            estimates = set(parsed.objects(sample, H.hasEstimate))
            require({parsed.value(e, H.forPath) for e in estimates} == paths, sample)
            require(len(estimates) == len(paths), sample)
    studies = set(parsed.subjects(RDF.type, H.RegionalMusclePath))
    paths = set(parsed.subjects(RDF.type, H.MusclePath))
    require(len(studies) == 48 and len(paths - studies) == 46, "Muscle path inventory")
    study_results = next(q["rows"] for q in catalogue["questions"] if q["number"] == 254)
    require({H[row[1]] for row in study_results} == studies, "Regional path query")
    for path in studies:
        require((path, H.spansGroup, None) not in parsed, path)
        require((None, H.includesPath, path) not in parsed, path)
        require((None, H.forPath, path) not in parsed, path)
    sides = {(row["region"], row["side"]) for row in rows if row["mode"] == "Regional"}
    regions = ("Head", "Neck", "Back", "Chest", "Abdomen", "Pelvis", "Hand", "Foot")
    require(sides == {(region, side) for region in regions for side in ("Left", "Right")},
            "Expected bilateral regional placements")
    for muscle in parsed.subjects(RDF.type, H.MusclePath):
        tendon = parsed.value(muscle, H.terminalTendon, any=False)
        endpoint = parsed.value(tendon, H.tendonEndpoint, any=False)
        require((muscle, H.hasPathPoint, endpoint) in parsed, muscle)
        require((endpoint, RDF.type, H.Attachment) in parsed, muscle)
    require(len(set(parsed.subjects(RDF.type, H.Ligament))) == 28, "Ligament inventory")
    for tissue in parsed.subjects(RDF.type, H.TissuePath):
        path = set(parsed.objects(tissue, H.hasPathPoint))
        require(sum((point, RDF.type, H.Attachment) in parsed for point in path) == 2, tissue)
        require({int(parsed.value(p, H.pathOrder)) for p in path} == set(range(1, len(path)+1)), tissue)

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
        modelVersion = VERSION,
        muscleDirectory = muscle_directory(parsed),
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
