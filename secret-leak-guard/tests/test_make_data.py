from ml.make_data import extract_variable_name


def test_extract_variable_name_python():
    text = 'api_key = "placeholder_value"'
    start = text.index("placeholder_value")
    assert extract_variable_name(text, start) == "api_key"


def test_extract_variable_name_json():
    text = '{"client_secret": "placeholder_value"}'
    start = text.index("placeholder_value")
    assert extract_variable_name(text, start) == "client_secret"


def test_extract_variable_name_yaml():
    text = 'auth_token: placeholder_value'
    start = text.index("placeholder_value")
    assert extract_variable_name(text, start) == "auth_token"


def test_extract_variable_name_env():
    text = 'DATABASE_PASSWORD=placeholder_value'
    start = text.index("placeholder_value")
    assert extract_variable_name(text, start) == "DATABASE_PASSWORD"


def test_extract_variable_name_unknown():
    text = 'Bearer placeholder_value'
    start = text.index("placeholder_value")
    assert extract_variable_name(text, start) == "UNKNOWN"
