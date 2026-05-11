# RFC-016: Email Integration Strategy

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 4

---

## Summary

This RFC defines the strategy for email integration: how the system connects to email providers, classifies incoming messages, summarizes content, and alerts the user to urgent communications.

---

## Motivation

Email is the most universal communication channel. A true digital companion should:
1. Know when important emails arrive
2. Summarize long threads without the user opening them
3. Alert immediately for urgent messages
4. Connect emails to people, tasks, and calendar events in memory
5. Respect privacy — read, but never send without explicit permission

---

## Design

### Provider Strategy

```
                    ┌──────────────────────┐
                    │  Email Service       │
                    │  (unified interface) │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │   Provider Router    │
                    └──┬───────────────┬───┘
                       │               │
              ┌────────▼──────┐ ┌──────▼───────┐
              │ GmailProvider │ │ IMAPProvider │
              │ (OAuth2 API)  │ │ (Universal)  │
              └───────────────┘ └──────────────┘
```

**Gmail API** is preferred because:
- Better structured data (labels, threads)
- Push notifications possible (future)
- OAuth2 is more secure than storing passwords
- Higher rate limits

**IMAP** is the fallback for non-Gmail accounts (Outlook, Yahoo, corporate).

### Read-Only by Default

**Phase 4 scope:** The companion can **read** emails but **cannot send or delete** them.

- OAuth scopes: `gmail.readonly` (not `gmail.send`)
- IMAP: login and fetch only
- This is a deliberate trust-building step
- Sending capability may be added in a future phase with explicit user opt-in

### Classification Pipeline

```
New email detected
    │
    ├──► Quick filter (sender rules, known contacts)
    │    ├── Known important sender → urgent
    │    ├── Known newsletter sender → newsletter
    │    └── Unknown → needs LLM classification
    │
    ├──► LLM Classification (for non-obvious emails)
    │    ├── Category: urgent/important/normal/newsletter/spam
    │    ├── Summary: 1-2 sentences
    │    ├── Action required: yes/no
    │    └── Related entities: people, tasks, dates
    │
    ├──► Cross-reference with memory
    │    ├── Is sender a known contact? → enrich notification
    │    ├── Is this related to an active task? → link them
    │    └── Does it mention a calendar event? → link it
    │
    └──► Dispatch notification based on classification
         ├── urgent → Toast + WebSocket + chat injection
         ├── important → WebSocket + next briefing
         ├── normal → WebSocket only
         └── newsletter/spam → silent (log only)
```

### Cost Optimization

LLM classification costs tokens. Optimize by:

1. **Skip known patterns:** Newsletters, auto-replies, no-reply addresses
2. **Use snippet first:** Gmail provides a 100-char snippet — often enough to classify
3. **Batch classify:** Process 5 emails in one LLM call
4. **Use cheapest model:** GPT-4o-mini or Claude Haiku for classification

```python
SKIP_CLASSIFICATION = [
    lambda e: "unsubscribe" in e.body.lower(),    # Newsletter
    lambda e: e.sender.startswith("noreply@"),     # Auto-generated
    lambda e: "mailer-daemon" in e.sender.lower(), # Bounce
    lambda e: e.subject.startswith("Re: Re: Re:"), # Deep thread
]
```

### Privacy Safeguards

| Safeguard | Implementation |
|---|---|
| Body not stored in full | Only snippet (100 chars) + summary cached |
| Emails never forwarded | Read-only scope |
| Classification results cached locally | SQLite email_cache table |
| Tokens stored encrypted | Fernet encryption |
| User can disconnect anytime | One-click disconnect + token revocation |
| No email content in logs | Sanitized logging |

---

## Decision

Use **Gmail API (OAuth2, readonly)** as primary provider with **IMAP fallback** for non-Gmail. Classify emails using LLM with cost optimization (skip known patterns, use cheapest model, batch processing). Store only snippets and summaries — never full email bodies. Read-only in Phase 4; sending is a future phase.
