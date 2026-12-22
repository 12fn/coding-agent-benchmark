from banner import address
from config import load_config


def test_deployment_port_overrides_file(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"port": 8000}')
    assert address(load_config(path, {"APP_PORT": "9000"})) == "localhost:9000"
