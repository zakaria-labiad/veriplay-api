from app.i18n.locale import get_locale_from_headers, get_text_direction, normalize_locale
from app.i18n.translator import translate, translate_validation_error


def test_normalize_locale_defaults_to_french() -> None:
    assert normalize_locale(None) == "fr"
    assert normalize_locale("es") == "fr"


def test_normalize_locale_accepts_supported_language_headers() -> None:
    assert normalize_locale("en-US,en;q=0.9") == "en"
    assert normalize_locale("fr-CA") == "fr"
    assert normalize_locale("ar-MA,ar;q=0.9") == "ar"


def test_get_locale_from_headers_prefers_x_locale() -> None:
    headers = {"X-Locale": "ar", "Accept-Language": "en-US,en;q=0.9"}

    assert get_locale_from_headers(headers) == "ar"
    assert get_text_direction("ar") == "rtl"


def test_get_locale_from_headers_ignores_invalid_x_locale() -> None:
    headers = {"X-Locale": "es", "Accept-Language": "en-US,en;q=0.9"}

    assert get_locale_from_headers(headers) == "en"


def test_translate_returns_french_message_for_known_api_error() -> None:
    assert translate("Invalid email or password", "fr") == "E-mail ou mot de passe invalide"


def test_translate_keeps_english_message_for_english_locale() -> None:
    assert translate("Invalid email or password", "en") == "Invalid email or password"


def test_translate_supports_nested_keys_and_arabic_locale() -> None:
    expected = "البريد الإلكتروني أو كلمة المرور غير صحيحة"

    assert translate("auth.errors.invalid_credentials", "ar") == expected


def test_translate_supports_analytics_date_range_errors() -> None:
    assert (
        translate("analytics.errors.invalid_date_range", "en")
        == "The start date must be before or equal to the end date"
    )
    assert (
        translate("analytics.errors.invalid_date_range", "fr")
        == "La date de début doit être antérieure ou égale à la date de fin"
    )
    assert translate("analytics.errors.invalid_date_range", "ar").startswith("يجب")


def test_translate_validation_error_localizes_required_field() -> None:
    error = {"type": "missing", "loc": ("body", "email"), "msg": "Field required", "input": {}}

    translated = translate_validation_error(error, "fr")

    assert translated["msg"] == "email est requis"
