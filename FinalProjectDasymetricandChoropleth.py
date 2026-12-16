import arcpy
import os

# Path to your shapefile
shapefile_path = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\cb_2018_19_bg_500k\cb_2018_19_bg_500k.shp"

# Create a feature layer from the shapefile
lyr = arcpy.MakeFeatureLayer_management(shapefile_path, "borders")


gdb = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\finalproject\finalproject.gdb"

# Import the shapefile
output_fc = os.path.join(gdb, "Iowa_BlockGroups")

arcpy.conversion.FeatureClassToFeatureClass(
    shapefile_path,
    gdb,
    "Iowa_BlockGroups"
)

# Verify import
print("Imported successfully:", arcpy.Exists(output_fc))

# Set the folder where you want your geodatabase
folder_path = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project"

# Name of your geodatabase
gdb_name = "final_project.gdb"

# Create the geodatabase
arcpy.management.CreateFileGDB(folder_path, gdb_name)

print("Geodatabase created successfully")

arcpy.env.workspace = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\final_project.gdb"

csv_path = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\nhgis0020_csv\nhgis0020_csv\nhgis0020_ds272_20245_blck_grp.csv"

arcpy.conversion.TableToTable(
    in_rows=csv_path,
    out_path=arcpy.env.workspace,
    out_name="blockgroup_data"
)

arcpy.env.overwriteOutput = True

# Input GeoJSON
buildings_json = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\Iowa.geojson\Iowa.geojson"

# Output geodatabase
gdb = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\final_project.gdb"

# Output feature class
output_fc = os.path.join(gdb, "Microsoft_Buildings")

try:
    # Check input file
    if not os.path.exists(buildings_json):
        raise FileNotFoundError("Cannot find Iowa.geojson. Check the file path.")

    # Check geodatabase
    if not arcpy.Exists(gdb):
        raise FileNotFoundError("Cannot find final_project.gdb.")

    print("Starting GeoJSON conversion...")

    # Convert GeoJSON
    arcpy.conversion.JSONToFeatures(
        buildings_json,
        output_fc,
        "POLYGON"
    )

    print("Microsoft buildings imported successfully")
    print("Output:", output_fc)

except Exception as e:
    print("ERROR OCCURRED:")
    print(e)

    print(arcpy.GetMessages(2))

# Create census block group layer
arcpy.management.MakeFeatureLayer(
    shapefile_path,
    "Iowa_BlockGroups"
)

print("Census block groups loaded")

# Select Scott County block groups
arcpy.management.SelectLayerByAttribute(
    "Iowa_BlockGroups",
    "NEW_SELECTION",
    "AFFGEOID LIKE '1500000US19163%'"
)

# Count selected block groups
count = int(
    arcpy.management.GetCount("Iowa_BlockGroups")[0]
)

print("Scott County block groups:", count)


# Export selected Scott County block groups

scott_bg = os.path.join(gdb, "Scott_County_BlockGroups")

arcpy.management.CopyFeatures(
    "Iowa_BlockGroups",
    scott_bg
)

# Verify output
print("Scott County block groups created:", arcpy.Exists(scott_bg))
print("Number of block groups:", arcpy.management.GetCount(scott_bg)[0])


# Input features to clip
in_features = "Microsoft_Buildings"

# Clip features (AOI)
clip_features = "Scott_County_BlockGroups"

# Output feature class
out_feature_class = "Buildings_Scott.shp"

# Run the Clip tool
arcpy.analysis.Clip(in_features, clip_features, out_feature_class)


# Input features to clip
in_features = "Iowa_BlockGroups"

# Clip features (AOI)
clip_features = "Scott_County_BlockGroups"

# Output feature class
out_feature_class = "Scott_CensusBlockGroups.shp"

# Run the Clip tool
arcpy.analysis.Clip(in_features, clip_features, out_feature_class)


csv_path = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\nhgis0020_csv\nhgis0020_csv\nhgis0020_ds272_20245_blck_grp.csv"

