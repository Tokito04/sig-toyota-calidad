"""python -m scripts.load_mongo_e2 [--file ...] [--write]"""
import argparse
from pathlib import Path
from src.load.mongo_loader import load_mongo

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=Path, default=Path("data/interim/e2/nhtsa_clean.jsonl"))
    parser.add_argument("--write", action="store_true", help="Escribir datos realmente a MongoDB")
    args = parser.parse_args()
    print(load_mongo(args.file, write=args.write))

if __name__ == "__main__":
    main()
