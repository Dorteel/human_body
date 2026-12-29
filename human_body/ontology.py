"""The blueprint, independent of the inventory."""

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

BASE    = "https://github.com/Dorteel/human_body#"
H       = Namespace(BASE)
VERSION = "8.3"

CLASSES = {
    "MuscleEntry":      "A skeletal muscle catalogue term independent of available geometry.",
    "NamedMuscle":      "An inventory entry for a named muscle.",
    "MuscleSeries":     "An inventory entry for a repeated set of muscles.",
    "MusclePart":       "A named part such as a head, belly or fibre division.",
    "MuscleGroup":      "A collective label, excluded from individual counts.",
    "MuscleRecord":     "A regional catalogue record, with side or ordinal where established.",
    "SkinPatch":        "A connected part of the skin below a reference cut.",
    "Movement":         "A replayable single-guide cycle under stated model conditions.",
    "LoadModel":        "Illustrative masses and offsets for one driven chain.",
    "ForcePolicy":      "The scalar assumptions for a hypothetical mechanics demonstration.",
    "LoadSample":       "One computed torque balance under a specified acceleration and load.",
    "PathEstimate":     "A path length and any supported force and stress estimates for one sample.",
    "HingeGuide":       "A one-axis demonstration in the reference frame with a chosen angular excursion.",
    "SkinEnvelope":     "A schematic outer cover for one configuration of the reference body.",
    "RegionalMusclePath": "A reference placement excluded from joint guides and load estimates.",
    "MusclePath":       "A muscle or selected head represented along one line of action.",
    "TendonSegment":    "The schematic terminal part of a muscle path, possibly shared anatomically.",
    "TissuePath":       "An ordered, bone-relative representation of one tissue or bundle.",
    "Ligament":         "A ligament or a specified bundle represented by a centreline.",
    "PathPoint":        "An ordered control point in its host bone's local frame.",
    "Attachment":       "A proposed surface point for a named attachment area.",
    "RoutingPoint":     "A free path guide attached to a moving coordinate frame.",
    "Skeleton":         "One reference skeleton.",
    "Bone":             "An individual skeletal element.",
    "AxialBone":        "A bone of the head, neck or trunk in the axial inventory.",
    "AppendicularBone": "A limb or girdle bone.",
    "Joint":            "A recorded pairwise skeletal connection, possibly a complex.",
    "JointComplex":     "A named group of one or more skeletal connections in this inventory.",
    "MotionConstraint": "A qualitative motion profile. Unlisted movements remain unspecified.",
    "MotionBenchmark":  "A population statistic in degrees, independent of subject limits.",
    "EvidenceStatus":   "How a particular claim is supported in this release.",
    "LandmarkTarget":   "A named surface to identify on a bone. Its coordinates may be unknown.",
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
    "catalogueEntry":   ("MuscleRecord", "MuscleEntry"),
    "partOfEntry":      ("MusclePart", "MuscleEntry"),
    "listedIn":         ("MuscleRecord", "AnatomicalRegion"),
    "representsRecord": ("MusclePath", "MuscleRecord"),
    "representsPart":   ("MusclePath", "MusclePart"),
    "hasSkinPatch":    ("SkinEnvelope", "SkinPatch"),
    "patchDriver":     ("SkinPatch", "Bone"),
    "followsGuide":    ("Movement", "HingeGuide"),
    "hasSample":       ("Movement", "LoadSample"),
    "includesPath":    ("Movement", "TissuePath"),
    "loadGuide":       ("LoadModel", "HingeGuide"),
    "usesPolicy":      ("LoadModel", "ForcePolicy"),
    "loadEvidence":    ("LoadModel", "EvidenceStatus"),
    "underModel":      ("LoadSample", "LoadModel"),
    "hasEstimate":     ("LoadSample", "PathEstimate"),
    "forPath":         ("PathEstimate", "TissuePath"),
    "guidesGroup":     ("HingeGuide", "JointComplex"),
    "drivesBone":      ("HingeGuide", "Bone"),
    "halfAngleBone":   ("HingeGuide", "Bone"),
    "guideEvidence":   ("HingeGuide", "EvidenceStatus"),
    "coversRegion":    ("SkinEnvelope", "AnatomicalRegion"),
    "skinDriver":      ("SkinEnvelope", "Bone"),
    "coverEvidence":   ("SkinEnvelope", "EvidenceStatus"),
    "terminalTendon":  ("MusclePath", "TendonSegment"),
    "tendonEndpoint":  ("TendonSegment", "Attachment"),
    "spansGroup":      ("TissuePath", "JointComplex"),
    "hasPathPoint":    ("TissuePath", "PathPoint"),
    "pathFrame":       ("PathPoint",  "Bone"),
    "pathEvidence":    ("TissuePath", "EvidenceStatus"),
    "hasComplex":         ("Skeleton",          "JointComplex"),
    "hasComponent":       ("JointComplex",      "Joint"),
    "participatingBone":  ("JointComplex",      "Bone"),
    "hasBenchmark":       ("JointComplex",      "MotionBenchmark"),
    "motionConstraint":   ("Joint",             "MotionConstraint"),
    "hasLandmarkTarget":  ("Joint",             "LandmarkTarget"),
    "targetBone":         ("LandmarkTarget",    "Bone"),
    "landmarkPosition":   ("LandmarkTarget",    "EvidenceStatus"),
    "componentEvidence":  ("Joint",             "EvidenceStatus"),
    "placementEvidence":  ("Joint",             "EvidenceStatus"),
    "axisEvidence":       ("Joint",             "EvidenceStatus"),
    "limitEvidence":      ("Joint",             "EvidenceStatus"),
    "motionEvidence":     ("MotionConstraint",  "EvidenceStatus"),
    "directPartOf":       ("AnatomicalRegion",  "AnatomicalRegion"),
    "memberOfRegion":     ("Bone",              "AnatomicalRegion"),
    "hasBone":            ("Skeleton",          "Bone"),
    "hasPose":            ("Bone",              "Pose"),
    "hasMesh":            ("Bone",              "Mesh"),
    "connectsBone":       ("Joint",             "Bone"),
    "hasPoint":           ("Joint",             "ConnectionPoint"),
    "onBone":             ("ConnectionPoint",   "Bone"),
}

