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

## v1.1 · Competency questions for the static skeleton

The 210 questions below are candidates for review. Each asks what a user should be able to learn from the ontology, a specific skeleton, or the evidence behind the model. For example, CQ11 asks about bone types. CQ169 asks which individual bones instantiate a type. CQ173 needs evidence of absence. A missing record alone only establishes a gap in our data.

### OD01 · Classes and individuals

Use classes for anatomical concepts, including lateralized concepts. In the proposed hierarchy, LeftFemur is a subclass of Femur, which is a subclass of Bone. The reference body's left femur is an individual of LeftFemur. A physical left femur and its digital representation can both instantiate this class. We defer modeling the distinction between them. This decision guides the next ontology revision. The current graph still represents laterality with the side property.

### Reading the catalogue alongside the viewer

The catalogue uses CQ01 through CQ210. The viewer retains its eight original query numbers from version 0.2. The table maps those saved queries to related catalogue questions. Some cover only part of a question or a single example.

| Viewer query | Catalogue references | Current coverage |
| --- | --- | --- |
| CQ1 | CQ04, CQ05, CQ08, CQ22 | Names, keys and regions for the reference inventory |
| CQ2 | CQ25, CQ26 | Counts by division |
| CQ3 | CQ53, CQ61, CQ63 | Named connections and neighbours of the left radius |
| CQ4 | CQ107, CQ116, CQ157 | Translation and orientation of the left radius |
| CQ5 | CQ146, CQ148 | Estimated joint points on the left radius |
| CQ6 | CQ196 | Inventory entries without a mesh |
| CQ7 | CQ65 | Bones without a recorded connection |
| CQ8 | CQ80 | Mesh key, source and vertex count for the left radius |

The viewer draws a straight edge between bone origins. Selecting an edge reveals all joint records for that pair. For example, the radius and ulna share one edge and two radioulnar joints. Estimated surface points remain separate data. Counting edges and counting joints answer different questions.

With Live SPARQL off, the viewer displays saved answers. Switch it on to edit a query or run a custom query against the embedded Turtle graph. Return bone and joint identifiers to highlight the results in 3D.

### How to review a question

For each accepted question, record its inputs, expected output, required classes and properties, answering method, example answer and validation status. Definitions call for ontology axioms. Retrieval and aggregation fit SPARQL. Distances, volumes and shortest paths may require additional computation. For validation, specify the scope of the dataset and how to interpret missing evidence.

### 1. Bone identification and nomenclature

- **CQ01** — What is a bone?
- **CQ02** — Which bones exist in the human body?
- **CQ03** — How many bones are there in the human body?
- **CQ04** — What is the English name of a given bone?
- **CQ05** — What is the Latin name of a given bone?
- **CQ06** — What alternative names does a given bone have?
- **CQ07** — Which bone corresponds to a given anatomical name?
- **CQ08** — What is the unique identifier of a given bone?
- **CQ09** — Which bones share the same anatomical name?
- **CQ10** — How can two bones of the same anatomical type be distinguished?

### 2. Bone classification

- **CQ11** — What types of bones exist?
- **CQ12** — To which type does a given bone belong?
- **CQ13** — Which bones belong to a given type?
- **CQ14** — How many bones belong to a given type?
- **CQ15** — What are the defining characteristics of a given bone type?
- **CQ16** — Which bone types are subtypes of another bone type?
- **CQ17** — Can a bone belong to multiple bone classifications?
- **CQ18** — Which bone classifications are mutually exclusive?
- **CQ19** — Which bones belong to the same anatomical type as a given bone?

### 3. Anatomical organization and mereology

- **CQ20** — What are the constituent parts of the human skeleton?
- **CQ21** — Which bones constitute a given anatomical region?
- **CQ22** — To which anatomical region does a given bone belong?
- **CQ23** — Which anatomical regions constitute another anatomical region?
- **CQ24** — Which anatomical regions contain a given anatomical region?
- **CQ25** — Which bones constitute the axial skeleton?
- **CQ26** — Which bones constitute the appendicular skeleton?
- **CQ27** — How many bones constitute a given anatomical region?
- **CQ28** — Can a bone belong to multiple anatomical regions?
- **CQ29** — Which anatomical structures are parts of a given bone?
- **CQ30** — Which bones are composed of multiple fused anatomical structures?
- **CQ31** — Which anatomical structures form shared boundaries between regions?
- **CQ32** — What is the complete part-whole hierarchy of a given bone?

### 4. Laterality and symmetry

- **CQ33** — On which side of the body is a given bone located?
- **CQ34** — Which bones belong to the left side of the body?
- **CQ35** — Which bones belong to the right side of the body?
- **CQ36** — Which bones are unpaired?
- **CQ37** — Which bones occur in bilateral pairs?
- **CQ38** — What is the contralateral counterpart of a given bone?
- **CQ39** — Does a given bone have a contralateral counterpart?
- **CQ40** — Which bones are situated on the anatomical midline?
- **CQ41** — Which bilateral bones are geometrically symmetrical?
- **CQ42** — To what extent do two contralateral bones differ geometrically?

### 5. Joints and articulations

- **CQ43** — What is a joint?
- **CQ44** — Which joints exist in the human body?
- **CQ45** — How many joints exist in the human body?
- **CQ46** — What is the English name of a given joint?
- **CQ47** — What is the Latin name of a given joint?
- **CQ48** — What types of joints exist?
- **CQ49** — To which type does a given joint belong?
- **CQ50** — Which joints belong to a given type?
- **CQ51** — Which bones participate in a given joint?
- **CQ52** — How many bones participate in a given joint?
- **CQ53** — In which joints does a given bone participate?
- **CQ54** — How many joints does a given bone participate in?
- **CQ55** — Which joints involve more than two bones?
- **CQ56** — Which joints consist of multiple articulations?
- **CQ57** — Which articulations constitute a given joint?
- **CQ58** — Can two bones participate together in multiple articulations?
- **CQ59** — Which joints have a contralateral counterpart?
- **CQ60** — To which anatomical region does a given joint belong?

### 6. Skeletal connectivity and topology

