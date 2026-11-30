import math
import ifcopenshell.util.unit
import ifcopenshell.util.element
from accessibility_helpers import ACCESS, floor_name, get_element_floor, get_measure, label


def analyse(model):
    """Run this check on the IFC model supplied by runall.py."""
    unit_scale = ifcopenshell.util.unit.calculate_unit_scale(model)
    # BR18 screening values (metres and gradient as a decimal).
    minimum_door_width = 0.77

    doors = model.by_type("IfcDoor")
    narrow_doors = []
    missing_doors = []
    clear_count = 0
    overall_count = 0

    for door in doors:
        location = f"{floor_name(get_element_floor(door))} | {label(door)}"
        width = get_measure(model, door, ACCESS, "ClearPassageWidth")
        source = "Clear passage"

        if width is None or width <= 0:
            # Check other exported property sets for the same named measurement.
            for pset in ifcopenshell.util.element.get_psets(door, psets_only=True):
                candidate = get_measure(model, door, pset, "ClearPassageWidth")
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

    report_lines = [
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
    report_lines.append("\nNOTE: Preliminary IFC screening, not proof of BR18 compliance.")

    return {
        "doors_found": len(doors),
        "minimum_width_m": minimum_door_width,
        "doors_below_minimum": len(narrow_doors),
        "doors_missing_width": len(missing_doors),
        "doors_using_clear_width": clear_count,
        "doors_using_overall_width": overall_count,
        "narrow_doors": narrow_doors,
        "missing_doors": missing_doors,
        "report": report_lines,
    }
