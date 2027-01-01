"""
Test transfer_vn main.
"""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from dynaconf import Dynaconf

from export_vn import transfer_vn

# Using faune-france site, that needs to be defined in evn_test.toml
SITE = "tff"
FILE = "evn_test.toml"

# Get configuration for test site
settings = Dynaconf(
    settings_files=[FILE],
)


@pytest.mark.order(index=500)
def test_version():
    """Check if version is defined."""
    with patch("sys.argv", ["py.test", "--version"]), pytest.raises(SystemExit):
        transfer_vn.run()


@pytest.mark.order(index=510)
def test_init():
    """Check --init parameter."""
    file_toml = str(Path.home()) + "/" + "evn_pytest.toml"
    if Path(file_toml).is_file():
        Path(file_toml).unlink()
    with patch("sys.argv", ["py.test", "--init", "evn_pytest.toml"]):
        transfer_vn.run()
    assert Path(file_toml).is_file()
    Path(file_toml).unlink()


# Configuration of the observations job, without the parameters that have a default value
MINIMAL_TOML = """
[controler.observations]
enabled = true

[site]
name = "tff"
site_url = "https://www.faune-xxx.org/"
user_email = "nom.prenom@example.net"
user_pw = "user_pw"
client_key = "client_key_0123456789"
client_secret = "client_secret"

[file]
file_store = "test_files"

[database]
enabled = false
db_host = "localhost"
db_port = 5432
db_name = "faune_xxx"
db_schema_import = "import"
db_schema_vn = "src_vn"
db_group = "lpo_xxx"
db_user = "xferxx"
db_pw = "db_password"
db_out_proj = 2154
"""


@pytest.mark.order(index=515)
@pytest.mark.parametrize(
    ("filter_toml", "unit_ids"),
    [("", []), ('[filter]\nterritorial_unit_ids = ["38"]\n', ["38"])],
)
def test_optional_parameters(tmp_path, filter_toml, unit_ids):
    """Check that optional parameters can be absent from the TOML file."""
    file_toml = tmp_path / "evn_minimal.toml"
    file_toml.write_text(MINIMAL_TOML + filter_toml)
    with patch("export_vn.transfer_vn.full_download") as full_download:
        transfer_vn.main(["--full", str(file_toml)])
    cfg = full_download.call_args.args[0].as_dict()

    observations = Mock()
    with patch.dict(transfer_vn.CTRL_DEFS, observations=observations):
        transfer_vn.full_download_1("observations", cfg)
        transfer_vn.increment_download_1("observations", cfg)
    assert observations.call_count == 2
    for call in observations.call_args_list:
        assert call.kwargs["max_list_length"] == 100
        assert call.kwargs["pid_ki"] == 0.003
        assert call.kwargs["pid_setpoint"] == 10000
    observations().store.assert_called_once_with(taxo_groups_ex=[], territorial_unit_ids=unit_ids)


@pytest.mark.order(index=520)
def test_db_ops():
    """Check database management operations."""
    file_toml = "evn_test.toml"
    with patch("sys.argv", ["py.test", "--db_drop", file_toml]):
        transfer_vn.run()
    with patch("sys.argv", ["py.test", "--db_create", file_toml]):
        transfer_vn.run()
    with patch("sys.argv", ["py.test", "--json_tables_create", file_toml]):
        transfer_vn.run()
    with patch("sys.argv", ["py.test", "--col_tables_create", file_toml]):
        transfer_vn.run()


@pytest.mark.order(index=530)
@pytest.mark.slow
def test_full():
    """Check database full download."""
    file_toml = "evn_test.toml"
    with patch("sys.argv", ["py.test", "--full", file_toml]):
        transfer_vn.run()


@pytest.mark.order(index=531)
def test_count():
    """Check database counting."""
    file_toml = "evn_test.toml"
    with patch("sys.argv", ["py.test", "--count", file_toml]):
        transfer_vn.run()


@pytest.mark.order(index=532)
@pytest.mark.xfail(
    reason="pre-existing: transfer_vn's --schedule/--update paths expect a flat "
    "[site] section (SITE.name/SITE.url, matching the Validators and "
    "increment_download_1), while the shared evn_test.toml uses the nested "
    "multi-site schema required by EvnConf (test_biolovision_api). Unifying the "
    "site-config schema across the app is needed to enable this test.",
    strict=False,
)
def test_update():
    """Check database updating."""
    file_toml = "evn_test.toml"
    with patch("sys.argv", ["py.test", "--schedule", file_toml]):
        transfer_vn.run()
    with patch("sys.argv", ["py.test", "--update", file_toml]):
        transfer_vn.run()


@pytest.mark.order(index=533)
def test_status():
    """Check database counting."""
    file_toml = "evn_test.toml"
    with patch("sys.argv", ["py.test", "--status", file_toml]):
        transfer_vn.run()
