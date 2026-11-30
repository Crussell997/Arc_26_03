import math
import ifcopenshell.util.element
from accessibility_helpers import get_text, get_measure, get_floors, floor_name, label


def analyse(model):
    """Run this check on the IFC model supplied by runall.py."""
    # BR18 screening values (metres and gradient as a decimal).
    minimum_ramp_width = 1.30
    maximum_ramp_gradient = 0.05

    stairs = model.by_type("IfcStair")
    elevators = [element for element in model.by_type("IfcTransportElement") if is_elevator(element)]
    ramps = model.by_type("IfcRamp")
    ramp_flights = model.by_type("IfcRampFlight")

    # Check the documented slope and clear width of each ramp flight.
    flight_results = {}
    flight_lines = []
    for flight in ramp_flights:
        angle = get_measure(model, flight, "Pset_RampFlightCommon", "Slope", "PLANEANGLEUNIT")
        gradient = abs(math.tan(angle)) if angle is not None and abs(angle) < math.pi / 2 else None
        width = get_measure(model, flight, "Pset_RampFlightCommon", "ClearWidth")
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

    report_lines = ["2. VERTICAL ACCESS", "------------------",
        f"Stairs: {len(stairs)} | Elevators: {len(elevators)} | Ramps: {len(ramp_status)}"]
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
    report_lines.append("\nNOTE: Preliminary IFC screening, not proof of BR18 compliance.")

    return {
        "stairs_found": len(stairs),
        "elevators_found": len(elevators),
        "ramps_found": len(ramp_status),
        "ramp_flights_found": len(ramp_flights),
        "maximum_ramp_gradient": maximum_ramp_gradient,
        "minimum_ramp_width_m": minimum_ramp_width,
        "stairs_without_floor": unknown_stairs,
        "floor_results": vertical_lines,
        "ramp_flight_results": flight_lines,
        "report": report_lines,
    }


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
