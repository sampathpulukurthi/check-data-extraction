from __future__ import annotations

import re
from datetime import date as date_cls, datetime, timedelta

from check_processing.models import CheckData


KNOWN_BANKS = [
    # More flexible patterns to handle OCR errors (extra chars, missing letters, joined/split words)
    ("Bank of America", [
        r"bank\s*[a-z]{0,2}\s*of\s*[a-z]{0,2}\s*ameri",  # tolerates OCR garble like "BANK OFC AMERICANA"
        r"bankof\s*america",
        r"\bb\s*of\s*a\b",
    ]),
    ("US Bank", [r"\bu\.?\s*s\.?\s*bank\b", r"\busbank\b", r"u\s*s\s*bancorp"]),
    ("JPMorgan Chase", [r"\bchase\b", r"jpmorgan", r"j\.?p\.?\s*morgan"]),
    ("Wells Fargo", [r"wells\s*[a-z]{0,2}\s*fargo"]),
    ("Citibank", [r"\bciti(?:bank|group)?\b"]),
    ("Capital One", [r"capital\s*one"]),
    ("PNC Bank", [r"\bpnc\b"]),
    ("TD Bank", [r"\btd\s*bank\b"]),
    ("HSBC", [r"\bhsbc\b"]),
    ("Truist", [r"\btruist\b"]),
    ("Regions Bank", [r"regions\s*bank"]),
    ("Fifth Third Bank", [r"fifth\s*third"]),
    ("KeyBank", [r"\bkeybank\b"]),
    ("Citizens Bank", [r"citizens\s*bank"]),
    ("Ally Bank", [r"\bally\s*bank\b"]),
    ("Charles Schwab", [r"charles\s*schwab", r"\bschwab\b"]),
    ("BMO Harris", [r"bmo\s*harris", r"\bbmo\b"]),
]

# Bank name fuzzy matching tokens (lowercase, no spaces).
# Only include tokens >= 10 chars to avoid false positives on short matches.
BANK_FUZZY_TOKENS = [
    ("Bank of America", "bankofamerica"),
    ("Wells Fargo", "wellsfargo"),
    ("Capital One", "capitalone"),
    ("JPMorgan Chase", "jpmorganchase"),
]

# Routing number prefix → bank lookup (FedACH directory subset).
# These are the most common routing numbers per major US bank.
ROUTING_TO_BANK = {
    # Bank of America
    "011000138": "Bank of America", "011900254": "Bank of America",
    "021000322": "Bank of America", "021200339": "Bank of America",
    "026009593": "Bank of America", "051000017": "Bank of America",
    "052001633": "Bank of America", "053000196": "Bank of America",
    "053904483": "Bank of America", "054001204": "Bank of America",
    "061000052": "Bank of America", "061100606": "Bank of America",
    "061112788": "Bank of America", "063000047": "Bank of America",
    "063100277": "Bank of America", "111000025": "Bank of America",
    "111900659": "Bank of America", "121000358": "Bank of America",
    "122000661": "Bank of America", "122101706": "Bank of America",
    "123006800": "Bank of America", "125000024": "Bank of America",
    # JPMorgan Chase
    "021000021": "JPMorgan Chase", "021100361": "JPMorgan Chase",
    "022300173": "JPMorgan Chase", "071000013": "JPMorgan Chase",
    "072000326": "JPMorgan Chase", "074000010": "JPMorgan Chase",
    "083000137": "JPMorgan Chase", "111000614": "JPMorgan Chase",
    "267084131": "JPMorgan Chase", "322271627": "JPMorgan Chase",
    # Wells Fargo
    "121000248": "Wells Fargo", "102000076": "Wells Fargo",
    "104000058": "Wells Fargo", "107002192": "Wells Fargo",
    "121042882": "Wells Fargo", "122105278": "Wells Fargo",
    # US Bank
    "091000022": "US Bank", "091300023": "US Bank", "123000220": "US Bank",
    "081202759": "US Bank", "082000549": "US Bank", "104000029": "US Bank",
    # Citibank
    "021000089": "Citibank", "031100209": "Citibank", "266086554": "Citibank",
    "321171184": "Citibank",
    # Capital One
    "031176110": "Capital One", "051405515": "Capital One",
    "065000090": "Capital One", "056073502": "Capital One",
    # PNC Bank
    "031000053": "PNC Bank", "043000096": "PNC Bank", "054000030": "PNC Bank",
    "071921891": "PNC Bank", "083000108": "PNC Bank", "267084199": "PNC Bank",
    # TD Bank
    "011103093": "TD Bank", "031101266": "TD Bank", "054001725": "TD Bank",
    "067014822": "TD Bank", "211370545": "TD Bank",
    # Truist
    "053101121": "Truist", "061000104": "Truist", "263191387": "Truist",
}

