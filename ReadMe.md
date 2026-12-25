# Human Body

- `source.csv` holds the reference bones, meshes, poses and connections.
- `human_body.ttl` contains the OWL ontology and RDF instances.
- `human_body/` is the Python package.
    - `ontology.py` defines the vocabulary and its axioms.
    - `populate.py` builds the graph and refreshes the browser snapshot.
    - `queries.py` defines the question templates, parameters, SPARQL and autocomplete catalogue.
- `visualization.html` displays the data, ontology, spatial graph and methodology.
- `methodology.md` records ontology engineering decisions and limitations.
- `Requirements.md` lists dependencies, their uses and build instructions.
- `daily report/` contains dated project journal entries.