arcpy.conversion.TableToTable(
    in_rows=csv_path,
    out_path=arcpy.env.workspace,
    out_name="blockgroup_data"
)

Scott_CensusBlockGroups = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\finalproject\Scott_CensusBlockGroups"

lyr = Scott_CensusBlockGroups

arcpy.management.AddJoin(
    lyr,
    "AFFGEOID",
    "blockgroup_data",
    "GEOID",
    "KEEP_COMMON"
)

print("Successfully joined shapefile and NHGIS table!")

# Input Microsoft building footprints
buildings = "Buildings_Scott"

# Input Census block groups
blockgroups = "Scott_CensusBlockGroups_Laye1"

# Output intersected buildings
intersect_output = "Scott_Buildings_Intersect"

# Intersect buildings with block groups
arcpy.analysis.Intersect(
    [buildings, blockgroups],
    intersect_output,
    "ALL"
)

print("Buildings successfully intersected with block groups")

arcpy.management.CalculateGeometryAttributes(
    intersect_output,
    [["FP_M2", "AREA_GEODESIC"]],
    area_unit="SQUARE_METERS"
)

print("Building areas calculated")

area_summary = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\finalproject\finalproject.gdb\Building_Area_Summary"

arcpy.analysis.Statistics(
    intersect_output,
    area_summary,
    [["FP_M2", "SUM"]],
    "Scott_CensusBlockGroups_GEOID"
)

print("Total building area calculated by block group")

arcpy.management.JoinField(
    intersect_output,
    "Scott_CensusBlockGroups_GEOID",
    area_summary,
    "Scott_CensusBlockGroups_GEOID",
    ["SUM_FP_M2"]
)

print("Building area totals joined successfully")

arcpy.management.AddField(
    intersect_output,
    "POP_EST",
    "DOUBLE"
)

arcpy.management.CalculateField(
    intersect_output,
    "POP_EST",
    "!blockgroup_data_TOTAL_POP! * !FP_M2! / !SUM_FP_M2!",
    "PYTHON3"
)

print("Estimated population calculated for buildings")

print("Output path:", intersect_output)
print("Exists:", arcpy.Exists(intersect_output))

if arcpy.Exists(intersect_output):

    desc = arcpy.Describe(intersect_output)

    print("Dataset:", desc.name)
    print("Geometry:", desc.shapeType)
    print("Coordinate system:", desc.spatialReference.name)

else:
    print("ERROR: Intersect output does not exist")

arcpy.management.MakeFeatureLayer(
    intersect_output,
    "Dasymetric_Population"
)

aprx = arcpy.mp.ArcGISProject("CURRENT")

map_obj = aprx.activeMap

map_obj.addLayer(
    arcpy.management.MakeFeatureLayer(
        intersect_output,
        "Dasymetric_Population"
    )[0]
)

print("Dasymetric population layer added")

import arcpy
import os

arcpy.env.overwriteOutput = True

# Your existing project geodatabase
gdb = r"S:\2026_Fall\SEES-3500\STUDENT\mjschmalz\final_project\finalproject\finalproject.gdb"

# Your existing building/block group intersect
intersect_output = "Scott_Buildings_Intersect"

# Coordinate system: NAD 1983 UTM Zone 15N
sr = arcpy.SpatialReference(26915)

print("Geodatabase exists:", arcpy.Exists(gdb))
print("Intersect exists:", arcpy.Exists(intersect_output))
print("Coordinate system:", sr.name)

for field in arcpy.ListFields(intersect_output):
    print(field.name, field.type)

bg_id_field = "Scott_CensusBlockGroups_GEOID"

pop_field = "blockgroup_data_TOTAL_POP"

income_field = "blockgroup_data_MED_INCOME"

age_field = "blockgroup_data_MEDAGE_TOTAL"

available_fields = {
    f.name for f in arcpy.ListFields(intersect_output)
}

required_fields = [
    bg_id_field,
    pop_field,
    income_field,
    age_field
]

