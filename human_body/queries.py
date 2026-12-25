"""The query catalogue shared by the CLI and the offline viewer.

Run python -B -m human_body.queries [number [bone_or_region_id]].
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
)

NUMBERS = [q.number for q in QUESTIONS]
START_QUESTION = 3
# (CQ number, resource ID, wording index). Wording 0 is the canonical title.
EXAMPLES = [(220, "B211", 0), (213, "R_LeftIndexFinger", 0), (212, "R_LeftUpperLimb", 1)]
CUSTOM_EXAMPLE = """# Change B149 (left radius) to another bone ID.
SELECT ?joint ?bone ?name WHERE {
  ?joint hb:connectsBone hb:B149, ?bone .
  FILTER (?bone != hb:B149)
  ?bone rdfs:label ?name .
} ORDER BY ?name"""


def local(term):
    return str(term).removeprefix(BASE)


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
