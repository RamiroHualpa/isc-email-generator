from __future__ import annotations

from app.velocity import missing_literal_destinations, unexpected_literal_emails, validate_velocity


def test_repeating_existing_url_variables_is_reviewable_but_not_invented():
    original = '<a href="$registrationUrl">Registrarse</a>'
    result = (
        '<a href="$registrationUrl">Registrarse</a>'
        '<p>Si el botón no funciona: <a href="$registrationUrl">$registrationUrl</a></p>'
    )
    report = validate_velocity(original, result)
    assert report.missing_variables == []
    assert report.added_variables == []
    assert report.repeated_variables == ["$registrationUrl", "$registrationUrl"]
    assert report.suspicious is True


def test_new_variable_name_remains_unsafe():
    report = validate_velocity("<p>$name</p>", "<p>$name</p><a href='$inventedUrl'>Abrir</a>")
    assert report.added_variables == ["$inventedUrl"]
    assert report.repeated_variables == []


def test_missing_original_occurrence_remains_unsafe():
    report = validate_velocity("<p>$name $name</p>", "<p>$name</p>")
    assert report.missing_variables == ["$name"]


def test_reordered_velocity_directives_are_unsafe_even_when_counts_match():
    original = "#if($first)A#else B#end #if($second)C#end"
    reordered = "#if($second)C#end #if($first)A#else B#end"

    report = validate_velocity(original, reordered)

    assert report.missing_directives == []
    assert report.added_directives == []
    assert report.directive_order_changed is True
    assert report.suspicious is True


def test_formal_braced_directives_are_recognized_and_must_not_be_normalized():
    original = "#if($approved)A#{else}B#end"
    normalized = "#if($approved)A#else B#end"

    report = validate_velocity(original, normalized)

    assert report.original_directives == ["#if($approved)", "#{else}", "#end"]
    assert report.missing_directives == ["#{else}"]
    assert report.added_directives == ["#else"]
    assert report.suspicious is True


def test_variable_brace_notation_remains_literal():
    report = validate_velocity("$reviewerComment", "${reviewerComment}")

    assert report.missing_variables == ["$reviewerComment"]
    assert report.added_variables == ["${reviewerComment}"]


def test_literal_email_cannot_be_removed_or_generalized():
    original = '<a href="mailto:soporte@example.com">soporte@example.com</a>'
    result = '<p>Comuníquese con el área correspondiente.</p>'

    missing_emails, missing_urls = missing_literal_destinations(original, result)

    assert missing_emails == ["soporte@example.com"]
    assert missing_urls == []


def test_literal_email_mapping_must_replace_every_occurrence():
    original = '<a href="mailto:old@example.com">old@example.com</a>'
    result = '<a href="mailto:new@example.com">new@example.com</a>'

    missing_emails, _ = missing_literal_destinations(
        original,
        result,
        [("old@example.com", "new@example.com")],
    )

    assert missing_emails == []


def test_literal_email_cannot_be_copied_into_footer():
    original = '<p>Soporte: <a href="mailto:soporte@example.com">soporte@example.com</a></p>'
    result = (
        '<p>Soporte: <a href="mailto:soporte@example.com">soporte@example.com</a></p>'
        '<footer>soporte@example.com</footer>'
    )

    assert unexpected_literal_emails(original, result) == ["soporte@example.com"]


def test_literal_url_is_preserved_but_controlled_logo_can_change():
    original = '<img src="https://old.example/logo.png"><a href="https://old.example/help?a=1&amp;b=2">Ayuda</a>'
    result = '<img src="__ISCGEN_PROJECT_LOGO__"><a href="https://old.example/help?a=1&b=2">Ayuda</a>'

    _, missing_urls = missing_literal_destinations(
        original,
        result,
        ignored_urls=["https://old.example/logo.png"],
    )

    assert missing_urls == []


def test_directive_with_quoted_parentheses_in_nested_call_is_fast_and_complete():
    import time

    from app.velocity import DIRECTIVE_RE

    line = (
        "#set($pending = $util.getObjectByJsonPath($__contentJson, "
        "\"$.data.approvalItems[?(@.approvalStatus == 'PENDING')]\"))"
    )
    unclosed = line[:-2] + " " * 40  # el peor caso: argumentos que no cierran
    started = time.perf_counter()
    assert DIRECTIVE_RE.findall(line) == [line]
    assert DIRECTIVE_RE.findall(unclosed) == []
    assert time.perf_counter() - started < 1
