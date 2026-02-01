"""Client email IMAP pour récupérer les emails."""

import email
import email.header
import imaplib
from datetime import datetime
from email.message import Message
from typing import Optional

from .base import BaseEmailClient, EmailAttachment, EmailMessage


class IMAPClient(BaseEmailClient):
    """Client IMAP pour se connecter aux boîtes mail standard."""

    def __init__(self, server: str, port: int, email_address: str, password: str):
        self.server = server
        self.port = port
        self.email_address = email_address
        self.password = password
        self._connection: Optional[imaplib.IMAP4_SSL] = None

    def connect(self) -> None:
        self._connection = imaplib.IMAP4_SSL(self.server, self.port)
        self._connection.login(self.email_address, self.password)

    def disconnect(self) -> None:
        if self._connection:
            try:
                self._connection.logout()
            except Exception:
                pass
            self._connection = None

    def fetch_emails(self, since_date: datetime, folder: str = "INBOX") -> list[EmailMessage]:
        if not self._connection:
            raise ConnectionError("Non connecté au serveur IMAP. Appelez connect() d'abord.")

        self._connection.select(folder, readonly=True)

        date_str = since_date.strftime("%d-%b-%Y")
        _, message_ids = self._connection.search(None, f'(SINCE {date_str})')

        emails = []
        for msg_id in message_ids[0].split():
            if not msg_id:
                continue
            _, msg_data = self._connection.fetch(msg_id, "(RFC822)")
            if msg_data[0] is None:
                continue

            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)
            parsed = self._parse_message(msg, folder)
            if parsed:
                emails.append(parsed)

        return emails

    def _parse_message(self, msg: Message, folder: str) -> Optional[EmailMessage]:
        subject = self._decode_header(msg.get("Subject", ""))
        sender = self._decode_header(msg.get("From", ""))
        message_id = msg.get("Message-ID", "")

        date_str = msg.get("Date", "")
        try:
            date = email.utils.parsedate_to_datetime(date_str)
        except Exception:
            date = datetime.now()

        body_text = ""
        body_html = None
        attachments = []

        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                disposition = str(part.get("Content-Disposition", ""))

                if "attachment" in disposition:
                    att = self._extract_attachment(part)
                    if att:
                        attachments.append(att)
                elif content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        body_text = payload.decode("utf-8", errors="replace")
                elif content_type == "text/html":
                    payload = part.get_payload(decode=True)
                    if payload:
                        body_html = payload.decode("utf-8", errors="replace")
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                if msg.get_content_type() == "text/html":
                    body_html = payload.decode("utf-8", errors="replace")
                else:
                    body_text = payload.decode("utf-8", errors="replace")

        return EmailMessage(
            message_id=message_id,
            subject=subject,
            sender=sender,
            date=date,
            body_text=body_text,
            body_html=body_html,
            attachments=attachments,
            folder=folder,
        )

    def _extract_attachment(self, part: Message) -> Optional[EmailAttachment]:
        filename = part.get_filename()
        if not filename:
            return None

        filename = self._decode_header(filename)
        content = part.get_payload(decode=True)
        if not content:
            return None

        return EmailAttachment(
            filename=filename,
            content=content,
            content_type=part.get_content_type(),
            size=len(content),
        )

    @staticmethod
    def _decode_header(value: str) -> str:
        if not value:
            return ""
        decoded_parts = email.header.decode_header(value)
        result = []
        for part, charset in decoded_parts:
            if isinstance(part, bytes):
                result.append(part.decode(charset or "utf-8", errors="replace"))
            else:
                result.append(part)
        return " ".join(result)
