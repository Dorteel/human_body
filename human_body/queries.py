"""The query catalogue shared by the CLI and the offline viewer.

Run python -B -m human_body.queries [number [resource_id]].
Each placeholder refers to a typed graph resource. Only its label appears in
the question. The SPARQL uses the resource ID from the same binding.
"""

import argparse
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from textwrap import dedent

from rdflib import RDF, RDFS, Graph
from rdflib.plugins.sparql import prepareQuery

from .ontology import BASE, H

PREFIX = f"""PREFIX hb: <{BASE}>
PREFIX rdfs: <{RDFS}>
"""


@dataclass(frozen=True)
class Parameter:
    name: str
    rdf_type: str
    default: str
    # Optional existence test for meaningful autocomplete suggestions.
    outgoing: str = ""
    incoming: str = ""


bone             = Parameter("bone", "Bone", "B149")
placed_bone      = Parameter("bone", "Bone", "B149", outgoing="hasMesh")
bone_with_points = Parameter("bone", "Bone", "B149", incoming="onBone")
region           = Parameter("region", "AnatomicalRegion", "R_LeftIndexFinger")
joint_group      = Parameter("complex", "JointComplex", "C_LeftElbow")
benchmark_group  = Parameter("complex", "JointComplex", "C_LeftElbow", outgoing="hasBenchmark")
parent_region    = Parameter("region", "AnatomicalRegion", "R_LeftUpperLimb", incoming="directPartOf")


@dataclass(frozen=True)
class Question:
    number: int
    title: str
    result_type: str
    sparql: str
    parameter: Parameter | None = None
    aliases: tuple[str, ...] = ()
    focus: str = "none"
    prefer_name: int | None = None  # index into (title, *aliases) for bare names

    @property
    def query(self):
        return PREFIX + dedent(self.sparql).strip()


