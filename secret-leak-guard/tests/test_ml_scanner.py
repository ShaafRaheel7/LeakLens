from ml.features import CONTEXT_WINDOW, build_candidate, normalize_file_extension
from scanner.scanner import extract_secrets, scan_repository


def test_normalize_env_extensions():
    assert normalize_file_extension(".env") == ".env"
    assert normalize_file_extension(".env.local") == ".env"
    assert normalize_file_extension("/tmp/.env.production") == ".env"
    assert normalize_file_extension("config.py") == ".py"
    assert normalize_file_extension("py") == ".py"


def test_extract_secrets_uses_shared_context_window(tmp_path):
    prefix = "x" * 120 + "\n"
    suffix = "\n" + "y" * 120
    target_line = 'api_key = "DEMO_SECRET_123456789"'
    content = prefix + target_line + suffix

    py_file = tmp_path / "config.py"
    py_file.write_text(content, encoding="utf-8")

    findings = extract_secrets(str(py_file))
    assert len(findings) == 1

    finding = findings[0]
    start = content.index("DEMO_SECRET_123456789")
    end = start + len("DEMO_SECRET_123456789")
    expected = build_candidate(
        content,
        start,
        end,
        str(py_file),
        variable_name="api_key",
    )

    assert finding["value"] == expected["value"]
    assert finding["variable_name"] == expected["variable_name"]
    assert finding["file_extension"] == ".py"
    assert finding["context"] == expected["context"]
    assert len(finding["context"]) <= len("DEMO_SECRET_123456789") + 2 * CONTEXT_WINDOW
    assert finding["line"] == 2


def test_scan_repository_scans_env_and_env_variants(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text('API_KEY="sk-1234567890abcdefghijklmnop"\n', encoding="utf-8")

    env_local = tmp_path / ".env.local"
    env_local.write_text('DATABASE_PASSWORD="MySuperSecretPassword123!"\n', encoding="utf-8")

    ignored_txt = tmp_path / "notes.txt"
    ignored_txt.write_text('API_KEY="sk-1234567890abcdefghijklmnop"\n', encoding="utf-8")

    findings = scan_repository(str(tmp_path))
    files_found = {f["file"] for f in findings}

    assert str(env_file) in files_found
    assert str(env_local) in files_found
    assert str(ignored_txt) not in files_found
    assert all(f["file_extension"] == ".env" for f in findings)
