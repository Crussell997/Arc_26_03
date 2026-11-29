from pathlib import Path
import math
import ifcopenshell
import ifcopenshell.util.unit
import ifcopenshell.util.element

# -------------------------------------------------
# SETTINGS
# -------------------------------------------------

# Change this path so it points to the IFC model on your own computer.
model_path = Path(r"C:\Users\pauli\OneDrive - Danmarks Tekniske Universitet\Skrivebord\skole\Kandidat\1. semester\41934 Advanced BIM\B308X.ifc")



# -------------------------------------------------
# SMALL HELPER FUNCTIONS
# -------------------------------------------------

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


def is_elevator(element):
    """Identify elevators by IFC type first, then by name if necessary."""
    predefined_type = ifcopenshell.util.element.get_predefined_type(element)

    # IFC2X3 uses OperationType instead of PredefinedType.
    predefined_type = predefined_type or getattr(element, "OperationType", None)
    predefined_type = str(predefined_type or "").upper()

    if predefined_type == "ELEVATOR":
        return True

    # Do not mistake explicitly classified escalators or moving walks for lifts.
    if predefined_type in ["ESCALATOR", "MOVINGWALKWAY", "MOVINGWALK", "CRANE", "HAULINGGEAR"]:
        return False

    element_text = get_text(element) + " " + predefined_type.lower()
    return "elevator" in element_text or "lift" in element_text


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


def get_measure(element, pset_name, property_name, unit_type="LENGTHUNIT"):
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


def find_bathrooms_from_toilets(toilets):
    """Identify room spaces containing toilet fixtures."""
    bathrooms = []
    unassigned_toilets = []

    for toilet in toilets:
        space = ifcopenshell.util.element.get_container(
            toilet, ifc_class="IfcSpace"
        )

        if space is None:
            unassigned_toilets.append(toilet)
        elif space not in bathrooms:
            bathrooms.append(space)

    return bathrooms, unassigned_toilets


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


# -------------------------------------------------
# OPEN IFC MODEL
# -------------------------------------------------

if not model_path.is_file():
    raise FileNotFoundError(f"No IFC file found at {model_path}. Change model_path above.")

model = ifcopenshell.open(str(model_path))
unit_scale = ifcopenshell.util.unit.calculate_unit_scale(model)

# BR18 screening values (metres and gradient as a decimal).
minimum_door_width = 0.77
minimum_ramp_width = 1.30
maximum_ramp_gradient = 0.05

# -------------------------------------------------
# CHECK 1: DOOR WIDTH
# -------------------------------------------------

doors = model.by_type("IfcDoor")
narrow_doors = []
missing_doors = []
clear_count = 0
overall_count = 0

for door in doors:
    location = f"{floor_name(get_element_floor(door))} | {label(door)}"
    width = get_measure(door, ACCESS, "ClearPassageWidth")
    source = "Clear passage"

    if width is None or width <= 0:
        # Check other exported property sets for the same named measurement.
        for pset in ifcopenshell.util.element.get_psets(door, psets_only=True):
            candidate = get_measure(door, pset, "ClearPassageWidth")
            if candidate is not None and candidate > 0:
                width = candidate
                break

    if width is not None and width > 0:
        clear_count += 1
    else:
        # Use overall width only as a preliminary screening value.
        overall = getattr(door, "OverallWidth", None)
        if overall is None or not math.isfinite(overall) or overall <= 0:
            missing_doors.append(location)
            continue
        width = overall * unit_scale
        source = "Overall width"
        overall_count += 1

    if width < minimum_door_width - 1e-8:
        narrow_doors.append(f"{location} | {source}: {width:.2f} m")

# -------------------------------------------------
# CHECK 2: STAIRS, ELEVATORS AND RAMPS
# -------------------------------------------------

stairs = model.by_type("IfcStair")
elevators = [element for element in model.by_type("IfcTransportElement") if is_elevator(element)]
ramps = model.by_type("IfcRamp")
ramp_flights = model.by_type("IfcRampFlight")

