"""Classificateur de documents immobiliers basé sur l'analyse de contenu."""

import re
from dataclasses import dataclass
from typing import Optional

from ..email_client.base import EmailMessage
from .categories import DocumentCategory


@dataclass
class ClassifiedDocument:
    """Document classifié avec ses métadonnées."""
    email: EmailMessage
    category: DocumentCategory
    confidence: float  # 0.0 à 1.0
    matched_keywords: list[str]
    attachment_filename: Optional[str] = None
    extracted_amount: Optional[float] = None
    extracted_property: Optional[str] = None


# Mots-clés par catégorie, avec poids de confiance
KEYWORD_RULES: dict[DocumentCategory, list[tuple[str, float]]] = {
    DocumentCategory.LOYER: [
        (r"loyer", 0.8),
        (r"encaissement\s+loyer", 0.95),
        (r"virement\s+locat", 0.9),
        (r"paiement\s+loyer", 0.9),
        (r"r[ée]ception\s+loyer", 0.85),
    ],
    DocumentCategory.QUITTANCE: [
        (r"quittance", 0.9),
        (r"quittance\s+de\s+loyer", 0.95),
    ],
    DocumentCategory.FACTURE_TRAVAUX: [
        (r"facture.*travaux", 0.9),
        (r"devis.*travaux", 0.7),
        (r"r[ée]novation", 0.75),
        (r"plombier|[ée]lectricien|peintre|ma[çc]on", 0.7),
        (r"facture.*r[ée]paration", 0.85),
    ],
    DocumentCategory.FACTURE_ENTRETIEN: [
        (r"entretien", 0.6),
        (r"facture.*entretien", 0.85),
        (r"chaudi[èe]re|climatisation|ventilation", 0.7),
        (r"ramonage", 0.8),
        (r"nettoyage", 0.5),
    ],
    DocumentCategory.ASSURANCE: [
        (r"assurance.*propri[ée]taire", 0.95),
        (r"assurance\s+pno", 0.95),
        (r"assurance.*habitation", 0.7),
        (r"assurance.*immeuble", 0.9),
        (r"prime\s+d.assurance", 0.8),
        (r"multirisque\s+immeuble", 0.9),
        (r"garantie\s+loyer", 0.85),
    ],
    DocumentCategory.TAXE_FONCIERE: [
        (r"taxe\s+fonci[èe]re", 0.95),
        (r"imp[ôo]t\s+foncier", 0.95),
        (r"avis.*taxe\s+fonci", 0.95),
    ],
    DocumentCategory.CHARGES_COPROPRIETE: [
        (r"charges?\s+(?:de\s+)?copropri[ée]t[ée]", 0.95),
        (r"syndic", 0.8),
        (r"appel\s+(?:de\s+)?charges", 0.85),
        (r"r[ée]gularisation\s+(?:de\s+)?charges", 0.9),
        (r"assembl[ée]e\s+g[ée]n[ée]rale.*copropri", 0.7),
    ],
    DocumentCategory.INTERET_EMPRUNT: [
        (r"int[ée]r[êe]ts?\s+(?:d.)?emprunt", 0.95),
        (r"[ée]ch[ée]ancier\s+(?:de\s+)?pr[êe]t", 0.85),
        (r"tableau\s+(?:d.)?amortissement", 0.9),
        (r"cr[ée]dit\s+immobilier", 0.85),
        (r"pr[êe]t\s+immobilier", 0.8),
    ],
    DocumentCategory.FRAIS_GESTION: [
        (r"frais\s+(?:de\s+)?gestion", 0.9),
        (r"honoraires?\s+(?:de\s+)?gestion", 0.9),
        (r"mandat\s+(?:de\s+)?gestion", 0.85),
        (r"agence\s+immobili[èe]re", 0.7),
    ],
    DocumentCategory.BAIL: [
        (r"bail", 0.8),
        (r"contrat\s+(?:de\s+)?(?:location|bail)", 0.95),
        (r"avenant\s+(?:au\s+)?bail", 0.9),
        (r"renouvellement\s+(?:de\s+)?bail", 0.9),
    ],
    DocumentCategory.ETAT_DES_LIEUX: [
        (r"[ée]tat\s+des\s+lieux", 0.95),
        (r"entr[ée]e\s+dans\s+les\s+lieux", 0.8),
        (r"sortie\s+des\s+lieux", 0.8),
    ],
    DocumentCategory.ACTE_NOTARIE: [
        (r"acte\s+(?:de\s+)?(?:vente|notari)", 0.95),
        (r"notaire", 0.7),
        (r"compromis\s+(?:de\s+)?vente", 0.9),
        (r"promesse\s+(?:de\s+)?vente", 0.9),
    ],
    DocumentCategory.DIAGNOSTIC: [
        (r"diagnostic", 0.8),
        (r"dpe|diagnostic\s+(?:de\s+)?performance\s+[ée]nerg", 0.95),
        (r"amiante|plomb|termite", 0.8),
        (r"diagnostic\s+immobilier", 0.95),
    ],
    DocumentCategory.RELEVE_BANCAIRE: [
        (r"relev[ée]\s+(?:de\s+)?(?:compte|bancaire)", 0.85),
        (r"relev[ée]\s+mensuel", 0.7),
    ],
    DocumentCategory.APPEL_DE_FONDS: [
        (r"appel\s+(?:de\s+)?fonds", 0.9),
        (r"travaux\s+copropri[ée]t[ée]", 0.8),
    ],
    DocumentCategory.AVIS_IMPOSITION: [
        (r"avis\s+d.imposition", 0.8),
        (r"d[ée]claration\s+(?:de\s+)?revenus?\s+fonciers?", 0.95),
        (r"formulaire\s+2044", 0.95),
        (r"revenus?\s+fonciers?", 0.8),
    ],
}

