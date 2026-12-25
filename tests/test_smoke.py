def test_project_scaffold_exists():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    assert (root / "app" / "api.py").exists()
    assert (root / "data" / "raw").is_dir()
