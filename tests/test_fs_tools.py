"""Tests for the file tools. They use the sample resumes, and temporary folders for anything that writes."""

import json
from pathlib import Path

import pytest

import fs_tools

SAMPLE_ROOT = Path(__file__).resolve().parent.parent / "sample_data"


@pytest.fixture(autouse=True)
def sample_root(monkeypatch):
    monkeypatch.setenv("FS_ROOT", str(SAMPLE_ROOT))


def test_read_pdf_docx_and_txt_extract_text():
    pdf = fs_tools.read_file("resumes/resume_john_doe.pdf")
    docx = fs_tools.read_file("resumes/resume_asha_menon.docx")
    txt = fs_tools.read_file("resumes/resume_meera_iyer.txt")
    assert pdf["ok"] and "John Doe" in pdf["content"]
    assert docx["ok"] and "Asha Menon" in docx["content"]
    assert txt["ok"] and "Meera Iyer" in txt["content"]


def test_read_returns_metadata():
    result = fs_tools.read_file("resumes/resume_priya_nair.pdf")
    assert result["name"] == "resume_priya_nair.pdf"
    assert result["extension"] == ".pdf"
    assert result["size_bytes"] > 0
    assert result["modified"].endswith("+00:00")
    assert result["characters"] == len(result["content"])


def test_read_missing_file_is_an_error_not_an_exception():
    result = fs_tools.read_file("resumes/does_not_exist.pdf")
    assert result == {"ok": False, "error": "Not a file: resumes/does_not_exist.pdf"}


def test_read_rejects_unsupported_type(tmp_path, monkeypatch):
    monkeypatch.setenv("FS_ROOT", str(tmp_path))
    (tmp_path / "photo.png").write_bytes(b"\x89PNG")
    result = fs_tools.read_file("photo.png")
    assert result["ok"] is False
    assert "Unsupported file type" in result["error"]


def test_paths_outside_the_root_are_refused():
    result = fs_tools.read_file("../README.md")
    assert result["ok"] is False
    assert "outside the allowed folder" in result["error"]


def test_absolute_path_outside_the_root_is_refused():
    outside = str(SAMPLE_ROOT.parent / "README.md")
    assert fs_tools.read_file(outside)["ok"] is False


def test_list_files_filters_by_extension():
    pdfs = fs_tools.list_files("resumes", ".pdf")
    assert [f["name"] for f in pdfs] == ["resume_john_doe.pdf", "resume_priya_nair.pdf"]
    assert all({"name", "size_bytes", "modified"} <= set(f) for f in pdfs)


def test_list_files_accepts_extension_without_dot():
    assert len(fs_tools.list_files("resumes", "txt")) == 3


def test_list_files_without_filter_returns_all_resumes():
    assert len(fs_tools.list_files("resumes")) == 7


def test_list_files_on_missing_folder_is_empty():
    assert fs_tools.list_files("no_such_folder") == []


def test_write_creates_folders_and_writes_text(tmp_path, monkeypatch):
    monkeypatch.setenv("FS_ROOT", str(tmp_path))
    result = fs_tools.write_file("summaries/2024/john_summary.txt", "Six years of Python.")
    assert result["ok"] is True
    assert (tmp_path / "summaries/2024/john_summary.txt").read_text(encoding="utf-8") == "Six years of Python."
    assert result["bytes_written"] == len("Six years of Python.".encode("utf-8"))


def test_write_refuses_other_file_types(tmp_path, monkeypatch):
    monkeypatch.setenv("FS_ROOT", str(tmp_path))
    result = fs_tools.write_file("summary.pdf", "x")
    assert result == {"ok": False, "error": "Only .txt and .md files can be written"}
    assert not (tmp_path / "summary.pdf").exists()


def test_write_refuses_paths_outside_the_root(tmp_path, monkeypatch):
    monkeypatch.setenv("FS_ROOT", str(tmp_path / "inside"))
    result = fs_tools.write_file("../escaped.txt", "x")
    assert result["ok"] is False
    assert not (tmp_path / "escaped.txt").exists()


def test_search_is_case_insensitive_and_returns_context():
    result = fs_tools.search_in_file("resumes/resume_sara_khan.txt", "PYTHON")
    assert result["ok"] is True
    assert result["match_count"] == 2
    first = result["matches"][0]
    assert first["line_number"] == 4
    assert "Python" in first["line"]
    assert len(first["context"]) == 3  # the matching line plus one line either side


def test_search_with_no_match_returns_zero():
    result = fs_tools.search_in_file("resumes/resume_arjun_das.txt", "python")
    assert result["match_count"] == 0
    assert result["matches"] == []


def test_search_needs_a_keyword():
    result = fs_tools.search_in_file("resumes/resume_arjun_das.txt", "   ")
    assert result == {"ok": False, "error": "A keyword is required"}


def test_run_tool_reports_unknown_tool_and_bad_arguments():
    assert fs_tools.run_tool("delete_everything", {}) == {"ok": False, "error": "Unknown tool: delete_everything"}
    result = fs_tools.run_tool("read_file", {"path": "resumes/resume_sara_khan.txt"})
    assert result["ok"] is False
    assert "Bad arguments for read_file" in result["error"]


def test_run_tool_result_is_json_serialisable():
    result = fs_tools.run_tool("list_files", {"directory": "resumes", "extension": ".docx"})
    json.dumps(result)  # must not raise
    assert len(result) == 2


def test_tool_specs_match_the_functions():
    names = {spec["name"] for spec in fs_tools.TOOL_SPECS}
    assert names == set(fs_tools.TOOL_FUNCTIONS)
    for spec in fs_tools.TOOL_SPECS:
        assert spec["input_schema"]["type"] == "object"
        assert spec["description"]
