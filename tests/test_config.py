from uae_cars_index import config


def test_load_reads_env_file_and_environ_overrides(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('ALGOLIA_APP_ID="FILEID"\nALGOLIA_API_KEY=filekey\n# comment\nBROKEN LINE\n')
    monkeypatch.setenv("ALGOLIA_API_KEY", "envkey")
    cfg = config.load(env)
    assert cfg["ALGOLIA_APP_ID"] == "FILEID"
    assert cfg["ALGOLIA_API_KEY"] == "envkey"  # process env wins


def test_load_missing_file_returns_environ_only(tmp_path, monkeypatch):
    monkeypatch.setenv("ALGOLIA_APP_ID", "X")
    cfg = config.load(tmp_path / "absent.env")
    assert cfg["ALGOLIA_APP_ID"] == "X"
