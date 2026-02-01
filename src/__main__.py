"""Permet de lancer l'application avec `python -m src`."""

import argparse

from .main import run


def main():
    parser = argparse.ArgumentParser(
        description="Assistant Comptable Immobilier - Analyse vos emails pour extraire les documents immobiliers"
    )
    parser.add_argument(
        "-d", "--days",
        type=int,
        default=None,
        help="Nombre de jours à analyser (défaut: 90 ou valeur .env)",
    )
    parser.add_argument(
        "-f", "--format",
        choices=["text", "csv", "json", "all"],
        default="all",
        help="Format de sortie du rapport (défaut: all)",
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="Répertoire de sortie (défaut: output/)",
    )

    args = parser.parse_args()
    run(scan_days=args.days, output_format=args.format, output_dir=args.output)


if __name__ == "__main__":
    main()
