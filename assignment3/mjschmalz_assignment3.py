"""Assignment 3: Spatial Overlays and Areal Interpolation.
Complete three functions using ArcPy and pathlib.Path. Prepare and project
copies before analysis; preserve inputs and avoid hardcoded paths or values.
Check input paths, geometry types, fields, coordinate systems, and output names.
Use try/except handling to catch and report errors.
Find and download census boundaries, a census/ACS numeric attribute, and roads (or another dataset with line geometry).
"""

from pathlib import Path
import arcpy
import os

def hawkid():
    # Replace BOTH placeholders before submitting.
    return ["matthew schmalz", "mjschmalz"]


def _check_exists(dataset):
    if not arcpy.Exists(str(dataset)):
        raise ValueError("Input does not exist: " + str(dataset))


def _check_fields(dataset, field_names):
    existing = [field.name.lower() for field in arcpy.ListFields(str(dataset))]
    for name in field_names:
        if name.lower() not in existing:
            raise ValueError("required field '" + name + "' is missing from " + str(dataset))


def _check_projected_meters(dataset):
    sr = arcpy.Describe(str(dataset)).spatialReference
    if sr is None or sr.name == "Unknown":
        raise ValueError("Coordinate sysstem is unknown: " + str(dataset))
    if sr.type != "Projected":
        raise ValueError("Dataset must use a projected coordinate system: " + str(dataset))
    if sr.linearUnitName is None or "meter" not in sr.linearUnitName.lower():
        raise ValueError("Dataset coordinate system must use meters: " + str(dataset))
    return sr


def _check_matching_systems(dataset1, dataset2):
    sr1 = _check_projected_meters(dataset1)
    sr2 = _check_projected_meters(dataset2)
    if sr1.factoryCode != sr2.factoryCode and sr1.name != sr2.name:
        raise ValueError("Inputs must use the same projected coordinate system.")


def _check_output(output_fc):
    output_path = Path(output_fc)
    if not arcpy.Exists(str(output_path.parent)):
        raise ValueError("Output geodatabase/folder does not exist: " + str(output_path.parent))
    if arcpy.Exists(str(output_path)):
        raise ValueError("Output already exists: " + str(output_path))


def _get_unique_name_field(dataset, preferred):
    fields = [field.name for field in arcpy.ListFields(dataset)]
    if preferred in fields:
        return preferred
    desc = arcpy.Describe(dataset)
    oid = desc.OIDFieldName
    if oid:
        return oid
    raise ValueError("Could not find a unique ID field.")


# Problem 1 (20 points)
def prepare_data(input_fc, output_geodatabase, out_coordinate_system,
                 join_table=None, join_field=None, value_field=None):
    try:
        _check_exists(input_fc)

        input_desc = arcpy.Describe(str(input_fc))
        input_sr = input_desc.spatialReference
        if input_sr is None or input_sr.name == "Unknown":
            raise ValueError("Input coordinate system is unknown.")
        if input_desc.shapeType not in ["Polygon", "Polyline", "Point"]:
            raise ValueError("input must be a point, line, or polygon feature class.")

        gdb_path = Path(output_geodatabase)
        if gdb_path.suffix.lower() != ".gdb":
            raise ValueError("Output geodatabase must have a .gdb extension.")
        if not arcpy.Exists(str(gdb_path)):
            parent = gdb_path.parent
            if not parent.exists():
                raise ValueError("The folder for the output geodatabase does not exist.")
            arcpy.management.CreateFileGDB(str(parent), gdb_path.stem)

        if isinstance(out_coordinate_system, int):
            output_sr = arcpy.SpatialReference(out_coordinate_system)
        else:
            output_sr = out_coordinate_system
        if output_sr is None or output_sr.name == "Unknown":
            raise ValueError("A valid output coordinate system is required.")
        if output_sr.type != "Projected" or "meter" not in output_sr.linearUnitName.lower():
            raise ValueError("Output coordinate system must be projected and use meters.")

        output_name = Path(str(input_fc)).stem
        output_fc = str(gdb_path / output_name)
        if arcpy.Exists(output_fc):
            raise ValueError("Output feature class already exists: " + output_fc)

        arcpy.management.Project(str(input_fc), output_fc, output_sr)

        supplied = [join_table is not None, join_field is not None, value_field is not None]
        if any(supplied) and not all(supplied):
            raise ValueError("Supply join_table, join_field, and value_field together.")

        if all(supplied):
            _check_exists(join_table)
            _check_fields(output_fc, [join_field])
            _check_fields(join_table, [value_field])

            temp_table = str(gdb_path / (output_name + "_join_temp"))
            if arcpy.Exists(temp_table):
                arcpy.management.Delete(temp_table)
            arcpy.conversion.TableToTable(str(join_table), str(gdb_path), Path(temp_table).name)

            table_fields = [field.name.lower() for field in arcpy.ListFields(temp_table)]
            if join_field.lower() not in table_fields:
                if "tract" not in table_fields or "block_group" not in table_fields:
                    raise ValueError("The join table needs the join field, or Tract and Block_Group fields.")
                _check_fields(output_fc, ["STATEFP", "COUNTYFP"])
                state_code = None
                county_code = None
                with arcpy.da.SearchCursor(output_fc, ["STATEFP", "COUNTYFP"]) as cursor:
                    for row in cursor:
                        state_code = str(row[0]).zfill(2)
                        county_code = str(row[1]).zfill(3)
                        break
                if state_code is None:
                    raise ValueError("The polygon Feature Class is empty; cannot build its census ID.")
                arcpy.management.AddField(temp_table, join_field, "TEXT", field_length=12)

                with arcpy.da.UpdateCursor(temp_table, ["Tract", "Block_Group", join_field]) as cursor:
                    for row in cursor:
                        if row[0] is None or row[1] is None:
                            row[2] = None
                        else:
                            tract_number = int(round(float(row[0]) * 100))
                            tract_code = str(tract_number).zfill(6)
                            block_code = str(int(row[1]))
                            row[2] = state_code + county_code + tract_code + block_code
                        cursor.updateRow(row)

            arcpy.management.JoinField(output_fc, join_field, temp_table, join_field, [value_field])
            arcpy.management.Delete(temp_table)

        return output_fc

    except Exception as error:
        arcpy.AddError("prepare_data failed: " + str(error))
        raise