for field in required_fields:
    if field not in available_fields:
        raise ValueError(f"Missing field: {field}")

print("All demographic fields found")

projected_buildings = os.path.join(
    gdb, "Scott_Buildings_UTM"
)

if arcpy.Exists(projected_buildings):
    arcpy.management.Delete(projected_buildings)

arcpy.management.Project(
    intersect_output,
    projected_buildings,
    sr
)

print("Buildings projected successfully")

print(
    arcpy.Describe(
        projected_buildings
    ).spatialReference.name
)

arcpy.management.AddField(
    projected_buildings,
    "FP_M2",
    "DOUBLE"
)

arcpy.management.CalculateGeometryAttributes(
    projected_buildings,
    [["FP_M2", "AREA"]],
    area_unit="SQUARE_METERS"
)

print("Building areas calculated")

area_summary = os.path.join(
    gdb, "Scott_BG_Area_Summary"
)

if arcpy.Exists(area_summary):
    arcpy.management.Delete(area_summary)

arcpy.analysis.Statistics(
    projected_buildings,
    area_summary,
    [["FP_M2", "SUM"]],
    bg_id_field
)

print("Building area summarized by block group")

arcpy.management.JoinField(
    projected_buildings,
    bg_id_field,
    area_summary,
    bg_id_field,
    ["SUM_FP_M2"]
)

print("Building area totals joined")

arcpy.management.AddField(
    projected_buildings,
    "POP_EST",
    "DOUBLE"
)

arcpy.management.CalculateField(
    projected_buildings,
    "POP_EST",
    f"0 if !{pop_field}! is None or !SUM_FP_M2! in (None, 0) else !{pop_field}! * !FP_M2! / !SUM_FP_M2!",
    "PYTHON3"
)

print("Population estimates calculated")

desc = arcpy.Describe(projected_buildings)

print("Coordinate system:", desc.spatialReference.name)
print("Minimum X:", desc.extent.XMin)
print("Maximum X:", desc.extent.XMax)
print("Minimum Y:", desc.extent.YMin)
print("Maximum Y:", desc.extent.YMax)

width = desc.extent.XMax - desc.extent.XMin
height = desc.extent.YMax - desc.extent.YMin

print("Width in meters:", width)
print("Height in meters:", height)

for fc in arcpy.ListFeatureClasses():
    print(fc)

block_groups = os.path.join(
    gdb,
    "Scott_County_BlockGroups"
)

print("Block groups exist:", arcpy.Exists(block_groups))

block_groups = os.path.join(
    gdb,
    "Iowa_BlockGroups"
)

for field in arcpy.ListFields(block_groups):
    print(field.name, field.type)

bg_layer = arcpy.management.MakeFeatureLayer(
    block_groups,
    "Scott_BG_Layer"
)

arcpy.management.SelectLayerByAttribute(
    bg_layer,
    "NEW_SELECTION",
    "GEOID LIKE '19163%'"
)

scott_bg = os.path.join(
    gdb,
    "Scott_County_BlockGroups"
)

if arcpy.Exists(scott_bg):
    arcpy.management.Delete(scott_bg)

arcpy.management.CopyFeatures(
    bg_layer,
    scott_bg
)

print("Scott County block groups extracted!")
print("Number of block groups:",
      arcpy.management.GetCount(scott_bg)[0])

projected_bg = os.path.join(
    gdb,
    "Scott_BlockGroups_UTM"
)

if arcpy.Exists(projected_bg):
    arcpy.management.Delete(projected_bg)

arcpy.management.Project(
    scott_bg,
    projected_bg,
    sr
)

print("Scott County projected")

desc = arcpy.Describe(projected_bg)

print("Coordinate system:", desc.spatialReference.name)
print("Width:", desc.extent.XMax - desc.extent.XMin)
print("Height:", desc.extent.YMax - desc.extent.YMin)

import arcpy
import os

arcpy.env.overwriteOutput = True

county_boundary = os.path.join(
    gdb,
    "Scott_County_Boundary"
)

