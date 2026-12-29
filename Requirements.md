# Dependencies

## Open the viewer

Open `visualization.html` directly in a modern browser. The spatial views require WebGL and a little-endian device. Three.js 0.160.1 is embedded with its MIT notice for rendering, camera transforms and picking. No server, network connection or Python installation is needed for viewing. External references open online. Files opens plain text from the local disk. It does not import changes into the model.

### Optional live queries

The viewer embeds [Oxigraph 0.5.14](https://github.com/oxigraph/oxigraph/tree/main/js) with its MIT notice. Live SPARQL starts off. Enabling it uses a Web Worker, WebAssembly and DecompressionStream to load the graph locally and run read-only queries. Switching it off terminates the worker. The saved results work without the engine. Removing the script block with id `oxigraphWorker` disables the switch.

The viewer stops live queries after 15 seconds and displays up to 1,000 results. The display cap applies after evaluation. Use SPARQL LIMIT to restrict the result set.

## Rebuild from this directory

Use Python 3.12 and an environment outside the repository. The commands below use a temporary virtual environment on Linux. Distributions that separate the venv module require the corresponding python3-venv package.

```sh
python3 -m venv /tmp/human-body-env
. /tmp/human-body-env/bin/activate
python -m pip install rdflib==7.6.0 Markdown==3.11.5
python -B -m human_body.populate
python -B -m human_body.queries 3 B149
```

- RDFLib 7.6.0 creates the schema in ontology.py, builds and parses Turtle in populate.py, and runs SPARQL in queries.py. It installs pyparsing for parsing queries.
- Python-Markdown 3.11.5 converts trusted methodology text into HTML in populate.py.
- The Python standard library handles CSV, Base64, binary layout, numerical checks, paths, command arguments, regular expressions and JSON. The package uses Python namespace packages, so it needs no initializer. The -B option prevents bytecode files.
- Keep the existing HTML. Its scripts and styles form the template. The build overwrites the embedded snapshot and the Turtle file. Run it after editing trusted inputs. Running the query module without arguments executes all 47 templates. Use the displayed number, for example `python -B -m human_body.queries 213`. Questions 3, 4, 5, 8, 219 and 220 accept a bone ID. Questions 212–214 accept a region ID, for example `python -B -m human_body.queries 213 R_RightThumb`. Questions 222–228 accept joint group IDs. CQ228 requires a published benchmark. CQ229 accepts a bone ID. CQ231 and CQ234 use joint groups with modelled paths. CQ232 and CQ244 use tissue paths. CQ233 uses a bone frame. CQ235 uses a muscle path, CQ240 a movement guide and CQ245–246 a built-in cycle. CQ249 accepts a region with direct muscle records. CQ251 accepts a muscle entry with named parts. CQ253 accepts a muscle path. The CLI checks that the identifier has the required type and data.
- Git tracks the document revisions. It is independent of the model build.

## Source preparation and testing

The CSV already contains the processed reference data. These tools were used outside the project and are unnecessary for rebuilding the graph.

- Node.js 24 and meshoptimizer decoded the [OrganUI conversion](https://github.com/organui/skeleton-3d/tree/main/public/models) of BodyParts3D 3.0. The input file was skeleton.glb with SHA-256 `3b7e32b50a4960e64e21af9ff3de04ee5100135897aece41846c0dfad720cb36`.
- NumPy and SciPy derived local frames, quaternions and nearest vertex pairs. See methodology.md for the conventions.
- Playwright and Chrome checked offline browser interactions and responsive layouts.

BodyParts3D, © The Database Center for Life Science licensed under CC Attribution-Share Alike 2.1 Japan. The adapted geometry and derived spatial data in the CSV, Turtle and viewer retain the [same licence](https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en).


## Editing the query interface

Edit the `Question` definitions in `human_body/queries.py`. Each entry declares its number, wording, result type, SPARQL and optional parameter, aliases and focus rule. Use the same parameter name in the wording and SPARQL, for example `{bone}` and `hb:{bone}`. The parameter defines the default example, RDF class and any required relationships. The examples at the top of the panel refer to these entries by number, resource ID and wording index.

Run `python -B -m human_body.populate` after edits. The build executes the templates for eligible resources and embeds the catalogue and saved results in the HTML. The browser matches typed text to those entries. Live SPARQL runs the selected query against the same snapshot. No Python process is needed while viewing.


## Joint layer checks

The joint layer uses the same dependencies. Running the build executes `verify_joint_layer` against the parsed Turtle and computed example answers before writing either output. Run these examples from the repository root.

```sh
python -B -m human_body.queries 222 C_LeftElbow
python -B -m human_body.queries 224 C_RightKnee
python -B -m human_body.queries 228 C_LeftAnkle
python -B -m human_body.queries 230
```

Open **Joints** in the viewer. Select a numbered contact, expand its point coordinates, then choose **All joints**. The whole skeleton shows 304 placed contacts. The other five remain available through the inspector. No extra server or network request is required for the joint data.

## Derived surface

The cover in source.csv was prepared with NumPy, SciPy and VTK 9.1. The stored envelope and weights are sufficient to rebuild the viewer. The Python package checks the encoding and closed topology without these additional dependencies.

## Movement library verification

Run the builder before querying. CQ243 lists 24 movements. Try `python -B -m human_body.queries 246 Move_LeftElbow_2` and compare the results with the viewer export at sample numbers 0, 25, 50, 75 and 100. Python uses finite differences and rounded coordinates. Expect small numerical differences. The viewer and graph should agree on missing forces. Load estimates depend on the illustrative parameters in source.csv.

The atlas uses WebGL for both 3D views. Browser storage for local files varies. Use JSON-LD export for portable copies. No server, network connection or application install is required to play a movement.