# Problem 2 (40 points)
def estimatePopulationInZone(source_polygons, population_field, study_zone,
                             output_fc):
    try:
        _check_exists(source_polygons)
        _check_exists(study_zone)
        _check_fields(source_polygons, [population_field])
        if arcpy.Describe(source_polygons).shapeType != "Polygon":
            raise ValueError("source_polygons must contain polygons.")
        if arcpy.Describe(study_zone).shapeType != "Polygon":
            raise ValueError("study_zone must contain polygons.")
        _check_matching_systems(source_polygons, study_zone)
        _check_output(output_fc)

        population_type = None
        for field in arcpy.ListFields(source_polygons):
            if field.name.lower() == population_field.lower():
                population_type = field.type
        if population_type not in ["SmallInteger", "Integer", "Single", "Double", "BigInteger"]:
            raise ValueError("The population field must be numeric.")
        with arcpy.da.SearchCursor(source_polygons, [population_field]) as cursor:
            for row in cursor:
                if row[0] is None or row[0] < 0:
                    raise ValueError("Population values must be present and nonnegative.")

        output_path = Path(output_fc)
        gdb = str(output_path.parent)
        temp_source = str(Path(gdb) / (output_path.stem + "_source_temp"))
        dissolved_zone = str(Path(gdb) / (output_path.stem + "_zone_temp"))
        intersect_fc = str(Path(gdb) / (output_path.stem + "_intersect_temp"))

        for temp in [temp_source, dissolved_zone, intersect_fc]:
            if arcpy.Exists(temp):
                arcpy.management.Delete(temp)

        arcpy.management.CopyFeatures(source_polygons, temp_source)
        arcpy.management.AddField(temp_source, "SRC_KM2", "DOUBLE")
        arcpy.management.CalculateGeometryAttributes(
            temp_source, [["SRC_KM2", "AREA"]], area_unit="SQUARE_KILOMETERS"
        )

        arcpy.management.Dissolve(study_zone, dissolved_zone)
        arcpy.analysis.Intersect([temp_source, dissolved_zone], intersect_fc, "ALL")

        if int(arcpy.management.GetCount(intersect_fc)[0]) == 0:
            arcpy.management.CreateFeatureclass(
                gdb, output_path.name, "POLYGON",
                template=temp_source,
                spatial_reference=arcpy.Describe(source_polygons).spatialReference
            )
            arcpy.management.AddField(str(output_path), "PART_KM2", "DOUBLE")
            arcpy.management.AddField(str(output_path), "EST_POP", "DOUBLE")
            total_population = 0
        else:
            arcpy.management.AddField(intersect_fc, "PART_KM2", "DOUBLE")
            arcpy.management.AddField(intersect_fc, "EST_POP", "DOUBLE")
            arcpy.management.CalculateGeometryAttributes(
                intersect_fc, [["PART_KM2", "AREA"]], area_unit="SQUARE_KILOMETERS"
            )
            arcpy.management.CalculateField(
                intersect_fc, "EST_POP",
                "(!" + population_field + "! * !PART_KM2!) / !SRC_KM2!",
                "PYTHON3"
            )
            arcpy.management.CopyFeatures(intersect_fc, str(output_path))
            total_population = 0.0
            with arcpy.da.SearchCursor(str(output_path), ["EST_POP"]) as cursor:
                for row in cursor:
                    if row[0] is not None:
                        total_population += row[0]

        for temp in [temp_source, dissolved_zone, intersect_fc]:
            if arcpy.Exists(temp):
                arcpy.management.Delete(temp)

        return total_population

    except Exception as error:
        arcpy.AddError("estimatePopulationInZone failed: " + str(error))
        raise