if arcpy.Exists(county_boundary):
    arcpy.management.Delete(county_boundary)

arcpy.management.Dissolve(
    projected_bg,
    county_boundary
)

print("Scott County boundary created")
print("Exists:", arcpy.Exists(county_boundary))

for dataset in [
    projected_bg,
    county_boundary,
    fishnet,
    projected_buildings
]:

    desc = arcpy.Describe(dataset)

    print("\nNAME:", desc.name)
    print("PATH:", desc.catalogPath)
    print("COORDINATE SYSTEM:",
          desc.spatialReference.name)
    print("EPSG:", desc.spatialReference.factoryCode)
    print("SHAPE:", desc.shapeType)

aprx = arcpy.mp.ArcGISProject("CURRENT")

map_obj = aprx.activeMap

print("MAP:", map_obj.name)
print("MAP COORDINATE SYSTEM:",
      map_obj.spatialReference.name)
print("MAP EPSG:",
      map_obj.spatialReference.factoryCode)

for layer in map_obj.listLayers():

    print("\nLAYER:", layer.name)

    if layer.isFeatureLayer:

        print("SOURCE:", layer.dataSource)

        try:
            print(
                "COORDINATE SYSTEM:",
                arcpy.Describe(
                    layer.dataSource
                ).spatialReference.name
            )
        except:
            print("Could not read coordinate system")

correct_sr = arcpy.Describe(
    projected_bg
).spatialReference

arcpy.management.DefineProjection(
    fishnet,
    correct_sr
)

print("Fishnet coordinate system corrected")

desc = arcpy.Describe(fishnet)

print("Coordinate system:", desc.spatialReference.name)
print("EPSG:", desc.spatialReference.factoryCode)

arcpy.env.outputCoordinateSystem = correct_sr
arcpy.env.overwriteOutput = True

arcpy.management.CreateFishnet(
    fishnet,
    origin,
    y_axis,
    100,
    100,
    0,
    0,
    corner,
    "NO_LABELS",
    "",
    "POLYGON"
)

print("New Scott County 100-meter fishnet created")

desc = arcpy.Describe(fishnet)

print("Coordinate system:", desc.spatialReference.name)
print("EPSG:", desc.spatialReference.factoryCode)

print(
    "Number of cells:",
    arcpy.management.GetCount(fishnet)[0]
)

grid_clipped = os.path.join(
    gdb,
    "Scott_100m_Grid"
)

print("Output path:", grid_clipped)

if arcpy.Exists(grid_clipped):
    arcpy.management.Delete(grid_clipped)

arcpy.analysis.Clip(
    fishnet,
    county_boundary,
    grid_clipped
)

print("Scott County 30-meter grid completed")

grid_clipped = os.path.join(
    gdb,
    "Scott_30m_Grid"
)

# Check that the grid exists
print("Grid exists:", arcpy.Exists(grid_clipped))

# Add unique grid identifier
existing = {
    f.name for f in arcpy.ListFields(grid_clipped)
}

if "GRID_ID" not in existing:
    arcpy.management.AddField(
        grid_clipped,
        "GRID_ID",
        "LONG"
    )

oid_field = arcpy.Describe(
    grid_clipped
).OIDFieldName

arcpy.management.CalculateField(
    grid_clipped,
    "GRID_ID",
    f"!{oid_field}!",
    "PYTHON3"
)

print("Grid IDs created")

projected_buildings = os.path.join(
    gdb,
    "Scott_Buildings_UTM"
)

print("Buildings exist:", arcpy.Exists(projected_buildings))

for field in arcpy.ListFields(projected_buildings):
    print(field.name, field.type)

bg_id_field = "Scott_CensusBlockGroups_GEOID"

pop_field = "blockgroup_data_TOTAL_POP"

income_field = "blockgroup_data_MED_INCOME"

age_field = "blockgroup_data_MEDAGE_TOTAL"

available = {
    f.name for f in arcpy.ListFields(projected_buildings)
}