# Mots-clés généraux indiquant un contexte immobilier
REAL_ESTATE_CONTEXT_KEYWORDS = [
    r"immobilier",
    r"appartement",
    r"maison",
    r"logement",
    r"locataire",
    r"propri[ée]taire",
    r"locat(?:ion|if)",
    r"bien\s+immobilier",
    r"adresse.*(?:rue|avenue|boulevard|impasse|chemin|place)",
]


class RealEstateClassifier:
    """Classifie les emails et documents selon leur pertinence immobilière."""

    def __init__(self, custom_keywords: Optional[dict] = None):
        self.keyword_rules = dict(KEYWORD_RULES)
        if custom_keywords:
            for category, keywords in custom_keywords.items():
                if category in self.keyword_rules:
                    self.keyword_rules[category].extend(keywords)
                else:
                    self.keyword_rules[category] = keywords

    def classify_email(self, email_msg: EmailMessage) -> list[ClassifiedDocument]:
        """Classifie un email et retourne les documents identifiés."""
        text = self._get_searchable_text(email_msg)
        results = []

        # Vérifier d'abord si l'email a un contexte immobilier
        if not self._has_real_estate_context(text):
            return results

        # Classifier le contenu de l'email
        category, confidence, matched = self._classify_text(text)

        if category != DocumentCategory.NON_IMMOBILIER:
            doc = ClassifiedDocument(
                email=email_msg,
                category=category,
                confidence=confidence,
                matched_keywords=matched,
                extracted_amount=self._extract_amount(text),
                extracted_property=self._extract_property_address(text),
            )
            results.append(doc)

        # Classifier chaque pièce jointe séparément
        for attachment in email_msg.attachments:
            att_category, att_confidence, att_matched = self._classify_attachment(
                attachment.filename, text
            )
            if att_category != DocumentCategory.NON_IMMOBILIER:
                att_doc = ClassifiedDocument(
                    email=email_msg,
                    category=att_category,
                    confidence=att_confidence,
                    matched_keywords=att_matched,
                    attachment_filename=attachment.filename,
                    extracted_amount=self._extract_amount(text),
                    extracted_property=self._extract_property_address(text),
                )
                results.append(att_doc)

        return results

    def _get_searchable_text(self, email_msg: EmailMessage) -> str:
        """Combine sujet + corps pour la recherche."""
        parts = [email_msg.subject, email_msg.body_text]
        return " ".join(p for p in parts if p).lower()

    def _has_real_estate_context(self, text: str) -> bool:
        """Vérifie si le texte a un contexte immobilier."""
        for pattern in REAL_ESTATE_CONTEXT_KEYWORDS:
            if re.search(pattern, text, re.IGNORECASE):
                return True

        # Vérifier aussi les mots-clés spécifiques des catégories
        for keywords in self.keyword_rules.values():
            for pattern, weight in keywords:
                if weight >= 0.8 and re.search(pattern, text, re.IGNORECASE):
                    return True

        return False

    def _classify_text(
        self, text: str
    ) -> tuple[DocumentCategory, float, list[str]]:
        """Classifie un texte et retourne la catégorie, la confiance et les mots-clés matchés."""
        best_category = DocumentCategory.NON_IMMOBILIER
        best_confidence = 0.0
        best_keywords: list[str] = []

        for category, keywords in self.keyword_rules.items():
            matched_keywords = []
            max_confidence = 0.0

            for pattern, weight in keywords:
                if re.search(pattern, text, re.IGNORECASE):
                    matched_keywords.append(pattern)
                    max_confidence = max(max_confidence, weight)

            if max_confidence > best_confidence:
                best_category = category
                best_confidence = max_confidence
                best_keywords = matched_keywords

        # Si on a un contexte immobilier mais pas de catégorie précise
        if best_confidence < 0.5 and self._has_real_estate_context(text):
            return DocumentCategory.AUTRE_IMMOBILIER, 0.5, best_keywords

        return best_category, best_confidence, best_keywords

    def _classify_attachment(
        self, filename: str, email_text: str
    ) -> tuple[DocumentCategory, float, list[str]]:
        """Classifie une pièce jointe par son nom de fichier + contexte email."""
        filename_lower = filename.lower()

        # Boost si le fichier est un PDF ou document courant
        is_document = any(
            filename_lower.endswith(ext)
            for ext in (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".jpeg", ".png")
        )

        if not is_document:
            return DocumentCategory.NON_IMMOBILIER, 0.0, []

        combined_text = f"{filename_lower} {email_text}"
        category, confidence, matched = self._classify_text(combined_text)

        # Boost pour les pièces jointes PDF (souvent les documents importants)
        if filename_lower.endswith(".pdf") and confidence > 0:
            confidence = min(confidence + 0.1, 1.0)

        return category, confidence, matched

    @staticmethod
    def _extract_amount(text: str) -> Optional[float]:
        """Extrait un montant en euros du texte."""
        patterns = [
            r"(\d[\d\s]*[.,]\d{2})\s*(?:€|euros?|eur)",
            r"(?:montant|total|somme)\s*:?\s*(\d[\d\s]*[.,]\d{2})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(" ", "").replace(",", ".")
                try:
                    return float(amount_str)
                except ValueError:
                    continue
        return None

    @staticmethod
    def _extract_property_address(text: str) -> Optional[str]:
        """Tente d'extraire une adresse de bien immobilier."""
        patterns = [
            r"(\d+\s*(?:bis|ter)?\s*,?\s*(?:rue|avenue|boulevard|impasse|chemin|place|allée|passage)\s+[^,\n]{3,50})",
            r"(?:bien|appartement|maison|logement|lot)\s+(?:sis\s+)?(?:au\s+)?(\d+[^,\n]{5,60})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None