QUESTIONS = (
    # Inventory and skeletal connections
    Question(
        number      = 1,
        title       = "Which bones belong to the skeleton and what are their Latin names?",
        result_type = "inventory",
        sparql      = """
            SELECT ?id ?bone ?latin ?region WHERE {
              hb:reference hb:hasBone ?id .
              ?id rdfs:label ?bone ; hb:latinName ?latin ; hb:region ?region .
            } ORDER BY ?bone
        """,
    ),

    Question(
        number      = 2,
        title       = "How many bones are in each division?",
        result_type = "counts",
        sparql      = """
            SELECT ?division (COUNT(?b) AS ?count) WHERE {
              ?division rdfs:subClassOf hb:Bone .
              ?b a ?division .
            } GROUP BY ?division ORDER BY ?division
        """,
    ),

    Question(
        number      = 3,
        title       = "Which bones connect to the {bone} and through which joints?",
        result_type = "connections",
        sparql      = """
            SELECT ?joint ?neighbour WHERE {
              ?j hb:connectsBone hb:{bone}, ?other ; rdfs:label ?joint .
              FILTER (?other != hb:{bone})
              ?other rdfs:label ?neighbour .
            } ORDER BY ?joint ?neighbour
        """,
        parameter   = bone,
        focus       = "connections",
        aliases     = ("Which bones are connected to the {bone}?", "Which bones connect to the {bone}?"),
    ),

    Question(
        number      = 4,
        title       = "Where is the {bone} and how is it oriented?",
        result_type = "pose",
        sparql      = """
            SELECT ?x ?y ?z ?qx ?qy ?qz ?qw WHERE {
              hb:{bone} hb:hasPose ?p .
              ?p hb:xMm ?x ; hb:yMm ?y ; hb:zMm ?z ;
                 hb:qX ?qx ; hb:qY ?qy ; hb:qZ ?qz ; hb:qW ?qw .
            }
        """,
        parameter   = placed_bone,
        focus       = "subject",
    ),

    Question(
        number      = 5,
        title       = "Where are the estimated connection points on the {bone}?",
        result_type = "points",
        sparql      = """
            SELECT ?joint ?x ?y ?z WHERE {
              ?j hb:hasPoint ?p ; rdfs:label ?joint .
              ?p a hb:EstimatedPoint ; hb:onBone hb:{bone} ;
                 hb:localXMm ?x ; hb:localYMm ?y ; hb:localZMm ?z .
            } ORDER BY ?joint ?x
        """,
        parameter   = bone_with_points,
        focus       = "subject",
    ),

    Question(
        number      = 6,
        title       = "Which bones lack a recorded mesh?",
        result_type = "bones",
        sparql      = """
            SELECT ?bone WHERE {
              ?b a hb:Bone ; rdfs:label ?bone .
              FILTER NOT EXISTS { ?b hb:hasMesh ?m }
            } ORDER BY ?bone
        """,
    ),

    Question(
        number      = 7,
        title       = "Which bones have no recorded joint?",
        result_type = "bones",
        sparql      = """
            SELECT ?bone WHERE {
              ?b a hb:Bone ; rdfs:label ?bone .
              FILTER NOT EXISTS { ?j hb:connectsBone ?b }
            } ORDER BY ?bone
        """,
    ),

    Question(
        number      = 8,
        title       = "How can I find the surface geometry of the {bone}?",
        result_type = "mesh",
        sparql      = """
            SELECT ?key ?source ?vertices WHERE {
              hb:{bone} hb:hasMesh ?m .
              ?m hb:csvKey ?key ; hb:sourceMesh ?source ; hb:vertexCount ?vertices .
            }
        """,
        parameter   = placed_bone,
        focus       = "subject",
    ),

    # Regional composition and location
    Question(
        number      = 212,
        title       = "What anatomical regions constitute the {region}?",
        result_type = "regions",
        sparql      = """
            SELECT ?region WHERE {
              ?r hb:directPartOf hb:{region} ; rdfs:label ?region .
            } ORDER BY ?region
        """,
        parameter   = parent_region,
        focus       = "region",
        aliases     = ("What is the {region} made of?",),
    ),

    Question(
        number      = 213,
        title       = "Where is the {region}?",
        result_type = "part-of chain",
        sparql      = """
            SELECT ?part (COUNT(DISTINCT ?step) AS ?distance) WHERE {
              hb:{region} hb:directPartOf+ ?step .
              ?step hb:directPartOf* ?ancestor .
              ?ancestor rdfs:label ?part .
            } GROUP BY ?part ORDER BY ?distance
        """,
        parameter   = region,
        focus       = "region",
    ),

    Question(
        number      = 214,
        title       = "Which bones belong directly to the {region}?",
        result_type = "bones",
        sparql      = """
            SELECT ?id ?bone WHERE {
              ?id hb:memberOfRegion hb:{region} ; rdfs:label ?bone .
            } ORDER BY ?id
        """,
        parameter   = region,
        focus       = "members",
        aliases     = ("Which bones are directly in the {region}?",),
    ),

    # Descriptions and coverage
    Question(
        number      = 219,
        title       = "What is the {bone} and where is it?",
        result_type = "text",
        sparql      = """
            SELECT ?description WHERE {
              hb:{bone} hb:anatomicalDescription ?description .
            }
        """,
        parameter   = bone,
        focus       = "subject",
        aliases     = ("Show me the {bone}.", "Where is the {bone}?"),
        prefer_name = 1,
    ),

    Question(
        number      = 220,
        title       = "What does the {bone} do?",
        result_type = "text",
        sparql      = """
            SELECT ?description WHERE {
              hb:{bone} hb:functionalDescription ?description .
            }
        """,
        parameter   = bone,
        focus       = "subject",
    ),

    Question(
        number      = 221,
        title       = "Which bones lack regional membership or either description?",
        result_type = "missing fields",
        sparql      = """
            SELECT ?id ?bone ?missing WHERE {
              ?id a hb:Bone ; rdfs:label ?bone .
              VALUES ?missing { hb:memberOfRegion hb:anatomicalDescription hb:functionalDescription }
              FILTER NOT EXISTS {
                ?id ?missing ?value .
                FILTER (STRLEN(REPLACE(STR(?value), "\\\\s", "")) > 0)
              }
            } ORDER BY ?id ?missing
        """,
    ),
    # Joint complexes preserve each existing pairwise connection as a component.
    Question(
        number      = 222,
        title       = "Which articulations make up the {complex}?",
        result_type = "components",
        sparql      = """
            SELECT ?component ?name ?anatomy WHERE {
              hb:{complex} hb:hasComponent ?component .
              ?component rdfs:label ?name ; hb:componentEvidence ?anatomy .
            } ORDER BY ?component
        """,
        parameter   = joint_group,
        focus       = "complex",
        aliases     = ("Show me the {complex}.", "What makes up the {complex}?"),
        prefer_name = 1,
    ),

    Question(
        number      = 223,
        title       = "Which bones meet at the {complex}?",
        result_type = "participants",
        sparql      = """
            SELECT ?component ?bone ?name WHERE {
              hb:{complex} hb:hasComponent ?component .
              ?component hb:connectsBone ?bone .
              ?bone rdfs:label ?name .
            } ORDER BY ?component ?bone
        """,
        parameter   = joint_group,
        focus       = "complex",
    ),

    Question(
        number      = 224,
        title       = "Where are the estimated points of the {complex}?",
        result_type = "coordinates",
        sparql      = """
            SELECT ?component ?bone ?localX ?localY ?localZ ?worldX ?worldY ?worldZ WHERE {
              hb:{complex} hb:hasComponent ?component .
              ?component hb:hasPoint ?point .
              ?point hb:onBone ?bone ;
                     hb:localXMm ?localX ; hb:localYMm ?localY ; hb:localZMm ?localZ ;
                     hb:referenceXMm ?worldX ; hb:referenceYMm ?worldY ; hb:referenceZMm ?worldZ .
            } ORDER BY ?component ?bone
        """,
        parameter   = joint_group,
        focus       = "complex",
    ),

    Question(
        number      = 225,
        title       = "What movements are recorded for the {complex}?",
        result_type = "motion constraints",
        sparql      = """
            SELECT ?component ?family ?movement ?evidence WHERE {
              hb:{complex} hb:hasComponent ?component .
              ?component hb:motionConstraint ?profile .
              ?profile hb:motionFamily ?family ; hb:motionEvidence ?evidence .
              OPTIONAL { ?profile hb:principalMotion ?action }
              BIND(COALESCE(?action, "Unknown") AS ?movement)
            } ORDER BY ?component ?movement
        """,
        parameter   = joint_group,
        focus       = "complex",
        aliases     = ("How does the {complex} move?",),
    ),

    Question(
        number      = 226,
        title       = "Which measurements are missing for the {complex}?",
        result_type = "evidence",
        sparql      = """
            SELECT ?component ?placement ?axis ?limits WHERE {
              hb:{complex} hb:hasComponent ?component .
              ?component hb:placementEvidence ?placement ; hb:axisEvidence ?axis ;
                         hb:limitEvidence ?limits .
              FILTER(hb:Unknown IN (?placement, ?axis, ?limits))
            } ORDER BY ?component
        """,
        parameter   = joint_group,
        focus       = "complex",
    ),

    Question(
        number      = 227,
        title       = "Which landmarks need tracing at the {complex}?",
        result_type = "landmark targets",
        sparql      = """
            SELECT ?component ?bone ?landmark ?coordinates WHERE {
              hb:{complex} hb:hasComponent ?component .
              ?component hb:hasLandmarkTarget ?target .
              ?target hb:targetBone ?bone ; rdfs:label ?landmark ; hb:landmarkPosition ?coordinates .
            } ORDER BY ?component ?bone
        """,
        parameter   = joint_group,
        focus       = "complex",
    ),

    Question(
        number      = 228,
        title       = "What population benchmarks are available for the {complex}?",
        result_type = "reference means",
        sparql      = """
            SELECT ?movement ?meanDegrees ?cohort ?source WHERE {
              hb:{complex} hb:hasBenchmark ?reference .
              ?reference hb:movement ?movement ; hb:meanDegrees ?meanDegrees ;
                         hb:cohort ?cohort ; rdfs:seeAlso ?source .
            } ORDER BY ?movement
        """,
        parameter   = benchmark_group,
        focus       = "complex",
    ),

    Question(
        number      = 229,
        title       = "Which joint groups involve the {bone}?",
        result_type = "complexes",
        sparql      = """
            SELECT ?group ?name WHERE {
              ?group hb:participatingBone hb:{bone} ; rdfs:label ?name .
            } ORDER BY ?group
        """,
        parameter   = bone,
        focus       = "subject",
    ),

    Question(
        number      = 230,
        title       = "Which connections have no estimated placement?",
        result_type = "missing placement",
        sparql      = """
            SELECT ?group ?component ?name WHERE {
              ?group hb:hasComponent ?component .
              ?component hb:placementEvidence hb:Unknown ; rdfs:label ?name .
            } ORDER BY ?component
        """,
    ),

    Question(
        number      = 231,
        title       = "Which ligaments are modelled at the {complex}?",
        result_type = "ligaments",
        sparql      = """
            SELECT ?path ?name ?role ?evidence WHERE {
              ?path a hb:Ligament ; hb:spansGroup hb:{complex} ; rdfs:label ?name ;
                    hb:actionText ?role ; hb:pathEvidence ?evidence .
            } ORDER BY ?name
        """,
        parameter   = Parameter("complex", "JointComplex", "C_LeftElbow", incoming="spansGroup"),
        focus       = "complex",
    ),

    Question(
        number      = 232,
        title       = "Where does the {path} attach?",
        result_type = "attachment sites",
        sparql      = """
            SELECT ?bone ?landmark ?xMm ?yMm ?zMm WHERE {
              hb:{path} hb:hasPathPoint ?p .
              ?p a hb:Attachment ; hb:pathOrder ?i ; hb:pathFrame ?bone ; rdfs:label ?landmark ;
                 hb:pathLocalXMm ?xMm ; hb:pathLocalYMm ?yMm ; hb:pathLocalZMm ?zMm .
            } ORDER BY ?i
        """,
        parameter   = Parameter("path", "TissuePath", "L_LeftUCL"),
    ),

    Question(
        number      = 233,
        title       = "Which tissue paths use the {bone} as a frame?",
        result_type = "tissue paths",
        sparql      = """
            SELECT DISTINCT ?path ?name ?lengthMm WHERE {
              ?path hb:hasPathPoint/hb:pathFrame hb:{bone} ; rdfs:label ?name ;
                    hb:pathLengthMm ?lengthMm .
            } ORDER BY ?name
        """,
        parameter   = Parameter("bone", "Bone", "B148", incoming="pathFrame"),
    ),

    Question(
        number      = 234,
        title       = "Which muscle paths cross the {complex}?",
        result_type = "muscles",
        sparql      = """
            SELECT ?path ?name ?action WHERE {
              ?path a hb:MusclePath ; hb:spansGroup hb:{complex} ;
                    rdfs:label ?name ; hb:actionText ?action .
            } ORDER BY ?name
        """,
        parameter   = Parameter("complex", "JointComplex", "C_LeftElbow", incoming="spansGroup"),
        focus       = "complex",
    ),

    Question(
        number      = 235,
        title       = "Where does the modelled tendon of the {muscle} end?",
        result_type = "tendon",
        sparql      = """
            SELECT ?tendon ?bone ?site ?fraction WHERE {
              hb:{muscle} hb:terminalTendon ?tendon .
              ?tendon hb:tendonEndpoint ?p ; hb:terminalFraction ?fraction .
              ?p hb:pathFrame ?bone ; rdfs:label ?site .
            }
        """,
        parameter   = Parameter("muscle", "MusclePath", "U_LeftBiceps"),
    ),

    Question(
        number      = 236,
        title       = "Which modelled muscles cross more than one joint group?",
        result_type = "multi-joint paths",
        sparql      = """
            SELECT ?path ?name (COUNT(?group) AS ?groups) WHERE {
              ?path a hb:MusclePath ; hb:spansGroup ?group ; rdfs:label ?name .
            } GROUP BY ?path ?name HAVING (COUNT(?group) > 1) ORDER BY ?name
        """,
    ),

    Question(
        number      = 237,
        title       = "What covers the reference body?",
        result_type = "skin envelope",
        sparql      = """
            SELECT ?surface ?source ?vertices ?triangles ?evidence WHERE {
              ?surface hb:coversRegion hb:R_HumanBody ; hb:shellSource ?source ;
                       hb:shellVertices ?vertices ; hb:shellTriangles ?triangles ;
                       hb:coverEvidence ?evidence .
            }
        """,
    ),

    Question(
        number      = 238,
        title       = "Which bone frames guide the skin?",
        result_type = "skin frames",
        sparql      = """
            SELECT ?bone ?name WHERE {
              hb:Cover hb:skinDriver ?bone .
              ?bone rdfs:label ?name .
            } ORDER BY ?name
        """,
    ),

    Question(
        number      = 239,
        title       = "Which movement guides can I play?",
        result_type = "demonstrations",
        sparql      = """
            SELECT ?guide ?name ?group ?degrees ?evidence WHERE {
              ?guide hb:guidesGroup ?group ; rdfs:label ?name ; hb:excursionDeg ?degrees ;
                     hb:guideEvidence ?evidence .
            } ORDER BY ?name
        """,
    ),

    Question(
        number      = 240,
        title       = "Which bones move with the {guide}?",
        result_type = "moving chain",
        sparql      = """
            SELECT ?bone ?name ?rule WHERE {
              VALUES ?rule { hb:drivesBone hb:halfAngleBone }
              hb:{guide} ?rule ?bone .
              ?bone rdfs:label ?name .
            } ORDER BY ?bone
        """,
        parameter   = Parameter("guide", "HingeGuide", "H_LeftElbow"),
    ),

    Question(
        number      = 241,
        title       = "What load assumptions are used for each movement guide?",
        result_type = "load context",
        sparql      = """
            SELECT ?guide ?massKg ?yMm ?zMm ?evidence WHERE {
              ?model hb:loadGuide ?guide ; hb:massKg ?massKg ; hb:payloadYMm ?yMm ;
                     hb:payloadZMm ?zMm ; hb:loadEvidence ?evidence .
            } ORDER BY ?guide
        """,
    ),

    Question(
        number      = 242,
        title       = "Which illustrative areas and force ceiling determine stress estimates?",
        result_type = "illustrative areas",
        sparql      = """
            SELECT ?muscleMm2 ?ligamentMm2 ?tendonMm2 ?ceilingN WHERE {
              hb:DemoPolicy hb:muscleArea ?muscleMm2 ; hb:ligamentArea ?ligamentMm2 ;
                hb:tendonArea ?tendonMm2 ; hb:forceCeiling ?ceilingN .
            }
        """,
    ),

    Question(
        number      = 243,
        title       = "Which movements are in the library?",
        result_type = "movements",
        sparql      = """
            SELECT ?movement ?name ?peakDeg ?durationSec ?model WHERE {
              ?movement a hb:Movement ; rdfs:label ?name ; hb:peakDeg ?peakDeg ;
                        hb:durationSec ?durationSec ; hb:modelVersion ?model .
            } ORDER BY ?name
        """,
    ),

    Question(
        number      = 244,
        title       = "Which movements include the {path}?",
        result_type = "movement paths",
        sparql      = """
            SELECT ?movement ?name WHERE {
              ?movement hb:includesPath hb:{path} ; rdfs:label ?name .
            } ORDER BY ?name
        """,
        parameter   = Parameter("path", "TissuePath", "U_LeftBiceps"),
    ),

    Question(
        number      = 245,
        title       = "What torque is required during {cycle}?",
        result_type = "movement samples",
        sparql      = """
            SELECT ?seconds ?degrees ?demandNm ?remainingNm WHERE {
              hb:{cycle} hb:hasSample ?s .
              ?s hb:timeSec ?seconds ; hb:angleDeg ?degrees ;
                 hb:requiredNm ?demandNm ; hb:unresolvedNm ?remainingNm .
            } ORDER BY ?seconds
        """,
        parameter   = Parameter("cycle", "Movement", "Move_LeftElbow_2"),
    ),

    Question(
        number      = 246,
        title       = "What happens to the tissues during {cycle}?",
        result_type = "path samples",
        sparql      = """
            SELECT ?seconds ?path ?lengthMm ?tensionN ?stressMPa ?status WHERE {
              hb:{cycle} hb:hasSample ?sample .
              ?sample hb:timeSec ?seconds ; hb:hasEstimate ?e .
              ?e hb:forPath ?path ; hb:sampleLengthMm ?lengthMm ; hb:estimateStatus ?status .
              OPTIONAL { ?e hb:tensionN ?tensionN ; hb:stressMPa ?stressMPa }
            } ORDER BY ?seconds ?path
        """,
        parameter   = Parameter("cycle", "Movement", "Move_LeftElbow_2"),
    ),

    Question(
        number      = 247,
        title       = "Which bone frames move each skin patch below the reference cut?",
        result_type = "skin patches",
        sparql      = """
            SELECT ?patch ?cutMm ?vertices ?bone ?name WHERE {
              hb:Cover hb:hasSkinPatch ?patch .
              ?patch hb:cutHeightMm ?cutMm ; hb:patchVertices ?vertices ; hb:patchDriver ?bone .
              ?bone rdfs:label ?name .
            } ORDER BY ?patch ?bone
        """,
    ),

    Question(
        number      = 248,
        title       = "How many muscle paths are recorded at each joint group, including zero?",
        result_type = "path coverage",
        sparql      = """
            SELECT ?group ?name (COUNT(DISTINCT ?path) AS ?paths) WHERE {
              ?group a hb:JointComplex ; rdfs:label ?name .
              OPTIONAL { ?path a hb:MusclePath ; hb:spansGroup ?group }
            } GROUP BY ?group ?name ORDER BY ?name
        """,
    ),

    Question(
        number      = 249,
        title       = "Which muscle records are listed directly in the {region}?",
        result_type = "muscle records",
        sparql      = """
            SELECT ?record ?name ?placement ?term WHERE {
              ?record hb:listedIn hb:{region} ; rdfs:label ?name ; hb:pathStatus ?placement ;
                      hb:catalogueEntry/hb:termNumber ?term .
            } ORDER BY ?name
        """,
        parameter   = Parameter("region", "AnatomicalRegion", "R_LeftHand", incoming="listedIn"),
    ),

    Question(
        number      = 250,
        title       = "Which muscle records still lack paths?",
        result_type = "unplaced records",
        sparql      = """
            SELECT ?record ?name ?region ?qualification WHERE {
              ?record a hb:MuscleRecord ; rdfs:label ?name ; hb:listedIn ?region ;
                      hb:catalogueEntry/hb:termQualifier ?qualification .
              FILTER NOT EXISTS { ?path hb:representsRecord ?record }
            } ORDER BY ?region ?name
        """,
    ),

    Question(
        number      = 251,
        title       = "Which named parts belong to the {entry}?",
        result_type = "muscle parts",
        sparql      = """
            SELECT ?part ?name ?term (COUNT(?path) AS ?drawnPaths) WHERE {
              ?part hb:partOfEntry hb:{entry} ; rdfs:label ?name ; hb:termNumber ?term .
              OPTIONAL { ?path hb:representsPart ?part }
            } GROUP BY ?part ?name ?term ORDER BY ?term
        """,
        parameter   = Parameter("entry", "MuscleEntry", "ME_TricepsBrachii", incoming="partOfEntry"),
    ),

    Question(
        number      = 252,
        title       = "How many muscle records have a path in each study region?",
        result_type = "coverage",
        sparql      = """
            SELECT ?region (COUNT(DISTINCT ?record) AS ?records)
                   (COUNT(DISTINCT ?drawn) AS ?withPath) WHERE {
              ?record hb:catalogueEntry/hb:studyRegion ?region .
              OPTIONAL { ?path hb:representsRecord ?record . BIND(?record AS ?drawn) }
            } GROUP BY ?region ORDER BY ?region
        """,
    ),

    Question(
        number      = 253,
        title       = "What does the {muscle} path represent?",
        result_type = "muscle identity",
        sparql      = """
            SELECT ?record ?name ?term ?part WHERE {
              hb:{muscle} hb:representsRecord ?record .
              ?record rdfs:label ?name ; hb:catalogueEntry/hb:termNumber ?term .
              OPTIONAL { hb:{muscle} hb:representsPart ?part }
            }
        """,
        parameter   = Parameter("muscle", "MusclePath", "U_LeftBiceps"),
    ),

    Question(
        number      = 254,
        title       = "Which regional muscle paths are excluded from movement calculations?",
        result_type = "regional attachments",
        sparql      = """
            SELECT ?region ?path ?name ?startBone ?endBone WHERE {
              ?path a hb:RegionalMusclePath ; rdfs:label ?name ;
                    hb:representsRecord/hb:catalogueEntry/hb:studyRegion ?region ;
                    hb:hasPathPoint ?start ; hb:terminalTendon/hb:tendonEndpoint ?end .
              ?start hb:pathOrder ?first ; hb:pathFrame ?startBone .
              FILTER (?first = 1)
              ?end hb:pathFrame ?endBone .
              FILTER NOT EXISTS { ?movement hb:includesPath ?path }
            } ORDER BY ?region ?name
        """,
    ),
)

