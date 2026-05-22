from check_processing.parser import parse_check_text, parse_micr_text


def test_parse_common_check_fields():
    raw_text = """
    Date 05/21/2026
    Pay to the order of Jane Smith
    One hundred twenty three and 45/100 dollars
    Memo: Invoice 4812
    $123.45
    021000021 1234567890 1042
    """

    result = parse_check_text(raw_text, confidence=91.2)

    assert result.date == "05/21/2026"
    assert result.payee == "Jane Smith"
    assert result.amount_numeric == "123.45"
    assert result.amount_words == "One hundred twenty three and 45/100 dollars"
    assert result.amount_words_numeric == "123.45"
    assert result.amount_consistent is True
    assert result.memo == "Invoice 4812"
    assert result.routing_number == "021000021"
    assert result.account_number == "1234567890"
    assert result.check_number == "1042"
    assert result.confidence == 91.2
    assert result.field_confidence["amount_numeric"] >= 95.0
    assert result.review_recommended_fields == []


def test_extracts_largest_currency_amount():
    raw_text = """
    Check No. 9876
    Pay to Test Vendor
    $12.00
    Total $1,245.67
    """

    result = parse_check_text(raw_text)

    assert result.amount_numeric == "1,245.67"
    assert result.check_number == "9876"


def test_flags_numeric_and_written_amount_mismatch():
    raw_text = """
    PAY EIGHT THOUSAND SEVEN HUNDRED SEVENTEEN DOLLARS FIFTY CENTS
    $717.50
    """

    result = parse_check_text(raw_text)

    assert result.amount_numeric == "717.50"
    assert result.amount_words_numeric == "8717.50"
    assert result.amount_consistent is False
    assert result.field_confidence["amount_numeric"] < 80
    assert "amount_numeric" in result.review_recommended_fields


def test_parse_e13b_micr_text():
    raw_micr = """
    C00124520  C  A061112788AC3299985343C
    """

    routing_number, account_number, check_number = parse_micr_text(raw_micr)

    assert routing_number == "061112788"
    assert account_number == "3299985343"
    assert check_number == "00124520"
