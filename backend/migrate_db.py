#!/usr/bin/env python3
"""
Database Migration Script
Adds new dual scoring fields to existing Scan table
"""

import sys
from pathlib import Path

# Add backend to path
BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

from sqlalchemy import create_engine, text, inspect
from database import DATABASE_URL, Scan
import os

def check_column_exists(engine, table_name, column_name):
    """Check if a column exists in a table"""
    inspector = inspect(engine)
    columns = [col['name'] for col in inspector.get_columns(table_name)]
    return column_name in columns

def migrate_database():
    """Add new dual scoring columns if they don't exist"""
    print("="*80)
    print("DATABASE MIGRATION: Adding Dual Scoring Fields")
    print("="*80)

    print(f"\nDatabase: {DATABASE_URL}")

    # Create engine
    try:
        engine = create_engine(DATABASE_URL)
        # Test connection
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("✓ Database connection successful")
    except Exception as e:
        print(f"✗ Failed to connect to database: {e}")
        print("\n  Trying to initialize database...")
        from database import init_db
        init_db()
        print("✓ Database initialized with all fields")
        return

    # List of new columns to add
    new_columns = [
        # Raw counts (ungrouped)
        ("rawCriticalCount", "INTEGER"),
        ("rawHighCount", "INTEGER"),
        ("rawMediumCount", "INTEGER"),
        ("rawLowCount", "INTEGER"),
        ("rawInfoCount", "INTEGER"),

        # Risk scores
        ("scannerRawScore", "INTEGER"),
        ("aiValidatedScore", "INTEGER"),

        # AI validation stats
        ("aiValidatedCount", "INTEGER"),
        ("aiUnvalidatedCount", "INTEGER"),
        ("aiConfirmedCritical", "INTEGER"),
        ("aiConfirmedHigh", "INTEGER"),
        ("aiConfirmedMedium", "INTEGER"),
        ("aiConfirmedLow", "INTEGER"),
    ]

    print(f"\nChecking table 'scans' for missing columns...")

    with engine.connect() as conn:
        added_count = 0
        skipped_count = 0

        for column_name, column_type in new_columns:
            if check_column_exists(engine, 'scans', column_name):
                print(f"  ⊘ {column_name:25} - already exists")
                skipped_count += 1
            else:
                # Add the column
                try:
                    sql = text(f"ALTER TABLE scans ADD COLUMN {column_name} {column_type}")
                    conn.execute(sql)
                    conn.commit()
                    print(f"  ✓ {column_name:25} - added ({column_type})")
                    added_count += 1
                except Exception as e:
                    print(f"  ✗ {column_name:25} - error: {e}")

    print(f"\n{'='*80}")
    print(f"Migration Summary:")
    print(f"  Added:   {added_count}")
    print(f"  Skipped: {skipped_count}")
    print(f"  Total:   {len(new_columns)}")
    print(f"{'='*80}")

    if added_count > 0:
        print("\n✓ Migration completed successfully!")
        print("\nNote: Existing scans will have NULL values for new fields.")
        print("      New scans will calculate both scores automatically.")
        print("\nTo recalculate scores for existing scans, run:")
        print("  python3 recalculate_scores.py")
    else:
        print("\n✓ All columns already exist - no migration needed")

if __name__ == "__main__":
    migrate_database()
