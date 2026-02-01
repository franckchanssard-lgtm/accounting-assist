"""Factory pour créer le bon client email selon la configuration."""

from .base import BaseEmailClient
from .gmail_api_client import GmailAPIClient
from .imap_client import IMAPClient


def create_email_client(config: dict) -> BaseEmailClient:
    """Crée le client email approprié selon la configuration.

    Args:
        config: Dictionnaire de configuration contenant les paramètres email.

    Returns:
        Instance de BaseEmailClient configurée.
    """
    provider = config.get("EMAIL_PROVIDER", "imap").lower()

    if provider == "gmail_api":
        return GmailAPIClient(
            credentials_file=config.get("GMAIL_CREDENTIALS_FILE", "config/credentials.json"),
            token_file=config.get("GMAIL_TOKEN_FILE", "config/token.json"),
        )

    # IMAP par défaut
    return IMAPClient(
        server=config.get("IMAP_SERVER", "imap.gmail.com"),
        port=int(config.get("IMAP_PORT", 993)),
        email_address=config["EMAIL_ADDRESS"],
        password=config["EMAIL_PASSWORD"],
    )