DATA = {
    "termNumber":      ("MuscleEntry", XSD.positiveInteger),
    "studyRegion":     ("MuscleEntry", XSD.string),
    "termQualifier":   ("MuscleEntry", XSD.string),
    "searchAlias":     ("MuscleEntry", XSD.string),
    "recordSide":      ("MuscleRecord", XSD.string),
    "seriesIndex":     ("MuscleRecord", XSD.positiveInteger),
    "pathStatus":      ("MuscleRecord", XSD.string),
    "patchVertices":   ("SkinPatch", XSD.positiveInteger),
    "cutHeightMm":     ("SkinPatch", XSD.double),
    "modelVersion":   ("Movement", XSD.string),
    "durationSec":    ("Movement", XSD.double),
    "addedKg":        ("Movement", XSD.double),
    "peakDeg":        ("Movement", XSD.double),
    "timeLaw":        ("Movement", XSD.string),
    "timeSec":        ("LoadSample", XSD.double),
    **{key: ("ForcePolicy", XSD.double) for key in (
        "gravity", "stiffness", "slackRatio", "strainCutoff", "muscleArea", "ligamentArea",
        "tendonArea", "forceCeiling", "minimumLever",
    )},
    "massKg":          ("LoadModel", XSD.double),
    **{kind + axis + "Mm": ("LoadModel", XSD.double)
       for kind in ("center", "payload") for axis in "XYZ"},
    **{key: ("LoadSample", XSD.double) for key in (
        "angleDeg", "accelerationRadS2", "externalKg", "requiredNm", "unresolvedNm",
    )},
    **{key: ("PathEstimate", XSD.double) for key in (
        "sampleLengthMm", "leverMm", "tensionN", "stressMPa", "tendonStressMPa", "effortFraction",
    )},
    "estimateStatus": ("PathEstimate", XSD.string),
    "demoMotion":      ("HingeGuide", XSD.string),
    "excursionDeg":    ("HingeGuide", XSD.decimal),
    **{"pivot" + axis + "Mm": ("HingeGuide", XSD.double) for axis in "XYZ"},
    **{"axis" + axis: ("HingeGuide", XSD.double) for axis in "XYZ"},
    "shellVertices":   ("SkinEnvelope", XSD.positiveInteger),
    "shellTriangles":  ("SkinEnvelope", XSD.positiveInteger),
    "shellSource":     ("SkinEnvelope", XSD.string),
    "terminalFraction": ("TendonSegment", XSD.decimal),
    "actionText":      ("TissuePath", XSD.string),
    "displayRadiusMm": ("TissuePath", XSD.double),
    "pathLengthMm":    ("TissuePath", XSD.double),
    "pathOrder":       ("PathPoint",  XSD.positiveInteger),
    **{"pathLocal" + axis + "Mm": ("PathPoint", XSD.double) for axis in "XYZ"},
    "motionFamily":    ("MotionConstraint", XSD.string),
    "principalMotion": ("MotionConstraint", XSD.string),
    "movement":        ("MotionBenchmark",  XSD.string),
    "cohort":          ("MotionBenchmark",  XSD.string),
    "meanDegrees":     ("MotionBenchmark",  XSD.decimal),
    **{"reference" + axis + "Mm": ("ConnectionPoint", XSD.decimal) for axis in "XYZ"},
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

    ontology = URIRef(BASE[:-1])
    graph.add((ontology, OWL.versionInfo, Literal(VERSION)))
    graph.add((ontology, OWL.versionIRI, URIRef(f"{ontology}/ontology/{VERSION}")))
    graph.add((H.JointComplex, OWL.disjointWith, H.Joint))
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
        if name != "principalMotion" and (not is_object_property or name in (
            "hasPose", "hasMesh", "onBone", "targetBone", "motionConstraint",
            "componentEvidence", "placementEvidence", "axisEvidence", "limitEvidence",
            "landmarkPosition", "motionEvidence",
        )):
            graph.add((H[name], RDF.type, OWL.FunctionalProperty))
    for category in (H.NamedMuscle, H.MuscleSeries, H.MuscleGroup, H.MusclePart):
        graph.add((category, RDFS.subClassOf, H.MuscleEntry))
    graph.add((H.MuscleRecord, OWL.disjointWith, H.TissuePath))
    graph.add((H.MuscleRecord, OWL.disjointWith, H.MuscleEntry))
    for relation in (H.catalogueEntry, H.partOfEntry, H.listedIn, H.representsRecord, H.representsPart):
        graph.add((relation, RDF.type, OWL.FunctionalProperty))
    graph.add((H.Ligament, RDFS.subClassOf, H.TissuePath))
    graph.add((H.Attachment, RDFS.subClassOf, H.PathPoint))
    graph.add((H.RoutingPoint, RDFS.subClassOf, H.PathPoint))
    graph.add((H.Attachment, OWL.disjointWith, H.RoutingPoint))
    graph.add((H.pathFrame, RDF.type, OWL.FunctionalProperty))
    graph.add((H.MusclePath, RDFS.subClassOf, H.TissuePath))
    graph.add((H.RegionalMusclePath, RDFS.subClassOf, H.MusclePath))
    graph.add((H.MusclePath, OWL.disjointWith, H.Ligament))
    graph.add((H.terminalTendon, RDF.type, OWL.FunctionalProperty))
    graph.add((H.tendonEndpoint, RDF.type, OWL.FunctionalProperty))
    return graph


if __name__ == "__main__":
    print(blueprint().serialize(format="turtle"))
