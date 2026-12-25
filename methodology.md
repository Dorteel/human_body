# Engineering a static skeleton

## 0.1 · What belongs to a bone?

Imagine lifting your forearm. The radius moves in the room. A mark on the radius stays at the same place in the bone's own coordinate system. This distinction motivates two separate things in the graph, a bone and its pose.

### 1. Domain and scope

Describe one reference adult in one configuration. Use the conventional 206-bone inventory (80 axial, 126 appendicular) as a check on this dataset. Individuals may vary. Record position, orientation, local shape and local connection points. Exclude motion, constraints, soft tissues and forces.

The first competency questions ask which bones exist, how they are named, which bones they connect to and how their shapes and connection points can be placed in the same frame. A missing measurement must remain unknown. The origin is a valid position.

### 2. Reuse decision

Follow [Ontology Development 101](https://protege.stanford.edu/publications/ontology_development/ontology101-noy-mcguinness.html). Defer alignment with anatomical ontologies. Use RDF, RDFS, OWL and XML Schema for representation. Source mesh identifiers are provenance only.

### 3. Terms

Start with skeleton, bone, joint, connection point, pose and mesh. Side, region, inventory division and Latin name describe a bone. A mesh describes shape. A pose relates a bone's local coordinates to the skeleton frame.

### 4. Class hierarchy

A skeleton contains individual bones. Axial bone and appendicular bone are disjoint subclasses of bone. The left and right humeri are distinct records. We defer a taxonomy of bone types until a question needs it.

### 5. Properties

Represent a joint as an entity so the same two bones can meet in more than one place. For example, the radius and ulna share proximal and distal radioulnar joints. Each end of a connection can have its own point expressed relative to its bone.

### 6. Facets

A pose has one translation in millimetres and one orientation. A point belongs to one bone and one joint. Check the concrete dataset separately from OWL inference. Under the open world assumption a missing triple alone cannot establish that a structure is absent.

### 7. Individuals

Build from a table with stable identifiers. Check inventory totals against [SEER](https://training.seer.cancer.gov/anatomy/skeletal/divisions/). Use [Terminologia Anatomica](https://fipat.library.dal.ca/wp-content/uploads/2020/09/FIPAT-TA2-Part-2.pdf) as a terminology reference. Keep laterality separate from the Latin base name.

## 0.2 · From the table to a spatial graph

### Scope and identifiers

The table contains 206 bone rows and 309 connection rows. A B key identifies a bone across the CSV, graph and viewer. Missing numbers are intentional. Joint keys use two bone numbers and a sequence number. The sequence distinguishes multiple connections between the same pair. Human-readable names can repeat.

The inventory includes one sternum, two hip bones, a sacrum and a coccyx. It excludes teeth and variable accessory sesamoids. The hyoid has no direct bony joint. The three ossicles on each side form a chain. Soft-tissue attachments to surrounding structures are outside this model.

### What counts as a connection?

Each Joint record describes a pairwise relationship. Its name can refer to an articulation, a component of a larger joint, or a complex. The count of records therefore cannot be interpreted as the number of human joints. The elbow, for example, has separate humeroulnar, humeroradial and proximal radioulnar records. The spatial graph draws the line from one bone origin through the two estimated points to the other origin. This line is a visualization aid.

The first connectivity pass is an author-curated anatomical hypothesis. See the [OpenStax upper limb reference](https://openstax.org/books/anatomy-and-physiology/pages/8-2-bones-of-the-upper-limb) for the example. There has been no comprehensive anatomical review. Skull contacts and small carpal and tarsal contacts in particular need review. Spinal contacts are grouped by adjacent levels. The rib ends appear open anteriorly because costal cartilage is outside the inventory. No evidence is inferred from proximity alone.

### Shape and pose

[OrganUI's model and manifest](https://github.com/organui/skeleton-3d/tree/main/public/models) supply simplified surfaces from one BodyParts3D 3.0 adult male. The mesh identifiers retain the names in that conversion. Three sternum parts were combined by concatenating vertices and offsetting triangle indices. The coccyx and six ossicles have no corresponding mesh. All seven have inventory entries and no invented spatial values. They are searchable but absent from both spatial views.

1. Restore the glTF node transforms and divide display coordinates by 0.0025 to recover nominal millimetres. Keep the centre of the original selection's bounds as world origin. Positive X points to the subject's left, positive Y superiorly and positive Z anteriorly.
2. Use the arithmetic mean of the vertices for each bone's position. This point may lie outside a curved bone. It is not a centre of mass.
3. Set local Y to the principal direction of greatest vertex variance, with its largest absolute component positive. Normalize the cross product of Y with world Z for local X. Local Z is X cross Y. Store this rotation as a unit quaternion in X Y Z W order. These axes depend on mesh sampling and can be unstable for nearly symmetric objects. They are unsuitable as anatomical joint axes.
4. Subtract the origin and apply the inverse rotation to express vertices in the local frame. Round to 0.02 mm increments for storage. That precision describes encoding only. Surface accuracy is limited by the source and simplification.
5. To place any local point, rotate it by the pose quaternion, then add the position. The viewer applies the identical transform to mesh vertices and connection points.

Each meshBase64 field decodes to little-endian binary. The first 6 times the vertex count bytes contain signed 16-bit XYZ triples in units of 0.02 mm. Remaining bytes contain unsigned 16-bit triples of zero-based vertex indices. The graph's csvKey identifies this payload in source.csv. Keep the CSV as plain text because some spreadsheets truncate long cells.

### Connection points and uncertainty

Choose candidate bone pairs anatomically first. For each pair with surfaces, find the vertex on A with the smallest Euclidean distance to a vertex on B and retain both vertices. For proximal and distal radioulnar and tibiofibular contacts restrict both searches to the corresponding superior or inferior half relative to each vertex mean. Store localA and localB separately. The surfaces need not touch. For example, the ethmoid and nasal meshes have about 9 mm separation at the nearest vertices. The values require anatomical review.

The 608 EstimatedPoint instances describe geometric proxies. They do not measure articular areas, tendon insertions, ligament attachments or rotation centres. An absent mesh leaves both endpoints of that record unknown. There are five such records. Future work can add reviewed landmarks alongside the estimates.

### Competency questions and checks

The natural-language questions and executable SPARQL live together in queries.py. The Queries control shows each result as of the most recent build.

| Question | Expected result for this snapshot |
| --- | --- |
| CQ1 · What is in the inventory? | 206 named bones with Latin labels |
| CQ2 · How is the inventory divided? | 80 axial and 126 appendicular |
| CQ3 · Which joints involve the left radius? | Five records, including two with the ulna |
| CQ4 · Where is the left radius? | One pose with seven components |
| CQ5 · Which estimated points lie on it? | Five local coordinate triples |
| CQ6 · Which bones lack surfaces? | Coccyx and six ossicles |
| CQ7 · Which bones have no recorded joint? | Hyoid |
| CQ8 · How is its geometry retrieved? | Key B149 and 1,359 vertices |

The builder checks keys, references, divisions, quaternion norms, mesh indices and membership of local points in their surfaces. It serializes and reads the graph before executing the questions. OWL functional properties express at most one value in this static version. Multiple poses over time would require revisiting that choice. No reasoner or motion solver is used.

### Attribution

BodyParts3D, © The Database Center for Life Science licensed under CC Attribution-Share Alike 2.1 Japan. Adapted from [OrganUI's simplified meshes](https://github.com/organui/skeleton-3d/blob/main/docs/MODEL_PROVENANCE.md). The geometry and derived spatial data remain under [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en). This is an educational reference model.