- **CQ61** — Which bones are directly connected to a given bone?
- **CQ62** — Are two given bones directly connected?
- **CQ63** — Through which joints are two given bones connected?
- **CQ64** — How many distinct bones are directly connected to a given bone?
- **CQ65** — Which bones have no direct connection to another bone?
- **CQ66** — Which bones are connected to exactly one other bone?
- **CQ67** — Which bone has the largest number of direct skeletal connections?
- **CQ68** — Are two given bones indirectly connected?
- **CQ69** — What is the shortest path between two given bones?
- **CQ70** — Which bones lie along a given skeletal path?
- **CQ71** — Which joints lie along a given skeletal path?
- **CQ72** — Are there multiple skeletal paths between two given bones?
- **CQ73** — Which bones form closed skeletal chains?
- **CQ74** — Which bones constitute a connected component of the skeleton?
- **CQ75** — Which bones connect two anatomical regions?
- **CQ76** — Which joints connect two anatomical regions?
- **CQ77** — Which bone's removal would disconnect a connected component?
- **CQ78** — Which joint's removal would disconnect a connected component?

### 7. Bone geometry

- **CQ79** — What is the geometry of a given bone?
- **CQ80** — How is the geometry of a given bone represented?
- **CQ81** — What is the length of a given bone?
- **CQ82** — What is the width of a given bone?
- **CQ83** — What is the depth of a given bone?
- **CQ84** — What is the volume of a given bone?
- **CQ85** — What is the surface area of a given bone?
- **CQ86** — What is the geometric centre of a given bone?
- **CQ87** — What are the principal geometric axes of a given bone?
- **CQ88** — What is the bounding box of a given bone?
- **CQ89** — Which points constitute the surface of a given bone?
- **CQ90** — Which anatomical structures constitute the geometry of a given bone?
- **CQ91** — Which bones have similar geometries?
- **CQ92** — Which bones have a geometric representation available?

### 8. Coordinate systems

- **CQ93** — Which coordinate systems exist in our model?
- **CQ94** — What is the global coordinate system of the human body?
- **CQ95** — What is the origin of the global coordinate system?
- **CQ96** — What do the global coordinate system's three axes represent anatomically?
- **CQ97** — What units of measurement are used?
- **CQ98** — Does each bone have its own local coordinate system?
- **CQ99** — What is the origin of a given bone's local coordinate system?
- **CQ100** — How are the axes of a bone's local coordinate system defined?
- **CQ101** — In which coordinate system is a given point expressed?
- **CQ102** — How can a local coordinate be transformed into a global coordinate?
- **CQ103** — How can a global coordinate be transformed into a local coordinate?
- **CQ104** — How can a coordinate be transformed between two bones' local coordinate systems?

### 9. Position

- **CQ105** — What is the position of a given bone?
- **CQ106** — Which point on the bone defines its position?
- **CQ107** — What are the global Cartesian coordinates of a given bone?
- **CQ108** — What is the position of a given bone relative to another bone?
- **CQ109** — What is the distance between the origins of two bones?
- **CQ110** — What is the minimum distance between the surfaces of two bones?
- **CQ111** — Which bone is spatially closest to a given bone?
- **CQ112** — Which bones are located within a specified distance of a given point?
- **CQ113** — Which bones occupy a given spatial region?
- **CQ114** — Which bones intersect geometrically?
- **CQ115** — Which bones are in physical contact in the reference configuration?

### 10. Orientation

- **CQ116** — What is the orientation of a given bone?
- **CQ117** — How is the orientation of a given bone represented?
- **CQ118** — Relative to which coordinate system is the orientation expressed?
- **CQ119** — What is the orientation of a given bone relative to another bone?
- **CQ120** — What is the angle between the longitudinal axes of two given bones?
- **CQ121** — Which direction does a given bone's longitudinal axis point towards?
- **CQ122** — What are the global directions of a bone's local coordinate axes?
- **CQ123** — Which bones have parallel principal axes within a specified tolerance?
- **CQ124** — Which bones have perpendicular principal axes within a specified tolerance?

### 11. Anatomical spatial relationships

- **CQ125** — Which bones are superior to a given bone?
- **CQ126** — Which bones are inferior to a given bone?
- **CQ127** — Which bones are anterior to a given bone?
- **CQ128** — Which bones are posterior to a given bone?
- **CQ129** — Which bones are medial to a given bone?
- **CQ130** — Which bones are lateral to a given bone?
- **CQ131** — Which bones are proximal to a given bone along a limb?
- **CQ132** — Which bones are distal to a given bone along a limb?
- **CQ133** — Which bones are ipsilateral to a given bone?
- **CQ134** — Which bones are contralateral to a given bone?
- **CQ135** — Which bones lie between two given bones?
- **CQ136** — Which bones surround a given anatomical space?

### 12. Anatomical landmarks and attachment points

- **CQ137** — What is an anatomical landmark?
- **CQ138** — Which anatomical landmarks exist on a given bone?
- **CQ139** — To which bone does a given anatomical landmark belong?
- **CQ140** — What is the English name of a given landmark?
- **CQ141** — What is the Latin name of a given landmark?
- **CQ142** — What types of anatomical landmarks exist?
- **CQ143** — Which landmarks participate in skeletal articulations?
- **CQ144** — Which attachment points exist on a given bone?
- **CQ145** — What is attached at a given attachment point?
- **CQ146** — What are the local coordinates of a given attachment point?
- **CQ147** — What are the global coordinates of a given attachment point?
- **CQ148** — Which attachment points participate in a given joint?
- **CQ149** — Which attachment points on two different bones correspond to one another?
- **CQ150** — What is the distance between two corresponding attachment points?
- **CQ151** — Can multiple structures share an attachment point?
- **CQ152** — Can a structure have multiple attachment points on the same bone?
- **CQ153** — Is a given attachment represented by a point, a line or an area?
- **CQ154** — Which attachment points are located on the surface of a given bone?
- **CQ155** — Which attachment points are estimated and which are anatomically documented?

### 13. Pose and skeletal configuration

- **CQ156** — What is a pose?
- **CQ157** — What constitutes the pose of a given bone?
- **CQ158** — Which bone does a given pose describe?
- **CQ159** — What is a skeletal configuration?
- **CQ160** — Which bone poses constitute a given skeletal configuration?
- **CQ161** — What is the reference configuration of the skeleton?
- **CQ162** — Does every bone have a pose in the reference configuration?
- **CQ163** — Can a bone have multiple poses in different configurations?
- **CQ164** — Which geometric properties remain unchanged across different poses?
- **CQ165** — Which spatial properties depend on the skeletal configuration?
- **CQ166** — What is the complete transformation required to place a given bone in the reference configuration?