# Check the documented slope and clear width of each ramp flight.
flight_results = {}
flight_lines = []
for flight in ramp_flights:
    angle = get_measure(flight, "Pset_RampFlightCommon", "Slope", "PLANEANGLEUNIT")
    gradient = abs(math.tan(angle)) if angle is not None and abs(angle) < math.pi / 2 else None
    width = get_measure(flight, "Pset_RampFlightCommon", "ClearWidth")
    if width is not None and width <= 0:
        width = None
    if ((gradient is not None and gradient > maximum_ramp_gradient + 1e-8)
        or (width is not None and width < minimum_ramp_width - 1e-8)):
        status = "Below requirement"
    elif gradient is None or width is None:
        status = "Cannot verify"
    else:
        status = "Slope and width meet limits"
    flight_results[flight] = status
    slope_text = f"{gradient:.2%}" if gradient is not None else "Not documented"
    width_text = f"{width:.2f} m" if width is not None else "Not documented"
    flight_lines.append(f"{label(flight)} | Slope: {slope_text} | Width: {width_text} | {status}")

# Include both whole ramps and standalone ramp flights.
ramp_floors = {}
ramp_status = {}
assigned_flights = []
for ramp in ramps:
    flights = [part for part in ifcopenshell.util.element.get_decomposition(ramp)
               if part.is_a("IfcRampFlight")]
    assigned_flights.extend(flights)
    floors = get_floors(ramp)
    for flight in flights:
        floors.update(get_floors(flight))
    ramp_floors[ramp] = floors
    statuses = [flight_results[flight] for flight in flights]
    if "Below requirement" in statuses:
        ramp_status[ramp] = "Below requirement"
    elif not flights or "Cannot verify" in statuses:
        ramp_status[ramp] = "Cannot verify"
    else:
        ramp_status[ramp] = "Slope and width meet limits"

for flight in ramp_flights:
    if flight not in assigned_flights:
        ramp_floors[flight] = get_floors(flight)
        ramp_status[flight] = flight_results[flight]

elevator_floors = {elevator: get_floors(elevator) for elevator in elevators}
stair_floors = set()
unknown_stairs = 0
for stair in stairs:
    floors = get_floors(stair)
    if not floors:
        unknown_stairs += 1
    stair_floors.update(floors)

vertical_lines = []
for floor in sorted(stair_floors, key=floor_name):
    if any(floor in floors for floors in elevator_floors.values()):
        result = "Elevator identified (potential alternative)."
    elif any(floor in floors and ramp_status[ramp] == "Slope and width meet limits"
             for ramp, floors in ramp_floors.items()):
        result = "Ramp identified; slope and width meet screening limits."
    elif any(floor in floors and ramp_status[ramp] == "Cannot verify"
             for ramp, floors in ramp_floors.items()):
        result = "Ramp identified, but slope or width cannot be verified."
    elif any(not floors for floors in elevator_floors.values()) or any(not floors for floors in ramp_floors.values()):
        result = "Cannot verify alternative: floor information is missing."
    else:
        result = "No suitable elevator or ramp identified."
    vertical_lines.append(f"{floor_name(floor)}: {result}")

# -------------------------------------------------
# CHECK 3: BATHROOM ACCESSIBILITY
# -------------------------------------------------

spaces = model.by_type("IfcSpace")
toilets = []
for element in model.by_type("IfcFlowTerminal"):
    kind = ifcopenshell.util.element.get_predefined_type(element)
    if str(kind).upper() == "TOILETPAN" or "toilet" in get_text(element):
        toilets.append(element)

bathrooms_from_toilets, unassigned_toilets = find_bathrooms_from_toilets(toilets)
bathrooms_by_storey = {}
bathroom_words = ["wc", "toilet", "bathroom", "restroom"]
accessible_words = ["accessible", "disabled", "wheelchair", "handicap", "handikap"]

for space in spaces:
    if (space in bathrooms_from_toilets or get_flag(space, ACCESS, "IsBathroom") is True
        or any(word in get_text(space) for word in bathroom_words)):
        floor = get_element_floor(space)
        bathrooms_by_storey.setdefault(floor, []).append(space)

toilet_floors = {}
for toilet in toilets:
    floor = get_element_floor(toilet)
    toilet_floors[floor] = toilet_floors.get(floor, 0) + 1


