from routerbench.schema import Extraction, parse_output, validate

TEXT = "Hi, Laura Chen (laura.chen@example.com) needs 2 standing desks by 2027-01-15."
GOOD = Extraction(customer_name="Laura Chen", email="laura.chen@example.com",
                  product="standing desk", quantity=2, delivery_date="2027-01-15")


def test_parse_valid_and_invalid_json():
    ext, err = parse_output(GOOD.model_dump_json())
    assert ext == GOOD and err == ""
    assert parse_output('{"customer_name": "La')[0] is None
    assert parse_output("[1, 2]")[1] == "JSON is not an object"


def test_validate_accepts_a_correct_output():
    assert validate(GOOD, TEXT) == []


def test_validate_catches_label_free_problems():
    bad = GOOD.model_copy(update={"email": "laura.chen@mail.example.com", "product": "footrest",
                                  "quantity": 0, "delivery_date": "15/01/2027", "customer_name": None})
    issues = validate(bad, TEXT)
    assert "missing customer_name" in issues
    assert "email does not appear in the message" in issues
    assert "product is not mentioned in the message" in issues
    assert "quantity out of range" in issues
    assert "delivery date is not ISO 8601" in issues


def test_validate_cannot_see_silent_errors():
    # An off-by-one quantity looks fine without the label: this is why agreement routing exists.
    assert validate(GOOD.model_copy(update={"quantity": 3}), TEXT) == []
