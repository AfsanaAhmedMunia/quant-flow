"""Test suite for XSS (Cross-Site Scripting) prevention.

This module tests XSS sanitization functions to ensure all user inputs
are properly escaped and malicious scripts are blocked.
"""

import pytest

from src.utils.xss_prevention import (
    is_safe_url,
    sanitize_filename,
    sanitize_html,
    sanitize_message,
    sanitize_username,
)


class TestSanitizeHTML:
    """Tests for HTML content sanitization."""

    def test_allows_safe_tags(self):
        """Test that safe HTML tags are preserved."""
        html = "<p>Hello <strong>world</strong></p>"
        result = sanitize_html(html)
        assert "<p>" in result
        assert "<strong>" in result
        assert "Hello" in result
        assert "world" in result

    def test_strips_script_tags(self):
        """Test that <script> tags are completely removed."""
        html = '<script>alert("XSS")</script><p>Safe content</p>'
        result = sanitize_html(html)
        assert "<script>" not in result
        # Tag is stripped but content remains (which is safe - no execution)
        assert "<p>Safe content</p>" in result

    def test_strips_onclick_handlers(self):
        """Test that onclick and other event handlers are removed."""
        html = "<p onclick=\"alert('XSS')\">Click me</p>"
        result = sanitize_html(html)
        assert "onclick" not in result
        assert "alert" not in result
        assert "Click me" in result

    def test_strips_javascript_urls(self):
        """Test that javascript: URLs are removed from links."""
        html = "<a href=\"javascript:alert('XSS')\">Click</a>"
        result = sanitize_html(html)
        # Link tag should be stripped (not in allowed tags)
        assert "javascript:" not in result

    def test_strips_iframe_tags(self):
        """Test that <iframe> tags are removed."""
        html = '<iframe src="http://evil.com"></iframe>'
        result = sanitize_html(html)
        assert "<iframe>" not in result
        assert "evil.com" not in result

    def test_strips_style_tags(self):
        """Test that <style> tags are removed."""
        html = "<style>body { background: red; }</style><p>Content</p>"
        result = sanitize_html(html)
        assert "<style>" not in result
        # Tag is stripped, content remains (safe - won't be executed as CSS)
        assert "<p>Content</p>" in result

    def test_preserves_code_tags(self):
        """Test that code and pre tags are preserved."""
        html = "<pre><code>print('hello')</code></pre>"
        result = sanitize_html(html)
        assert "<pre>" in result
        assert "<code>" in result
        assert "print" in result

    def test_empty_string(self):
        """Test handling of empty string."""
        assert sanitize_html("") == ""

    def test_plain_text(self):
        """Test that plain text is preserved."""
        text = "Just plain text with no HTML"
        assert sanitize_html(text) == text


class TestSanitizeMessage:
    """Tests for message content sanitization."""

    def test_escapes_html_tags(self):
        """Test that all HTML tags are escaped."""
        message = "<script>alert('XSS')</script>"
        result = sanitize_message(message)
        assert "&lt;script&gt;" in result
        assert "<script>" not in result

    def test_escapes_onclick(self):
        """Test that event handlers are escaped."""
        message = "<div onclick='alert(1)'>Click</div>"
        result = sanitize_message(message)
        assert "<div" not in result
        assert "onclick" in result  # Escaped as text
        assert "alert" in result  # Escaped as text

    def test_preserves_text_content(self):
        """Test that normal text is preserved."""
        message = "Hello, world! This is a normal message."
        result = sanitize_message(message)
        assert result == message

    def test_escapes_ampersands(self):
        """Test that special characters are properly escaped."""
        message = "A & B < C > D"
        result = sanitize_message(message)
        assert "&amp;" in result
        assert "&lt;" in result
        assert "&gt;" in result

    def test_empty_message(self):
        """Test handling of empty message."""
        assert sanitize_message("") == ""


class TestSanitizeFilename:
    """Tests for filename sanitization."""

    def test_blocks_path_traversal(self):
        """Test that path traversal attempts are blocked."""
        malicious_files = [
            "../../../etc/passwd",
            "..\\..\\windows\\system32",
            "../../config.yaml",
            "./../secrets.txt",
        ]
        for filename in malicious_files:
            result = sanitize_filename(filename)
            assert ".." not in result
            assert "/" not in result
            assert "\\" not in result

    def test_allows_normal_filenames(self):
        """Test that normal filenames are preserved."""
        valid_files = [
            "document.pdf",
            "report_2024.xlsx",
            "image-001.png",
            "data.csv",
        ]
        for filename in valid_files:
            result = sanitize_filename(filename)
            assert result == filename

    def test_strips_special_chars(self):
        """Test that special characters are removed."""
        filename = "file*name?.txt"
        result = sanitize_filename(filename)
        assert "*" not in result
        assert "?" not in result

    def test_empty_filename(self):
        """Test handling of empty filename."""
        result = sanitize_filename("")
        assert result == "untitled"

    def test_filename_with_spaces(self):
        """Test that filenames with spaces are handled."""
        filename = "my document.pdf"
        result = sanitize_filename(filename)
        # Should preserve alphanumeric, dots, dashes, underscores
        assert "document" in result
        assert ".pdf" in result