required_fields = [
    bg_id_field,
    pop_field,
    income_field,
    age_field
]

for field in required_fields:
    print(field, "FOUND" if field in available else "MISSING")

for field in ["FP_M2", "SUM_FP_M2", "POP_EST"]:
    if field in {
        f.name for f in arcpy.ListFields(projected_buildings)
    }:
        arcpy.management.DeleteField(
            projected_buildings,
            field
        )

arcpy.management.AddField(
    projected_buildings,
    "FP_M2",
    "DOUBLE"
)

arcpy.management.CalculateGeometryAttributes(
    projected_buildings,
    [["FP_M2", "AREA"]],
    area_unit="SQUARE_METERS"
)

print("Building footprint areas calculated")

area_summary = os.path.join(
    gdb,
    "Scott_BG_Area_Summary"
)

if arcpy.Exists(area_summary):
    arcpy.management.Delete(area_summary)

arcpy.analysis.Statistics(
    projected_buildings,
    area_summary,
    [["FP_M2", "SUM"]],
    bg_id_field
)

print("Total building area summarized")

arcpy.management.JoinField(
    projected_buildings,
    bg_id_field,
    area_summary,
    bg_id_field,
    ["SUM_FP_M2"]
)

print("Building area totals joined")

arcpy.management.AddField(
    projected_buildings,
    "POP_EST",
    "DOUBLE"
)

arcpy.management.CalculateField(
    projected_buildings,
    "POP_EST",
    f"0 if !{pop_field}! is None or !SUM_FP_M2! in (None, 0) else !{pop_field}! * !FP_M2! / !SUM_FP_M2!",
    "PYTHON3"
)

print("Estimated population calculated")

grid_layer = arcpy.management.MakeFeatureLayer(
    grid_clipped,
    "Scott_Grid_Layer"
)

arcpy.management.SelectLayerByLocation(
    grid_layer,
    "INTERSECT",
    projected_buildings
)

grid_with_buildings = os.path.join(
    gdb,
    "Scott_30m_Grid_Buildings"
)

if arcpy.Exists(grid_with_buildings):
    arcpy.management.Delete(grid_with_buildings)

arcpy.management.CopyFeatures(
    grid_layer,
    grid_with_buildings
)

print("Grid cells containing buildings selected")

print(
    "Selected cells:",
    arcpy.management.GetCount(grid_with_buildings)[0]
)

grid_intersect = os.path.join(
    gdb,
    "Scott_30m_Building_Intersect"
)

if arcpy.Exists(grid_intersect):
    arcpy.management.Delete(grid_intersect)

arcpy.analysis.PairwiseIntersect(
    [projected_buildings, grid_with_buildings],
    grid_intersect,
    "ALL"
)

print("Building/grid intersection completed")

arcpy.management.AddField(
    grid_intersect,
    "OVERLAP_M2",
    "DOUBLE"
)

arcpy.management.CalculateGeometryAttributes(
    grid_intersect,
    [["OVERLAP_M2", "AREA"]],
    area_unit="SQUARE_METERS"
)

print("Grid overlap areas calculated")

fields_to_add = [
    ("CELL_POP", "DOUBLE"),
    ("INC_WT", "DOUBLE"),
    ("INC_AREA", "DOUBLE"),
    ("AGE_WT", "DOUBLE"),
    ("AGE_AREA", "DOUBLE")
]

existing = {
    f.name for f in arcpy.ListFields(grid_intersect)
}

for name, field_type in fields_to_add:
    if name not in existing:
        arcpy.management.AddField(
            grid_intersect,
            name,
            field_type
        )

print("Calculation fields created")

arcpy.management.CalculateField(
    grid_intersect,
    "CELL_POP",
    "0 if !FP_M2! in (None, 0) or !POP_EST! is None else !POP_EST! * !OVERLAP_M2! / !FP_M2!",
    "PYTHON3"
)

print("Population allocated to grid cells")

