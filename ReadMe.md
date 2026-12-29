# Human Body

Open [the movement library](visualization.html#movement) locally or start with [the left elbow carrying 2 kg](visualization.html#Move_LeftElbow_2). Select the short head of the biceps and press **Play**. The estimates use illustrative inputs and limited anatomy.

- `source.csv` holds the reference bones, meshes, poses, joint groups, connections, motion profiles benchmarks, muscle terms, tissue paths, the skin envelope, load models and movement recipes.
- `human_body.ttl` contains the OWL ontology and RDF instances.
- `human_body/` is the Python package.
    - `ontology.py` defines the vocabulary and its axioms.
    - `populate.py` builds and checks the graph and refreshes the browser snapshot.
    - `queries.py` defines the question templates, parameters, SPARQL and autocomplete catalogue.
- `visualization.html` displays the data, ontology, spatial graph, joints, movement experiments and methodology.
- `methodology.md` records ontology engineering decisions and limitations.
- `Requirements.md` lists dependencies, their uses and build instructions.
- `daily report/` contains dated project journal entries.

## Muscle inventory

Open [Muscles](visualization.html#muscles). Choose a region or search for a muscle by name, alias or printed TA2 number. **Without a 3D path** lists terms with no matching drawing. [Triceps brachii](visualization.html#ME_TricepsBrachii) shows how several heads can belong to one muscle. Opening a part limits the 3D links to that part.

CQ249–253 distinguish catalogue terms, regional records, parts and illustrative paths. Parts and groups contribute no additional regional records. A series can stand for several muscles. Some entries describe variants or sex-specific structures. See the [methodology](methodology.md) for the reference selection and remaining gaps.

To inspect a placement, open [the back](visualization.html#U_LeftTrapeziusTransverseFibres), [head](visualization.html#U_LeftMasseterSuperficialPart), [chest](visualization.html#U_LeftPectoralisMajorSternocostalPart), [abdomen](visualization.html#U_LeftRectusAbdominis), [hand](visualization.html#U_LeftAbductorPollicisBrevis) or [foot](visualization.html#U_LeftAbductorHallucis). The **View** menu in Movement switches between regional reference poses and the movement library. CQ254 lists the paths excluded from movement calculations.

In v8.3, 84 of 550 regional records have at least one illustrative 3D path. The other 466 lack a path. See CQ252 for a breakdown. The inventory includes series with unresolved members and terms with unresolved laterality. It cannot establish a full individual muscle count.

## Movement

Open **Movement** for a separate 3D view. Select a side, joint and tissue. Turn the model by dragging, zoom with the wheel and choose **Fit** after isolating a structure. CQ231–233 expose ligaments, attachment sites and paths. These are illustrative estimates for selected regions.

The muscle layer adds selected bilateral heads and illustrative terminal tendons. In **Movement**, select a path to see its action and attachments. Use **Only selected path** to disentangle overlapping structures. CQ234–236 cover paths and terminal segments.

Turn on **Skin** for a schematic whole-body envelope. Slide its opacity from transparent to opaque. CQ237–238 describe the mesh and its frame bindings.

Use **Side** in Movement, then **Play**, **Pause** or the angle slider. **Reset** returns to the supplied reference pose. CQ239–240 describe twelve illustrative single-axis guides. The reported change is the difference from each reference path length.

For a load comparison, scrub the elbow to 60° and vary **Added mass**. Scrubbing holds the pose. Playback includes angular acceleration. Inspect the remaining torque and any excluded terms. CQ241–242 and the methodology record the hypothetical inputs. The forces and stresses are teaching estimates with no clinical interpretation.

## Replay and export

Select **Movement → Movement library → Left elbow flexion with 2 kg added** and press **Play**. Select the biceps path for its cycle graph. Switch to 0 kg and compare. For a custom experiment change the peak angle or duration and adjust the mass.

- **Save** keeps the recipe in this browser if local storage is available.
- **Export** downloads the entire cycle with 101 samples as JSON-LD. Use the same model version to resolve the referenced anatomy and assumptions.
- **Import** recomputes a saved recipe from its settings. Keep the downloaded file when moving to another browser or computer.
- CQ243–246 query the 24 built-in cycles and their five stored instants each. Custom settings do not rewrite the reference graph.

The envelope, hinge guides, force model and limited set of muscle and ligament paths are illustrative. Unmodelled anatomy and unknown parameters remain open work.
