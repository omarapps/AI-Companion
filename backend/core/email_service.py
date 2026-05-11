from __future__ import annotations

import email as email_parser
from datetime import datetime, timezone
from email.header import decode_header
from typing import Optional

from litellm import acompletion

from backend.config import AppConfig
from backend.utils.logger import get_logger

logger = get_logger(__name__)

CLASSIFY_PROMPT = """You are an email classifier. Analyze the email below and return ONLY valid JSON:
{
  "classification": "urgent|important|normal",
  "reason": "one sentence explaining why"
}

- urgent: time-sensitive, deadlines, problems, emergencies
- important: needs attention today but not immediately critical
- normal: newsletters, promotions, general updates, social

Email:
From: {from_addr}
Subject: {subject}
Body: {body}
"""

SUMMARIZE_PROMPT = "Summarize this email in 2-3 sentences in the user's language:\n\nFrom: {from_addr}\nSubject: {subject}\n\n{body}"


def _decode_mime_header(value: str) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    decoded = []
    for part, charset in parts:
        if isinstance(part, bytes):
            try:
                decoded.append(part.decode(charset or "utf-8", errors="replace"))
            except (LookupError, UnicodeDecodeError):
                decoded.append(part.decode("utf-8", errors="replace"))
        else:
            decoded.append(part)
    return " ".join(decoded)


def _parse_email_body(msg: email_parser.message.Message) -> tuple[str, str]:
    text = ""
    html = ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if ctype == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    try:
                        text += payload.decode(charset, errors="replace")
                    except (LookupError, UnicodeDecodeError):
                        text += payload.decode("utf-8", errors="replace")
            elif ctype == "text/html":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    try:
                        html += payload.decode(charset, errors="replace")
                    except (LookupError, UnicodeDecodeError):
                        html += payload.decode("utf-8", errors="replace")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            try:
                text = payload.decode(charset, errors="replace")
            except (LookupError, UnicodeDecodeError):
                text = payload.decode("utf-8", errors="replace")
    return text[:50000], html[:100000]


