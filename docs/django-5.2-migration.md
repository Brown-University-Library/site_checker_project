# Moving Site Checker to Django 5.2

The new migration, `0002_align_checksite_fields_django52`, follows `0001_initial`. The original migration created `CheckSite.id` as a regular integer. The current model settings call for a larger integer. Both Django 4.2 and 5.2 detect that difference. On MySQL the migration widens the existing primary key to `BIGINT` and keeps automatic numbering. On SQLite, Django copies the rows into a replacement table and retains their IDs. The other seven changes record admin help text and generate no SQL. All stored checks, including their IDs, schedules, recipients, and result histories, should survive.

## Check each server before updating the checkout

From the current checkout, run these commands with the existing environment. They list the migration files on disk, show which files Django considers applied, and read the names recorded in the configured database. The last command shows any migrations already pending under the old release. These commands leave the database as it is.

```sh
find site_checker_app/migrations -name '*.py' -print
uv run --no-sync ./manage.py showmigrations site_checker_app --database default
uv run --no-sync ./manage.py shell -c "from django.db import connection; from django.db.migrations.recorder import MigrationRecorder; print(sorted(name for app, name in MigrationRecorder(connection).applied_migrations() if app == 'site_checker_app'))"
uv run --no-sync ./manage.py migrate --plan --database default
```

The rehearsal started with only `0001_initial` for Site Checker. Git ignores most new migration files in this repository. If a server has another file or recorded migration, preserve it and compare its operations with the new migration before updating that checkout. A server might already have widened the ID. Resolve any difference on a restored copy before applying the upgrade. Avoid deleting, overwriting, or marking migrations as applied to get past a conflict.

## Rehearse on a restored copy

1. Take a consistent full backup using the database's normal backup tool. For MySQL with InnoDB tables, a typical choice is `mysqldump --single-transaction --quick --no-tablespaces` with the existing client credentials and database name. For SQLite, use the SQLite shell's `.backup` command. Use a new backup destination in a private directory outside Git. Restore into a **separate, empty database on the same engine and version as the server**. Use a separate checkout and dotenv file for the rehearsal. The settings read the enclosing dotenv file and override matching shell variables.
2. Confirm the rehearsal checkout points to the restored database. Save every check for comparison using the commands below. Keep the terminal open so `review_dir` remains set. The export contains private service details and belongs with the backup.

   ```sh
   umask 077
   review_dir=$(mktemp -d)
   uv run --no-sync ./manage.py dumpdata site_checker_app.CheckSite --all --indent 2 --output "$review_dir/before.json"
   ```

3. Switch the rehearsal checkout to the upgrade. Set `app_group=staging` for the staging dependencies, `app_group=prod` for production, or `app_group=local` for local SQLite. Install from the lockfile, inspect the plan, and review the SQL Django generates for this database.

   ```sh
   uv sync --locked --group "$app_group"
   uv run --no-sync ./manage.py check
   uv run --no-sync ./manage.py migrate --plan --database default
   uv run --no-sync ./manage.py sqlmigrate site_checker_app 0002_align_checksite_fields_django52 --database default
   ```

4. For the starting history above, the plan should list only `site_checker_app.0002_align_checksite_fields_django52`. Apply the reviewed plan to the copy, compare the records, and open the status page and a saved check in the admin.

   ```sh
   uv run --no-sync ./manage.py migrate --database default
   uv run --no-sync ./manage.py dumpdata site_checker_app.CheckSite --all --indent 2 --output "$review_dir/after.json"
   cmp "$review_dir/before.json" "$review_dir/after.json"
   uv run --no-sync ./manage.py migrate --plan --database default
   ```

   A successful `cmp` exits with status zero and prints nothing. Django should report `No planned migration operations.`

## Apply on staging, then production

On each target, pause the scheduled checker and staff edits before taking a fresh full backup. Verify the backup completed and save a new before-export using the same steps. Install the reviewed release and its locked dependency group. Recheck the migration plan before the updated app or scheduled checker begins serving requests or writing results.

If the plan matches the rehearsal, run the migration and repeat the export comparison, final plan check, and page checks. Collect the updated admin assets with `uv run --no-sync ./manage.py collectstatic --noinput`. Resume writes after the checks pass. If a step fails or rows differ, keep writes paused, preserve the backup and both exports, and inspect the database and migration history. Confirm the recovery decision before restoring over a target database. Use the matching pre-upgrade application release with a restored pre-upgrade database.
