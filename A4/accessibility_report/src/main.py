def create_report(results):

    report = {
        "Status": "Preliminary accessibility assessment - review required."
    }

    sections = {
        "door_accessibility": "Doors",
        "vertical_accessibility": "Vertical access",
        "bathroom_accessibility": "Bathrooms",
    }

    # Combine the results from the three accessibility checks.
    for name, heading in sections.items():
        report[heading] = {
            key: value for key, value in results[name].items()
            if key != "Scope"
        }

    report["Scope"] = "Preliminary IFC screening, not proof of BR18 compliance."

    return report