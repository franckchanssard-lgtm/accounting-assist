"""Interface de base pour les clients email."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class EmailAttachment:
    """Représente une pièce jointe d'un email."""
    filename: str
    content: bytes
    content_type: str
    size: int


@dataclass
class EmailMessage:
    """Représente un email parsé."""
    message_id: str
    subject: str
    sender: str
    date: datetime
    body_text: str
    body_html: Optional[str] = None
    attachments: list[EmailAttachment] = field(default_factory=list)
    folder: str = "INBOX"

    @property
    def has_attachments(self) -> bool:
        return len(self.attachments) > 0


class BaseEmailClient(ABC):
    """Interface abstraite pour les clients email."""

    @abstractmethod
    def connect(self) -> None:
        """Établir la connexion au serveur email."""
        ...

    @abstractmethod
    def disconnect(self) -> None:
        """Fermer la connexion."""
        ...

    @abstractmethod
    def fetch_emails(self, since_date: datetime, folder: str = "INBOX") -> list[EmailMessage]:
        """Récupérer les emails depuis une date donnée."""
        ...

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
