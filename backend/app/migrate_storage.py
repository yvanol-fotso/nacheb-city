import argparse

from sqlalchemy import select

from .db import SessionLocal
from .models import Document
from .storage import get_storage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--to", choices=["local", "r2"], required=True)
    ap.add_argument("--delete-source", action="store_true")
    args = ap.parse_args()
    dst = get_storage(args.to)
    moved = 0
    with SessionLocal() as db:
        for d in db.scalars(select(Document).where(Document.backend != args.to)).all():
            src = get_storage(d.backend)
            dst.put(d.key, src.get(d.key), d.content_type)
            if args.delete_source:
                src.delete(d.key)
            d.backend = args.to
            db.commit()
            moved += 1
    print(f"{moved} fichier(s) déplacé(s) vers {args.to}")


if __name__ == "__main__":
    main()