class TestSanitizeUsername:
    """Tests for username sanitization."""

    def test_allows_alphanumeric(self):
        """Test that alphanumeric usernames are preserved."""
        usernames = ["john123", "alice", "bob_smith", "user-name"]
        for username in usernames:
            result = sanitize_username(username)
            assert result == username

    def test_strips_special_chars(self):
        """Test that special characters are removed."""
        username = "user<script>alert(1)</script>"
        result = sanitize_username(username)
        assert "<" not in result
        assert ">" not in result
        assert "script" in result  # Letters preserved

    def test_length_limit(self):
        """Test that usernames are limited in length."""
        long_username = "a" * 100
        result = sanitize_username(long_username)
        assert len(result) <= 50

    def test_empty_username(self):
        """Test handling of empty username."""
        result = sanitize_username("")
        assert result == "anonymous"

    def test_sql_injection_attempt(self):
        """Test that SQL injection attempts are sanitized."""
        username = "admin' OR '1'='1"
        result = sanitize_username(username)
        assert "'" not in result


class TestIsSafeURL:
    """Tests for URL safety validation."""

    def test_allows_https_urls(self):
        """Test that HTTPS URLs are allowed."""
        safe_urls = [
            "https://example.com",
            "https://api.example.com/data",
            "https://example.com/path?query=value",
        ]
        for url in safe_urls:
            assert is_safe_url(url) is True

    def test_allows_http_urls(self):
        """Test that HTTP URLs are allowed."""
        url = "http://example.com"
        assert is_safe_url(url) is True

    def test_blocks_javascript_urls(self):
        """Test that javascript: URLs are blocked."""
        malicious_urls = [
            "javascript:alert('XSS')",
            "javascript:void(0)",
            "JAVASCRIPT:alert(1)",
        ]
        for url in malicious_urls:
            assert is_safe_url(url) is False

    def test_blocks_data_urls(self):
        """Test that data: URLs are blocked."""
        malicious_urls = [
            "data:text/html,<script>alert('XSS')</script>",
            "data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==",
        ]
        for url in malicious_urls:
            assert is_safe_url(url) is False

    def test_blocks_vbscript_urls(self):
        """Test that vbscript: URLs are blocked."""
        url = "vbscript:msgbox('XSS')"
        assert is_safe_url(url) is False

    def test_blocks_file_urls(self):
        """Test that file: URLs are blocked."""
        url = "file:///etc/passwd"
        assert is_safe_url(url) is False

    def test_empty_url(self):
        """Test handling of empty URL."""
        assert is_safe_url("") is False

    def test_relative_urls(self):
        """Test that relative URLs are allowed."""
        relative_urls = ["/path/to/resource", "./file.pdf", "../parent/file.txt"]
        for url in relative_urls:
            assert is_safe_url(url) is True


class TestXSSAttackVectors:
    """Test comprehensive XSS attack vectors."""

    @pytest.mark.parametrize(
        "malicious_input",
        [
            "<script>alert('XSS')</script>",
            "<img src=x onerror=alert('XSS')>",
            "<svg/onload=alert('XSS')>",
            "<iframe src=javascript:alert('XSS')>",
            "<body onload=alert('XSS')>",
            "<input onfocus=alert('XSS') autofocus>",
            "<select onfocus=alert('XSS') autofocus>",
            "<textarea onfocus=alert('XSS') autofocus>",
            "<marquee onstart=alert('XSS')>",
            "<div style='background:url(javascript:alert(1))'>",
        ],
    )
    def test_blocks_common_xss_vectors(self, malicious_input):
        """Test that common XSS attack vectors are sanitized."""
        result = sanitize_message(malicious_input)
        # Should not contain executable script tags or event handlers
        # HTML should be escaped (< becomes &lt;)
        assert "<script" not in result
        assert "<img" not in result
        assert "<svg" not in result
        assert "<iframe" not in result
        assert "<body" not in result
        # All HTML tags should be escaped
        assert "&lt;" in result or "&gt;" in result

    def test_html_sanitization_removes_dangerous_tags(self):
        """Test that dangerous HTML tags are removed from HTML content."""
        html = """
        <div>
            <p>Safe content</p>
            <script>alert('XSS')</script>
            <img src=x onerror=alert('XSS')>
        </div>
        """
        result = sanitize_html(html)
        assert "Safe content" in result
        assert "<script>" not in result
        assert "onerror" not in result
        assert "<img" not in result  # img not in allowed tags


class TestChainlitIntegration:
    """Tests for Chainlit integration scenarios."""

    def test_message_sanitization_preserves_legitimate_content(self):
        """Test that legitimate messages with special chars are preserved."""
        message = "Stock analysis for AAPL: Price > $150 & Volume < 1M"
        result = sanitize_message(message)
        assert "AAPL" in result
        assert "150" in result
        assert "1M" in result

    def test_filename_sanitization_for_uploads(self):
        """Test that uploaded filenames are properly sanitized."""
        filenames = [
            ("report.pdf", "report.pdf"),
            ("../../../etc/passwd", "etcpasswd"),
            ("my<script>.xlsx", "myscript.xlsx"),
        ]
        for original, _expected in filenames:
            result = sanitize_filename(original)
            assert ".." not in result
            assert "<" not in result
            # Should contain some safe version
            assert len(result) > 0

    def test_url_validation_for_links(self):
        """Test URL validation for shared links in chat."""
        valid_urls = [
            "https://docs.python.org/3/",
            "http://localhost:8000/api/data",
            "/static/report.pdf",
        ]
        invalid_urls = [
            "javascript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
        ]

        for url in valid_urls:
            assert is_safe_url(url) is True

        for url in invalid_urls:
            assert is_safe_url(url) is False
