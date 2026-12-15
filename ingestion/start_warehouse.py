"""
Nyalakan SQL warehouse Databricks dan tunggu sampai RUNNING.

Dipakai sebagai langkah pertama pipeline (GitHub Actions / lokal) supaya
ingest & dbt tidak gagal karena warehouse masih STOPPED.

ID warehouse diambil dari DATABRICKS_HTTP_PATH (/sql/1.0/warehouses/<id>),
jadi tidak butuh secret tambahan. Hanya pakai library bawaan Python.
"""

import json
import os
import sys
import time
import urllib.request

from dotenv import load_dotenv

load_dotenv()

HOST = os.environ["DATABRICKS_HOST"].removeprefix("https://").rstrip("/")
TOKEN = os.environ["DATABRICKS_TOKEN"]
WAREHOUSE_ID = os.environ["DATABRICKS_HTTP_PATH"].rstrip("/").split("/")[-1]

TIMEOUT_SECONDS = 600
POLL_SECONDS = 10


def call(method: str, path: str) -> dict:
    req = urllib.request.Request(
        f"https://{HOST}{path}",
        method=method,
        headers={"Authorization": f"Bearer {TOKEN}"},
        data=b"{}" if method == "POST" else None,
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
        return json.loads(body) if body else {}


def state() -> str:
    return call("GET", f"/api/2.0/sql/warehouses/{WAREHOUSE_ID}").get("state", "UNKNOWN")


def main() -> None:
    current = state()
    print(f"Warehouse {WAREHOUSE_ID}: {current}")
    if current == "RUNNING":
        return

    if current in ("STOPPED", "STOPPING"):
        print("Mengirim perintah start...")
        call("POST", f"/api/2.0/sql/warehouses/{WAREHOUSE_ID}/start")

    deadline = time.time() + TIMEOUT_SECONDS
    while time.time() < deadline:
        time.sleep(POLL_SECONDS)
        current = state()
        print(f"  status: {current}")
        if current == "RUNNING":
            print("Warehouse siap.")
            return
        if current == "STOPPED":
            # start terkirim saat masih STOPPING; kirim ulang
            call("POST", f"/api/2.0/sql/warehouses/{WAREHOUSE_ID}/start")

    sys.exit(f"Warehouse tidak RUNNING dalam {TIMEOUT_SECONDS} detik (status: {current}).")


if __name__ == "__main__":
    main()
