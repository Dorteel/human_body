"""Run all competency questions, or pass a question number and optional bone ID."""
from pathlib import Path
import re
import sys
from rdflib import Graph

PREFIX = """PREFIX hb: <https://github.com/Dorteel/human_body#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
"""
QUESTIONS = [
    ("Which bones belong to the skeleton and what are their Latin names?", """
SELECT ?id ?bone ?latin ?region WHERE {
  hb:reference hb:hasBone ?id .
  ?id rdfs:label ?bone ; hb:latinName ?latin ; hb:region ?region .
} ORDER BY ?bone"""),
    ("How many bones are in each division?", """
SELECT ?division (COUNT(?b) AS ?count) WHERE {
  ?division rdfs:subClassOf hb:Bone .
  ?b a ?division .
} GROUP BY ?division ORDER BY ?division"""),
    ("Which bones connect to the left radius and through which joints?", """
SELECT ?joint ?neighbour WHERE {
  ?j hb:connectsBone hb:B149, ?other ; rdfs:label ?joint .
  FILTER (?other != hb:B149)
  ?other rdfs:label ?neighbour .
} ORDER BY ?joint ?neighbour"""),
    ("Where is the left radius and how is it oriented?", """
SELECT ?x ?y ?z ?qx ?qy ?qz ?qw WHERE {
  hb:B149 hb:hasPose ?p .
  ?p hb:xMm ?x ; hb:yMm ?y ; hb:zMm ?z ;
     hb:qX ?qx ; hb:qY ?qy ; hb:qZ ?qz ; hb:qW ?qw .
}"""),
    ("Where are the estimated connection points on the left radius?", """
SELECT ?joint ?x ?y ?z WHERE {
  ?j hb:hasPoint ?p ; rdfs:label ?joint .
  ?p a hb:EstimatedPoint ; hb:onBone hb:B149 ;
     hb:localXMm ?x ; hb:localYMm ?y ; hb:localZMm ?z .
} ORDER BY ?joint ?x"""),
    ("Which bones lack a recorded mesh?", """
SELECT ?bone WHERE {
  ?b a hb:Bone ; rdfs:label ?bone .
  FILTER NOT EXISTS { ?b hb:hasMesh ?m }
} ORDER BY ?bone"""),
    ("Which bones have no recorded joint?", """
SELECT ?bone WHERE {
  ?b a hb:Bone ; rdfs:label ?bone .
  FILTER NOT EXISTS { ?j hb:connectsBone ?b }
} ORDER BY ?bone"""),
    ("How can I find the surface geometry of the left radius?", """
SELECT ?key ?source ?vertices WHERE {
  hb:B149 hb:hasMesh ?m .
  ?m hb:csvKey ?key ; hb:sourceMesh ?source ; hb:vertexCount ?vertices .
}"""),
]


def run(graph, index, bone="B149"):
    if not re.fullmatch(r"B[0-9]{3}", bone):
        raise ValueError("Expected a bone key such as B149")
    title, body = QUESTIONS[index]
    query = PREFIX + body.strip().replace("hb:B149", "hb:" + bone)
    results = graph.query(query)
    return dict(title=title.replace("the left radius", bone) if bone != "B149" else title,
                query=query, columns=list(map(str, results.vars)),
                rows=[[str(cell).removeprefix("https://github.com/Dorteel/human_body#")
                       for cell in row] for row in results])


if __name__ == "__main__":
    graph = Graph().parse(Path(__file__).resolve().parents[1] / "human_body.ttl")
    for i in [int(sys.argv[1])-1] if len(sys.argv)>1 else range(len(QUESTIONS)):
        result = run(graph, i, sys.argv[2] if len(sys.argv)>2 else "B149")
        print(result["title"], result["query"], sep="\n")
        for row in [result["columns"], *result["rows"]]:
            print(*row, sep="\t")