NUMBERS = [q.number for q in QUESTIONS]
START_QUESTION = 3
# (CQ number, resource ID, wording index). Wording 0 is the canonical title.
EXAMPLES = [
    (222, "C_LeftElbow",       1),
    (220, "B211",              0),
    (213, "R_LeftIndexFinger", 0),
    (212, "R_LeftUpperLimb",   1),
]
CUSTOM_EXAMPLE = """# Change B149 (left radius) to another bone ID.
SELECT ?joint ?bone ?name WHERE {
  ?joint hb:connectsBone hb:B149, ?bone .
  FILTER (?bone != hb:B149)
  ?bone rdfs:label ?name .
} ORDER BY ?name"""


def local(term):
    return "—" if term is None else str(term).removeprefix(BASE)


def eligible(graph, param, node):
    return (
        (node, RDF.type, H[param.rdf_type]) in graph
        and (not param.outgoing or (node, H[param.outgoing], None) in graph)
        and (not param.incoming or (None, H[param.incoming], node) in graph)
    )


def targets(graph, focus, node):
    """Spatial metadata only. The answer itself always comes from SPARQL."""
    if focus == "none":
        return []
    if focus == "complex":
        return [local(node)]
    if focus == "subject":
        return [local(node)]
    if focus == "connections":
        joints = set(graph.subjects(H.connectsBone, node))
        neighbours = {b for j in joints for b in graph.objects(j, H.connectsBone)}
        return sorted(map(local, joints | neighbours | {node}))
    if focus in ("region", "members"):
        groups = graph.transitive_subjects(H.directPartOf, node) if focus == "region" else [node]
        return sorted(
            {local(b) for group in groups for b in graph.subjects(H.memberOfRegion, group)}
        )
    raise ValueError(f"Unknown focus mode {focus}")


