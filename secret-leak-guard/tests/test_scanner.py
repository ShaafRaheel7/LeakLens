
from guard.scanner import (
    calculate_entropy,
    mask_secret,
    is_placeholder,
    scan_line
)

def test_entropy():
    assert calculate_entropy("aaaaaa") == 0.0

def test_mask_secret():
    result = mask_secret("abcdefghijk")

    assert result == "abc*****ijk"

def test_placeholder():
    assert is_placeholder("changeme")

def test_detect_api_key():
    code = 'API_KEY = "DEMO_SECRET_123456789"'

    results = scan_line(code, 1, "config.py")

    assert len(results) > 0
    assert results[0]["line"] == 1

def test_ignore_placeholder():
    code = 'API_KEY = "changeme"'

    results = scan_line(code, 1, "config.py")

    assert len(results) == 0

def test_detect_javascript_secret():
    code = 'const API_SECRET = "DEMO_SECRET_123456789";'

    results = scan_line(code, 5, "config.js")

    assert len(results) > 0