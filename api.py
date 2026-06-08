import sqlite3
from contextlib import contextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="DormSys API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = Path(__file__).parent / "db.sqlite"

# Seed data matching Variant 18 exam tables
SEED = [
    {"RoomID": 1, "RoomNumber": "101", "Type": "Single", "PricePerMonth": 150.00},
    {"RoomID": 2, "RoomNumber": "202", "Type": "Double", "PricePerMonth": 100.00},
    {"RoomID": 3, "RoomNumber": "305", "Type": "Triple", "PricePerMonth": 80.00},
]


@contextmanager
def get_db():
    """Helper function get_db() — connects to SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS Rooms (
                RoomID        INTEGER PRIMARY KEY,
                RoomNumber    TEXT    NOT NULL,
                Type          TEXT    NOT NULL DEFAULT '',
                PricePerMonth REAL    NOT NULL DEFAULT 0.0
            )
        """)
        if conn.execute("SELECT COUNT(*) FROM Rooms").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO Rooms VALUES (:RoomID, :RoomNumber, :Type, :PricePerMonth)",
                SEED,
            )


init_db()


# Pydantic model for Rooms — Question 5(a)
class RoomIn(BaseModel):
    RoomID:       int
    RoomNumber:   str   = Field(min_length=1, max_length=10)
    Type:         str   = Field(min_length=2, max_length=30)
    PricePerMonth: float = Field(gt=0.0, le=5000.0)


# GET /rooms — return all records
@app.get("/rooms")
def get_rooms():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM Rooms ORDER BY RoomID").fetchall()
    return [dict(r) for r in rows]


# POST /rooms — add a new record
@app.post("/rooms", status_code=201)
def add_room(room: RoomIn):
    with get_db() as conn:
        exists = conn.execute(
            "SELECT 1 FROM Rooms WHERE RoomID = ?", (room.RoomID,)
        ).fetchone()
        if exists:
            raise HTTPException(status_code=400, detail=f"RoomID {room.RoomID} already exists")
        conn.execute(
            "INSERT INTO Rooms VALUES (?, ?, ?, ?)",
            (room.RoomID, room.RoomNumber, room.Type, room.PricePerMonth),
        )
    return room.model_dump()


# DELETE /rooms/{id} — delete a record by ID
@app.delete("/rooms/{room_id}")
def delete_room(room_id: int):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM Rooms WHERE RoomID = ?", (room_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"RoomID {room_id} not found")
        conn.execute("DELETE FROM Rooms WHERE RoomID = ?", (room_id,))
    return dict(row)
