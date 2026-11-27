# Castlefield: real maps to Darkride terrain

A technical handoff for Caitlyn and her AI, based on Dan's actual Castlefield,
Manchester prototype. The scene is approximately **1,610 x 1,610 metres**,
centred on Castlefield Viaduct. It uses native editable Darkride Terrain entities.

**[Read the complete handoff](./Castlefield-terrain-guide-for-Caitlyn.txt)**

**[Download the complete source kit](https://github.com/judasshuffle/darkride-castlefield-terrain/releases/tag/v1.0.0)**

The release ZIP includes the cached elevation GeoTIFF, OpenStreetMap XML, Python
generators, preview images, generated terrain assets, tile manifest and rail
draft audits. The repository keeps the readable scripts and documentation;
large datasets and generated terrain are in the release. No train models or
Darkride bundled material textures are included.

## What the workflow does

- Uses Environment Agency 1 m LiDAR DTM elevations for the ground shape.
- Draws OSM feature masks for waterways, grass/parks, roads and railway guides.
- Encodes signed voxel samples and material IDs into Darkride terrain assets.
- Adds finer paint masks to sharpen material boundaries independently of voxels.
- Recesses continuous canal beds, retaining steep industrial banks; bridge decks
  are separate geometry rather than solid terrain across the channel.
- Divides the mile into tiles and records a limited one-boundary seam experiment.
- Creates placeholder building boxes and rail/viaduct guides from OSM ways.

The guide explains coordinates, binary layout, ATP deployment, smoothing and
limitations. It distinguishes measured elevations from estimated widths/depths
and draft railway geometry. It also records the native train physics/server
script subscription finding, separately from the terrain-generation recipe.

## Give this to your AI

Start with the complete handoff linked above. For detailed inspection, give it
the relevant Python scripts or unpack the release ZIP into its workspace. Ask it
to preserve the source geotransform and attribution, reproject map vectors into
the elevation CRS, and start with a small pilot before adapting the whole map.

## Reproduce the saved terrain recipe

Extract the release ZIP and work inside `Castlefield-terrain-handoff/`. Its
scripts expect the input data beside them. Python dependencies are `numpy`,
`Pillow`, `scipy`, `requests` and `networkx`.

```sh
python -m pip install numpy Pillow scipy requests networkx
python make-map-preview.py
python make-terrain-test.py
python make-sharp-paint.py
python clear-canal-webs.py
python build-mile-tiles.py
```

Use the included cached data for reproducing the saved prototype. The historical
fetch script requests Overpass JSON, while the generators consume the separately
acquired OSM XML included in the kit. These are different input formats.

The scripts contain prototype constants specific to this crop. Some write local
example JavaScript installers with Dan's original domain entity IDs. Review and
adapt IDs, guards, placement and ATP paths before running generated installers
in a world. Running the Python generators alone does not change a live domain.

## Known limits

The coordinate conversion in the original prototype is approximate. Water depths,
some widths and building/rail heights are estimates. The centre pilot has finer
paint than the surrounding tiles. A one-column overlap was prepared for one
tile boundary; it is not a proven universal seam fix. Early rail beams are visual
guides, not the final standard-gauge track or a complete working railway network.
See the full guide before adapting or extending the recipe.

## Data attribution and rights

Elevation: Environment Agency LiDAR Composite DTM 1 m, 2022 composite.
Contains public sector information licensed under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

Map data: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright),
available under the [ODbL](https://opendatacommons.org/licenses/odbl/1-0/).

Source catalogue and acquisition links are recorded in the handoff. Preserve
source attribution and applicable data licence obligations when sharing derived
content. No separate open-source licence has been selected for the project code;
the data licences above apply to their respective source data.