@cache
def prepared(question):
    # Parse once for the whole inventory. Use an RDFLib binding for each resource.
    query = question.query
    if question.parameter:
        marker = "hb:{" + question.parameter.name + "}"
        if marker not in query:
            raise ValueError(f"Missing SPARQL parameter in CQ{question.number}")
        query = query.replace(marker, "?inputResource")
    return prepareQuery(query)


def run(graph, index, key=None):
    question = QUESTIONS[index]
    param    = question.parameter
    node     = None
    bindings = {}
    title, query = question.title, question.query
    if param:
        key = key if key is not None else param.default
        node = H[key]
        if not eligible(graph, param, node):
            raise ValueError(
                f"CQ{question.number} needs an eligible {param.rdf_type} ID, got {key}"
            )
        bindings["inputResource"] = node
        label = str(graph.value(node, RDFS.label)).lower()
        title = title.format(**{param.name: label})
        query = query.replace("hb:{" + param.name + "}", "hb:" + key)
    elif key is not None:
        raise ValueError(f"CQ{question.number} takes no parameter")
    results = graph.query(prepared(question), initBindings=bindings)
    return {
        "number":  question.number,
        "title":   title,
        "query":   query,
        "columns": list(map(str, results.vars)),
        "rows":    [[local(cell) for cell in row] for row in results],
        "targets": targets(graph, question.focus, node),
    }


