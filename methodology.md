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
