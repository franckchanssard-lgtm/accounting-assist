"""Catégories de documents immobiliers pour la comptabilité."""

from enum import Enum


class DocumentCategory(Enum):
    """Catégories de documents liés à l'activité immobilière."""

    # Revenus
    LOYER = "loyer"
    QUITTANCE = "quittance"

    # Charges déductibles
    FACTURE_TRAVAUX = "facture_travaux"
    FACTURE_ENTRETIEN = "facture_entretien"
    ASSURANCE = "assurance"
    TAXE_FONCIERE = "taxe_fonciere"
    CHARGES_COPROPRIETE = "charges_copropriete"
    INTERET_EMPRUNT = "interet_emprunt"
    FRAIS_GESTION = "frais_gestion"

    # Documents juridiques
    BAIL = "bail"
    ETAT_DES_LIEUX = "etat_des_lieux"
    ACTE_NOTARIE = "acte_notarie"

    # Diagnostics et conformité
    DIAGNOSTIC = "diagnostic"

    # Administration
    RELEVE_BANCAIRE = "releve_bancaire"
    APPEL_DE_FONDS = "appel_de_fonds"
    AVIS_IMPOSITION = "avis_imposition"

    # Non classifié
    AUTRE_IMMOBILIER = "autre_immobilier"
    NON_IMMOBILIER = "non_immobilier"

    @property
    def label(self) -> str:
        """Libellé lisible de la catégorie."""
        labels = {
            "loyer": "Loyer / Encaissement",
            "quittance": "Quittance de loyer",
            "facture_travaux": "Facture de travaux",
            "facture_entretien": "Facture d'entretien",
            "assurance": "Assurance (PNO / habitation)",
            "taxe_fonciere": "Taxe foncière",
            "charges_copropriete": "Charges de copropriété",
            "interet_emprunt": "Intérêts d'emprunt",
            "frais_gestion": "Frais de gestion",
            "bail": "Bail / Contrat de location",
            "etat_des_lieux": "État des lieux",
            "acte_notarie": "Acte notarié",
            "diagnostic": "Diagnostic immobilier",
            "releve_bancaire": "Relevé bancaire",
            "appel_de_fonds": "Appel de fonds copropriété",
            "avis_imposition": "Avis d'imposition",
            "autre_immobilier": "Autre document immobilier",
            "non_immobilier": "Non lié à l'immobilier",
        }
        return labels.get(self.value, self.value)

    @property
    def is_deductible(self) -> bool:
        """Indique si cette catégorie correspond à une charge déductible."""
        return self in {
            DocumentCategory.FACTURE_TRAVAUX,
            DocumentCategory.FACTURE_ENTRETIEN,
            DocumentCategory.ASSURANCE,
            DocumentCategory.TAXE_FONCIERE,
            DocumentCategory.CHARGES_COPROPRIETE,
            DocumentCategory.INTERET_EMPRUNT,
            DocumentCategory.FRAIS_GESTION,
        }

    @property
    def is_revenue(self) -> bool:
        """Indique si cette catégorie correspond à un revenu."""
        return self in {
            DocumentCategory.LOYER,
            DocumentCategory.QUITTANCE,
        }
