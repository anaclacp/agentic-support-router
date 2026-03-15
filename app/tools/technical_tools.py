"""Mock technical support tools — replace with real integrations."""


async def check_service_status(service_name: str) -> dict:
    """Check the current operational status of a service component.

    Args:
        service_name: Name of the service to check.
            One of: ``'api'``, ``'dashboard'``, ``'notifications'``,
            ``'integrations'``, ``'mobile'``.

    Returns:
        A dict with ``status``, ``latency_ms`` and ``message`` fields.
        Returns an error dict if the service name is not recognised.
    """
    services_db: dict[str, dict] = {
        "api": {
            "service": "api",
            "status": "operational",
            "latency_ms": 42,
            "message": "All API endpoints are responding normally.",
            "last_checked": "2026-03-14T10:00:00Z",
        },
        "dashboard": {
            "service": "dashboard",
            "status": "degraded",
            "latency_ms": 1850,
            "message": (
                "Dashboard is experiencing elevated response times. "
                "Engineering team is investigating."
            ),
            "last_checked": "2026-03-14T10:00:00Z",
        },
        "notifications": {
            "service": "notifications",
            "status": "operational",
            "latency_ms": 110,
            "message": "Email and push notifications are being delivered normally.",
            "last_checked": "2026-03-14T10:00:00Z",
        },
        "integrations": {
            "service": "integrations",
            "status": "outage",
            "latency_ms": None,
            "message": (
                "Third-party integration sync is currently unavailable. "
                "Affected integrations: Slack, GitHub, Jira. ETA for resolution: 2 hours."
            ),
            "last_checked": "2026-03-14T10:00:00Z",
        },
        "mobile": {
            "service": "mobile",
            "status": "degraded",
            "latency_ms": 920,
            "message": (
                "iOS and Android apps may experience slow load times. "
                "A fix is being deployed."
            ),
            "last_checked": "2026-03-14T10:00:00Z",
        },
    }
    normalised = service_name.lower().strip()
    if normalised not in services_db:
        return {
            "error": f"Unknown service '{service_name}'. "
            "Valid services: api, dashboard, notifications, integrations, mobile."
        }
    return services_db[normalised]


async def get_known_issues(category: str) -> dict:
    """Retrieve a list of currently known issues for a given category.

    Args:
        category: Issue category to filter by.
            Examples: ``'integrations'``, ``'performance'``, ``'mobile'``,
            ``'auth'``, ``'notifications'``.

    Returns:
        A dict with an ``issues`` list. Each issue has ``id``, ``title``,
        ``severity``, ``status`` and ``created_at`` fields.
        Returns a dict with an empty list if the category has no known issues.
    """
    issues_db: dict[str, list[dict]] = {
        "integrations": [
            {
                "id": "ISSUE-0412",
                "title": "Slack integration not syncing messages",
                "severity": "high",
                "status": "in_progress",
                "created_at": "2026-03-14T08:30:00Z",
                "affected_users": 340,
            },
            {
                "id": "ISSUE-0409",
                "title": "GitHub webhook delivery failures",
                "severity": "medium",
                "status": "in_progress",
                "created_at": "2026-03-13T15:00:00Z",
                "affected_users": 120,
            },
            {
                "id": "ISSUE-0401",
                "title": "Jira task import duplicating items",
                "severity": "medium",
                "status": "monitoring",
                "created_at": "2026-03-12T09:00:00Z",
                "affected_users": 75,
            },
        ],
        "performance": [
            {
                "id": "ISSUE-0410",
                "title": "Dashboard slow load times in EU region",
                "severity": "high",
                "status": "in_progress",
                "created_at": "2026-03-14T07:45:00Z",
                "affected_users": 890,
            },
            {
                "id": "ISSUE-0405",
                "title": "Search indexing lag on large workspaces",
                "severity": "low",
                "status": "monitoring",
                "created_at": "2026-03-11T12:00:00Z",
                "affected_users": 210,
            },
        ],
        "mobile": [
            {
                "id": "ISSUE-0411",
                "title": "iOS app crashing on task creation (v4.2.1)",
                "severity": "high",
                "status": "in_progress",
                "created_at": "2026-03-14T09:00:00Z",
                "affected_users": 560,
            },
            {
                "id": "ISSUE-0407",
                "title": "Android push notifications delayed",
                "severity": "medium",
                "status": "resolved",
                "created_at": "2026-03-10T10:00:00Z",
                "affected_users": 0,
            },
        ],
        "auth": [
            {
                "id": "ISSUE-0403",
                "title": "SSO SAML login failing for certain IdP configurations",
                "severity": "high",
                "status": "monitoring",
                "created_at": "2026-03-12T14:00:00Z",
                "affected_users": 45,
            },
        ],
        "notifications": [
            {
                "id": "ISSUE-0406",
                "title": "Email digest not sending on weekends",
                "severity": "low",
                "status": "resolved",
                "created_at": "2026-03-09T08:00:00Z",
                "affected_users": 0,
            },
        ],
    }
    normalised = category.lower().strip()
    issues = issues_db.get(normalised, [])
    return {
        "category": category,
        "total": len(issues),
        "issues": issues,
    }