ADDRESS_LINE_PATTERN = re.compile(
    r"\b\d{1,6}\s+[A-Z0-9][A-Z0-9\s\.,#\-]{2,}\b",
    re.IGNORECASE,
)
CITY_STATE_ZIP_PATTERN = re.compile(
    r"\b([A-Z][A-Za-z\.\s]+?)[,\s]+([A-Z]{2})\s+(\d{5}(?:-\d{4})?)\b"
)


DATE_PATTERN = re.compile(
    r"\b(?:date[:\s]*)?("
    r"(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4})|"
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{2,4})"
    r")\b",
    re.IGNORECASE,
)
MONEY_PATTERN = re.compile(r"(?<!\d)\$?\s*(\d{1,3}(?:,\d{3})*|\d+)\.(\d{2})(?!\d)")
ROUTING_PATTERN = re.compile(r"(?:^|\D)(\d{9})(?:\D|$)")
CHECK_NUMBER_PATTERN = re.compile(r"\b(?:check|no\.?|number)\s*[:#]?\s*(\d{3,10})\b", re.IGNORECASE)
PAY_TO_PATTERN = re.compile(
    r"(?:pay\s+to\s+the\s+order\s+of|to\s+the\s+order\s+of|pay\s+to|payee)\s*[:\-]?\s*(.*)",
    re.IGNORECASE,
)
MEMO_PATTERN = re.compile(r"\b(?:memo|for)\s*[:\-]\s*(.+)", re.IGNORECASE)
AMOUNT_WORDS_PATTERN = re.compile(
    r"([a-z][a-z\s-]+?(?:\s+and\s+\d{1,2}/100)?\s+dollars?(?:\s+[a-z\s-]+?\s+cents?)?)",
    re.IGNORECASE,
)


def parse_check_text(raw_text: str, confidence: float | None = None) -> CheckData:
    """Parse OCR text from a bank check into likely fields."""

    lines = _clean_lines(raw_text)
    normalized_text = "\n".join(lines)

    amount_numeric = _extract_amount_numeric(normalized_text)
    amount_source = "ocr" if amount_numeric else None
    date = _first_match(DATE_PATTERN, normalized_text)
    date_iso = _parse_date_iso(date)
    date_validity = _date_validity(date_iso)
    payee = _extract_payee(lines)
    payee_address = _extract_payee_address(lines)
    memo = _extract_memo(lines)
    amount_words = _extract_amount_words(lines)
    amount_words_numeric = _amount_words_to_numeric(amount_words)

    # Phase 1 fallback: if numeric is missing but we have words, derive numeric from words
    if amount_numeric is None and amount_words_numeric:
        amount_numeric = amount_words_numeric
        amount_source = "derived_from_words"

    amount_consistent = _amounts_match(amount_numeric, amount_words_numeric)
    routing_number, account_number, micr_check_number = _extract_micr_numbers(lines)
    check_number = _extract_check_number(normalized_text) or micr_check_number
    bank_name = _extract_bank_name(normalized_text, routing_number=routing_number)
    account_holder_address = _extract_account_holder_address(lines)
    field_confidence = _build_field_confidence(
        confidence=confidence,
        date=date,
        payee=payee,
        payee_address=payee_address,
        amount_numeric=amount_numeric,
        amount_words=amount_words,
        amount_words_numeric=amount_words_numeric,
        amount_consistent=amount_consistent,
        memo=memo,
        routing_number=routing_number,
        account_number=account_number,
        check_number=check_number,
    )

    # Cap derived amount confidence at 75 so it stays flagged for review
    if amount_source == "derived_from_words" and field_confidence.get("amount_numeric") is not None:
        field_confidence["amount_numeric"] = min(field_confidence["amount_numeric"], 75.0)

    return CheckData(
        date=date,
        date_iso=date_iso,
        date_validity=date_validity,
        payee=payee,
        payee_address=payee_address,
        amount_numeric=amount_numeric,
        amount_source=amount_source,
        amount_words=amount_words,
        amount_words_numeric=amount_words_numeric,
        amount_consistent=amount_consistent,
        memo=memo,
        bank_name=bank_name,
        account_holder_address=account_holder_address,
        routing_number=routing_number,
        account_number=account_number,
        check_number=check_number,
        field_confidence=field_confidence,
        review_recommended_fields=review_fields(field_confidence),
        raw_text=raw_text,
        confidence=confidence,
    )