arcpy.management.CalculateField(
    grid_intersect,
    "INC_WT",
    f"0 if !{income_field}! is None or !{income_field}! < 0 else !{income_field}! * !OVERLAP_M2!",
    "PYTHON3"
)

arcpy.management.CalculateField(
    grid_intersect,
    "INC_AREA",
    f"0 if !{income_field}! is None or !{income_field}! < 0 else !OVERLAP_M2!",
    "PYTHON3"
)

print("Income contributions calculated")

arcpy.management.CalculateField(
    grid_intersect,
    "AGE_WT",
    f"0 if !{age_field}! is None or !{age_field}! < 0 else !{age_field}! * !OVERLAP_M2!",
    "PYTHON3"
)

arcpy.management.CalculateField(
    grid_intersect,
    "AGE_AREA",
    f"0 if !{age_field}! is None or !{age_field}! < 0 else !OVERLAP_M2!",
    "PYTHON3"
)

print("Age contributions calculated")

grid_summary = os.path.join(
    gdb,
    "Scott_30m_Demographic_Summary"
)

if arcpy.Exists(grid_summary):
    arcpy.management.Delete(grid_summary)

arcpy.analysis.Statistics(
    grid_intersect,
    grid_summary,
    [
        ["CELL_POP", "SUM"],
        ["INC_WT", "SUM"],
        ["INC_AREA", "SUM"],
        ["AGE_WT", "SUM"],
        ["AGE_AREA", "SUM"]
    ],
    "GRID_ID"
)

print("Grid demographic summaries completed")

arcpy.management.JoinField(
    grid_with_buildings,
    "GRID_ID",
    grid_summary,
    "GRID_ID",
    [
        "SUM_CELL_POP",
        "SUM_INC_WT",
        "SUM_INC_AREA",
        "SUM_AGE_WT",
        "SUM_AGE_AREA"
    ]
)

print("Demographic summaries joined")

final_fields = [
    ("POP_30M", "DOUBLE"),
    ("MEDINC_30M", "DOUBLE"),
    ("MEDAGE_30M", "DOUBLE"),
    ("CELL_M2", "DOUBLE"),
    ("POP_KM2", "DOUBLE")
]

existing = {
    f.name for f in arcpy.ListFields(grid_with_buildings)
}

for name, field_type in final_fields:
    if name not in existing:
        arcpy.management.AddField(
            grid_with_buildings,
            name,
            field_type
        )

print("Final demographic fields created")

arcpy.management.CalculateField(
    grid_with_buildings,
    "POP_30M",
    "0 if !SUM_CELL_POP! is None else !SUM_CELL_POP!",
    "PYTHON3"
)

arcpy.management.CalculateField(
    grid_with_buildings,
    "MEDINC_30M",
    "None if !SUM_INC_AREA! in (None, 0) else !SUM_INC_WT! / !SUM_INC_AREA!",
    "PYTHON3"
)

arcpy.management.CalculateField(
    grid_with_buildings,
    "MEDAGE_30M",
    "None if !SUM_AGE_AREA! in (None, 0) else !SUM_AGE_WT! / !SUM_AGE_AREA!",
    "PYTHON3"
)

arcpy.management.CalculateGeometryAttributes(
    grid_with_buildings,
    [["CELL_M2", "AREA"]],
    area_unit="SQUARE_METERS"
)

arcpy.management.CalculateField(
    grid_with_buildings,
    "POP_KM2",
    "0 if !CELL_M2! in (None, 0) else !POP_30M! / !CELL_M2! * 1000000",
    "PYTHON3"
)

print("All three demographic maps calculated")

aprx = arcpy.mp.ArcGISProject("CURRENT")

map_obj = aprx.activeMap

population_layer = map_obj.addDataFromPath(
    grid_with_buildings
)
population_layer.name = "Scott County - Population 30m"

income_layer = map_obj.addDataFromPath(
    grid_with_buildings
)
income_layer.name = "Scott County - Median Income 30m"

