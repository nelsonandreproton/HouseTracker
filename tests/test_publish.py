from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_publish_script_scrapes_builds_and_deploys_without_committing_the_db():
    text = (ROOT / "scripts" / "publish.sh").read_text(encoding="utf-8")
    assert "housetracker.scrape" in text
    assert "housetracker.build" in text
    assert "housetracker.report" in text
    assert "pages deploy" in text and "--project-name=housetracker" in text
    assert "CLOUDFLARE_API_TOKEN" in text and "CLOUDFLARE_ACCOUNT_ID" in text
    assert 'DB_PATH="${DB_PATH:-data/housetracker.db}"' in text
    assert ".venv" in text and "requirements.txt" in text
    assert "save_state.sh" not in text
    assert "Not deploying: e-leiloes or Leilosoc failed" in text
    assert 'echo "$CLOUDFLARE_API_TOKEN"' not in text
    assert 'echo "$CLOUDFLARE_ACCOUNT_ID"' not in text
    assert "echo ${CLOUDFLARE_API_TOKEN" not in text
    assert "echo ${CLOUDFLARE_ACCOUNT_ID" not in text


def test_publish_workflow_is_manual_and_skips_deploy_when_a_source_is_broken():
    text = (ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8")
    assert "schedule:" not in text
    assert "workflow_dispatch" in text
    assert "python -m housetracker.report" in text
    report_at = text.index("housetracker.report")
    deploy_at = text.index("pages deploy")
    assert report_at < deploy_at