# Problem 3 (40 points)
def summarizeLineLength(lines, polygons, polygon_id_field, output_fc):
    try:
        _check_exists(lines)
        _check_exists(polygons)
        _check_fields(polygons, [polygon_id_field])
        if arcpy.Describe(lines).shapeType != "Polyline":
            raise ValueError("lines MUST contain polyline features.")
        if arcpy.Describe(polygons).shapeType != "Polygon":
            raise ValueError("polygons MUST contain polygon features.")
        _check_matching_systems(lines, polygons)
        _check_output(output_fc)

        id_type = None
        for field in arcpy.ListFields(polygons):
            if field.name.lower() == polygon_id_field.lower():
                id_type = field.type
        if id_type not in ["String", "SmallInteger", "Integer", "BigInteger"]:
            raise ValueError("Polygon ID must be a unique text or integer field.")

        ids = set()
        with arcpy.da.SearchCursor(polygons, [polygon_id_field]) as cursor:
            for row in cursor:
                if row[0] is None:
                    raise ValueError("Polygon IDs cannot be null.")
                if row[0] in ids:
                    raise ValueError("Polygon IDs must be unique.")
                ids.add(row[0])

        output_path = Path(output_fc)
        gdb = str(output_path.parent)
        intersect_fc = str(Path(gdb) / (output_path.stem + "_line_intersect_temp"))
        stats_table = str(Path(gdb) / (output_path.stem + "_line_stats_temp"))
        for temp in [intersect_fc, stats_table]:
            if arcpy.Exists(temp):
                arcpy.management.Delete(temp)

        arcpy.analysis.Intersect([lines, polygons], intersect_fc, "ALL", output_type="LINE")
        arcpy.management.AddField(intersect_fc, "LINE_KM", "DOUBLE")
        arcpy.management.CalculateGeometryAttributes(
            intersect_fc, [["LINE_KM", "LENGTH"]], length_unit="KILOMETERS"
        )

        arcpy.analysis.Statistics(
            intersect_fc, stats_table, [["LINE_KM", "SUM"]], polygon_id_field
        )

        arcpy.management.CopyFeatures(polygons, str(output_path))
        arcpy.management.AddField(str(output_path), "LINE_KM", "DOUBLE")
        stats_fields = [field.name for field in arcpy.ListFields(stats_table)]
        sum_field = None
        for field_name in stats_fields:
            if field_name.upper().startswith("SUM_LINE_KM"):
                sum_field = field_name
        if sum_field is not None and int(arcpy.management.GetCount(stats_table)[0]) > 0:
            arcpy.management.JoinField(
                str(output_path), polygon_id_field, stats_table,
                polygon_id_field, [sum_field]
            )
            joined_sum = None
            for field in arcpy.ListFields(str(output_path)):
                if field.name.lower() == sum_field.lower():
                    joined_sum = field.name
            if joined_sum:
                arcpy.management.CalculateField(
                    str(output_path), "LINE_KM", "!" + joined_sum + "!", "PYTHON3"
                )
                arcpy.management.DeleteField(str(output_path), [joined_sum])

        arcpy.management.CalculateField(
            str(output_path), "LINE_KM",
            "0 if !LINE_KM! is None else !LINE_KM!", "PYTHON3"
        )

        for temp in [intersect_fc, stats_table]:
            if arcpy.Exists(temp):
                arcpy.management.Delete(temp)

        return str(output_path)

    except Exception as error:
        arcpy.AddError("summarizeLineLength failed: " + str(error))
        raise


######################################################################
# MAKE NO CHANGES BEYOND THIS POINT.
######################################################################
if __name__ == "__main__" and hawkid()[1] == "hawkid":
    print("### Error: YOU MUST provide your HawkID in the hawkid() function.")