### 14. Reference body and individual variation

- **CQ167** — Which human body does a given skeleton belong to?
- **CQ168** — Which skeleton does a given bone belong to?
- **CQ169** — Which bones are instances of a given anatomical bone type?
- **CQ170** — Which bones correspond to one another across different human bodies?
- **CQ171** — How many bones does a particular individual have?
- **CQ172** — Which bones are expected to occur in a conventional reference skeleton?
- **CQ173** — Which expected bones are absent from a particular skeleton?
- **CQ174** — Which additional bones are present in a particular skeleton?
- **CQ175** — Which bones exhibit anatomical variation?
- **CQ176** — Which anatomical properties belong to the general concept of a bone type?
- **CQ177** — Which anatomical properties belong to an individual bone?

### 15. Provenance and epistemic status

- **CQ178** — What is the source of a given anatomical assertion?
- **CQ179** — What is the source of a given bone's geometry?
- **CQ180** — What is the source of a given bone's position?
- **CQ181** — What is the source of a given bone's orientation?
- **CQ182** — What is the source of a given skeletal connection?
- **CQ183** — What is the source of a given anatomical name?
- **CQ184** — Which assertions were obtained directly from source data?
- **CQ185** — Which assertions were computationally derived?
- **CQ186** — Which assertions were manually introduced?
- **CQ187** — Which assertions are estimates?
- **CQ188** — How was a given estimate calculated?
- **CQ189** — What is the uncertainty associated with a given measurement?
- **CQ190** — Which assertions have been anatomically verified?
- **CQ191** — Which assertions remain unverified?
- **CQ192** — Which assertions have conflicting sources?

### 16. Completeness and consistency

- **CQ193** — Which bones lack an English name?
- **CQ194** — Which bones lack a Latin name?
- **CQ195** — Which bones lack a classification?
- **CQ196** — Which bones lack a geometric representation?
- **CQ197** — Which bones lack a position?
- **CQ198** — Which bones lack an orientation?
- **CQ199** — Which bones lack a local coordinate system?
- **CQ200** — Which recorded joints lack participating bones?
- **CQ201** — Which joints lack corresponding connection points?
- **CQ202** — Which connection points lack coordinates?
- **CQ203** — Which connection points are inconsistent with their bone's geometry?
- **CQ204** — Which paired bones lack a recorded contralateral counterpart?
- **CQ205** — Which individuals have contradictory classifications?
- **CQ206** — Which individuals have contradictory laterality assignments?
- **CQ207** — Which skeletal connections have been duplicated?
- **CQ208** — Which spatial measurements lack a unit of measurement?
- **CQ209** — Which spatial assertions lack a reference coordinate system?
- **CQ210** — Which assertions lack provenance?

## v1.2 · Anatomical regions and bone descriptions

### 1. Scope and competency questions

A region groups anatomical structures. Its location follows its members as the body moves. It has no independent 3D boundary. This cycle covers regional membership and two short descriptions per bone. Functions remain plain text.

Six questions from the review are now executable. CQ212 means “What is the left upper limb made of?” Here the answer lists its immediate regions. CQ214 asks for individual bones.

| ID | Question | Example answer or check |
| --- | --- | --- |
| CQ212 | What anatomical regions constitute the left upper limb? | Left shoulder, arm, elbow, forearm, wrist and hand |
| CQ213 | Where is the left index finger? | Left fingers → left hand → left upper limb → limbs → human body |
| CQ214 | Which bones belong directly to a given region? | The left index finger has a proximal, middle and distal phalanx. |
| CQ219 | What is this bone and where is it? | Return its anatomical description. |
| CQ220 | What does this bone do? | Return its functional description. |
| CQ221 | Which bones lack regional membership or either description? | Report each missing field by bone ID. |

### 2. Reuse the v1.1 ontology

Keep the existing bone identifiers, classes, poses, meshes and joint records. Retain the original `region` string for compatibility. Review broad labels such as “Arm & forearm” bone by bone before assigning precise memberships. A label alone cannot distinguish the two regions.

### 3. Terms and agreed grouping

Indentation means “part of”. Each line lists the immediate children of the named group. Paired regions have left and right counterparts in the reference body.

- **Human body** → Head, Neck, Trunk, Limbs
    - **Head** → Cranial region, Facial region, Ear region
        - **Facial region** → Orbital region, Nasal region, Oral region
    - **Neck** → Anterior neck, Posterior neck
    - **Trunk** → Thorax, Abdomen, Pelvis, Back
        - **Back** → Thoracic region, Lumbar region, Sacral region
    - **Limbs** → Upper limb, Lower limb
        - **Upper limb** → Shoulder, Arm, Elbow, Forearm, Wrist, Hand
            - **Hand** → Palm, Fingers
                - **Fingers** → Thumb, Index finger, Middle finger, Ring finger, Little finger
        - **Lower limb** → Hip, Thigh, Knee, Leg, Ankle, Foot
            - **Foot** → Hindfoot, Midfoot, Forefoot, Toes
                - **Toes** → Great toe, Second toe, Third toe, Fourth toe, Fifth toe

### 4. Classes and hierarchy

Add `AnatomicalRegion`. Apply OD01 to region concepts. For example, `LeftHand` is a subclass of `Hand`, and `Hand` is a subclass of `AnatomicalRegion`. The reference body's left hand is an individual. Its relationship to the left upper limb is a part-whole relationship. Use the whole body as the root grouping for regional queries.

### 5. Properties

| Property | From | To | Questions |
| --- | --- | --- | --- |
| `directPartOf` | AnatomicalRegion | Immediate parent region | CQ212–213 |
| `memberOfRegion` | Bone | Direct region | CQ214 |
| `anatomicalDescription` | Bone | English text | CQ219 |
| `functionalDescription` | Bone | English text | CQ220 |

### 6. Constraints and writing rules

- Every region must reach the root. Reject cycles. Store only immediate links.
- A bone may belong to several regions. Follow `hb:memberOfRegion/hb:directPartOf*` to include descendants in a region query. CQ214 uses only the first link.
- Require at least one direct region and one nonempty English text for each description per bone. Check coverage with CQ221.
- Write simple declarative sentences. State one fact per sentence. Describe shape or location in the anatomical field. Describe what the bone does in the functional field. Review the wording by reading each answer on its own.