async def get_error_details(error_code: str) -> dict:
    """Look up details and resolution steps for a specific error code.

    Args:
        error_code: The error code to look up, e.g. ``'ERR_SYNC_001'``.

    Returns:
        A dict with ``code``, ``title``, ``description``, ``severity`` and
        ``resolution_steps`` fields.
        Returns an error dict if the code is not recognised.
    """
    errors_db: dict[str, dict] = {
        "ERR_SYNC_001": {
            "code": "ERR_SYNC_001",
            "title": "Integration sync failed",
            "description": (
                "The synchronisation between the product and the connected third-party "
                "service failed. This is typically caused by an expired OAuth token "
                "or a temporary outage on the integration provider's side."
            ),
            "severity": "high",
            "resolution_steps": [
                "Go to Settings > Integrations and disconnect the affected integration.",
                "Reconnect the integration and re-authorise with your provider credentials.",
                "If the issue persists, check the integration provider's status page.",
                "Contact support if the problem continues after re-authorisation.",
            ],
        },
        "ERR_AUTH_403": {
            "code": "ERR_AUTH_403",
            "title": "Access forbidden",
            "description": (
                "The user does not have permission to access the requested resource. "
                "This can occur when workspace roles change or when accessing a "
                "resource that belongs to a different workspace."
            ),
            "severity": "medium",
            "resolution_steps": [
                "Verify that your account has the required role (Admin or Member) for the resource.",
                "Ask a workspace Admin to review and update your permissions.",
                "Ensure you are logged into the correct workspace.",
                "Log out and log back in to refresh your session token.",
            ],
        },
        "ERR_IMPORT_005": {
            "code": "ERR_IMPORT_005",
            "title": "CSV import validation failed",
            "description": (
                "The uploaded CSV file contains formatting errors that prevented "
                "successful import. Common causes include missing required columns, "
                "incorrect date formats or file encoding issues."
            ),
            "severity": "low",
            "resolution_steps": [
                "Download the CSV import template from Settings > Import.",
                "Ensure all required columns (Title, Status, Assignee) are present.",
                "Use ISO 8601 date format (YYYY-MM-DD) for all date fields.",
                "Save the file with UTF-8 encoding before uploading.",
            ],
        },
        "ERR_NOTIF_010": {
            "code": "ERR_NOTIF_010",
            "title": "Email notification delivery failure",
            "description": (
                "One or more email notifications could not be delivered. "
                "This may be caused by an invalid email address, a full mailbox, "
                "or the recipient's server blocking automated emails."
            ),
            "severity": "low",
            "resolution_steps": [
                "Verify the email address in your profile settings.",
                "Check your spam/junk folder for emails from the product.",
                "Add noreply@yourproduct.com to your email whitelist.",
                "Contact your IT team if your organisation blocks automated emails.",
            ],
        },
        "ERR_WEBHOOK_007": {
            "code": "ERR_WEBHOOK_007",
            "title": "Webhook endpoint unreachable",
            "description": (
                "The product was unable to deliver a webhook event to the configured "
                "endpoint. The endpoint returned a non-2xx status code or timed out."
            ),
            "severity": "medium",
            "resolution_steps": [
                "Check that your webhook endpoint URL is correct and publicly accessible.",
                "Ensure your server responds with a 2xx status code within 10 seconds.",
                "Review the webhook delivery logs in Settings > Webhooks.",
                "Use the 'Test Webhook' button to send a test payload and debug the response.",
            ],
        },
        "ERR_EXPORT_003": {
            "code": "ERR_EXPORT_003",
            "title": "Data export timed out",
            "description": (
                "The data export job exceeded the maximum allowed processing time. "
                "This typically affects workspaces with a large number of tasks or attachments."
            ),
            "severity": "medium",
            "resolution_steps": [
                "Try exporting a smaller date range or fewer projects at a time.",
                "Schedule the export during off-peak hours (between 02:00–06:00 UTC).",
                "Contact support to request a full data export for large workspaces.",
            ],
        },
    }
    normalised = error_code.upper().strip()
    if normalised not in errors_db:
        return {
            "error": f"Unknown error code '{error_code}'. "
            "Please double-check the code displayed in the application."
        }
    return errors_db[normalised]