class EmailService:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()
        self._imap = None

    async def _connect_imap(self):
        if self._imap is None:
            import aioimaplib
            host = self.config.EMAIL_IMAP_HOST
            port = self.config.EMAIL_IMAP_PORT
            user = self.config.EMAIL_IMAP_USER
            password = self.config.EMAIL_IMAP_PASSWORD
            if not user or not password:
                raise ValueError("Email credentials not configured. Set EMAIL_IMAP_USER and EMAIL_IMAP_PASSWORD in .env")
            self._imap = aioimaplib.IMAP4_SSL(host=host, port=port)
            await self._imap.wait_hello_from_server()
            await self._imap.login(user, password)
            await self._imap.select("INBOX")
            logger.info("imap_connected", host=host, user=user)
        return self._imap

    async def _disconnect_imap(self):
        if self._imap:
            try:
                await self._imap.logout()
            except Exception:
                pass
            self._imap = None

    async def fetch_new_emails(self, since: Optional[datetime] = None) -> list[dict]:
        try:
            imap = await self._connect_imap()
        except Exception as e:
            logger.error("imap_connect_failed", error=str(e))
            return []

        try:
            if since:
                date_str = since.strftime("%d-%b-%Y")
                status, ids = await imap.search(f"SINCE {dateStr}")
            else:
                status, ids = await imap.search("UNSEEN")

            if status != "OK" or not ids:
                return []

            id_list = ids[0].split()
            if not id_list:
                return []

            id_list = id_list[-self.config.EMAIL_MAX_PER_CHECK:]

            emails = []
            for uid in id_list:
                try:
                    status, data = await imap.fetch(uid, "(RFC822)")
                    if status != "OK" or not data:
                        continue
                    raw_email = data[0][1]
                    msg = email_parser.message_from_bytes(raw_email)
                    parsed = self._parse_email(msg)
                    if parsed:
                        emails.append(parsed)
                except Exception as e:
                    logger.warning("imap_fetch_failed", uid=str(uid), error=str(e))
                    continue

            return emails
        except Exception as e:
            logger.error("imap_search_failed", error=str(e))
            return []
        finally:
            pass

    async def ensure_connected(self):
        await self._connect_imap()

    async def disconnect(self):
        await self._disconnect_imap()

    def _parse_email(self, msg: email_parser.message.Message) -> Optional[dict]:
        try:
            message_id = msg.get("Message-ID", "") or msg.get("Message-ID", "")
            if not message_id:
                return None

            from_raw = msg.get("From", "")
            from_name = ""
            from_addr = from_raw
            if "<" in from_raw and ">" in from_raw:
                from_name = from_raw.split("<")[0].strip().strip('"')
                from_addr = from_raw.split("<")[1].split(">")[0].strip()
            from_name = _decode_mime_header(from_name) or from_name

            subject = _decode_mime_header(msg.get("Subject", ""))

            date_str = msg.get("Date", "")
            received_at = datetime.now(timezone.utc)
            if date_str:
                try:
                    from email.utils import parsedate_to_datetime
                    received_at = parsedate_to_datetime(date_str).astimezone(timezone.utc)
                except Exception:
                    pass

            body_text, body_html = _parse_email_body(msg)

            to_raw = msg.get("To", "")
            to_addrs = _decode_mime_header(to_raw)

            thread_id = msg.get("References", "") or msg.get("In-Reply-To", "") or message_id
            thread_id = thread_id.split()[-1] if thread_id.split() else message_id

            return {
                "message_id": message_id.strip("<>"),
                "thread_id": thread_id.strip("<>"),
                "from_address": from_addr,
                "from_name": from_name,
                "to_addresses": to_addrs,
                "subject": subject[:500] if subject else "",
                "body_text": body_text[:50000] if body_text else "",
                "body_html": body_html[:100000] if body_html else "",
                "received_at": received_at,
            }
        except Exception as e:
            logger.warning("email_parse_failed", error=str(e))
            return None

    async def classify_email(self, from_addr: str, subject: str, body: str) -> tuple[str, str]:
        if not self.config.OPENAI_API_KEY:
            return "normal", "No LLM configured"

        try:
            prompt = CLASSIFY_PROMPT.format(from_addr=from_addr or "", subject=subject or "", body=(body or "")[:2000])
            response = await acompletion(
                model="openai/gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                api_key=self.config.OPENAI_API_KEY,
                temperature=0.1,
                max_tokens=200,
            )
            text = response.choices[0].message.content or ""
            text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            import json
            result = json.loads(text)
            return result.get("classification", "normal"), result.get("reason", "")
        except Exception as e:
            logger.warning("email_classify_failed", error=str(e))
            return "normal", ""

    async def summarize_email(self, from_addr: str, subject: str, body: str) -> str:
        if not self.config.OPENAI_API_KEY:
            return body[:200] if body else ""

        try:
            prompt = SUMMARIZE_PROMPT.format(from_addr=from_addr or "", subject=subject or "", body=(body or "")[:3000])
            response = await acompletion(
                model="openai/gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                api_key=self.config.OPENAI_API_KEY,
                temperature=0.3,
                max_tokens=500,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            logger.warning("email_summarize_failed", error=str(e))
            return (body or "")[:200]

    async def check_and_classify(self, repo, user_id: str = "default_user") -> list[dict]:
        latest = await repo.get_latest_received(user_id)
        emails = await self.fetch_new_emails(since=latest)
        results = []

        for email_data in emails:
            existing = await repo.get_by_message_id(email_data["message_id"])
            if existing:
                continue

            classification, reason = await self.classify_email(
                email_data["from_address"],
                email_data["subject"],
                email_data["body_text"],
            )
            email_data["classification"] = classification

            body_len = len(email_data.get("body_text", "") or "")
            if body_len > 500:
                summary = await self.summarize_email(
                    email_data["from_address"],
                    email_data["subject"],
                    email_data["body_text"],
                )
                email_data["summary"] = summary

            email_data["user_id"] = user_id
            created = await repo.create(**email_data)
            results.append({
                "id": created.id,
                "from_address": created.from_address,
                "from_name": created.from_name,
                "subject": created.subject,
                "classification": classification,
                "summary": created.summary,
                "received_at": created.received_at.isoformat() if created.received_at else None,
            })

        if results:
            logger.info("emails_fetched", count=len(results))
        return results
