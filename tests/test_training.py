from pathlib import Path
def test_demo_datasets_exist():
    root=Path(__file__).resolve().parents[1]
    assert (root/"data/demo/text_demo.csv").exists()
    assert (root/"data/demo/url_demo.csv").exists()
