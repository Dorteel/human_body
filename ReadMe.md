# Human Body

- `source.csv` holds the reference bones, meshes, poses, joint groups, connections, motion profiles and benchmarks.
- `human_body.ttl` contains the OWL ontology and RDF instances.
- `human_body/` is the Python package.
    - `ontology.py` defines the vocabulary and its axioms.
    - `populate.py` builds and checks the graph and refreshes the browser snapshot.
    - `queries.py` defines the question templates, parameters, SPARQL and autocomplete catalogue.
- `visualization.html` displays the data, ontology, spatial graph, joint layer and methodology.
- `methodology.md` records ontology engineering decisions and limitations.
- `Requirements.md` lists dependencies, their uses and build instructions.
- `daily report/` contains dated project journal entries.

## Movement

Open **Movement** for a separate 3D view. Select a side, joint and tissue. Turn the model by dragging, zoom with the wheel and choose **Fit** after isolating a structure. CQ231–233 expose ligaments, attachment sites and paths. These are illustrative estimates for selected regions.

The muscle layer adds selected bilateral heads and illustrative terminal tendons. In **Movement**, select a path to see its action and attachments. Use **Only selected path** to disentangle overlapping structures. CQ234–236 cover paths and terminal segments.

Turn on **Skin** for a schematic whole-body envelope. Slide its opacity from transparent to opaque. CQ237–238 describe the mesh and its frame bindings.

Use **Side** in Movement, then **Play**, **Pause** or the angle slider. **Reset** returns to the supplied reference pose. CQ239–240 describe twelve illustrative single-axis guides. The reported change is the difference from each reference path length.

For a load comparison, scrub the elbow to 60° and vary **Added mass**. Scrubbing holds the pose. Playback includes angular acceleration. Inspect the remaining torque and any excluded terms. CQ241–242 and the methodology record the hypothetical inputs. The forces and stresses are teaching estimates with no clinical interpretation.