bathroom_lines = []
for floor in sorted(set(toilet_floors) | set(bathrooms_by_storey), key=floor_name):
    rooms = bathrooms_by_storey.get(floor, [])
    accessible_rooms = []
    named_rooms = []
    for room in rooms:
        flag = get_flag(room, "Pset_SpaceCommon", "HandicapAccessible")
        if flag is True:
            accessible_rooms.append(room)
        elif flag is None and any(word in get_text(room) for word in accessible_words):
            named_rooms.append(room)
    bathroom_lines.append(f"{floor_name(floor)}: {toilet_floors.get(floor, 0)} toilet fixture(s), {len(rooms)} bathroom space(s).")
    if not rooms:
        bathroom_lines.append("  Cannot verify: no individual bathroom spaces identified.")
    elif floor is None:
        bathroom_lines.append("  Cannot verify which floor these bathrooms serve.")
    elif accessible_rooms:
        bathroom_lines.append("  Marked accessible: " + "; ".join(label(room) for room in accessible_rooms))
    elif named_rooms:
        bathroom_lines.append("  Potential accessible WC (name only): " + "; ".join(label(room) for room in named_rooms))
    else:
        bathroom_lines.append("  No accessible WC identified in the available information.")

# -------------------------------------------------
# PRINT AND SAVE REPORT
# -------------------------------------------------

report_lines = [
    "ACCESSIBILITY CHECK REPORT", "==========================",
    f"Model: {model_path.name}", "",
    "1. DOOR WIDTH", "-------------",
    f"Doors found: {len(doors)} | Minimum screening width: {minimum_door_width:.2f} m",
    f"Below minimum: {len(narrow_doors)} | Missing width: {len(missing_doors)}"
]

if not doors:
    report_lines.append("Cannot verify: no doors identified.")
if narrow_doors:
    report_lines.append("\nDoors to review:")
    for number, door in enumerate(narrow_doors, 1):
        report_lines.append(f"{number}. {door}")
if missing_doors:
    report_lines.append("\nDoors without usable width:")
    report_lines.extend("- " + door for door in missing_doors)
if overall_count:
    report_lines.append(f"\nNote: {overall_count} door(s) use overall width, not measured free passage.")
if doors:
    report_lines.append("Action: Confirm applicable BR18 doors and their actual clear passage.")

report_lines.extend(["", "2. VERTICAL ACCESS", "------------------",
    f"Stairs: {len(stairs)} | Elevators: {len(elevators)} | Ramps: {len(ramp_status)}"])
if not stairs:
    report_lines.append("No stairs identified; stair alternatives not assessed.")
if vertical_lines:
    report_lines.extend(["\nFloors with stairs:"] + vertical_lines)
if unknown_stairs:
    report_lines.append(f"Cannot verify: {unknown_stairs} stair(s) have no identified floor.")
if elevators:
    report_lines.append("\nElevator locations (assigned/referenced floors):")
    for elevator, floors in elevator_floors.items():
        report_lines.append(f"- {label(elevator)}: " + (", ".join(sorted(floor_name(f) for f in floors)) or "Unknown"))
if ramp_status:
    report_lines.append("\nRamp checks: maximum slope 5%, minimum clear width 1.30 m.")
    report_lines.extend("- " + line for line in flight_lines)
    for ramp, status in ramp_status.items():
        if ramp not in flight_results:
            report_lines.append(f"- {label(ramp)}: {status}.")
    report_lines.append("Review ramp landings, handrails and actual connections manually.")
if elevators or ramp_status:
    report_lines.append("Action: Confirm the alternatives actually serve the required floors.")
if not elevators and (stairs or ramp_status):
    report_lines.append("Action: Review whether an elevator is required under BR18 section 244.")

report_lines.extend(["", "3. BATHROOM ACCESSIBILITY", "-------------------------",
    f"Toilets: {len(toilets)} | Bathroom spaces: {sum(len(rooms) for rooms in bathrooms_by_storey.values())}"])
report_lines.extend(bathroom_lines)
if not bathroom_lines:
    report_lines.append("Cannot verify: no bathroom spaces or toilet fixtures identified.")
if unassigned_toilets:
    report_lines.append(f"\n{len(unassigned_toilets)} toilet fixture(s) are not linked to individual room spaces.")
    report_lines.append("Action: Link toilets to their bathroom IfcSpace elements.")
if bathrooms_by_storey:
    report_lines.append("Action: Confirm accessible WC provision and dimensions under BR18 section 214.")

report_lines.extend(["", "NOTE: Preliminary IFC screening, not proof of BR18 compliance."])
report = "\n".join(report_lines)
print(report)

output_path = Path("accessibility_report.txt")
with open(output_path, "w", encoding="utf-8") as file:
    file.write(report)
print(f"\nReport saved as: {output_path.resolve()}")
