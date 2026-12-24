import os
import posixpath

from django.core.management.base import BaseCommand

from posts.models import Post


class Command(BaseCommand):
    help = "Delete uploaded post image files that are no longer referenced by any Post."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List orphaned files without deleting them.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        field = Post._meta.get_field("image")
        storage = field.storage
        prefix = str(field.upload_to).strip("/")

        referenced = {
            name.replace("\\", "/")
            for name in Post.objects.exclude(image="").values_list("image", flat=True)
        }
        orphans = [
            name
            for name in self._list_files(storage, prefix)
            if name not in referenced
        ]

        for name in orphans:
            if not dry_run:
                storage.delete(name)
            self.stdout.write(f"{'Would delete' if dry_run else 'Deleted'} {name}")

        verb = "Would delete" if dry_run else "Deleted"
        self.stdout.write(
            self.style.SUCCESS(f"{verb} {len(orphans)} orphaned file(s).")
        )

    def _list_files(self, storage, prefix):
        """Return stored file names below `prefix` for local or remote storage."""
        try:
            root = storage.path(prefix)
        except (NotImplementedError, ValueError):
            root = None

        if root is not None:
            names = []
            for dirpath, _dirnames, filenames in os.walk(root):
                for filename in filenames:
                    relative = os.path.relpath(os.path.join(dirpath, filename), root)
                    names.append(
                        posixpath.join(prefix, relative.replace(os.sep, "/"))
                    )
            return names

        names = []
        directories, filenames = storage.listdir(prefix)
        for filename in filenames:
            names.append(posixpath.join(prefix, filename))
        for directory in directories:
            names.extend(self._list_files(storage, posixpath.join(prefix, directory)))
        return names
