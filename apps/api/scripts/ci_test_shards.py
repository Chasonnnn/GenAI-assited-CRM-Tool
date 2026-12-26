"""Split backend test files into CI groups of similar duration.

As a pytest plugin, ``pytest tests -p scripts.ci_test_shards --ci-group parallel-1/5``
collects the files of one group. ``record`` rewrites the duration file from the JUnit
reports that the CI groups upload.

The plugin filters one walk of the tests directory. Do not pass the files as arguments:
pytest lists the whole directory again for each file argument, in each xdist worker.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

DURATIONS = Path(__file__).resolve().parents[1] / "tests" / "ci_test_durations.json"

# These files assert on database-wide state, so they run in the serial groups.
SERIAL_FILES = {
    "test_cli_backfill_permissions.py",
    "test_email_delivery_outbox.py",
    "test_ops_cli_integration.py",
    "test_sync_scheduler_global_scans.py",
}

# Each of the 4 workers imports every file of its group, so a file costs worker time
# in addition to its JUnit seconds.
FILE_OVERHEAD_SECONDS = 0.2


def is_serial(name: str) -> bool:
    # Migration tests change the schema under exclusive locks.
    return name.startswith("test_migration_") or name in SERIAL_FILES


def group_files(tests_dir: Path, kind: str) -> list[str]:
    if kind not in ("parallel", "serial"):
        raise ValueError(f"unknown test group kind: {kind}")
    return sorted(
        path.as_posix()
        for path in tests_dir.rglob("test_*.py")
        if is_serial(path.name) == (kind == "serial")
    )


def assign_shards(files: list[str], durations: dict[str, float], count: int) -> list[list[str]]:
    """Give each file, longest first, to the shard with the least total cost."""
    # A file without a recorded duration counts as a typical file.
    default = statistics.median(durations.values()) if durations else 1.0

    def cost(name: str) -> float:
        return durations.get(name, default) + FILE_OVERHEAD_SECONDS

    shards: list[list[str]] = [[] for _ in range(count)]
    loads = [0.0] * count
    for file in sorted(files, key=lambda name: (-cost(name), name)):
        index = loads.index(min(loads))
        shards[index].append(file)
        loads[index] += cost(file)
    return [sorted(shard) for shard in shards]


def select_group(root: Path, group: str) -> set[Path]:
    """Return the test files of a group such as ``parallel-2/5`` or ``serial-1/2``."""
    match = re.fullmatch(r"(parallel|serial)-(\d+)/(\d+)", group)
    if match is None or not 1 <= int(match[2]) <= int(match[3]):
        raise ValueError(f"expected parallel-N/COUNT or serial-N/COUNT, got {group!r}")
    files = [
        Path(file).relative_to(root).as_posix() for file in group_files(root / "tests", match[1])
    ]
    durations = json.loads(DURATIONS.read_text()) if DURATIONS.exists() else {}
    shards = assign_shards(files, durations, int(match[3]))
    return {root / file for file in shards[int(match[2]) - 1]}


def pytest_addoption(parser) -> None:
    parser.addoption("--ci-group", help="collect one CI group: parallel-N/COUNT or serial-N/COUNT")


def pytest_configure(config) -> None:
    import pytest

    group = config.getoption("--ci-group")
    try:
        config.ci_group_files = select_group(config.rootpath, group) if group else None
    except ValueError as error:
        raise pytest.UsageError(f"--ci-group: {error}") from error
    config.ci_group_unvisited = set(config.ci_group_files or ())


def pytest_ignore_collect(collection_path: Path, config) -> bool | None:
    if config.ci_group_files is None or collection_path.is_dir():
        return None
    if collection_path not in config.ci_group_files:
        return True
    config.ci_group_unvisited.discard(collection_path)
    return None  # Keep pytest's own ignore rules for the files of this group.


def pytest_collection_modifyitems(config) -> None:
    # Pytest skips some directories, such as tests/build; their files must not vanish from CI.
    if config.ci_group_files is not None and config.ci_group_unvisited:
        import pytest

        missing = ", ".join(sorted(map(str, config.ci_group_unvisited)))
        raise pytest.UsageError(f"--ci-group: pytest did not visit {missing}")


def junit_file_durations(reports: list[Path]) -> dict[str, float]:
    totals: Counter[str] = Counter()
    for report in reports:
        for case in ET.parse(report).iter("testcase"):
            parts = case.get("classname", "").split(".")
            module = next((i for i, part in enumerate(parts) if part.startswith("test_")), None)
            if module is not None:
                totals["/".join(parts[: module + 1]) + ".py"] += float(case.get("time") or 0)
    return {file: round(seconds, 1) for file, seconds in sorted(totals.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("record")
    record.add_argument("reports", type=Path, nargs="+")
    args = parser.parse_args()
    DURATIONS.write_text(json.dumps(junit_file_durations(args.reports), indent=1) + "\n")


if __name__ == "__main__":
    main()