age_layer = map_obj.addDataFromPath(
    grid_with_buildings
)
age_layer.name = "Scott County - Median Age 30m"

print("All three maps added")

block_groups = os.path.join(
    gdb,
    "Scott_BlockGroups_UTM"
)

print("Block groups exist:", arcpy.Exists(block_groups))

print("\nAVAILABLE FIELDS:")

for field in arcpy.ListFields(block_groups):
    print(field.name, field.type)

block_groups = os.path.join(
    gdb,
    "Scott_BlockGroups_UTM"
)

demographic_table = os.path.join(
    gdb,
    "blockgroup_data"
)

arcpy.management.JoinField(
    block_groups,
    "GEOID",
    demographic_table,
    "GEOID",
    [
        "TOTAL_POP",
        "MED_INCOME",
        "MEDAGE_TOTAL"
    ]
)

print("Demographic data successfully joined")

for field in arcpy.ListFields(block_groups):
    print(field.name)

aprx = arcpy.mp.ArcGISProject("CURRENT")

map_obj = aprx.activeMap

# Add population layer
pop_bg = map_obj.addDataFromPath(block_groups)
pop_bg.name = "Block Groups - Population"

# Add income layer
income_bg = map_obj.addDataFromPath(block_groups)
income_bg.name = "Block Groups - Median Income"

# Add age layer
age_bg = map_obj.addDataFromPath(block_groups)
age_bg.name = "Block Groups - Median Age"

print("All three block-group layers added")

import arcpy
import os

block_groups = os.path.join(gdb, "Scott_BlockGroups_UTM")

print("BLOCK GROUP FIELDS:")
for field in arcpy.ListFields(block_groups):
    print(field.name)

print("\nGEODATABASE TABLES:")
for table in arcpy.ListTables():
    print(table)

for table in arcpy.ListTables():
    print(f"\nTABLE: {table}")

    fields = [f.name for f in arcpy.ListFields(table)]
    print("FIELDS:", fields)

    for field in fields:
        if "GEO" in field.upper() or "ID" in field.upper():
            print(field, [
                row[0] for row in arcpy.da.SearchCursor(
                    table, [field]
                )
            ][:5])

block_groups = os.path.join(gdb, "Scott_BlockGroups_UTM")

print("BLOCK GROUP FIELDS:")
for field in arcpy.ListFields(block_groups):
    print(field.name)

print("\nBLOCK GROUP GEOID EXAMPLES:")
for field in arcpy.ListFields(block_groups):
    if "GEO" in field.name.upper():
        print(field.name, [
            row[0] for row in arcpy.da.SearchCursor(
                block_groups, [field.name]
            )
        ][:5])

import arcpy
import os

block_groups = os.path.join(gdb, "Scott_BlockGroups_UTM")
demographic_table = os.path.join(gdb, "blockgroup_data")

# 1. Create a clean GEOID field in the demographic table
table_fields = [f.name for f in arcpy.ListFields(demographic_table)]

if "GEOID_JOIN" not in table_fields:
    arcpy.management.AddField(
        demographic_table, "GEOID_JOIN", "TEXT", field_length=12
    )

# 2. Remove the Census prefix
with arcpy.da.UpdateCursor(
    demographic_table, ["GEOID", "GEOID_JOIN"]
) as cursor:
    for row in cursor:
        if row[0]:
            row[1] = str(row[0])[-12:]
            cursor.updateRow(row)

# 3. Remove existing demographic fields from block groups
for field in ["TOTAL_POP", "MED_INCOME", "MEDAGE_TOTAL"]:
    if field in [f.name for f in arcpy.ListFields(block_groups)]:
        arcpy.management.DeleteField(block_groups, field)

# 4. Join using the cleaned GEOID
arcpy.management.JoinField(
    block_groups,
    "GEOID",
    demographic_table,
    "GEOID_JOIN",
    ["TOTAL_POP", "MED_INCOME", "MEDAGE_TOTAL"]
)

print("Demographic join completed")


