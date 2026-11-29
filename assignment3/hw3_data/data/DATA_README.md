# Assignment 3 example data and calls

Unzip hw3_data.zip. Run your completed functions in licensed ArcGIS Pro Python. Keep each shapefile's components together. The supplied data are for testing; you must also download census boundaries, a census/ACS table, and road polylines for your own study area.

## Census example

block_groups.shp and population.csv contain the Week 10 Perry County, Missouri example: 16 block groups, 2022 TIGER/Line boundaries, and 2018–2022 ACS five-year population estimates. The polygons use geographic NAD83. Their 12-character GEOID values match the CSV; preserve leading zeros. POP_TOTAL sums to **18,970**. The CSV also contains NAME and POP_MOE90, but this assignment only requires importing the selected key and value.

Recorded sources: [2022 Missouri block groups](https://www2.census.gov/geo/tiger/TIGER2022/BG/tl_2022_29_bg.zip) and [2022 ACS five-year API](https://api.census.gov/data/2022/acs/acs5).

## Practice inputs

| Base name | Contents |
| --- | --- |
| practice_polygons | Three 1 km² squares; ZONE_ID A, B, C; POP_TOTAL 1000, 2000, 500 |
| practice_zone | Two overlapping rectangles whose union covers half of A and B |
| practice_lines | Routes giving A = 2, B = 1, C = 0 km |
| practice_polygons_geographic | The same squares in geographic NAD83 |
| practice_lines_geographic | The same routes in geographic NAD83 |
| practice_points | Four points; POINT_ID 1 and 2 lie inside the combined zone |
| practice_boundary_lines | Shared-boundary line and point-only touch; A = 1, B = 1, C = 0 km |
| practice_far_zone | No overlap with the other practice features |

Practice inputs use EPSG 26916 except the two geographic variants (4269). Prepare all inputs in 26916 before analysis. The synthetic test area is separate from Perry County; do not combine their geometries.

Known results: population **1,500** (A = 500 and B = 1,000); clipped lines **2 km**; clipped polygons **1 km²**; clipped point IDs **1 and 2**. No population overlap returns zero with an empty output. Allow small numerical tolerances after projection; do not depend on feature order.

## Preparation and analysis examples

These calls use your completed functions. Replace the example folder and module name.

```python
from pathlib import Path
import arcpy
import hawkid_assignment3 as hw3

folder = Path(r"C:\GIS\Assignment3")
data = folder / "data"
gdb = folder / "practice.gdb"  # New geodatabase for this test case.

polygons = hw3.prepare_data(data / "practice_polygons.shp", gdb, 26916)
roads = hw3.prepare_data(data / "practice_lines_geographic.shp", gdb, 26916)
zone = hw3.prepare_data(data / "practice_zone.shp", gdb, 26916)
far_zone = hw3.prepare_data(data / "practice_far_zone.shp", gdb, 26916)

total = hw3.estimatePopulationInZone(
    polygons, "POP_TOTAL", zone, str(gdb / "population_overlap"))
print(total)  # 1500

hw3.summarizeLineLength(
    roads, polygons, "ZONE_ID", str(gdb / "polygon_lengths"))

empty_total = hw3.estimatePopulationInZone(
    polygons, "POP_TOTAL", far_zone, str(gdb / "population_empty"))
print(empty_total)  # 0

# Clip is a direct workflow step, not an additional function to implement.
arcpy.management.Dissolve(zone, str(gdb / "combined_zone"))
arcpy.analysis.Clip(roads, str(gdb / "combined_zone"), str(gdb / "clipped_roads"))

# Separate census test: project polygons and join one CSV attribute.
census = hw3.prepare_data(
    data / "block_groups.shp", folder / "census.gdb", 26916,
    data / "population.csv", "GEOID", "POP_TOTAL")
```

prepare_data returns a feature-class path, not the geodatabase path. It creates the geodatabase on the first call and reuses it for additional inputs. Output feature classes use input base names; existing names are rejected. When joining, it also creates <input_base_name>_attributes containing the selected text key and Double value.

For your own data, pass different file paths, EPSG, shared key name, and value field. Normalize the CSV header/key name to match the polygons before calling. Use clean matching text IDs and numeric values; clean missing-data codes beforehand. Other CSV columns may be ignored. A negative non-population attribute is allowed in preparation; population estimation requires nonnegative counts.

Use a new geodatabase for each fresh test case, including tests with different output projections. Repeated analysis calls need new output names. Inspect the calculated fields and compare the results with the known answers above. For own-data population estimation, choose or create an overlapping study-zone polygon. Calculate Field and Summary Statistics may be used within your overlay workflow.
