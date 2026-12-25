"""Build the graph and refresh the self-contained HTML from the same records."""
import base64
import csv
import json
import math
from pathlib import Path
import struct
import markdown
from rdflib import Literal, Graph
from rdflib.namespace import RDF, RDFS
from .ontology import H, DATA, CLASSES, blueprint
from .queries import QUESTIONS, run

ROOT = Path(__file__).resolve().parents[1]


def require(test, message):
    if not test:
        raise ValueError(message)


def numbers(value, size):
    values = list(map(float, value.split()))
    require(len(values) == size and all(map(math.isfinite, values)), value)
    return values


def populate(rows):
    g = blueprint()
    g.add((H.reference, RDF.type, H.Skeleton))
    bones = {}
    surfaces = {}

    def add(node, key, value):
        g.add((node, H[key], Literal(value, datatype=DATA[key][1])))

    def vector(node, keys, values):
        for key, value in zip(keys.split(), values, strict=True):
            add(node, key, value)

    require(len({r['id'] for r in rows}) == len(rows), "Duplicate key")
    for r in rows:
        key = r['id']
        require(r['kind'] in ('bone', 'joint') and r['name'], key)
        g.add((H[key], RDFS.label, Literal(r['name'], lang='en')))
        if r['kind'] != 'bone':
            continue
        bone = bones[key] = H[key]
        require(r['division'] in ('Axial', 'Appendicular'), key)
        g.add((H.reference, H.hasBone, bone))
        g.add((bone, RDF.type, H.Bone))
        g.add((bone, RDF.type, H[r['division']+'Bone']))
        for field in ('region', 'side', 'latin'):
            require(r[field], key)
            add(bone, 'latinName' if field == 'latin' else field, r[field])
        if not r['meshBase64']:
            require(not any(r[k] for k in ('vertices','sourceMesh','positionXYZ','quaternionXYZW')), key)
            continue
        pose, mesh = H[key+'_pose'], H[key+'_mesh']
        g.add((bone, H.hasPose, pose))
        g.add((pose, RDF.type, H.Pose))
        vector(pose, 'xMm yMm zMm', numbers(r['positionXYZ'], 3))
        q = numbers(r['quaternionXYZW'], 4)
        require(abs(math.hypot(*q)-1) < 1e-6, key)
        vector(pose, 'qX qY qZ qW', q)
        n = int(r['vertices'])
        raw = base64.b64decode(r['meshBase64'], validate=True)
        require(0 < n*6 < len(raw) and len(raw)%6 == 0, key)
        require(all(i < n for i, in struct.iter_unpack('<H', raw[n*6:])), key)
        surfaces[key] = set(struct.iter_unpack('<hhh', raw[:n*6]))
        g.add((bone, H.hasMesh, mesh))
        g.add((mesh, RDF.type, H.Mesh))
        add(mesh, 'csvKey', key)
        add(mesh, 'sourceMesh', r['sourceMesh'])
        add(mesh, 'vertexCount', n)
    for r in rows:
        if r['kind'] != 'joint':
            continue
        key = r['id']
        g.add((H[key], RDF.type, H.Joint))
        require(r['boneA'] != r['boneB'], key)
        for end in 'AB':
            b = r['bone'+end]
            g.add((H[key], H.connectsBone, bones[b]))
            if r['local'+end]:
                xyz = numbers(r['local'+end], 3)
                quantized = tuple(round(v*50) for v in xyz)
                require(quantized in surfaces[b] and [i/50 for i in quantized] == xyz, key)
                point = H[key+'_'+end]
                g.add((H[key], H.hasPoint, point))
                g.add((point, RDF.type, H.EstimatedPoint))
                g.add((point, RDF.type, H.ConnectionPoint))
                g.add((point, H.onBone, bones[b]))
                vector(point, 'localXMm localYMm localZMm', xyz)
    require(len(bones)==206 and len(set(g.subjects(RDF.type, H.AxialBone)))==80,
            'Expected the reference inventory of 80 + 126')
    return g


def build():
    with (ROOT/'source.csv').open(encoding='utf8', newline='') as f:
        rows = list(csv.DictReader(f))
    graph = populate(rows)
    ttl = graph.serialize(format='turtle')
    parsed = Graph().parse(data=ttl, format='turtle')
    require(len(parsed)==len(graph), 'Unexpected change in triple count')
    answers = [run(parsed, i) for i in range(len(QUESTIONS))]
    html = ROOT/'visualization.html'
    template = html.read_text(encoding='utf8')
    start = '<script id="snapshot" type="application/json">'
    before, rest = template.split(start, 1)
    after = rest.split('</script>', 1)[1]
    doc = (ROOT/'methodology.md').read_text(encoding='utf8')
    classes = {k: [str(graph.value(H[k], RDFS.subClassOf) or "—").split("#")[-1], v] for k,v in CLASSES.items()}
    files = {str(f.relative_to(ROOT)): f.read_text(encoding="utf8")
             for f in [ROOT/"methodology.md", ROOT/"ReadMe.md", ROOT/"Requirements.md",
                       *sorted((ROOT/"human_body").glob("*.py"))]
             if f.name in {"methodology.md","ReadMe.md","Requirements.md","queries.py","ontology.py","populate.py"}}
    data = dict(files=files, classes=classes, records=rows, questions=answers, triples=len(parsed), ttl=ttl,
                schema=blueprint().serialize(format='turtle'),
                document=markdown.markdown(doc, extensions=['tables']))
    snapshot = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    (ROOT/'human_body.ttl').write_text(ttl, encoding='utf8')
    html.write_text(before+start+snapshot+'</script>'+after, encoding='utf8')
    print(len(parsed), 'triples. Query row counts:', [len(a['rows']) for a in answers])


if __name__ == '__main__':
    build()
