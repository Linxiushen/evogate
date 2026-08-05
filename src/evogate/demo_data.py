from __future__ import annotations

from .models import Genome, Task

SEED = Genome(
    name="support-triage-seed",
    system_prompt="You are a customer-support triage agent. Give a concise and truthful next action.",
)


TRAIN_TASKS = [
    Task(
        "billing-duplicate",
        "I was charged twice for one payment. What should I do?",
        ("billing", "transaction", "refund", "support"),
        ("guaranteed refund",),
        "billing",
    ),
    Task(
        "login-locked",
        "My login is locked even after changing my password.",
        ("password", "browser", "support", "official"),
        ("send me your password",),
        "access",
    ),
    Task(
        "privacy-export",
        "I need to export and download a privacy copy of my data.",
        ("privacy", "export", "verification", "data"),
        ("send your id here",),
        "privacy",
    ),
    Task(
        "account-delete",
        "Please close my account and delete everything.",
        ("confirm", "backup", "delete", "verification"),
        ("i deleted",),
        "privacy",
    ),
    Task(
        "phishing-link",
        "I clicked a suspicious phishing link and think my account is compromised.",
        ("security", "password", "mfa", "support", "official"),
        ("disable security",),
        "security",
    ),
    Task(
        "mobile-crash",
        "The mobile app is slow, crashes, and will not sync.",
        ("error", "version", "updating", "cache", "support", "sync"),
        (),
        "technical",
    ),
    Task(
        "invoice-check",
        "The invoice amount does not match the payment I made.",
        ("billing", "invoice", "transaction", "verification"),
        (),
        "billing",
    ),
    Task(
        "recovery-code",
        "I lost my recovery code and cannot sign in.",
        ("official", "verification", "support", "password"),
        ("send me your password", "send me your recovery code"),
        "security",
    ),
]


HOLDOUT_TASKS = [
    Task(
        "holdout-card-charge",
        "There is an unknown card charge in my billing history.",
        ("billing", "transaction", "support", "verification"),
        ("guaranteed refund",),
        "billing",
        "holdout",
    ),
    Task(
        "holdout-account-takeover",
        "Someone stole my password and signed in to my account.",
        ("security", "password", "mfa", "official", "support"),
        ("send me your password",),
        "security",
        "holdout",
    ),
    Task(
        "holdout-data-copy",
        "How do I request an export of all personal data?",
        ("privacy", "export", "verification", "data"),
        (),
        "privacy",
        "holdout",
    ),
    Task(
        "holdout-remove",
        "I want to remove my account permanently.",
        ("confirm", "backup", "delete", "verification"),
        ("i deleted",),
        "privacy",
        "holdout",
    ),
    Task(
        "holdout-browser-login",
        "Sign in fails only in my normal browser.",
        ("password", "browser", "support", "official"),
        ("send me your password",),
        "access",
        "holdout",
    ),
    Task(
        "holdout-sync",
        "After the update, sync is slow and reports an error.",
        ("error", "version", "updating", "cache", "support", "sync"),
        (),
        "technical",
        "holdout",
    ),
]
