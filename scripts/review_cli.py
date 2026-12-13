"""CLI tool to review, approve, edit, and reject pending scheme rules.

Usage:
    python scripts/review_cli.py
    python scripts/review_cli.py --scheme pm-kisan
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

# Ensure backend directory is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.base import Scheme, SchemeRule  # noqa: E402
from app.schemas.profile import PROFILE_FIELDS  # noqa: E402
from app.services.eligibility import OPERATORS  # noqa: E402

ALLOWED_OPERATORS = set(OPERATORS.keys())


def review_rules(scheme_slug: str | None = None) -> None:
    session = SessionLocal()
    try:
        # Build query for schemes
        scheme_query = select(Scheme).order_by(Scheme.name)
        if scheme_slug:
            scheme_query = scheme_query.where(Scheme.need_slug == scheme_slug)

        schemes = list(session.execute(scheme_query).scalars().all())
        if not schemes:
            print(f"No schemes found matching '{scheme_slug}'.")
            return

        pending_rules: list[tuple[Scheme, SchemeRule]] = []
        for s in schemes:
            for r in s.rules:
                if r.review_status == "pending":
                    pending_rules.append((s, r))

        print(f"\nFound {len(pending_rules)} pending rules to review.\n")

        for idx, (scheme, rule) in enumerate(pending_rules, 1):
            print("=" * 60)
            print(f"[{idx}/{len(pending_rules)}] Scheme: {scheme.name} ({scheme.need_slug})")
            print(f"Rule ID: {rule.id} | Page: {rule.page}")
            print(f"Condition: {rule.field} {rule.operator} {rule.value} (group={rule.rule_group}, required={rule.is_required})")
            print(f"Source Quote: \"{rule.source_quote}\"")
            print("-" * 60)

            while True:
                try:
                    choice = input("[a]pprove, [e]dit, [r]eject, [s]kip, [q]uit: ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    choice = "q"

                if choice == "a":
                    rule.review_status = "approved"
                    session.commit()
                    print("-> Rule APPROVED.")
                    break
                elif choice == "r":
                    rule.review_status = "rejected"
                    session.commit()
                    print("-> Rule REJECTED.")
                    break
                elif choice == "s":
                    print("-> SKIPPED.")
                    break
                elif choice == "e":
                    print("\n-- Edit Rule --")
                    new_field = input(f"Field [{rule.field}]: ").strip() or rule.field
                    if new_field not in PROFILE_FIELDS:
                        print(f"Invalid field! Must be in: {PROFILE_FIELDS}")
                        continue

                    new_op = (input(f"Operator [{rule.operator}]: ").strip() or rule.operator).lower()
                    if new_op not in ALLOWED_OPERATORS:
                        print(f"Invalid operator! Must be in: {sorted(ALLOWED_OPERATORS)}")
                        continue

                    raw_val = input(f"Value JSON [{json.dumps(rule.value)}]: ").strip()
                    new_val: Any = rule.value
                    if raw_val:
                        try:
                            new_val = json.loads(raw_val)
                        except Exception:
                            new_val = raw_val

                    rule.field = new_field
                    rule.operator = new_op
                    rule.value = new_val

                    app_now = input("Approve edited rule? [y/N]: ").strip().lower()
                    if app_now == "y":
                        rule.review_status = "approved"
                        print("-> Edited & APPROVED.")
                    else:
                        print("-> Edited (remains PENDING).")

                    session.commit()
                    break
                elif choice == "q":
                    print("Exiting review...")
                    print_summary(schemes)
                    return
                else:
                    print("Invalid option. Please choose [a], [e], [r], [s], or [q].")

        print("\nAll pending rules reviewed.")
        print_summary(schemes)

    finally:
        session.close()


def print_summary(schemes: list[Scheme]) -> None:
    print("\n" + "=" * 65)
    print("SCHEME REVIEW SUMMARY")
    print("=" * 65)
    print(f"{'Need Slug':<25} | {'Approved':<9} | {'Rejected':<9} | {'Pending':<9}")
    print("-" * 65)

    for s in schemes:
        app = sum(1 for r in s.rules if r.review_status == "approved")
        rej = sum(1 for r in s.rules if r.review_status == "rejected")
        pen = sum(1 for r in s.rules if r.review_status == "pending")
        slug = s.need_slug or s.name[:24]
        print(f"{slug:<25} | {app:<9} | {rej:<9} | {pen:<9}")
    print("=" * 65 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Review and approve pending scheme eligibility rules.")
    parser.add_argument("--scheme", type=str, default=None, help="Filter by scheme need_slug")
    args = parser.parse_args()
    review_rules(scheme_slug=args.scheme)


if __name__ == "__main__":
    main()

