"""Read-only check: list users whose email collides after normalization
(stripped + lowercased), before creating the unique index on users.email.

Run against the local/dev database first, never directly against prod:

    cd backend
    python -m scripts.find_duplicate_emails

Does not modify anything - if it reports duplicates, resolve them by hand
(merge, delete, or rename) before the unique index can be created.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from models import normalize_email


async def find_duplicates():
    groups: dict[str, list[dict]] = {}
    async for user in config.db.users.find({}, {"id": 1, "email": 1, "username": 1, "is_admin": 1, "created_at": 1}):
        key = normalize_email(user.get("email", ""))
        groups.setdefault(key, []).append(user)

    duplicates = {email: docs for email, docs in groups.items() if len(docs) > 1}

    if not duplicates:
        print(f"No duplicate emails found (checked {len(groups)} distinct normalized emails).")
        return

    print(f"Found {len(duplicates)} email(s) with more than one account:\n")
    for email, docs in duplicates.items():
        print(f"- {email} ({len(docs)} accounts)")
        for doc in docs:
            print(
                f"    id={doc.get('id')} raw_email={doc.get('email')!r} "
                f"username={doc.get('username')!r} is_admin={doc.get('is_admin', False)} "
                f"created_at={doc.get('created_at')}"
            )
    print("\nResolve these manually (merge/delete/rename) before the unique index can be created.")


if __name__ == "__main__":
    asyncio.run(find_duplicates())