def export_catalogue(graph):
    """Build the default library and compact offline answers for autocomplete."""
    if len(set(NUMBERS)) != len(QUESTIONS):
        raise ValueError("Duplicate competency question number")
    questions = []
    for index, question in enumerate(QUESTIONS):
        default  = run(graph, index)
        param    = question.parameter
        variants = {}
        if param:
            for node in sorted(set(graph.subjects(RDF.type, H[param.rdf_type]))):
                if not eligible(graph, param, node):
                    continue
                key = local(node)
                answer = default if key == param.default else run(graph, index, key)
                variants[key] = {
                    "name":    str(graph.value(node, RDFS.label)).lower(),
                    "rows":    answer["rows"],
                    "targets": answer["targets"],
                }
        questions.append(
            {
                **default,
                "resultType":    question.result_type,
                "parameter":     asdict(param) if param else None,
                "patterns":      [question.title, *question.aliases],
                "preferName":    question.prefer_name,
                "focus":         question.focus,
                "queryTemplate": question.query,
                "variants":      variants,
            }
        )
    if START_QUESTION not in NUMBERS:
        raise ValueError("Invalid default competency question")
    for number, key, wording in EXAMPLES:
        q = questions[NUMBERS.index(number)]
        if key not in q["variants"] or not 0 <= wording < len(q["patterns"]):
            raise ValueError(f"Invalid autocomplete example CQ{number}")
    return {
        "questions":       questions,
        "examples":        EXAMPLES,
        "initialQuestion": START_QUESTION,
        "customExample":   CUSTOM_EXAMPLE,
        "namespace":       BASE,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", nargs="?", type=int, choices=NUMBERS)
    parser.add_argument("key", nargs="?")
    args = parser.parse_args()
    graph = Graph().parse(Path(__file__).resolve().parents[1] / "human_body.ttl")
    for number in [args.number] if args.number else NUMBERS:
        try:
            result = run(graph, NUMBERS.index(number), args.key)
        except ValueError as exc:
            parser.error(str(exc))
        print(result["title"], result["query"], sep="\n")
        for row in [result["columns"], *result["rows"]]:
            print(*row, sep="\t")
