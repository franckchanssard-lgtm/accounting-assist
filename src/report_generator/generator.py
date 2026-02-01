"""Générateur de rapports comptables pour l'activité immobilière."""

import json
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..document_classifier.categories import DocumentCategory
from ..document_classifier.classifier import ClassifiedDocument


class ReportGenerator:
    """Génère des rapports structurés pour la comptable."""

    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.reports_dir = self.output_dir / "reports"
        self.documents_dir = self.output_dir / "documents"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.documents_dir.mkdir(parents=True, exist_ok=True)

    def save_attachments(self, documents: list[ClassifiedDocument]) -> list[str]:
        """Sauvegarde les pièces jointes classifiées dans des dossiers organisés."""
        saved_files = []

        for doc in documents:
            if doc.attachment_filename is None:
                continue

            # Créer un sous-dossier par catégorie
            category_dir = self.documents_dir / doc.category.value
            category_dir.mkdir(parents=True, exist_ok=True)

            # Trouver la pièce jointe correspondante
            for att in doc.email.attachments:
                if att.filename == doc.attachment_filename:
                    # Préfixer avec la date pour le tri
                    date_prefix = doc.email.date.strftime("%Y%m%d")
                    safe_name = self._safe_filename(att.filename)
                    filepath = category_dir / f"{date_prefix}_{safe_name}"

                    # Éviter les doublons
                    counter = 1
                    while filepath.exists():
                        stem = filepath.stem
                        filepath = filepath.with_name(f"{stem}_{counter}{filepath.suffix}")
                        counter += 1

                    filepath.write_bytes(att.content)
                    saved_files.append(str(filepath))
                    break

        return saved_files

    def generate_summary_report(
        self,
        documents: list[ClassifiedDocument],
        period_start: datetime,
        period_end: Optional[datetime] = None,
    ) -> str:
        """Génère un rapport de synthèse en texte pour la comptable."""
        if period_end is None:
            period_end = datetime.now()

        # Grouper par catégorie
        by_category: dict[DocumentCategory, list[ClassifiedDocument]] = defaultdict(list)
        for doc in documents:
            by_category[doc.category].append(doc)

        # Calculer les totaux
        total_revenus = 0.0
        total_charges = 0.0
        for doc in documents:
            if doc.extracted_amount:
                if doc.category.is_revenue:
                    total_revenus += doc.extracted_amount
                elif doc.category.is_deductible:
                    total_charges += doc.extracted_amount

        lines = [
            "=" * 70,
            "RAPPORT COMPTABLE - ACTIVITÉ IMMOBILIÈRE",
            "=" * 70,
            f"Période : du {period_start.strftime('%d/%m/%Y')} au {period_end.strftime('%d/%m/%Y')}",
            f"Généré le : {datetime.now().strftime('%d/%m/%Y à %H:%M')}",
            f"Nombre total de documents : {len(documents)}",
            "",
            "-" * 70,
            "SYNTHÈSE FINANCIÈRE",
            "-" * 70,
            f"  Revenus locatifs identifiés :  {total_revenus:>10.2f} €",
            f"  Charges déductibles identifiées : {total_charges:>10.2f} €",
            f"  Résultat foncier estimé :    {total_revenus - total_charges:>10.2f} €",
            "",
        ]

        # Détail par catégorie
        lines.append("-" * 70)
        lines.append("DÉTAIL PAR CATÉGORIE")
        lines.append("-" * 70)

        for category in DocumentCategory:
            docs = by_category.get(category, [])
            if not docs:
                continue

            lines.append(f"\n  [{category.label}] ({len(docs)} document(s))")
            lines.append("  " + "~" * 50)

            for doc in sorted(docs, key=lambda d: d.email.date):
                date_str = doc.email.date.strftime("%d/%m/%Y")
                amount_str = f"{doc.extracted_amount:.2f} €" if doc.extracted_amount else "N/A"
                filename = doc.attachment_filename or "(corps de l'email)"
                lines.append(f"    {date_str} | {filename:<40} | {amount_str:>12}")
                lines.append(f"             Objet : {doc.email.subject[:60]}")
                lines.append(f"             De : {doc.email.sender[:50]}")
                if doc.extracted_property:
                    lines.append(f"             Bien : {doc.extracted_property}")
                lines.append("")

        # Biens identifiés
        properties = set()
        for doc in documents:
            if doc.extracted_property:
                properties.add(doc.extracted_property)

        if properties:
            lines.append("-" * 70)
            lines.append("BIENS IMMOBILIERS IDENTIFIÉS")
            lines.append("-" * 70)
            for prop in sorted(properties):
                lines.append(f"  - {prop}")
            lines.append("")

        lines.append("=" * 70)
        lines.append("FIN DU RAPPORT")
        lines.append("=" * 70)

        report_text = "\n".join(lines)

        # Sauvegarder le rapport
        report_filename = f"rapport_{period_start.strftime('%Y%m%d')}_{period_end.strftime('%Y%m%d')}.txt"
        report_path = self.reports_dir / report_filename
        report_path.write_text(report_text, encoding="utf-8")

        return str(report_path)

    def generate_csv_report(
        self,
        documents: list[ClassifiedDocument],
        period_start: datetime,
        period_end: Optional[datetime] = None,
    ) -> str:
        """Génère un rapport CSV importable dans un tableur."""
        if period_end is None:
            period_end = datetime.now()

        header = "Date;Catégorie;Type;Objet;Expéditeur;Fichier;Montant;Bien;Confiance"
        rows = [header]

        for doc in sorted(documents, key=lambda d: d.email.date):
            charge_type = ""
            if doc.category.is_revenue:
                charge_type = "Revenu"
            elif doc.category.is_deductible:
                charge_type = "Charge déductible"
            else:
                charge_type = "Document"

            row = ";".join([
                doc.email.date.strftime("%d/%m/%Y"),
                doc.category.label,
                charge_type,
                self._csv_escape(doc.email.subject),
                self._csv_escape(doc.email.sender),
                doc.attachment_filename or "",
                f"{doc.extracted_amount:.2f}" if doc.extracted_amount else "",
                doc.extracted_property or "",
                f"{doc.confidence:.0%}",
            ])
            rows.append(row)

        csv_text = "\n".join(rows)

        report_filename = f"rapport_{period_start.strftime('%Y%m%d')}_{period_end.strftime('%Y%m%d')}.csv"
        report_path = self.reports_dir / report_filename
        report_path.write_text(csv_text, encoding="utf-8-sig")  # BOM pour Excel

        return str(report_path)

    def generate_json_export(self, documents: list[ClassifiedDocument]) -> str:
        """Génère un export JSON structuré pour intégration avec d'autres outils."""
        data = {
            "generated_at": datetime.now().isoformat(),
            "total_documents": len(documents),
            "documents": [],
        }

        for doc in documents:
            data["documents"].append({
                "date": doc.email.date.isoformat(),
                "category": doc.category.value,
                "category_label": doc.category.label,
                "is_deductible": doc.category.is_deductible,
                "is_revenue": doc.category.is_revenue,
                "subject": doc.email.subject,
                "sender": doc.email.sender,
                "attachment": doc.attachment_filename,
                "amount": doc.extracted_amount,
                "property": doc.extracted_property,
                "confidence": doc.confidence,
                "matched_keywords": doc.matched_keywords,
            })

        export_path = self.reports_dir / "export.json"
        export_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        return str(export_path)

    @staticmethod
    def _safe_filename(filename: str) -> str:
        """Nettoie un nom de fichier pour le système de fichiers."""
        keepchars = (" ", ".", "_", "-")
        return "".join(c for c in filename if c.isalnum() or c in keepchars).strip()

    @staticmethod
    def _csv_escape(value: str) -> str:
        """Échappe une valeur pour CSV (séparateur point-virgule)."""
        if ";" in value or '"' in value or "\n" in value:
            return '"' + value.replace('"', '""') + '"'
        return value