### 7. Example individuals and acceptance checks

The reference body's left femur (`B211`) belongs directly to the left thigh, left hip and left knee in this example. Each region is part of the left lower limb.

| Field | Example text |
| --- | --- |
| Anatomical description | The left femur is a long bone in the left thigh. It extends from the hip to the knee. |
| Functional description | The left femur supports body weight. It transfers force between the hip and the knee. |

Check that a left lower limb query returns B211 once. A right lower limb query must exclude it. Changing the pose must leave membership unchanged. Removing either description from the example must make CQ221 report the missing field.

The source table contains 82 region individuals. Their IDs begin with `R_`. The `regionClass` column names the OWL class. The `directPartOf` column holds one parent ID except at the root. Bone rows list direct memberships separated by vertical bars. Regions can overlap. For example, the carpal bones belong to the wrist and hand. A group can contain no bones directly.

The descriptions are short educational summaries. The region assignments reflect this project's grouping choices. Neither has received expert review. References include OpenStax on the [skull](https://openstax.org/books/anatomy-and-physiology/pages/7-2-the-skull), [spine](https://openstax.org/books/anatomy-and-physiology/pages/7-3-the-vertebral-column), [rib cage](https://openstax.org/books/anatomy-and-physiology/pages/7-4-the-thoracic-cage), [shoulder](https://openstax.org/books/anatomy-and-physiology/pages/8-1-the-pectoral-girdle), [upper limb](https://openstax.org/books/anatomy-and-physiology/pages/8-2-bones-of-the-upper-limb), [pelvis](https://openstax.org/books/anatomy-and-physiology/pages/8-3-the-pelvic-girdle) and [lower limb](https://openstax.org/books/anatomy-and-physiology/pages/8-4-bones-of-the-lower-limb), and the [NIDCD account of hearing](https://www.nidcd.nih.gov/health/how-do-we-hear).

## v2.0 · Phase 1 — Joints

### 1. Domain, scope and competency questions

Where does the left elbow bend? We can name the bones, inspect where the meshes approach each other and identify the surfaces to trace. We still need measured landmarks to describe an axis in this body. The layer covers every connection in the v1.2 inventory. That inventory is an incomplete model of one skeleton.

| ID | Question | Acceptance check |
| --- | --- | --- |
| CQ222 | Which articulations make up the left elbow? | Humeroradial, humeroulnar and proximal radioulnar |
| CQ223 | Which bones meet at the left elbow? | Three distinct bones and six component memberships |
| CQ224 | Where are the estimated points of the left elbow? | Six endpoints, each in bone-local and reference XYZ, in mm |
| CQ225 | What movements are recorded for the left elbow? | Eight component and motion combinations |
| CQ226 | Which measurements are missing for the left elbow? | Three estimated placements. Axes and individual limits remain unknown. |
| CQ227 | Which landmarks need tracing at the left elbow? | Six surface roles, including two uses of the radial head |
| CQ228 | What population benchmarks are available for the left elbow? | Four cohort means in degrees with the source |
| CQ229 | Which joint groups involve the left radius? | Elbow, distal radioulnar joint and wrist |
| CQ230 | Which connections have no estimated placement? | Four middle-ear connections and the sacrococcygeal joint |

### 2. Local reuse

Keep the v1.2 namespace and every existing bone, pose, region, joint and point identifier. No ontology is imported. The version IRI ends in `/ontology/2.0`. A later movement record can identify this version, component IDs and the assumptions used separately. Ligaments, muscles, skin, motion playback and load calculations remain future work.

### 3. Terms and evidence

A **joint complex** is a named group for browsing. Its components are the original pairwise records. A group can cover one connection, several parts of a joint, or a family such as the skull sutures. Counts of these groups are not anatomical joint counts. Some spinal and rib records already summarize multiple contacts.

Evidence describes an individual claim. **Reviewed** means checked against a cited general source during this cycle. It implies neither independent clinical review nor a measurement of this skeleton. **Estimated** marks sampled mesh points. **Unknown** means a reviewed value is missing. An unlisted movement carries no prohibition.

### 4. Classes

Keep Joint and JointComplex disjoint. Joint describes a connection between two bones. JointComplex collects the components. EstimatedPoint remains a ConnectionPoint. LandmarkTarget identifies a surface that still needs localization. MotionConstraint describes principal movement qualitatively. MotionBenchmark records a cohort statistic. EvidenceStatus distinguishes the three statuses above.

### 5. Properties and source records

| Source data | Graph relationship | Use |
| --- | --- | --- |
| complex row and joint.complexID | hasComplex, hasComponent, participatingBone | The union of the component bone pairs |
| joint.localA and localB | hasPoint, onBone, local and reference XYZ | Two coordinate frames for the same estimate |
| joint.landmarkA and landmarkB | hasLandmarkTarget, targetBone, landmarkPosition | Surface roles on a particular bone |
| joint.review and sourceURL | componentEvidence, rdfs:seeAlso | Review of the named anatomical pairing |
| joint.motionID and profile row | motionConstraint, motionFamily, principalMotion, motionEvidence | Shared qualitative motion vocabulary |
| benchmark row | hasBenchmark, movement, cohort, meanDegrees | Population context shared across sides |
| availability of measurements | placementEvidence, axisEvidence, limitEvidence | Evidence for this individual |

### 6. Facets and limits

Each component has one group in this release, two distinct bones and one motion profile. A profile can have several principal motions. Motions at different contacts can be coupled. Do not sum them to obtain degrees of freedom. The 277 components with a sourced profile include generalizations by joint family. For 32 components, motion remains unresolved. These include intertarsal, intermetacarpal and intermetatarsal contacts, the sacrococcygeal joint and the spheno-occipital union. Pair-specific review currently covers the six elbow records only.

The placement rule uses the original nearest sampled vertices. Rotate each local vertex by its own bone's normalized XYZW quaternion and add the bone translation. The graph stores reference coordinates to six decimal places for reproducibility. The input mesh grid is 0.02 mm. No clinical precision is implied. The viewer projects the midpoint of each pair for navigation and shows the endpoints in close-up. Neither the midpoint nor the segment between vertices defines a rotation axis. If either mesh is missing, neither point is supplied.

The [CDC range of motion study](https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html) provides ten reference means for males aged 20–44 across elbow, hip, knee and ankle. The cohort choice is illustrative. For example, 144.6° is the reported elbow flexion mean. It is not a stop angle. Neither the age of this individual nor any individual motion limits have been inferred.

