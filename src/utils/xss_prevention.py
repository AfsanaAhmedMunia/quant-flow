"""XSS prevention utilities for sanitizing user input."""

import re

import bleach  # type: ignore[import-untyped]

# Allowed HTML tags for chat messages (very restrictive)
ALLOWED_TAGS = [
    "p",
    "br",
    "strong",
    "em",
    "code",
    "pre",
]

# Allowed HTML attributes
ALLOWED_ATTRIBUTES = {
    "*": ["class"],  # Only class attribute on any tag
}


def sanitize_html(content: str, strip: bool = True) -> str:
    """Sanitize HTML content to prevent XSS attacks.

    Args:
        content: HTML content to sanitize
        strip: If True, strip all disallowed tags. If False, escape them.

    Returns:
        Sanitized HTML content

    Example:
        >>> sanitize_html("<script>alert('XSS')</script>Hello")
        "Hello"
        >>> sanitize_html("<strong>Bold</strong> text")
        "<strong>Bold</strong> text"
    """
    if not content:
        return ""

    # Use bleach to sanitize HTML
    cleaned: str = bleach.clean(
        content,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip=strip,
    )

    return cleaned


def sanitize_message(message: str) -> str:
    """Sanitize a chat message for safe display.

    This is a stricter version that escapes all HTML by default.

    Args:
        message: Chat message content

    Returns:
        Sanitized message with HTML escaped

    Example:
        >>> sanitize_message("<script>alert('XSS')</script>")
        "&lt;script&gt;alert('XSS')&lt;/script&gt;"
    """
    if not message:
        return ""

    # Completely escape HTML - no tags allowed in messages
    escaped: str = bleach.clean(message, tags=[], strip=False)
    return escaped


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename to prevent path traversal and XSS.

    Args:
        filename: Filename to sanitize

    Returns:
        Sanitized filename

    Example:
        >>> sanitize_filename("../../../etc/passwd")
        "etcpasswd"
        >>> sanitize_filename("<script>alert.pdf")
        "scriptalert.pdf"
    """
    if not filename:
        return "untitled"

    # Remove path separators and parent directory references
    filename = filename.replace("../", "").replace("..\\", "")
    filename = filename.replace("/", "").replace("\\", "")

    # Remove special characters that could be dangerous
    # Keep only alphanumeric, dash, underscore, and dot
    filename = re.sub(r"[^\w\-.]", "", filename)

    # If empty after sanitization, return default
    if not filename:
        return "untitled"

    return filename


def sanitize_username(username: str) -> str:
    """Sanitize a username for safe display.

    Args:
        username: Username to sanitize

    Returns:
        Sanitized username

    Example:
        >>> sanitize_username("<script>admin</script>")
        "scriptadminscript"
        >>> sanitize_username("admin' OR '1'='1")
        "admin OR 11"
    """
    if not username:
        return "anonymous"

    # Remove any special characters that could be used for attacks
    # Keep only alphanumeric, dash, and underscore
    username = re.sub(r"[^\w\-]", "", username)

    # Limit length
    username = username[:50]

    # If empty after sanitization, return default
    if not username:
        return "anonymous"

    return username


def is_safe_url(url: str) -> bool:
    """Check if a URL is safe (no javascript: or data: schemes).

    Args:
        url: URL to check

    Returns:
        True if URL is safe, False otherwise

    Example:
        >>> is_safe_url("https://example.com")
        True
        >>> is_safe_url("javascript:alert(1)")
        False
    """
    if not url:
        return False

    url_lower = url.lower().strip()

    # Reject dangerous URL schemes
    dangerous_schemes = [
        "javascript:",
        "data:",
        "vbscript:",
        "file:",
        "about:",
    ]

    return all(not url_lower.startswith(scheme) for scheme in dangerous_schemes)