def review_fields(
    field_confidence: dict[str, float | None],
    threshold: float = 80.0,
) -> list[str]:
    """Return field names that should be sent to human review."""

    return [
        field
        for field, score in field_confidence.items()
        if score is None or score < threshold
    ]


def parse_micr_text(micr_text: str | None) -> tuple[str | None, str | None, str | None]:
    """Parse an E13B OCR line into routing, account, and check numbers."""

    if not micr_text:
        return None, None, None

    normalized = re.sub(r"\s+", "", micr_text.upper())

    # Common E13B output from the model on US checks:
    # C<check>C A<routing>A C<account>C
    structured = re.search(
        r"C(?P<check>\d{6,10})C.*?A(?P<routing>\d{9})A.*?C(?P<account>\d{6,14})C",
        normalized,
    )
    if structured:
        return (
            structured.group("routing"),
            structured.group("account"),
            structured.group("check"),
        )

    groups = re.findall(r"\d{6,14}", normalized)
    routing = next((group for group in groups if len(group) == 9), None)
    check_number = groups[0] if groups and 6 <= len(groups[0]) <= 10 else None
    account_number = next(
        (
            group
            for group in groups
            if group != routing and group != check_number and 6 <= len(group) <= 14
        ),
        None,
    )
    return routing, account_number, check_number


def extract_bank_of_america_check_number(region_text: str) -> str | None:
    """Extract the printed check number from the right side of a BoA-style check."""

    for line in _clean_lines(region_text):
        digit_groups = re.findall(r"\d{6,10}", line)
        if digit_groups:
            return digit_groups[0]
    return None


def extract_amount_from_regions(region_texts: dict[str, str]) -> tuple[str | None, str | None]:
    """Extract numeric amount and amount words from targeted OCR regions."""

    amount_numeric = None
    amount_words = None

    # Try to extract numeric amount from box regions
    for region_name, text in region_texts.items():
        if "amount_box" in region_name and text:
            extracted = _extract_amount_numeric(text)
            if extracted:
                amount_numeric = extracted
                break

    # Try to extract amount words from text regions
    for region_name, text in region_texts.items():
        if "amount_words" in region_name and text:
            lines = _clean_lines(text)
            extracted = _extract_amount_words(lines)
            if extracted:
                amount_words = extracted
                break

    return amount_numeric, amount_words


def _build_field_confidence(
    *,
    confidence: float | None,
    date: str | None,
    payee: str | None,
    payee_address: str | None = None,
    amount_numeric: str | None,
    amount_words: str | None,
    amount_words_numeric: str | None,
    amount_consistent: bool | None,
    memo: str | None,
    routing_number: str | None,
    account_number: str | None,
    check_number: str | None,
) -> dict[str, float | None]:
    base = confidence if confidence is not None else 50.0

    amount_numeric_confidence = _score_present(amount_numeric, base, 18)
    amount_words_confidence = _score_present(amount_words, base, 15)
    if amount_consistent is True:
        amount_numeric_confidence = max(amount_numeric_confidence or 0, 95.0)
        amount_words_confidence = max(amount_words_confidence or 0, 92.0)
    elif amount_consistent is False:
        amount_numeric_confidence = min(amount_numeric_confidence or 0, 55.0)
        amount_words_confidence = min(max(amount_words_confidence or 0, 82.0), 88.0)

    return {
        "date": _score_present(date, base, 35, floor=82),
        "payee": _score_present(payee, base, 32, floor=78),
        "payee_address": _score_present(payee_address, base, 25, floor=75),
        "amount_numeric": amount_numeric_confidence,
        "amount_words": amount_words_confidence,
        "amount_words_numeric": _score_present(amount_words_numeric, base, 30, floor=80),
        "memo": _score_optional(memo, base, 12),
        "routing_number": _score_present(routing_number, base, 25),
        "account_number": _score_present(account_number, base, 20),
        "check_number": _score_present(check_number, base, 35, floor=88),
    }


