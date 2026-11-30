import argparse
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from door_accessibility.src.main import analyse as check_doors
from vertical_accessibility.src.main import analyse as check_vertical
from bathroom_accessibility.src.main import analyse as check_bathrooms
from accessibility_report.src.main import create_report

from settings import MODEL_PATH

ANALYSES = {
    "door_accessibility": check_doors,
    "vertical_accessibility": check_vertical,
    "bathroom_accessibility": check_bathrooms,
}


def save_result(result, results_dir):
    # Reject unsupported values before creating a run folder.
    content = json.dumps(result, indent=2, allow_nan=False)
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = Path(tempfile.mkdtemp(prefix=f"run-{timestamp}-", dir=results_dir))
    output = run_dir / "result.json"
    output.write_text(content + "\n", encoding="utf-8")
    return output


def main():
    parser = argparse.ArgumentParser(description="Run your analysis on a local IFC.")
    parser.add_argument(
        "model", nargs="?", type=Path,
        help="IFC path (defaults to MODEL_PATH in settings.py)",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        help="Optional output root; writes <root>/<analysis-name>/run-.../result.json",
    )
    args = parser.parse_args()
    if args.model is None:
        if not MODEL_PATH.strip():
            parser.error("Set MODEL_PATH in settings.py or pass an IFC path.")
        args.model = Path(MODEL_PATH)
        if not args.model.is_absolute():
            args.model = Path(__file__).resolve().parent / args.model
    if not args.model.is_file():
        parser.error(f"IFC file not found: {args.model}")

    import ifcopenshell

    model = ifcopenshell.open(str(args.model))
    run_analyses(model, args.results_dir)


def run_analyses(model, results_dir=None):

    results = {}

    for name, analyse in ANALYSES.items():
        result = analyse(model)

        destination = (
            Path(__file__).resolve().parent / name / "results"
            if results_dir is None else Path(results_dir) / name
        )

        output = save_result(result, destination)
        results[name] = result

        print(f"{name}: Result saved to: {output.resolve()}")

    # Create the combined accessibility report.
    report = create_report(results)

    destination = (
        Path(__file__).resolve().parent / "accessibility_report" / "results"
        if results_dir is None else Path(results_dir) / "accessibility_report"
    )

    output = save_result(report, destination)

    print(f"Accessibility report saved to: {output.resolve()}")


if __name__ == "__main__":
    main()
