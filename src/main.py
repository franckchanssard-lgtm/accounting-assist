"""Point d'entrée principal de l'assistant comptable immobilier."""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from .document_classifier.categories import DocumentCategory
from .document_classifier.classifier import ClassifiedDocument, RealEstateClassifier
from .email_client.base import EmailMessage
from .email_client.factory import create_email_client
from .report_generator.generator import ReportGenerator

console = Console()


def load_config() -> dict:
    """Charge la configuration depuis le fichier .env."""
    load_dotenv()

    config = {}
    for key in [
        "EMAIL_PROVIDER",
        "IMAP_SERVER",
        "IMAP_PORT",
        "EMAIL_ADDRESS",
        "EMAIL_PASSWORD",
        "GMAIL_CREDENTIALS_FILE",
        "GMAIL_TOKEN_FILE",
        "OUTPUT_DIR",
        "SCAN_DAYS",
        "LANGUAGE",
    ]:
        value = os.getenv(key)
        if value:
            config[key] = value

    return config


def display_results(documents: list[ClassifiedDocument]) -> None:
    """Affiche les résultats de classification dans le terminal."""
    if not documents:
        console.print("[yellow]Aucun document immobilier trouvé dans la période analysée.[/yellow]")
        return

    table = Table(title="Documents immobiliers identifiés", show_lines=True)
    table.add_column("Date", style="cyan", width=12)
    table.add_column("Catégorie", style="green", width=25)
    table.add_column("Objet", width=40)
    table.add_column("Fichier", width=30)
    table.add_column("Montant", style="yellow", justify="right", width=12)
    table.add_column("Confiance", justify="center", width=10)

    for doc in sorted(documents, key=lambda d: d.email.date, reverse=True):
        confidence_color = "green" if doc.confidence >= 0.8 else "yellow" if doc.confidence >= 0.6 else "red"
        table.add_row(
            doc.email.date.strftime("%d/%m/%Y"),
            doc.category.label,
            doc.email.subject[:40],
            doc.attachment_filename or "-",
            f"{doc.extracted_amount:.2f} €" if doc.extracted_amount else "-",
            f"[{confidence_color}]{doc.confidence:.0%}[/{confidence_color}]",
        )

    console.print(table)

    # Résumé
    revenues = sum(d.extracted_amount or 0 for d in documents if d.category.is_revenue)
    charges = sum(d.extracted_amount or 0 for d in documents if d.category.is_deductible)

    summary = Table(title="Résumé financier", show_header=False)
    summary.add_column("Label", width=35)
    summary.add_column("Montant", justify="right", width=15)
    summary.add_row("Revenus locatifs identifiés", f"[green]{revenues:.2f} €[/green]")
    summary.add_row("Charges déductibles identifiées", f"[red]{charges:.2f} €[/red]")
    summary.add_row("Résultat foncier estimé", f"[bold]{revenues - charges:.2f} €[/bold]")

    console.print(summary)


def run(
    scan_days: int | None = None,
    output_format: str = "all",
    output_dir: str | None = None,
) -> None:
    """Exécute l'assistant comptable immobilier.

    Args:
        scan_days: Nombre de jours à scanner (défaut: depuis .env ou 90).
        output_format: Format de sortie - "text", "csv", "json" ou "all".
        output_dir: Répertoire de sortie (défaut: depuis .env ou "output").
    """
    console.print(Panel(
        "[bold blue]Assistant Comptable Immobilier[/bold blue]\n"
        "Analyse des emails pour extraire les documents immobiliers",
        border_style="blue",
    ))

    # Charger la configuration
    config = load_config()
    days = scan_days or int(config.get("SCAN_DAYS", "90"))
    out_dir = output_dir or config.get("OUTPUT_DIR", "output")
    since_date = datetime.now() - timedelta(days=days)

    console.print(f"\nPériode d'analyse : {days} derniers jours (depuis le {since_date.strftime('%d/%m/%Y')})")

    # Phase 1 : Récupération des emails
    emails: list[EmailMessage] = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Connexion à la boîte mail...", total=None)

        try:
            client = create_email_client(config)
            with client:
                progress.update(task, description="Récupération des emails...")
                emails = client.fetch_emails(since_date)
                progress.update(task, description=f"{len(emails)} emails récupérés")
        except Exception as e:
            console.print(f"[red]Erreur de connexion email : {e}[/red]")
            console.print("[dim]Vérifiez votre configuration dans le fichier .env[/dim]")
            sys.exit(1)

    console.print(f"[green]✓[/green] {len(emails)} emails récupérés")

    # Phase 2 : Classification
    classifier = RealEstateClassifier()
    documents: list[ClassifiedDocument] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Analyse des emails...", total=len(emails))
        for email_msg in emails:
            classified = classifier.classify_email(email_msg)
            documents.extend(classified)
            progress.advance(task)

    console.print(f"[green]✓[/green] {len(documents)} documents immobiliers identifiés")

    # Afficher les résultats
    display_results(documents)

    if not documents:
        return

    # Phase 3 : Génération des rapports
    report_gen = ReportGenerator(output_dir=out_dir)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Génération des rapports...", total=None)

        # Sauvegarder les pièces jointes
        saved = report_gen.save_attachments(documents)
        if saved:
            console.print(f"[green]✓[/green] {len(saved)} pièces jointes sauvegardées")

        # Générer les rapports demandés
        if output_format in ("text", "all"):
            path = report_gen.generate_summary_report(documents, since_date)
            console.print(f"[green]✓[/green] Rapport texte : {path}")

        if output_format in ("csv", "all"):
            path = report_gen.generate_csv_report(documents, since_date)
            console.print(f"[green]✓[/green] Rapport CSV : {path}")

        if output_format in ("json", "all"):
            path = report_gen.generate_json_export(documents)
            console.print(f"[green]✓[/green] Export JSON : {path}")

    console.print(Panel(
        "[bold green]Terminé ![/bold green]\n"
        f"Les rapports sont disponibles dans le dossier [bold]{out_dir}/reports[/bold]\n"
        f"Les pièces jointes sont dans [bold]{out_dir}/documents[/bold]",
        border_style="green",
    ))