def _score_present(
    value: str | None,
    base: float,
    boost: float,
    *,
    floor: float | None = None,
) -> float | None:
    if value is None:
        return None
    score = min(99.0, round(base + boost, 1))
    if floor is not None:
        score = max(score, floor)
    return score


def _score_optional(value: str | None, base: float, boost: float) -> float | None:
    if value is None:
        return None
    return min(95.0, round(base + boost, 1))


def _clean_lines(raw_text: str) -> list[str]:
    return [re.sub(r"\s+", " ", line).strip() for line in raw_text.splitlines() if line.strip()]


def _first_match(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    return match.group(1).strip() if match else None


def _extract_amount_numeric(text: str) -> str | None:
    matches = MONEY_PATTERN.findall(text)
    if not matches:
        return None

    amounts = []
    for dollars, cents in matches:
        numeric = float(f"{dollars.replace(',', '')}.{cents}")
        amounts.append((numeric, f"{dollars}.{cents}"))

    # The legal amount box is often the largest currency-like value on the check.
    return max(amounts, key=lambda item: item[0])[1]


def _extract_payee(lines: list[str]) -> str | None:
    for index, line in enumerate(lines):
        match = PAY_TO_PATTERN.search(line)
        if match:
            candidate = _trim_field(match.group(1))
            if candidate:
                return candidate
            if index + 1 < len(lines):
                return _trim_field(lines[index + 1])
    return None


def _extract_memo(lines: list[str]) -> str | None:
    for line in lines:
        match = MEMO_PATTERN.search(line)
        if match:
            return _trim_field(match.group(1))
    return None


def _extract_amount_words(lines: list[str]) -> str | None:
    for line in lines:
        lowered = line.lower()
        if "dollar" in lowered or "/100" in lowered:
            match = AMOUNT_WORDS_PATTERN.search(line)
            if match:
                return _trim_field(match.group(1))
    return None


def _extract_check_number(text: str) -> str | None:
    match = CHECK_NUMBER_PATTERN.search(text)
    return match.group(1) if match else None


def _amounts_match(amount_numeric: str | None, amount_words_numeric: str | None) -> bool | None:
    if amount_numeric is None or amount_words_numeric is None:
        return None
    return amount_numeric.replace(",", "") == amount_words_numeric.replace(",", "")


def _amount_words_to_numeric(amount_words: str | None) -> str | None:
    if not amount_words:
        return None

    normalized = amount_words.lower()
    normalized = re.sub(r"[^a-z0-9/\s-]", " ", normalized)
    normalized = re.sub(r"\bpay\b", " ", normalized)
    normalized = re.sub(r"\bdollars?\b.*$", " dollars", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()

    dollar_words = normalized.split(" dollar", 1)[0].strip()
    dollar_words = re.sub(r"\band\s+\d{1,2}/100\b", "", dollar_words).strip()
    cents = _extract_cents(amount_words)
    dollars = _words_to_int(dollar_words)
    if dollars is None:
        return None
    return f"{dollars}.{cents:02d}"


def _extract_cents(amount_words: str) -> int:
    fraction_match = re.search(r"\b(\d{1,2})/100\b", amount_words)
    if fraction_match:
        return int(fraction_match.group(1))

    cents_match = re.search(r"dollars?\s+([a-z\s-]+?)\s+cents?", amount_words, re.IGNORECASE)
    if not cents_match:
        return 0

    cents = _words_to_int(cents_match.group(1))
    return cents if cents is not None and 0 <= cents <= 99 else 0


def _words_to_int(words: str) -> int | None:
    words = words.lower()
    units = {
        "zero": 0,
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "eleven": 11,
        "twelve": 12,
        "thirteen": 13,
        "fourteen": 14,
        "fifteen": 15,
        "sixteen": 16,
        "seventeen": 17,
        "eighteen": 18,
        "nineteen": 19,
    }
    tens = {
        "twenty": 20,
        "thirty": 30,
        "forty": 40,
        "fifty": 50,
        "sixty": 60,
        "seventy": 70,
        "eighty": 80,
        "ninety": 90,
    }

    total = 0
    current = 0
    saw_number = False
    tokens = re.sub(r"-", " ", words).split()
    for token in tokens:
        if token == "and":
            continue
        if token in units:
            current += units[token]
            saw_number = True
        elif token in tens:
            current += tens[token]
            saw_number = True
        elif token == "hundred":
            current = max(current, 1) * 100
            saw_number = True
        elif token == "thousand":
            total += max(current, 1) * 1000
            current = 0
            saw_number = True
        else:
            return None

    return total + current if saw_number else None


def _extract_micr_numbers(lines: list[str]) -> tuple[str | None, str | None, str | None]:
    candidates = []
    for line in lines:
        digits = re.sub(r"\D", " ", line)
        groups = [group for group in digits.split() if len(group) >= 3]
        if sum(len(group) for group in groups) >= 18:
            candidates.extend(groups)

    routing = next((group for group in candidates if len(group) == 9), None)
    account = next((group for group in candidates if group != routing and len(group) >= 6), None)
    check_number = next((group for group in reversed(candidates) if 3 <= len(group) <= 6), None)

    if routing is None:
        routing = _find_any_routing_candidate("\n".join(lines))

    return routing, account, check_number


def _find_any_routing_candidate(text: str) -> str | None:
    match = ROUTING_PATTERN.search(text)
    return match.group(1) if match else None


def _trim_field(value: str) -> str | None:
    cleaned = re.sub(r"[_*]+", " ", value)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = cleaned.strip(" :-\t")
    cleaned = re.sub(r"^[a-z]\s+(?=[A-Z0-9&])", "", cleaned)
    return cleaned or None


def _extract_bank_name(text: str, routing_number: str | None = None) -> str | None:
    """Detect known bank names using multiple strategies.

    Strategy 1: Regex match (handles clean OCR)
    Strategy 2: Routing number lookup (most reliable - MICR OCR is robust)
    Strategy 3: Fuzzy match on alphanumeric-stripped text (handles OCR garble)
    """
    # Strategy 1: Direct regex match
    lowered = text.lower()
    for canonical_name, patterns in KNOWN_BANKS:
        for pattern in patterns:
            if re.search(pattern, lowered):
                return canonical_name

    # Strategy 2: Routing number lookup (very reliable since MICR is clean)
    if routing_number and routing_number in ROUTING_TO_BANK:
        return ROUTING_TO_BANK[routing_number]

    # Strategy 3: Fuzzy match on stripped text (alphanumeric only, no spaces)
    # Helps with OCR errors like "BANKOFAMERICAN" or "BAKOFAMERICA"
    stripped = re.sub(r"[^a-z]", "", lowered)
    for canonical_name, token in BANK_FUZZY_TOKENS:
        if _fuzzy_contains(stripped, token, max_errors=2):
            return canonical_name

    return None


def _fuzzy_contains(haystack: str, needle: str, max_errors: int = 2) -> bool:
    """Check if `haystack` contains `needle` allowing up to `max_errors` substitutions/deletions/insertions."""
    if not needle or not haystack:
        return False
    if needle in haystack:
        return True
    # Sliding window over multiple sizes (n - max_errors to n + max_errors)
    n = len(needle)
    for window_size in range(max(1, n - max_errors), n + max_errors + 1):
        for i in range(len(haystack) - window_size + 1):
            window = haystack[i : i + window_size]
            if _edit_distance_within(window, needle, max_errors):
                return True
    return False


def _edit_distance_within(a: str, b: str, max_errors: int) -> bool:
    """Bounded Levenshtein - returns True if edit distance(a, b) <= max_errors."""
    if abs(len(a) - len(b)) > max_errors:
        return False
    # Standard DP, early exit if min row exceeds max_errors
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        if min(curr) > max_errors:
            return False
        prev = curr
    return prev[-1] <= max_errors


def _parse_date_iso(date_str: str | None) -> str | None:
    """Convert various date formats to ISO 8601 (YYYY-MM-DD)."""
    if not date_str:
        return None

    cleaned = date_str.strip().rstrip(",")
    formats = [
        "%m/%d/%Y", "%m/%d/%y",
        "%m-%d-%Y", "%m-%d-%y",
        "%d/%m/%Y", "%d/%m/%y",
        "%B %d, %Y", "%B %d %Y",
        "%b %d, %Y", "%b %d %Y",
        "%b. %d, %Y", "%b. %d %Y",
        "%B %d, %y", "%b %d, %y",
    ]
    for fmt in formats:
        try:
            parsed = datetime.strptime(cleaned, fmt).date()
            # Handle 2-digit years: assume 20xx for years <= current year + 10, else 19xx
            if parsed.year < 100:
                current_year = date_cls.today().year
                pivot = (current_year % 100) + 10
                if parsed.year <= pivot:
                    parsed = parsed.replace(year=parsed.year + 2000)
                else:
                    parsed = parsed.replace(year=parsed.year + 1900)
            return parsed.isoformat()
        except ValueError:
            continue
    return None


def _date_validity(date_iso: str | None) -> str | None:
    """Determine if a check date is valid, stale, post-dated, or invalid."""
    if not date_iso:
        return None

    try:
        check_date = date_cls.fromisoformat(date_iso)
    except ValueError:
        return "invalid"

    today = date_cls.today()
    six_months_ago = today - timedelta(days=183)

    if check_date > today:
        return "post_dated"
    if check_date < six_months_ago:
        return "stale"
    return "valid"


def _extract_account_holder_address(lines: list[str]) -> str | None:
    """Extract account holder address from the top portion of the check.

    Account holder info typically appears at the top-left, BEFORE the
    'PAY TO THE ORDER OF' line.
    """
    pay_to_index = _find_pay_to_index(lines)
    candidate_lines = lines[:pay_to_index] if pay_to_index is not None else lines[: max(1, len(lines) // 3)]
    return _find_address_block(candidate_lines)


def _extract_payee_address(lines: list[str]) -> str | None:
    """Extract payee address from lines AFTER the 'PAY TO THE ORDER OF' line."""
    pay_to_index = _find_pay_to_index(lines)
    if pay_to_index is None:
        return None

    # Look in the 5 lines after the payee line
    search_window = lines[pay_to_index + 1 : pay_to_index + 6]
    return _find_address_block(search_window)


def _find_pay_to_index(lines: list[str]) -> int | None:
    """Return the index of the line containing the payee marker."""
    for index, line in enumerate(lines):
        if PAY_TO_PATTERN.search(line):
            return index
        # Also match standalone "TO THE ORDER OF" or "ORDER OF"
        if re.search(r"(?:to\s+the\s+)?order\s+of", line, re.IGNORECASE):
            return index
    return None


def _find_address_block(candidate_lines: list[str]) -> str | None:
    """Find a multi-line address block (street + city/state/zip) in given lines."""
    street_line = None
    city_state_zip = None

    for line in candidate_lines:
        if city_state_zip is None:
            csz_match = CITY_STATE_ZIP_PATTERN.search(line)
            if csz_match:
                city_state_zip = f"{csz_match.group(1).strip()}, {csz_match.group(2)} {csz_match.group(3)}"
                continue
        if street_line is None and ADDRESS_LINE_PATTERN.search(line):
            # Skip lines that look like noisy MICR/garbage
            digit_count = sum(1 for c in line if c.isdigit())
            if digit_count < len(line) * 0.6:  # not mostly digits
                street_line = _trim_field(line)

    parts = [part for part in (street_line, city_state_zip) if part]
    if not parts:
        return None
    return ", ".join(parts)
