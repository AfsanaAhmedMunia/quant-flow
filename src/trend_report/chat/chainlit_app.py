"""Chainlit chat application with XSS prevention.

This module provides a secure Chainlit chat interface with XSS sanitization
for user inputs, messages, and file uploads.
"""

import chainlit as cl

from src.utils.xss_prevention import (
    is_safe_url,
    sanitize_filename,
    sanitize_html,
    sanitize_message,
    sanitize_username,
)


@cl.on_chat_start
async def on_chat_start():
    """Initialize chat session with security measures."""
    # Get user info and sanitize
    user = cl.user_session.get("user")
    if user:
        username = sanitize_username(user.get("username", "Anonymous"))
        user["username"] = username

    await cl.Message(
        content="Welcome to the Quant Flow assistant! How can I help you today?",
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """Handle incoming messages with XSS sanitization.

    Args:
        message: Incoming message from user
    """
    # Sanitize message content to prevent XSS
    sanitized_content = sanitize_message(message.content)

    # Log original vs sanitized for security monitoring
    if sanitized_content != message.content:
        print(
            f"[SECURITY] Sanitized message from {message.author}: "
            f"original length={len(message.content)}, "
            f"sanitized length={len(sanitized_content)}"
        )

    # Process attachments if any
    if message.elements:
        for element in message.elements:
            # Sanitize filenames to prevent path traversal
            if hasattr(element, "name"):
                original_name = element.name
                element.name = sanitize_filename(original_name)
                if element.name != original_name:
                    print(f"[SECURITY] Sanitized filename: " f"{original_name} -> {element.name}")

            # Check URLs if present
            if hasattr(element, "url") and element.url and not is_safe_url(element.url):
                await cl.Message(
                    content="⚠️ Unsafe URL detected and blocked for security reasons."
                ).send()
                return

    # Process the sanitized message
    # TODO: Add actual agent/LLM processing here
    response_content = f"You said: {sanitized_content}"

    # Send response (HTML content should also be sanitized)
    await cl.Message(content=sanitize_html(response_content)).send()


@cl.on_settings_update
async def on_settings_update(settings: dict):
    """Handle settings updates with input sanitization.

    Args:
        settings: User settings dictionary
    """
    # Sanitize all string settings values
    sanitized_settings = {}
    for key, value in settings.items():
        if isinstance(value, str):
            sanitized_settings[key] = sanitize_message(value)
        else:
            sanitized_settings[key] = value

    cl.user_session.set("settings", sanitized_settings)


@cl.password_auth_callback
def auth_callback(username: str, password: str) -> cl.User | None:
    """Authenticate user with sanitized inputs.

    Args:
        username: Username to authenticate
        password: Password (not sanitized for auth, but username is)

    Returns:
        User object if authenticated, None otherwise
    """
    # Sanitize username before processing
    safe_username = sanitize_username(username)

    # TODO: Add actual authentication logic
    # For now, just demonstrate sanitization
    if safe_username and password:
        return cl.User(identifier=safe_username, metadata={"username": safe_username})

    return None
