from service_log import parse_line

def test_message_with_spaces():
    line = "2024-01-01T10:00:00Z INFO stock - order imported  \n"
    assert parse_line(line) == dict(timestamp="2024-01-01T10:00:00Z",
                                     level="INFO", service="stock", message="order imported  ")
