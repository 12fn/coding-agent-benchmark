import json
import pytest
from config import load_config


@pytest.mark.parametrize("data,env,expected", [
    ({}, {}, ("localhost",8080,False)),
    ({"host":" ops ","port":"1","debug":True,"extra":[]}, {"APP_EXTRA":"x"}, ("ops",1,True)),
    ({"debug":True}, {"APP_DEBUG":" FaLsE "}, ("localhost",8080,False)),
    ({"port":False,"host":None}, {"APP_PORT":" 65535 ","APP_HOST":" edge "}, ("edge",65535,False)),
])
def test_effective_config(tmp_path, data, env, expected):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert load_config(path, env) == dict(zip(("host","port","debug"), expected))


@pytest.mark.parametrize("data,env", [
    ([], {}), ({}, {"APP_HOST":""}), ({"port":9}, {"APP_PORT":""}),
    ({"port":True}, {}), ({"port":65536}, {}), ({"port":"+1"}, {}),
    ({}, {"APP_DEBUG":"0"}), ({"host":4}, {}), ({"port":"١"}, {}),
])
def test_reject_invalid_effective_values(tmp_path, data, env):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(path, env)
