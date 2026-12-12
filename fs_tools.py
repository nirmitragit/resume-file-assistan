"""File tools for the resume assistant.

Every path is resolved against one root folder (FS_ROOT, default ./sample_data). A path that points outside
that folder is refused. The language model can only reach files the tools can see.

Each tool returns a dict with "ok": True on success or "ok": False and "error" on failure. The exception is
list_files, which returns a list as the brief asks. A missing or outside-root directory gives an empty list.

TOOL_SPECS describes each tool for the language model (the JSON schema for tool use). TOOL_FUNCTIONS maps
the tool name to the function, and run_tool calls one tool from a model request.
"""

from __future__ import annotations

import functools
import inspect
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from docx import Document
from pypdf import PdfReader

DEFAULT_ROOT = Path(__file__).resolve().parent / "sample_data"
SUPPORTED_READ_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
CONTEXT_LINES = 1  # lines shown before and after a search match


class ToolError(Exception):
    """Raised inside a tool; converted to an error dict by the tool wrapper."""


def root_dir() -> Path:
    return Path(os.environ.get("FS_ROOT", DEFAULT_ROOT)).resolve()


def resolve_path(path: str) -> Path:
    """Turn a path given by the caller into an absolute path inside the root. Raises ToolError if it is outside."""
    if not path or not str(path).strip():
        raise ToolError("A path is required")
    root = root_dir()
    candidate = Path(path)
    full = (candidate if candidate.is_absolute() else root / candidate).resolve()
    try:
        full.relative_to(root)
    except ValueError:
        raise ToolError(f"Path is outside the allowed folder: {path}") from None
    return full


def _metadata(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "name": path.name,
        "path": str(path.relative_to(root_dir())).replace("\\", "/"),
        "extension": path.suffix.lower(),
        "size_bytes": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(timespec="seconds"),
    }


def _extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    if suffix == ".docx":
        doc = Document(str(path))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts).strip()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    raise ToolError(f"Unsupported file type: {suffix or 'no extension'}. Supported: {sorted(SUPPORTED_READ_EXTENSIONS)}")


def _guarded(fn):
    """Turns ToolError and OS errors into {"ok": False, "error": ...} so the model gets a clear message."""

    @functools.wraps(fn)  # keeps the real signature, so run_tool can check arguments
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ToolError as exc:
            return {"ok": False, "error": str(exc)}
        except FileNotFoundError:
            return {"ok": False, "error": "File not found"}
        except PermissionError:
            return {"ok": False, "error": "Permission denied"}
        except Exception as exc:  # unreadable or corrupt file, for example
            return {"ok": False, "error": f"Could not read the file: {type(exc).__name__}: {exc}"}

    return wrapper


@_guarded
def read_file(filepath: str) -> dict:
    """Read a PDF, DOCX, TXT or MD file. Returns its text and metadata."""
    path = resolve_path(filepath)
    if not path.is_file():
        raise ToolError(f"Not a file: {filepath}")
    text = _extract_text(path)
    return {"ok": True, "content": text, "characters": len(text), **_metadata(path)}


def list_files(directory: str, extension: str | None = None) -> list[dict]:
    """List files in a directory. Filter by extension, e.g. '.pdf'. Returns name, size and modified date."""
    try:
        folder = resolve_path(directory)
    except ToolError:
        return []
    if not folder.is_dir():
        return []
    wanted = None
    if extension:
        wanted = extension.lower() if extension.startswith(".") else "." + extension.lower()
    files = []
    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue
        if wanted and path.suffix.lower() != wanted:
            continue
        files.append(_metadata(path))
    return files


@_guarded
def write_file(filepath: str, content: str) -> dict:
    """Write text to a file, creating folders as needed. Overwrites an existing file."""
    path = resolve_path(filepath)
    if path.is_dir():
        raise ToolError(f"Path is a folder: {filepath}")
    if path.suffix.lower() not in {".txt", ".md"}:
        raise ToolError("Only .txt and .md files can be written")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return {"ok": True, "bytes_written": len(content.encode("utf-8")), **_metadata(path)}


@_guarded
def search_in_file(filepath: str, keyword: str) -> dict:
    """Case-insensitive search for a keyword. Returns each matching line with the lines around it."""
    if not keyword or not keyword.strip():
        raise ToolError("A keyword is required")
    needle = keyword.strip().lower()
    path = resolve_path(filepath)
    if not path.is_file():
        raise ToolError(f"Not a file: {filepath}")
    lines = _extract_text(path).splitlines()
    matches = []
    for index, line in enumerate(lines):
        if needle in line.lower():
            start = max(0, index - CONTEXT_LINES)
            end = min(len(lines), index + CONTEXT_LINES + 1)
            matches.append({
                "line_number": index + 1,
                "line": line.strip(),
                "context": [text.strip() for text in lines[start:end]],
            })
    return {"ok": True, "keyword": keyword, "match_count": len(matches), "matches": matches,
            "file": _metadata(path)["path"]}


TOOL_FUNCTIONS = {
    "read_file": read_file,
    "list_files": list_files,
    "write_file": write_file,
    "search_in_file": search_in_file,
}

TOOL_SPECS = [
    {
        "name": "read_file",
        "description": "Read the text of a resume or document (PDF, DOCX, TXT or MD). Paths are relative to the "
                       "resumes folder, for example 'resumes/resume_john_doe.pdf'.",
        "input_schema": {
            "type": "object",
            "properties": {"filepath": {"type": "string", "description": "Path to the file"}},
            "required": ["filepath"],
        },
    },
    {
        "name": "list_files",
        "description": "List the files in a folder, optionally filtered by extension such as '.pdf'. Returns name, "
                       "size and modified date for each file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "directory": {"type": "string", "description": "Folder path, for example 'resumes'"},
                "extension": {"type": "string", "description": "Optional extension filter, for example '.pdf'"},
            },
            "required": ["directory"],
        },
    },
    {
        "name": "write_file",
        "description": "Write text to a .txt or .md file, creating folders as needed. Overwrites an existing file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Path of the file to write"},
                "content": {"type": "string", "description": "Text to write"},
            },
            "required": ["filepath", "content"],
        },
    },
    {
        "name": "search_in_file",
        "description": "Search one file for a keyword (case-insensitive). Returns each matching line with the lines "
                       "around it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {"type": "string", "description": "Path to the file to search"},
                "keyword": {"type": "string", "description": "Word or phrase to search for"},
            },
            "required": ["filepath", "keyword"],
        },
    },
]


def run_tool(name: str, arguments: dict) -> Any:
    """Run one tool by name. Unknown names and bad arguments come back as error dicts, never exceptions."""
    fn = TOOL_FUNCTIONS.get(name)
    if fn is None:
        return {"ok": False, "error": f"Unknown tool: {name}"}
    # Check the arguments against the signature before calling, so a bad call is not mistaken for a file error.
    try:
        inspect.signature(fn).bind(**arguments)
    except TypeError as exc:
        return {"ok": False, "error": f"Bad arguments for {name}: {exc}"}
    return fn(**arguments)
