"""PostgreSQL: customers, visits, technicians, waiting list, call responses, schedule."""
from datetime import date
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from app import config

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def connect() -> psycopg.Connection:
    return psycopg.connect(config.POSTGRES_URL, row_factory=dict_row)


def fetch(sql: str, params=None) -> list[dict]:
    with connect() as conn:
        return conn.execute(sql, params).fetchall()


def reset() -> None:
    """Drop everything and load the mock data again."""
    with connect() as conn:
        conn.execute((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        for statement in (SQL_DIR / "seed.sql").read_text(encoding="utf-8").split(";\n"):
            if statement.strip():
                params = {"tomorrow": config.tomorrow()} if "%(tomorrow)s" in statement else None
                conn.execute(statement, params)


def get_visit(visit_id: int) -> dict:
    rows = fetch(
        """SELECT v.*, c.name, c.phone, c.language, c.do_not_call
           FROM visits v JOIN customers c ON c.id = v.customer_id WHERE v.id = %s""",
        (visit_id,),
    )
    if not rows:
        raise ValueError(f"No visit with id {visit_id}")
    return rows[0]


def visits_to_call() -> list[int]:
    """Visits for tomorrow that nobody has called about. Do-not-call customers are left out."""
    rows = fetch(
        """SELECT v.id FROM visits v JOIN customers c ON c.id = v.customer_id
           WHERE v.visit_date = %s AND v.status = 'booked' AND NOT c.do_not_call ORDER BY v.id""",
        (config.tomorrow(),),
    )
    return [row["id"] for row in rows]


def save_response(visit_id: int, attempt: int, raw_input: str | None, outcome: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO call_responses (visit_id, attempt, raw_input, outcome) VALUES (%s, %s, %s, %s)",
            (visit_id, attempt, raw_input, outcome),
        )


def set_do_not_call(customer_id: int) -> None:
    with connect() as conn:
        conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))


def set_status(visit_id: int, status: str, reason: str, details: dict | None = None) -> None:
    details = details or {}
    with connect() as conn:
        conn.execute(
            """UPDATE visits SET status = %s, reason = %s, updated_at = now(),
                      problem = COALESCE(%s, problem), landmark = COALESCE(%s, landmark)
               WHERE id = %s""",
            (status, reason, details.get("problem"), details.get("landmark"), visit_id),
        )


def free_technicians(day: date, slot: str, conn: psycopg.Connection) -> list[int]:
    rows = conn.execute(
        """SELECT t.id FROM technicians t WHERE NOT EXISTS (
               SELECT 1 FROM visits v WHERE v.technician_id = t.id AND v.visit_date = %s
               AND v.slot = %s AND v.status <> 'released') ORDER BY t.id""",
        (day, slot),
    ).fetchall()
    return [row["id"] for row in rows]


def free_slots(day: date) -> list[str]:
    with connect() as conn:
        return [slot for slot in config.SLOTS if free_technicians(day, slot, conn)]


def move_visit(visit_id: int, day: date, slot: str) -> bool:
    """Move a visit to a free technician. Returns False if the slot is full.

    Two calls may see the same free technician at the same moment. The unique index lets
    only one of them win; the other gets UniqueViolation and tries the next technician.
    """
    with connect() as conn:
        for technician_id in free_technicians(day, slot, conn):
            try:
                with conn.transaction():  # savepoint, so a failed try does not end the outer one
                    conn.execute(
                        """UPDATE visits SET technician_id = %s, visit_date = %s, slot = %s,
                                  updated_at = now() WHERE id = %s""",
                        (technician_id, day, slot, visit_id),
                    )
                return True
            except psycopg.errors.UniqueViolation:
                continue
    return False


def fill_from_waiting_list(day: date) -> list[dict]:
    """Give free slots to waiting customers: priority first, then who joined first."""
    results = []
    with connect() as conn:
        waiting = conn.execute(
            """SELECT w.*, c.name FROM waiting_list w JOIN customers c ON c.id = w.customer_id
               WHERE w.status = 'waiting' AND NOT c.do_not_call
               ORDER BY w.priority, w.joined_at FOR UPDATE OF w"""
        ).fetchall()
        for person in waiting:
            result = {"waiting_id": person["id"], "customer": person["name"], "visit_id": None}
            for slot in person["preferred_slots"]:
                reason = f"Filled free {slot} slot from waiting list (priority {person['priority']})"
                visit_id = _book_waiting(conn, person, day, slot, reason)
                if visit_id:
                    result.update(visit_id=visit_id, slot=slot, reason=reason)
                    break
            else:
                wanted = ", ".join(person["preferred_slots"])
                result["reason"] = f"Still waiting: no free technician in {wanted}"
            results.append(result)
    return results


def _book_waiting(conn, person: dict, day: date, slot: str, reason: str) -> int | None:
    for technician_id in free_technicians(day, slot, conn):
        try:
            with conn.transaction():
                row = conn.execute(
                    """INSERT INTO visits (customer_id, technician_id, visit_date, slot, status,
                                           source, appliance, problem, reason)
                       VALUES (%s, %s, %s, %s, 'confirmed', 'waiting_list', %s, %s, %s) RETURNING id""",
                    (person["customer_id"], technician_id, day, slot,
                     person["appliance"], person["problem"], reason),
                ).fetchone()
                conn.execute(
                    "UPDATE waiting_list SET status = 'scheduled', visit_id = %s WHERE id = %s",
                    (row["id"], person["id"]),
                )
            return row["id"]
        except psycopg.errors.UniqueViolation:
            continue
    return None


def tomorrow_schedule() -> list[dict]:
    return fetch((SQL_DIR / "tomorrow_schedule.sql").read_text(encoding="utf-8"))
