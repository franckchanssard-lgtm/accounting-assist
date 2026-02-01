"""Client Gmail API pour récupérer les emails via l'API Google."""

import base64
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .base import BaseEmailClient, EmailAttachment, EmailMessage


class GmailAPIClient(BaseEmailClient):
    """Client utilisant l'API Gmail (nécessite OAuth2)."""

    SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

    def __init__(self, credentials_file: str, token_file: str = "config/token.json"):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self._service = None

    def connect(self) -> None:
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
        except ImportError:
            raise ImportError(
                "Les dépendances Gmail API ne sont pas installées. "
                "Exécutez: pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib"
            )

        creds = None
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, self.SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_file, self.SCOPES)
                creds = flow.run_local_server(port=0)

            Path(self.token_file).parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_file, "w") as token:
                token.write(creds.to_json())

        self._service = build("gmail", "v1", credentials=creds)

    def disconnect(self) -> None:
        self._service = None

    def fetch_emails(self, since_date: datetime, folder: str = "INBOX") -> list[EmailMessage]:
        if not self._service:
            raise ConnectionError("Non connecté à Gmail API. Appelez connect() d'abord.")

        query = f"after:{since_date.strftime('%Y/%m/%d')}"
        if folder != "INBOX":
            query += f" in:{folder}"

        emails = []
        page_token = None

        while True:
            results = (
                self._service.users()
                .messages()
                .list(userId="me", q=query, pageToken=page_token)
                .execute()
            )

            messages = results.get("messages", [])
            for msg_meta in messages:
                msg = (
                    self._service.users()
                    .messages()
                    .get(userId="me", id=msg_meta["id"], format="full")
                    .execute()
                )
                parsed = self._parse_gmail_message(msg, folder)
                if parsed:
                    emails.append(parsed)

            page_token = results.get("nextPageToken")
            if not page_token:
                break

        return emails

    def _parse_gmail_message(self, msg: dict[str, Any], folder: str) -> Optional[EmailMessage]:
        headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}

        subject = headers.get("Subject", "")
        sender = headers.get("From", "")
        message_id = headers.get("Message-ID", msg["id"])

        date_str = headers.get("Date", "")
        try:
            from email.utils import parsedate_to_datetime
            date = parsedate_to_datetime(date_str)
        except Exception:
            # Timestamp Gmail en millisecondes
            date = datetime.fromtimestamp(int(msg.get("internalDate", 0)) / 1000)

        body_parts: dict[str, list] = {"text": [], "html": []}
        attachments: list[EmailAttachment] = []

        self._extract_parts(msg["payload"], body_parts, attachments, msg["id"])

        body_text = body_parts["text"][0] if body_parts["text"] else ""
        body_html = body_parts["html"][0] if body_parts["html"] else None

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

    def _extract_parts(
        self,
        payload: dict,
        body_parts: dict[str, list],
        attachments: list[EmailAttachment],
        msg_id: str,
    ) -> None:
        if "parts" in payload:
            for part in payload["parts"]:
                self._extract_parts(part, body_parts, attachments, msg_id)
            return

        mime_type = payload.get("mimeType", "")
        body = payload.get("body", {})
        filename = payload.get("filename", "")

        if filename and body.get("attachmentId"):
            att_data = (
                self._service.users()
                .messages()
                .attachments()
                .get(userId="me", messageId=msg_id, id=body["attachmentId"])
                .execute()
            )
            content = base64.urlsafe_b64decode(att_data["data"])
            attachments.append(
                EmailAttachment(
                    filename=filename,
                    content=content,
                    content_type=mime_type,
                    size=len(content),
                )
            )
        elif "data" in body:
            decoded = base64.urlsafe_b64decode(body["data"]).decode("utf-8", errors="replace")
            if mime_type == "text/plain":
                body_parts["text"].append(decoded)
            elif mime_type == "text/html":
                body_parts["html"].append(decoded)
