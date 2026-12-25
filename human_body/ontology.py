"""The blueprint, independent of the inventory."""

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

BASE = "https://github.com/Dorteel/human_body#"
H    = Namespace(BASE)

CLASSES = {
    "Skeleton":         "One reference skeleton.",
    "Bone":             "An individual skeletal element.",
    "AxialBone":        "A bone of the head, neck or trunk in the axial inventory.",
    "AppendicularBone": "A limb or girdle bone.",
    "Joint":            "A recorded pairwise skeletal connection, possibly a complex.",
    "Pose":             "Placement of a bone in the reference frame.",
    "Mesh":             "Indexed triangle surface in bone-local coordinates.",
    "ConnectionPoint":  "A representative location on one bone for one connection.",
    "EstimatedPoint":   "A surface vertex used as a geometric estimate.",
}

# Class subsumption is independent of the part-whole links in source.csv.
REGION_TYPES = [
    "HumanBody", "Head", "CranialRegion", "FacialRegion", "NasalRegion", "OralRegion",
    "Neck", "AnteriorNeck", "PosteriorNeck", "Trunk", "Thorax", "Abdomen", "Pelvis", "Back",
    "ThoracicRegion", "LumbarRegion", "SacralRegion", "Limbs",
]

PAIRED_TYPES = [
    "OrbitalRegion", "EarRegion", "UpperLimb", "Shoulder", "Arm", "Elbow", "Forearm", "Wrist", "Hand",
    "Palm", "Fingers", "Thumb", "IndexFinger", "MiddleFinger", "RingFinger", "LittleFinger",
    "LowerLimb", "Hip", "Thigh", "Knee", "Leg", "Ankle", "Foot", "Hindfoot", "Midfoot", "Forefoot", "Toes",
    "GreatToe", "SecondToe", "ThirdToe", "FourthToe", "FifthToe",
]

REGION_PARENTS = {name: "AnatomicalRegion" for name in REGION_TYPES + PAIRED_TYPES}
REGION_PARENTS.update({side + name: name for name in PAIRED_TYPES for side in ("Left", "Right")})
CLASSES["AnatomicalRegion"] = (
    "A grouping of anatomical structures without an independent spatial boundary."
)
for name in REGION_PARENTS:
    label = "".join((" " if i and c.isupper() else "") + c.lower() for i, c in enumerate(name))
    CLASSES[name] = f"Anatomical grouping for the {label}."

OBJECTS = {
    "directPartOf":   ("AnatomicalRegion", "AnatomicalRegion"),
    "memberOfRegion": ("Bone",             "AnatomicalRegion"),
    "hasBone":        ("Skeleton",         "Bone"),
    "hasPose":        ("Bone",             "Pose"),
    "hasMesh":        ("Bone",             "Mesh"),
    "connectsBone":   ("Joint",            "Bone"),
    "hasPoint":       ("Joint",            "ConnectionPoint"),
    "onBone":         ("ConnectionPoint",  "Bone"),
}

DATA = {
    "anatomicalDescription": ("Bone", RDF.langString),
    "functionalDescription": ("Bone", RDF.langString),
    "latinName":             ("Bone", XSD.string),
    "region":                ("Bone", XSD.string),
    "side":                  ("Bone", XSD.string),
    "vertexCount":           ("Mesh", XSD.positiveInteger),
    "sourceMesh":            ("Mesh", XSD.string),
    "csvKey":                ("Mesh", XSD.string),
    **{axis + "Mm": ("Pose", XSD.double) for axis in "xyz"},
    **{"q" + axis: ("Pose", XSD.double) for axis in "XYZW"},
    **{"local" + axis + "Mm": ("ConnectionPoint", XSD.double) for axis in "XYZ"},
}


def blueprint():
    """Declare the classes, then their relationships and property constraints."""
    graph = Graph()
    graph.bind("hb", H)
    graph.add((URIRef(BASE[:-1]), RDF.type, OWL.Ontology))

    for name, description in CLASSES.items():
        graph.add((H[name], RDF.type, OWL.Class))
        graph.add((H[name], RDFS.comment, Literal(description, lang="en")))

    for name, parent in REGION_PARENTS.items():
        graph.add((H[name], RDFS.subClassOf, H[parent]))
    for name in ("AxialBone", "AppendicularBone"):
        graph.add((H[name], RDFS.subClassOf, H.Bone))
    graph.add((H.EstimatedPoint, RDFS.subClassOf, H.ConnectionPoint))
    graph.add((H.AxialBone, OWL.disjointWith, H.AppendicularBone))

    for name, (domain, target) in {**OBJECTS, **DATA}.items():
        is_object_property = name in OBJECTS
        property_type = OWL.ObjectProperty if is_object_property else OWL.DatatypeProperty
        range_type    = H[target] if is_object_property else target

        graph.add((H[name], RDF.type,    property_type))
        graph.add((H[name], RDFS.domain, H[domain]))
        graph.add((H[name], RDFS.range,  range_type))
        if not is_object_property or name in ("hasPose", "hasMesh", "onBone"):
            graph.add((H[name], RDF.type, OWL.FunctionalProperty))
    return graph


if __name__ == "__main__":
    print(blueprint().serialize(format="turtle"))
