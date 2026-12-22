"""Seed Ghana crops.  pip install "psycopg[binary]"
Usage: DATABASE_URL=postgresql://... python seed_ghana_crops.py

Values are starting estimates based on FAO-56 ranges and typical variety
durations. Validate locally (CSIR-CRI / CSIR-SARI) before advising farmers.
"""
import os

from agronomy_engine import CROPS

COLUMNS = list(next(iter(CROPS.values())).__dataclass_fields__)


def main() -> None:
    import psycopg

    updates = ", ".join(f"{c}=EXCLUDED.{c}" for c in COLUMNS if c != "code")
    sql = (
        f"INSERT INTO crops ({', '.join(COLUMNS)}) "
        f"VALUES ({', '.join(['%s'] * len(COLUMNS))}) "
        f"ON CONFLICT (code) DO UPDATE SET {updates}"
    )
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn, conn.cursor() as cur:
        cur.executemany(sql, [[getattr(c, f) for f in COLUMNS] for c in CROPS.values()])
    print(f"Seeded {len(CROPS)} crops")


if __name__ == "__main__":
    main()
