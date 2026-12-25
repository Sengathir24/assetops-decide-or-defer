"""Trusted one-shot setup: load the task data and create scoped runtime accounts.

Runs before the MCP services start. It reuses the AssetOpsBench loader pinned in
the services image, so documents, design docs and indexes match the runtime.
Only this container and the verifier collect hook hold the admin password.
"""

import os
import sys
import time
from pathlib import Path

import requests

BASE = os.environ["COUCHDB_URL"].rstrip("/")
ADMIN = (os.environ["COUCHDB_USERNAME"], os.environ["COUCHDB_PASSWORD"])
DATA = Path(__file__).with_name("data")

# database -> source file, loaded through couchdb.loader.load_collection
COLLECTIONS = {
    "workorder": DATA / "workorders.csv",
    "failure_code": DATA / "failure_codes.csv",
    "iot": DATA / "chiller_6.json",
    "asset": DATA / "asset_profile.json",
}
# runtime account -> (password, databases, read_only)
ACCOUNTS = {
    "wo_runtime": ("wo-disposable-pw", ["workorder", "failure_code"], False),
    "iot_runtime": ("iot-disposable-pw", ["iot", "asset"], True),
}


def call(method, path, **kwargs):
    response = requests.request(method, f"{BASE}/{path}", auth=ADMIN, timeout=30, **kwargs)
    if response.status_code not in (200, 201, 202, 412):
        sys.exit(f"setup failed: {method} {path} -> {response.status_code} {response.text[:200]}")
    return response


def wait_for_couchdb():
    for _ in range(60):
        try:
            if requests.get(f"{BASE}/_up", timeout=3).ok:
                return
        except requests.RequestException:
            pass
        time.sleep(1)
    sys.exit("setup failed: CouchDB did not become ready")


def main():
    wait_for_couchdb()
    for system_db in ("_users", "_replicator"):
        call("PUT", system_db)

    from couchdb import loader  # imported after the env is set; reads COUCHDB_* at import

    for db, source in COLLECTIONS.items():
        name, count = loader.load_collection(db, str(source), drop=True)
        print(f"loaded {count} documents into {name}")

    for user, (password, databases, read_only) in ACCOUNTS.items():
        call("PUT", f"_users/org.couchdb.user:{user}", json={
            "name": user, "password": password, "type": "user",
            "roles": ["reader"] if read_only else []})
        for db in databases:
            call("PUT", f"{db}/_security", json={
                "admins": {"names": ["admin"], "roles": []},
                "members": {"names": [user], "roles": []}})
            if read_only:
                call("PUT", f"{db}/_design/read_only", json={"validate_doc_update": (
                    "function(n,o,u){if(u.roles.indexOf('reader')!==-1)"
                    "{throw({forbidden:'read-only runtime account'});}}")})
    print("PASS: task data loaded; scoped runtime accounts created")


if __name__ == "__main__":
    main()