### 7. Individuals, evidence and checks

In **Joints**, choose **Left elbow**. The distal humerus meets the ulna at the trochlea and the radius at the capitulum. The radial head also meets the radial notch of the ulna. These are three entries in C_LeftElbow. J149_150_1 is proximal and J149_150_2 belongs to a different group at the wrist end of the forearm. The [elbow review](https://pmc.ncbi.nlm.nih.gov/articles/PMC8258984/) and [OpenStax upper limb chapter](https://openstax.org/books/anatomy-and-physiology/pages/8-2-bones-of-the-upper-limb) support this anatomy. A future flexion model still needs a reviewed distal humerus axis and motion measurements. The forearm also needs evidence at its distal articulation.

The source table cites each general motion profile. Start with [types of movement](https://openstax.org/books/anatomy-and-physiology/pages/9-5-types-of-body-movements) and [selected synovial joints](https://openstax.org/books/anatomy-and-physiology/pages/9-6-anatomy-of-selected-synovial-joints). Membership in a browsing group is a project decision. It does not assert that all group members share one joint capsule.

The build checks 113 groups, 309 components, 304 estimated pairs, five missing placements and the nine example answers. It checks the coordinate transform using a known quarter turn and a translation. The viewer offers **All joints** for whole-body navigation. Use the group list to separate overlapping markers or find unplaced connections.

## v3.0 · Phase 2 · Ligament paths

### 1. Scope and questions

Begin with both shoulders, elbows, wrists, hips, knees and ankles. Which ligaments are modelled at a joint group (CQ231)? Where do they attach (CQ232)? Which paths use a given bone as a frame (CQ233)? This is a bilateral teaching set. Many ligaments and bundles remain unrepresented.

### 2. Local reuse

Reuse v2.0 Bone, JointComplex, EvidenceStatus, frames and poses. Anatomical articles support the descriptions in each source row. No external ontology is imported.

### 3. Terms

An attachment area has a name. We assign a representative point to each end. A routing point can lie away from a surface. A path is the ordered sequence of these points.

### 4. Classes

Ligament specializes TissuePath. Attachment and RoutingPoint are disjoint kinds of PathPoint. Illustrative is an evidence status. Existing joint estimates retain their own identities.

### 5. Properties

Each path spans a joint group and has a role, a display radius and an ordered set of points. Each point has a bone frame and local XYZ millimetres. Rows use boneA and boneB for the endpoints. Optional via entries give a bone ID and local XYZ, separated by vertical bars between entries. Every anatomical reference is attached with rdfs:seeAlso.

### 6. Facets and checks

I chose approximate areas by inspecting reference coordinates and projected candidate endpoints onto sampled vertices of the named bones. I reflected candidate areas for the other side and sampled that side separately. Guides bend the path around a region. They do not solve contact. Check both endpoints against their mesh, enforce side consistency and a continuous point order, then sum the segment lengths in the reference frame. Radius is a display choice. Rest length, mechanical cross section, stiffness and measured attachment coordinates remain unknown.

### 7. Individuals

The 28 paths represent 14 bilateral examples. Select **Movement → Elbow** and compare the two collateral bundles. Toggle translucent bones and inspect each endpoint. The [elbow review](https://pmc.ncbi.nlm.nih.gov/articles/PMC8258984/) and [instability review](https://pmc.ncbi.nlm.nih.gov/articles/PMC5821063/) inform the descriptions. For other regions follow the links in the inspector. At the knee, the fibular collateral path reaches the fibula even though the tibiofemoral component has only two bones.

## v4.0 · Phase 3 · Muscles and tendons

### 1. Scope and questions

CQ234 asks which muscle paths span a joint group. CQ235 traces a terminal tendon to its destination. CQ236 finds paths that cross several groups. Start with major limb examples, including individual heads. Axial muscles, most intrinsic hand and foot muscles, fascia and detailed wrapping surfaces remain outside this set.

### 2. Local reuse

Reuse v3.0 tissue paths, attachment points, bone frames, joint groups and evidence. The [arm](https://www.kenhub.com/en/library/anatomy/arm-muscles), [hip and thigh](https://www.kenhub.com/en/library/anatomy/hip-and-thigh-muscles) and [leg](https://www.kenhub.com/en/library/anatomy/leg-muscles) references describe anatomy. Their terminology systems are not imported.

### 3. Terms

The first anchor represents an origin area. The last represents the insertion of the modelled path. The path between the two may cross several joints. A muscle belly tapers into a terminal tendon segment.

### 4. Classes

MusclePath specializes TissuePath. TendonSegment describes part of that representation. Two paths may share a tendon in the body. The separate terminal segments in the model do not establish distinct anatomical tendons.

### 5. Properties

Each path has one or more spansGroup links and a functional description. The terminalTendon points to its terminalFraction and tendonEndpoint. For the quadriceps paths the endpoint is on the patella. The patellar ligament continues separately to the tibia.

### 6. Facets and checks

The endpoint tests from v3.0 apply. Radius, routing points and terminal fraction are illustrative design values. Every terminal fraction lies strictly between zero and one. The mesh sweeps circular rings along the path and tapers them by distance. Volume, force capacity, fibre direction and activation cannot be inferred from this shape.

### 7. Individuals

A pair of 23-path sets gives 46 paths and 46 terminal segments. At the left elbow select the short head of biceps brachii. Inspect its scapular and radial endpoints. At the shoulder the same path retains its ID. At the ankle compare gastrocnemius and soleus. Their lines both reach the calcaneus. The drawing omits the detailed architecture of the shared Achilles tendon.

## v5.0 · Phase 4 · A deformable cover

### 1. Scope and questions

CQ237 identifies the surface that covers this reference body. CQ238 asks which bone frames guide it. The model describes an outer boundary, with no claims about skin thickness, histology, friction or material properties.

### 2. Local reuse

Reuse v4.0 bone poses, local geometry, the whole body region and Illustrative status. The surface derives entirely from our existing skeleton and authored cross sections.

### 3. Terms

An envelope is a triangle surface in reference millimetres. A driver is a coordinate frame. A vertex blends up to two transformations. The trunk can stay in the original frame.

### 4. Classes

SkinEnvelope describes a representation with weights. Bone-local Mesh retains its own encoding.

### 5. Properties and construction

The Cover row records shellSource, counts and coversRegion. I lofted elliptical cross sections for the trunk and head, paired arms, legs and feet. I combined the volumes with the bone vertices on a 3 mm grid, dilated by two voxels, closed by three and filled enclosed cavities. A Gaussian filter with sigma 1.6 voxels softened the boundary. I extracted the 0.35 surface with VTK Flying Edges, kept the largest connected region, reduced it to 49,000 faces and applied 18 windowed sinc iterations with pass band 0.12. The stored surface is the reference input for subsequent builds.

The first 6 bytes per vertex store signed little-endian XYZ at 0.05 mm per unit, followed by a separate block of three bytes per vertex for two frame numbers and the first weight in units of 1/255. The second weight is the complement. Frame zero means the unchanged world frame. Other numbers map to B-prefixed bone IDs. The last block holds unsigned little-endian 16-bit triangle indices. Surface position and relative proximity to the limb and trunk profiles guide the blend. The bone drivers act as frame references, without implying direct attachment of skin to bone.

### 6. Facets and checks

The builder checks face indices, edge pairing, used vertices and driver poses. An independent point-in-surface test during preparation classified all 122,962 sampled bone vertices inside the stored rest cover. This test says nothing about containment during movement. Nearby digits can merge, small facial details are absent and extreme poses can cause intersections.

### 7. Individuals

Cover contains 24,502 vertices and uses twelve moving frames. Choose **Skin** in Movement to inspect the whole envelope. Vary opacity to see how the bone surfaces sit within it.

## v6.0 · Phase 5 · Moving one chain at a time

### 1. Scope and questions

CQ239 lists the available demonstrations. CQ240 asks which bones move with each guide. What happens to the path through the left biceps as the forearm rises?

### 2. Local reuse

Reuse v5.0, its reference pose, groups, paths and skin bindings. All guide parameters are local design assumptions. The joint layer continues to report unknown measured axes and limits.

### 3. Terms

A guide gives a pivot in reference millimetres, a unit axis, a direction, an excursion in degrees and the set of bones carried along. Zero means the supplied reference pose. A pose sample is a transient result at a specified angle.

### 4. Classes

HingeGuide represents an authored movement rule. This leaves the original Joint, Pose and MotionConstraint identities intact. A multi-axis joint can have a single illustrative guide here.

### 5. Properties and playback

Apply a right-handed rotation about the reference axis to each moving bone’s offset from the pivot, add the pivot back, and premultiply its starting quaternion by the same rotation. The knee carries the patella through half the angle as a visual approximation. Recompute attachment and guide positions from their own frames. Total path length is the sum of the segment lengths. Skin vertices blend the current frame transforms relative to rest.

### 6. Facets and checks

We check the axis norm, positive excursion, laterality, unique moving IDs, existing poses and group coverage. Playback always starts from the reference transforms so repeated cycles cannot accumulate rotation. Each gesture uses one axis, no joint contact solver, no ground constraints and no collision correction. The shoulder girdle stays fixed. Path guides can intersect bones. The selected excursions are animation settings.

### 7. Individuals

Twelve guides cover the same six groups on each side. H_LeftElbow carries the radius, ulna and hand together. Select **Side**, start the demonstration, pause it and scrub the angle. Watch the change in each modelled length relative to rest. Switch back to the atlas to compare the original estimates.

## v7.0 · Phase 6 · A load experiment

### 1. Scope and questions

CQ241 asks for the mass and load offsets of the moving chain. CQ242 asks which assumed areas and force ceiling convert tension to nominal stress. Hold the elbow at 60° and change the added mass. Can the available paths explain the demand? The purpose is to explore a model, with no clinical, injury, training or subject-specific interpretation.

### 2. Local reuse

Reuse v6.0 guides, bone poses and tissue paths. The [moment arm paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC4404026/) discusses virtual work, the [OpenSim introduction](https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim/pages/53089624/) discusses distributing loads and the [ligament review](https://pmc.ncbi.nlm.nih.gov/articles/PMC2695438/) discusses nonlinear behaviour. These are conceptual references. This implementation uses only the local ontology and its own deliberately simple equations.

### 3. Terms

The chain mass acts at one model point. An optional extra mass acts at a distal point. Both offsets are from the pivot, in reference XYZ millimetres. Positive torque acts in the chosen guide direction. The residual is the demand left after the included paths contribute.

### 4. Classes

LoadModel connects a HingeGuide to an illustrative ForcePolicy. A LoadSample records conditions and torque. Each PathEstimate belongs to one sample and refers to a tissue path. Zero effort means that the solver assigned no active force. It conveys no measurement of muscle activation.

### 5. Properties and calculation

Each moving point contributes mass times squared perpendicular distance to the axis to the inertia, in kg m². Multiply inertia by angular acceleration in rad/s² and subtract the component of the gravitational torque along the unit axis. Gravity acts along negative Y. During the cosine cycle of duration T and peak angle A radians, acceleration is A × (2π/T)² × cos(2πt/T) / 2. Manually setting the angle switches to a static hold with zero acceleration. Pausing freezes a sampled instant.

The signed lever is the negative derivative of total path length with respect to angle in radians. Each segment contributes its unit direction dotted with the difference of the endpoint derivatives. A rotating endpoint has derivative axis cross pivot offset, scaled by the driven fraction. A stationary point contributes zero.

Subtract the torques of included passive ligaments. Share the remaining demand among pulling muscles with compatible signed levers of at least 2 mm. Minimize the sum of squared forces by allocating in proportion to moment arm. Cap saturated paths and redistribute. Report the signed unresolved torque, even if no actuator can contribute. A terminal tendon carries the assigned muscle tension. Divide by the assumed area in mm² to give nominal MPa.

### 6. Facets and limits

All mass, area, stiffness, threshold and offset values are made-up inputs to a mechanical experiment. No calibration to the reference person is implied. Each muscle has the same 450 N ceiling and 600 mm² effective area. The terminal area is 45 mm². The ligament model uses 35 mm² and a one-sided spring of 8 N/mm after a slack length of 102% of reference length. Above 10% extension relative to that slack length the estimate is withheld and that term is excluded from the balance. This cutoff is a numerical guard, with no biological meaning. Effort is the assigned fraction of the arbitrary ceiling. The solver omits co-contraction, fibre mechanics, contact, ground support, joint reaction forces and coupling between guides. A residual of zero only indicates balance in this simplified model.

### 7. Individuals

D_LeftElbow and D_RightElbow each use a 1.4 kg point mass and a separate 0–5 kg payload. In **Movement**, scrub to an angle, change the payload and compare tension, nominal stress and the remaining torque. A dash in a force field means unavailable. The path length is still displayed when the passive model is outside its range.

## v8.0 · Phase 7 · A movement library with results

### 1. Scope and questions

CQ243 lists the library. CQ244 finds the movements that include a named tissue path. CQ245 retrieves a torque history. CQ246 follows individual tissues through a cycle, including unsupported samples.

### 2. Local reuse

Reuse v7.0 HingeGuide, LoadModel, LoadSample, PathEstimate and TissuePath. Samples keep the guide, load policy and version that give the numbers meaning. We retain our own namespace and identifiers throughout.

### 3. Terms

A cycle stores the angle at its peak, added mass, duration and time law. A sample is one instant in a cycle. A path estimate records the length, signed lever, status and any supported forces for that instant.

### 4. Classes

Movement is a reproducible specification. LoadSample and PathEstimate are dependent results. The same biceps path can participate in different movements without duplicating that anatomical record.

### 5. Properties and playback

Movement followsGuide, includesPath and hasSample link the specification, paths and results. The cosine cycle starts at zero, reaches the peak halfway through and returns to zero. The library stores five instants per reference movement. The turn and both endpoints have angular acceleration. A static hold at the same angle has zero acceleration, so the two experiments can differ.

The browser computes a 61-point chart and exports 101 evenly spaced samples in JSON-LD, using the same vocabulary and the versioned model. The JSON-LD carries results and references back to the local ontology. A gap signals that the chosen model cannot support an estimate. Model IDs, masses, areas and angles have the units documented in the previous iteration.

### 6. Facets and checks

The library includes two loads for every guide. Require exactly one estimate per participating path per stored instant. The Python build uses a central difference of 0.00001 radians on either side of the current angle. The viewer evaluates the derivative directly. Both check the same one-axis illustration. Input ranges are 1° to the guide's excursion, 2–8 s in half-second steps and 0–5 kg in tenths. Changing the side or joint starts a new demonstration.

### 7. Individuals

Move_LeftElbow_0 and Move_LeftElbow_2 differ by 2 kg. Select each in Movement to compare them. The 24 built-in cycles are populated in the graph on every build. Save retains custom settings in this browser when available. Export writes an independent file with sample values. Import checks the model version and local input bounds and recomputes from the settings. It ignores supplied sample values. Imported and saved cycles stay local to the viewer and leave the reference graph unchanged.

## v8.1 · Review after the first playback

### 1. Scope and competency questions

Mark observed that moving an arm pulled the thigh and that many muscles were absent. This cycle asks which bone frames can move each of three separate skin patches below a cut through the reference model (CQ247), and how many muscle paths are recorded at each joint group, including groups with none (CQ248). The scope is a binding repair and coverage audit. The muscle inventory is incomplete.

### 2. Local reuse

Reuse v8.0 SkinEnvelope, Bone, HingeGuide, JointComplex and MusclePath. Keep the geometry, reference frame, movements and load assumptions unchanged. Use only the existing local graph and source mesh.

### 3. Terms

A patch is a connected portion of the skin mesh below a specified reference height. A driver is a bone frame with nonzero weight on at least one vertex. An unweighted world frame remains stationary. A path count describes this dataset. A count of zero leaves the anatomy open.

### 4. Classes

SkinPatch identifies a portion of the existing SkinEnvelope. Its boundary depends on this mesh and cut. It carries no claim about anatomical region boundaries. MusclePath continues to describe one modelled route, which can represent a head or part of a muscle.

### 5. Properties

The envelope hasSkinPatch links lead to the patches. Each records its cut height in millimetres, vertex count and patchDriver links. Each MusclePath may span several groups. Start the coverage query at every group and count distinct paths so the result includes empty groups.

### 6. Facets and checks

Keep vertices strictly below Y = 220 mm and the mesh edges joining them. At this height the left and right distal arms are separate from the central surface. Determine component membership from connectivity and reference positions before inspecting the weights. Require two lateral patches, one central patch and no extra islands. Check the lateral drivers against the corresponding shoulder chain and exclude both arm chains from the central patch. Reject any lower-limb guide that can influence either arm patch. Also test playback away from zero, where a return-to-rest check would miss the error.

### 7. Individuals and acceptance

The three reference patches contain 2,514 left arm vertices, 2,473 right arm vertices and 11,937 central vertices. The old width threshold captured 210 thigh vertices and missed 273 arm vertices. Assign the former to their own femur. Restore the forearm and elbow blend on the latter. This check is specific to the separated patches below the cut. For a different surface, review the cut and expected components again.

The existing 46 pathways cover selected examples in 12 of 113 browsing groups. Neither that count nor a successful query establishes complete anatomical coverage. The next muscle iteration needs a separately justified inventory, stable identities for muscles and their parts, and an explicit account of omissions and unresolved placements.

## v8.2 · Return to Phase 3 · A muscle inventory independent of geometry

### 1. Scope and competency questions

Which named skeletal muscles belong to each region of the reference body? Which are represented by a drawn path? Can we find a named muscle without a surface, distinguish a head from its parent, and tell which structures are still missing geometry? Can we start at the foot and find the individual interossei? Can we account for every selected source number even when all paths are hidden?

This is a catalogue of skeletal muscle terminology and expected regional records for an adult model. The reference mesh is male. Keep variants and sex-specific terms available for study without asserting that all occur in that individual. Smooth muscle of organs and vessels and cardiac muscle belong to separate future inventories. A collective name can denote a series with uncertain membership. We will not turn its name into a fabricated count of individual muscles.

### 2. Reuse decision

Use only the local v8.1 ontology. Reuse AnatomicalRegion, the existing regional hierarchy, MusclePath and TendonSegment. As in the skeleton inventory, use [FIPAT Terminologia Anatomica, second edition, part 2, chapter 4](https://fipat.library.dal.ca/wp-content/uploads/2020/09/FIPAT-TA2-Part-2.pdf#page=53) as a nomenclature reference. Printed entry numbers are provenance. We import no external classes or axioms. The reference section runs from head muscles through the plantar interossei. We check the selected anatomical terms separately from the graphical paths. The chapter also includes headings, fascia, ligaments, tendon sheaths and other structures that do not belong in the muscle list.

### 3. Terms

Separate a catalogue entry, a regional occurrence, a named part or group, a series and a rendered path. A record can be identifiable by name and region before its attachments are known. A path represents one line of action. A muscle can have several. The paths of two heads of triceps brachii refer to the same parent on the same side.

### 4. Classes

MuscleEntry is the root of the local catalogue. Distinguish named muscles, series, parts and group labels. Regional records instantiate the catalogue in the atlas. Keep these records separate from TissuePath and from its geometry. A catalogue includes alternative or variable terms without treating their presence on this person as established.

### 5. Properties

Keep names, a citation number, study region and reference qualification on the entry. Connect each regional record to its entry and the existing anatomical region. Use side and an ordinal when applicable. Link paths directly to regional records. A separate relationship connects named parts to their parent entry. Never infer a precise location from the region alone.

### 6. Facets and checks

Freeze the expected terminology numbers before comparing them to the path set. Require unique keys, a valid local region, a valid parent for each part and an explicit placement status for every regional record. Check both sides when paired. Check repeated hand and foot groups against the [intrinsic hand](https://teachmeanatomy.info/upper-limb/muscles/hand/) and [intrinsic foot](https://teachmeanatomy.info/lower-limb/muscles/foot/) descriptions. Treat the separate thumb palmar interosseous entry as a variant. Retain the short spinal series as named series pending a level-by-level review. A passing inventory test establishes coverage of the documented reference selection. It cannot establish subject-specific presence or validate geometry.

### 7. Individuals and acceptance

The 406 terms comprise 242 named muscle entries, 26 series, 96 named parts and 42 group labels. They produce 550 regional records across 14 study regions under the stated counting rules. CQ249 lists records directly associated with a local anatomical region. CQ250 returns the missing paths. CQ251 distinguishes heads of the triceps. CQ252 counts distinct records per study region. CQ253 follows a path back to a record and, where known, a part. In this release, 46 paths refer to 42 records and leave 508 records without geometry. Zero records have paths in the head, neck, back, chest, abdomen, pelvis, hand and foot.

The build checks reference numbers, totals per region, path identity and agreement with the missing-path query after a Turtle round trip. Deleting any one term must fail the inventory check. The next iterations must resolve the remaining series and side assignments, review the attachment evidence and check placement separately. Keep Phase 3 open.

## v8.3 · Return to Phase 3 · Regional attachments

### 1. Scope and competency questions

Start with the eight study regions with zero paths in CQ252. Can we inspect a path on both sides of each region? Which bone carries each endpoint? Which placements have no movement simulation? An attachment study represents a selected line through a muscle in the reference pose. A broad sheet or a multi-headed muscle may need many such lines and a surface model.

### 2. Reuse decision

Use only the local v8.2 ontology, frames, bone meshes, inventory identities, attachment points, tendon segments and path conventions. Use anatomical descriptions to identify candidate landmarks. Keep a citation on each path. The references give no coordinates for this donor.

### 3. Terms

Separate an attachment study from a path included in a movement. Distinguish the bony landmark, a selected mesh vertex, a routing guide and a hypothetical terminal segment. A guide is a drawing control.

### 4. Classes

Introduce RegionalMusclePath under MusclePath. Keep its TissuePath and MusclePath assertions explicit for offline queries. Reuse the term and record for each identity, including named heads or parts when specified.

### 5. Properties

Follow representsRecord and catalogueEntry to get the study region. Use pathFrame for the bone at each endpoint and pathOrder for sequence. Keep spansGroup for the movement model. Do not assign a joint to a study simply to make it appear in the viewer.

### 6. Facets and checks

Allow a paired path to attach to a midline bone. Reject contralateral frames and mismatched records. Require a citation, two labelled mesh vertices, valid guides and a terminal fraction. Check each region on both sides. Exclude study paths from movement samples, loads and force plots. Test opening a study after movement and switching back to a cycle.

### 7. Individuals and acceptance

CQ254 follows each reference path to its start and end bones. There are 24 bilateral examples. They add 48 paths for 42 previously unrepresented records. Trapezius has three illustrative routes per side. Pectoralis major has two. Both still have one record per side. Here is the count of distinct records with any path in each newly drawn study region.

| Study region | With a path | Regional records | Anatomical reference |
| --- | ---: | ---: | --- |
| Head | 4 | 111 | [Muscles of mastication](https://teachmeanatomy.info/head/muscles/mastication/) |
| Neck | 2 | 62 | [Geniohyoid](https://teachmeanatomy.info/ENCYCLOPAEDIA/G/GENIOHYOID/) |
| Back | 10 | 85 | [Superficial back muscles](https://teachmeanatomy.info/back/muscles/superficial/) |
| Chest | 4 | 24 | [Pectoral muscles](https://teachmeanatomy.info/upper-limb/muscles/pectoral-region/) |
| Abdomen | 2 | 14 | [Rectus abdominis](https://teachmeanatomy.info/encyclopaedia/r/rectus-abdominis/) |
| Pelvis | 2 | 26 | [Pelvic floor](https://teachmeanatomy.info/pelvis/muscles/pelvic-floor/) |
| Hand | 12 | 40 | [Intrinsic hand muscles](https://teachmeanatomy.info/upper-limb/muscles/hand/) |
| Foot | 6 | 44 | [Intrinsic foot muscles](https://teachmeanatomy.info/lower-limb/muscles/foot/) |

Choose candidate neighbourhoods on the reference skeleton. For each end, inspect nearby vertices and reject a segment that cuts through a bone. Save the selected vertex and the routing guides in the local frames. The builder checks intersection of the interior of each new reference segment with the indexed bone triangles. It skips parallel faces and the first and last 0.001% of each segment to allow endpoint contact. This test cannot detect overlap of the outer muscle surfaces or verify the precise landmark. The last 12% of each new line is a schematic drawing convention. Widths and segment fractions are author estimates.

Of the 550 records, 84 have an illustrative path and 466 still lack one. The 46 paths in the movement model retain their existing assumptions. In the whole-body view, points follow their frames. This can change the appearance of a reference path even when it contributes no force. Inspect regional attachments at rest. The model still needs independent landmark review, level-specific records for unresolved series, wrapping and soft-tissue attachment models.
