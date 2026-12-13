import argparse
import sys

from sqlalchemy import select

from .db import SessionLocal, engine
from .main import ensure_columns
from .models import Base, Building
from .seed import clear_data, ensure_admin, seed_demo


def _confirm(message: str, yes: bool) -> None:
    if yes:
        return
    if input(f"{message} Tapez « oui » pour confirmer : ").strip().lower() != "oui":
        print("Annulé.")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="Gestion des données de démonstration")
    sub = parser.add_subparsers(dest="cmd", required=True)
    seed = sub.add_parser("seed", help="Remplit la base avec les données de démonstration")
    seed.add_argument("--reset", action="store_true", help="Efface d'abord toutes les données métier")
    seed.add_argument("--yes", action="store_true", help="Ne demande pas de confirmation")
    clear = sub.add_parser("clear", help="Supprime toutes les données métier (les comptes administrateurs sont conservés)")
    clear.add_argument("--yes", action="store_true", help="Ne demande pas de confirmation")
    args = parser.parse_args()

    Base.metadata.create_all(engine)
    ensure_columns()
    with SessionLocal() as db:
        ensure_admin(db)
        if args.cmd == "clear":
            _confirm("Tous les immeubles, locataires, séjours et versements vont être supprimés.", args.yes)
            clear_data(db)
            print("Données supprimées.")
            return
        if db.scalar(select(Building.id).limit(1)):
            if not args.reset:
                print("La base contient déjà des données. Relancez avec --reset pour les remplacer.")
                sys.exit(1)
            _confirm("Toutes les données actuelles vont être supprimées puis remplacées.", args.yes)
            clear_data(db)
        seed_demo(db)
        print("Données de démonstration créées.")


if __name__ == "__main__":
    main()
