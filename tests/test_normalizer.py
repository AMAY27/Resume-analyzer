from analyzer.parsers.text_normalizer import normalize_text


def test_ligatures_are_replaced():
    assert "Refined" in normalize_text("Reﬁned")
    assert "office" in normalize_text("ofﬁce")


def test_smart_quotes_replaced():
    assert normalize_text("“hello” ‘world’") == '"hello" \'world\''


def test_bullets_normalized():
    assert "• one" in normalize_text("● one")
    assert "• two" in normalize_text("◦ two")


def test_whitespace_collapsed():
    assert normalize_text("a   b\t\tc") == "a b c"
    assert normalize_text("a\n\n\n\nb") == "a\n\nb"


def test_empty():
    assert normalize_text("") == ""
