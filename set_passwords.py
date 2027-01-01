"""One-time CLI script: assign random bcrypt passwords to accounts without a valid hash.

Run manually after running procedures.sql:
    python set_passwords.py

Saves generated credentials to initial_passwords.csv (excluded by .gitignore).
"""

from __future__ import annotations

import csv
from pathlib import Path

import auth
import db

OUTPUT_CSV = Path(__file__).resolve().parent / "initial_passwords.csv"


def main() -> None:
    accounts = db.get_accounts_for_password_init()
    updated_rows: list[dict[str, str]] = []

    for acc in accounts:
        stored_hash = acc.get("PasswordHash")
        if auth.is_valid_bcrypt_hash(stored_hash):
            continue

        plain_pwd = auth.generate_random_password(12)
        pw_hash = auth.hash_password(plain_pwd)
        role = acc["Role"]
        account_id = int(acc["AccountID"])

        if role == "Student":
            db.reset_student_password(account_id, pw_hash)
        elif role == "Instructor":
            db.reset_instructor_password(account_id, pw_hash)
        else:
            continue

        updated_rows.append(
            {
                "Role": role,
                "ID": str(account_id),
                "Name": acc["FullName"],
                "Email": acc["Email"],
                "InitialPassword": plain_pwd,
            }
        )

    if not updated_rows:
        print("All accounts already have valid bcrypt password hashes. Nothing changed.")
        return

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["Role", "ID", "Name", "Email", "InitialPassword"],
        )
        writer.writeheader()
        writer.writerows(updated_rows)

    print(f"Updated {len(updated_rows)} account(s).")
    print(f"Credentials saved to: {OUTPUT_CSV}")
    print("Keep initial_passwords.csv private (it is listed in .gitignore).")


if __name__ == "__main__":
    main()
