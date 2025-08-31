from src.generate_and_moderate import create_post

def test_pipeline_runs():
    result = create_post("Say something cheerful about coding.")
    assert "candidate" in result or "post" in result