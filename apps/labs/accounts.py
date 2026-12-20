import argparse
from getpass import getpass
import re
import sqlite3
from werkzeug.security import generate_password_hash
from indexer import STATE


def initialize():
    STATE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STATE / "reviews.db")
    db.execute(
        "CREATE TABLE IF NOT EXISTS accounts(name TEXT PRIMARY KEY, role TEXT NOT NULL,secret TEXT NOT NULL)"
    )
    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("role", choices=["reader", "reviewer", "disable"])
    args = parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9._-]{3,64}", args.name) or args.name in (
        "reader",
        "reviewer",
    ):
        parser.error("Invalid or reserved username")
    initialize()
    with sqlite3.connect(STATE / "reviews.db") as db:
        if args.role == "disable":
            db.execute("DELETE FROM accounts WHERE name=?", (args.name,))
        else:
            password = getpass("Password: ")
            if len(password) < 16 or password != getpass("Repeat password: "):
                parser.error("Use at least 16 matching characters")
            db.execute(
                "INSERT OR REPLACE INTO accounts VALUES(?,?,?)",
                (args.name, args.role, generate_password_hash(password)),
            )
