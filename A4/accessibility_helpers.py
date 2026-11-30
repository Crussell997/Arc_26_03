import math
import ifcopenshell
import ifcopenshell.util.unit
import ifcopenshell.util.element

def get_text(element):
    """Collect simple text fields from an IFC element."""
    text = ""

    if getattr(element, "Name", None):
        text += " " + str(element.Name)

    if getattr(element, "LongName", None):
        text += " " + str(element.LongName)

    if getattr(element, "ObjectType", None):
        text += " " + str(element.ObjectType)

    if getattr(element, "PredefinedType", None):
        text += " " + str(element.PredefinedType)

    return text.lower()


def get_element_floor(element):
    """Find the building storey assigned to an IFC element."""
    floor = ifcopenshell.util.element.get_container(
        element, ifc_class="IfcBuildingStorey"
    )
    if floor is not None:
        return floor
    # Spaces are often aggregated into a storey rather than contained in it.
    for relation in getattr(element, "Decomposes", []):
        parent = relation.RelatingObject
        if parent.is_a("IfcBuildingStorey"):
            return parent
    return None

def get_unit_scale(unit, unit_type):
    """Convert an IFC length or angle unit to metres or radians."""
    if unit is None or getattr(unit, "UnitType", None) != unit_type:
        return None

    if unit.is_a("IfcSIUnit"):
        expected = "METRE" if unit_type == "LENGTHUNIT" else "RADIAN"
        if unit.Name == expected:
            return ifcopenshell.util.unit.get_prefix_multiplier(unit.Prefix)

    if unit.is_a("IfcConversionBasedUnit"):
        factor = unit.ConversionFactor
        base_scale = get_unit_scale(factor.UnitComponent, unit_type)
        if base_scale is not None:
            return factor.ValueComponent.wrappedValue * base_scale

    return None


def get_measure(model, element, pset_name, property_name, unit_type="LENGTHUNIT"):
    """Read a typed IFC property and convert it to metres or radians."""
    prop = ifcopenshell.util.element.get_pset(
        element, pset_name, property_name, verbose=True
    )
    if not isinstance(prop, dict) or prop.get("value") is None or "id" not in prop:
        return None

    # Use the property's own unit if defined, otherwise its project unit.
    property_entity = model.by_id(prop["id"])
    nominal = getattr(property_entity, "NominalValue", None)
    expected = ("IfcPlaneAngleMeasure",) if unit_type == "PLANEANGLEUNIT" else (
        "IfcPositiveLengthMeasure", "IfcLengthMeasure"
    )
    if nominal is None or nominal.is_a() not in expected:
        return None

    unit = ifcopenshell.util.unit.get_property_unit(property_entity, model)
    scale = get_unit_scale(unit, unit_type)
    if scale is None:
        return None

    value = float(prop["value"]) * scale
    return value if math.isfinite(value) else None

# Optional project property set, not a standard IFC property set.
ACCESS = "A4_Accessibility"


def get_flag(element, pset, name):
    """Only accept actual IFC Boolean values, not text such as 'yes'."""
    value = ifcopenshell.util.element.get_pset(element, pset, name)
    return value if isinstance(value, bool) else None


def get_floors(element):
    """Find assigned and additionally referenced storeys."""
    floors = set()
    floor = get_element_floor(element)
    if floor is not None:
        floors.add(floor)
    if hasattr(element, "ReferencedInStructures"):
        for structure in ifcopenshell.util.element.get_referenced_structures(element):
            if structure.is_a("IfcBuildingStorey"):
                floors.add(structure)
    return floors


def floor_name(floor):
    return (floor.Name or floor.GlobalId) if floor else "Unknown storey"


def label(element):
    return f"{element.Name or element.is_a()} ({element.GlobalId})"
