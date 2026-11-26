"""Carga explícita MongoDB de documentos estructurados, sin texto libre."""
from __future__ import annotations
import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()  # Carga variables de entorno desde .env si existe
SAFE_FIELDS = {
    "record_id", "record_type", "external_id", "make", "model", "model_year", "component",
    "source", "data_nature", "schema_version", "pii_screened", "date_complaint_filed",
    "date_of_incident", "crash", "fire", "number_of_injuries", "number_of_deaths",
    "report_received_date", "units_affected", "park_it", "park_outside",
}

def validate_document(item: dict) -> dict:
    if not isinstance(item, dict) or set(item) - SAFE_FIELDS:
        raise ValueError("Documento contiene columnas no autorizadas (posible narrativa o PII)")
    if item.get("pii_screened") is not True or item.get("source") != "NHTSA_API":
        raise ValueError("Documento sin saneamiento validado")
    if not item.get("record_id") or item.get("record_type") not in ("complaints", "recalls"):
        raise ValueError("Documento sin identidad válida")
    return item

def read_docs(path: Path) -> list[dict]:
    docs = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                docs.append(validate_document(json.loads(line)))
    return docs

def load_mongo(path: Path, write: bool = False) -> dict:
    docs = read_docs(path)
    if not write:
        return {"mode": "dry-run", "valid_records": len(docs)}
    uri = os.environ.get("MONGODB_URI")
    if not uri:
        raise ValueError("Falta MONGODB_URI en el entorno")
    from pymongo import MongoClient, UpdateOne
    with MongoClient(uri, serverSelectionTimeoutMS=10000) as client:
        client.admin.command("ping")
        collection = client[os.getenv("MONGODB_DATABASE", "sig_toyota")]["nhtsa_clean"]
        collection.create_index("record_id", unique=True)
        if docs:
            collection.bulk_write([
                UpdateOne({"record_id": record["record_id"]}, {"$set": record}, upsert=True)
                for record in docs
            ], ordered=False)
        count = collection.count_documents({"record_id": {"$in": [d["record_id"] for d in docs]}})
    return {"mode": "write", "submitted": len(docs), "matched_by_id": count}
