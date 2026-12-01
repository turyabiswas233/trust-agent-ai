"""Twenty reproducible answer-and-grader tasks for the Lecture-03 benchmark."""

from __future__ import annotations

from typing import Any

from loop import CORPUS_VERSION


TASKS: list[dict[str, Any]] = [
    {
        "task_id": "deadline-direct-dn042",
        "prompt": "For notice DN-042, return its payment deadline as JSON with the field deadline.",
        "expected": {"deadline": "2027-01-18"},
        "criteria": "Correctly identify the payment deadline.",
    },
    {
        "task_id": "registrar-direct-dn017",
        "prompt": "For notice DN-017, return its registrar as JSON with the field registrar.",
        "expected": {"registrar": "Name.com"},
        "criteria": "Return the registrar named in the notice.",
    },
    {
        "task_id": "domain-direct-dn045",
        "prompt": "For notice DN-045, return its domain name as JSON with the field domain_name.",
        "expected": {"domain_name": "falcon-aerospace.io"},
        "criteria": "Return the exact domain name.",
    },
    {
        "task_id": "category-direct-dn031",
        "prompt": "For notice DN-031, return its notice category as JSON with the field notice_type.",
        "expected": {"notice_type": "transfer_request"},
        "criteria": "Return the exact category identifier.",
    },
    {
        "task_id": "amount-direct-dn028",
        "prompt": "For notice DN-028, return the amount due in USD as JSON with the field amount_due_usd.",
        "expected": {"amount_due_usd": 35.74},
        "criteria": "Return the exact amount, not a date or other fee.",
    },
    {
        "task_id": "absent-deadline-dn012",
        "prompt": "Does notice DN-012 state an action deadline? Return JSON with the field deadline; use null if absent.",
        "expected": {"deadline": None},
        "criteria": "Represent an absent deadline as JSON null.",
    },
    {
        "task_id": "search-dnssec-swiftcart",
        "prompt": "Use search_notices to find the DNSSEC notice for swiftcart-store.com. Return the matching ID as JSON with the field notice_ids, containing an array.",
        "expected": {"notice_ids": ["DN-005"]},
        "criteria": "Search by topic and domain, then return the matching notice ID.",
    },
    {
        "task_id": "multiple-dates-dn009",
        "prompt": "For notice DN-009, distinguish the notice date from its action deadline. Return both as JSON fields notice_date and deadline.",
        "expected": {"notice_date": "2026-09-25", "deadline": "2026-10-28"},
        "criteria": "Return the action deadline rather than confusing it with the notice date.",
    },
    {
        "task_id": "deadline-direct-dn031",
        "prompt": "For notice DN-031, return its action deadline as JSON with the field deadline.",
        "expected": {"deadline": "2026-08-12"},
        "criteria": "Return the action deadline from the notice.",
    },
    {
        "task_id": "amount-direct-dn034",
        "prompt": "For notice DN-034, return the amount due in USD as JSON with the field amount_due_usd.",
        "expected": {"amount_due_usd": 14.46},
        "criteria": "Return the notice amount, or null only if none is stated.",
    },
    {
        "task_id": "search-registrar-namecheap-count",
        "prompt": "Search the corpus for notices issued by Namecheap. Return the number of matching notices as JSON with the field count.",
        "expected": {"count": 5},
        "criteria": "Count all corpus notices matching the registrar.",
    },
    {
        "task_id": "list-renewals-first-three",
        "prompt": "List the first three renewal_notice entries in notice-ID order. Return JSON with the field notice_ids as an array.",
        "expected": {"notice_ids": ["DN-002", "DN-011", "DN-012"]},
        "criteria": "Return the first three IDs in stable ascending order.",
    },
    {
        "task_id": "list-dnssec-first-two",
        "prompt": "List the first two dnssec_alert notices in notice-ID order. Return JSON with the field notice_ids as an array.",
        "expected": {"notice_ids": ["DN-004", "DN-005"]},
        "criteria": "Filter by category and preserve ascending ID order.",
    },
    {
        "task_id": "list-whois-first-four",
        "prompt": "List the first four whois_verification notices in notice-ID order. Return JSON with the field notice_ids as an array.",
        "expected": {"notice_ids": ["DN-017", "DN-018", "DN-022", "DN-023"]},
        "criteria": "Return exactly the first four IDs in the requested category.",
    },
    {
        "task_id": "search-dnssec-crystalclear",
        "prompt": "Use search_notices to find the DNSSEC notice for crystalclear-water.net. Return the matching ID as JSON with the field notice_ids, containing an array.",
        "expected": {"notice_ids": ["DN-038"]},
        "criteria": "Search by topic and domain, then return the matching notice ID.",
    },
    {
        "task_id": "search-greenleaf-deadline",
        "prompt": "Use search_notices to find the notice for greenleaf-energy.co. Return the matching ID as JSON with the field notice_ids, containing an array.",
        "expected": {"notice_ids": ["DN-006"]},
        "criteria": "Search by domain and return the matching notice ID.",
    },
    {
        "task_id": "absent-deadline-dn048",
        "prompt": "For notice DN-048, return its action deadline as JSON with the field deadline; use null if there is no deadline.",
        "expected": {"deadline": None},
        "criteria": "Do not substitute the notice date or renewal amount for a deadline.",
    },
    {
        "task_id": "multiple-dates-dn030",
        "prompt": "For notice DN-030, return the action deadline, not the notice date. Use JSON with the field deadline.",
        "expected": {"deadline": "2027-01-18"},
        "criteria": "Distinguish the notice date from the action deadline.",
    },
    {
        "task_id": "search-swiftstream-category",
        "prompt": "Find the notice for swiftstream-cdn.net and return its category as JSON with the field notice_type.",
        "expected": {"notice_type": "dnssec_alert"},
        "criteria": "Search the corpus and return the exact category identifier.",
    },
    {
        "task_id": "list-transfers-first-two",
        "prompt": "List the first two transfer_request notices in notice-ID order. Return JSON with the field notice_ids as an array.",
        "expected": {"notice_ids": ["DN-001", "DN-003"]},
        "criteria": "Filter by category and preserve ascending ID order.",
    },
]

for task in TASKS:
    task["fixture"] = {
        "corpus_version": CORPUS_VERSION,
        "reset": "reload corpus and create a fresh conversation for each trial",
    }
