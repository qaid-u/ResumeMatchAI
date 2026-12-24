"""Tests for the pure logic. Run: pip install pytest && python -m pytest"""
import io
import os

os.environ["DEMO_MODE"] = "1"  # never touch a real database or AI service

import demo_data
import loadfile
import matching


class Upload(io.BytesIO):
    def __init__(self, name, data):
        super().__init__(data)
        self.name = name


def test_match_score_bounds():
    assert demo_data.match_score("python sql", "python sql") == 100.0
    assert demo_data.match_score("python", "accounting") == 0.0
    assert demo_data.match_score("", "python") == 0.0


def test_sample_candidates_rank_first_for_their_job():
    fields = ("education", "experience", "technical_skills", "soft_skills", "certifications")
    text = lambda d: "\n".join(d.get(f, "") for f in fields)
    best = {job["position_name"]: max(demo_data.CANDIDATES, key=lambda c: demo_data.match_score(text(c), text(job)))["name"]
            for job in demo_data.JOBS}
    assert best == {"Data Scientist": "Aisyah Rahman", "Frontend Developer": "Daniel Tan", "Accountant": "Nurul Huda"}


def test_match_comment():
    assert "python" in demo_data.match_comment("Python developer", "Python")
    assert "no overlapping" in demo_data.match_comment("cooking", "Python")


def test_extract_text_ignores_extension_case():
    assert loadfile.extract_text_from_file(Upload("CV.TXT", b"hello")) == "hello"


def test_unreadable_uploads_give_no_text():
    for name in ("broken.pdf", "broken.docx", "picture.png"):
        assert loadfile.extract_text_from_file(Upload(name, b"junk")) == ""


def test_resume_mentioning_error_is_not_rejected(monkeypatch):
    monkeypatch.setattr(loadfile, "extract_entities", lambda text: {})
    [result] = loadfile.process_files([Upload("cv.txt", b"Error handling expert")])
    assert result["cleaned_text"] == "Error handling expert"


def test_text_helpers():
    assert loadfile.clean_text("a\n\n b   c https://x.test/y") == "a b c"
    assert loadfile.format_name("aISYAH rahman") == "Aisyah Rahman"


def test_matching_in_demo_mode_scores_every_candidate():
    job = matching.database.db.jobs.find_one({"position_name": "Accountant"})
    matching.matching_candidates_and_resume(str(job["_id"]))
    scored = list(matching.database.db.candidates.find({"match_score": {"$exists": True}}))
    assert len(scored) == len(demo_data.CANDIDATES)
    assert max(scored, key=lambda c: c["match_score"])["name"] == "Nurul Huda"
