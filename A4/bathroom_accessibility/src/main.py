import ifcopenshell.util.element
from accessibility_helpers import ACCESS, get_text, get_flag, get_element_floor, floor_name, label


def analyse(model):
    """Run this check on the IFC model supplied by runall.py."""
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

    report_lines = ["3. BATHROOM ACCESSIBILITY", "-------------------------",
        f"Toilets: {len(toilets)} | Bathroom spaces: {sum(len(rooms) for rooms in bathrooms_by_storey.values())}"]
    report_lines.extend(bathroom_lines)
    if not bathroom_lines:
        report_lines.append("Cannot verify: no bathroom spaces or toilet fixtures identified.")
    if unassigned_toilets:
        report_lines.append(f"\n{len(unassigned_toilets)} toilet fixture(s) are not linked to individual room spaces.")
        report_lines.append("Action: Link toilets to their bathroom IfcSpace elements.")
    if bathrooms_by_storey:
        report_lines.append("Action: Confirm accessible WC provision and dimensions under BR18 section 214.")
    report_lines.append("\nNOTE: Preliminary IFC screening, not proof of BR18 compliance.")

    return {
        "toilets_found": len(toilets),
        "bathroom_spaces_found": sum(len(rooms) for rooms in bathrooms_by_storey.values()),
        "toilets_without_space": len(unassigned_toilets),
        "floor_results": bathroom_lines,
        "report": report_lines,
    }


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

