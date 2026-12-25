"""The blueprint, independent of the inventory."""
from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

BASE = "https://github.com/Dorteel/human_body#"
H = Namespace(BASE)
CLASSES = {
    "Skeleton": "One reference skeleton.",
    "Bone": "An individual skeletal element.",
    "AxialBone": "A bone of the head, neck or trunk in the axial inventory.",
    "AppendicularBone": "A limb or girdle bone.",
    "Joint": "A recorded pairwise skeletal connection, possibly a complex.",
    "Pose": "Placement of a bone in the reference frame.",
    "Mesh": "Indexed triangle surface in bone-local coordinates.",
    "ConnectionPoint": "A representative location on one bone for one connection.",
    "EstimatedPoint": "A surface vertex used as a geometric estimate.",
}
OBJECTS = {
    "hasBone": ("Skeleton", "Bone"),
    "hasPose": ("Bone", "Pose"),
    "hasMesh": ("Bone", "Mesh"),
    "connectsBone": ("Joint", "Bone"),
    "hasPoint": ("Joint", "ConnectionPoint"),
    "onBone": ("ConnectionPoint", "Bone"),
}
DATA = {
    "latinName": ("Bone", XSD.string), "region": ("Bone", XSD.string),
    "side": ("Bone", XSD.string), "vertexCount": ("Mesh", XSD.positiveInteger),
    "sourceMesh": ("Mesh", XSD.string), "csvKey": ("Mesh", XSD.string),
    **{axis + "Mm": ("Pose", XSD.double) for axis in "xyz"},
    **{"q" + axis: ("Pose", XSD.double) for axis in "XYZW"},
    **{"local" + axis + "Mm": ("ConnectionPoint", XSD.double) for axis in "XYZ"},
}


def blueprint():
    g = Graph()
    g.bind("hb", H)
    g.add((URIRef(BASE[:-1]), RDF.type, OWL.Ontology))
    for name, description in CLASSES.items():
        g.add((H[name], RDF.type, OWL.Class))
        g.add((H[name], RDFS.comment, Literal(description, lang="en")))
    for name in ("AxialBone", "AppendicularBone"):
        g.add((H[name], RDFS.subClassOf, H.Bone))
    g.add((H.EstimatedPoint, RDFS.subClassOf, H.ConnectionPoint))
    g.add((H.AxialBone, OWL.disjointWith, H.AppendicularBone))
    for name, (domain, target) in {**OBJECTS, **DATA}.items():
        obj = name in OBJECTS
        g.add((H[name], RDF.type, OWL.ObjectProperty if obj else OWL.DatatypeProperty))
        g.add((H[name], RDFS.domain, H[domain]))
        g.add((H[name], RDFS.range, H[target] if obj else target))
        if not obj or name in ("hasPose", "hasMesh", "onBone"):
            g.add((H[name], RDF.type, OWL.FunctionalProperty))
    return g


if __name__ == "__main__":
    print(blueprint().serialize(format="turtle"))
