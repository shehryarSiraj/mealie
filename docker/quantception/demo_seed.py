"""One-time demo seed for a fresh Mealie data volume.

Waits until Mealie has started (so its database migrations and default admin exist), then,
using Mealie's own services rather than its HTTP API (no login needed):
  * seeds the bundled English foods, labels and units, and
  * imports the sample recipes that ship in Mealie's test data
    (tests/data/migrations/mealie.zip and chowdown.zip) with the built-in migrators.

Writes /app/data/.demo-seeded when done, so it never runs twice. Delete that file to re-run.
"""

import shutil
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

MARKER = Path("/app/data/.demo-seeded")
ARCHIVES = Path("/app/demo-seed")
LOCALE = "en-US"


def log(msg: str) -> None:
    print(f"[demo-seed] {msg}", flush=True)


def wait_for_mealie(port: int, timeout: int = 600) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/app/about", timeout=5) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(3)
    return False


def main() -> int:
    if MARKER.exists():
        log("already seeded, skipping")
        return 0

    from mealie.core.config import get_app_settings

    settings = get_app_settings()
    if not wait_for_mealie(settings.API_PORT):
        log("Mealie did not come up in time, skipping")
        return 1

    from mealie.db.db_setup import session_context
    from mealie.lang.providers import get_locale_provider
    from mealie.repos.all_repositories import get_repositories
    from mealie.services.migrations import ChowdownMigrator, MealieAlphaMigrator
    from mealie.services.seeder.seeder_service import SeederService

    with session_context() as session:
        group = get_repositories(session).groups.get_by_name(settings.DEFAULT_GROUP)
        household = get_repositories(session, group_id=group.id).households.get_by_name(settings.DEFAULT_HOUSEHOLD)
        repos = get_repositories(session, group_id=group.id, household_id=household.id)

        if repos.recipes.get_all(limit=1):
            log("recipes already exist, not seeding")
            MARKER.touch()
            return 0

        admin = next(u for u in repos.users.get_all() if u.admin)

        log("seeding foods, labels and units")
        seeder = SeederService(repos)
        seeder.seed_foods(LOCALE)
        seeder.seed_units(LOCALE)

        translator = get_locale_provider(LOCALE)
        for name, migrator in (("mealie.zip", MealieAlphaMigrator), ("chowdown.zip", ChowdownMigrator)):
            with tempfile.TemporaryDirectory() as tmp:
                archive = Path(tmp) / name
                shutil.copy(ARCHIVES / name, archive)
                report = migrator(
                    archive=archive,
                    db=repos,
                    session=session,
                    user_id=admin.id,
                    household_id=household.id,
                    group_id=group.id,
                    add_migration_tag=False,
                    translator=translator,
                ).migrate(f"Demo seed: {name}")
                log(f"imported {name}: {report.status}")

    MARKER.touch()
    log("done")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # never take the app down because seeding failed
        log(f"failed: {e!r}")
        sys.exit(1)
