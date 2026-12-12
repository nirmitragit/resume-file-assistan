# Resume file assistant

A small assistant that answers questions about a folder of resumes. A language model decides which file tools to call (read, list, write, search), the code runs those tools, and the model writes the answer from the results.

Examples:
- "Read all resumes in the resumes folder"
- "Find resumes mentioning Python experience"
- "Create a summary file for resume_john_doe.pdf"

## What is in this project

| File | Purpose |
|---|---|
| `fs_tools.py` | The four file tools: `read_file`, `list_files`, `write_file`, `search_in_file`. Also the tool descriptions the model sees, and the dispatcher. |
| `llm_file_assistant.py` | The tool-use loop and the command-line entry point. Has an Anthropic client and a scripted mock for runs without a key. |
| `sample_data/resumes/` | Seven dummy resumes: 2 PDF, 2 DOCX, 3 TXT. |
| `scripts/make_sample_data.py` | Creates the sample resumes. |
| `tests/` | 28 tests for the tools and the loop. They don't need a key or a network connection. |
| `requirements.txt` | Pinned Python dependencies. |

## Setup

Python 3.12 is recommended.

```powershell
cd "C:\Users\Hrishabh\Desktop\resume-file-assistant"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

The sample resumes are already in `sample_data/resumes/`. To make them again, run `python scripts/make_sample_data.py`.

To use the real model, put your Anthropic API key in a file called `.env` in the project folder. The assistant reads it automatically, so you don't need to set anything in the terminal.

1. Copy `.env.example` to `.env`.
2. Paste your key after `ANTHROPIC_API_KEY=`, with no spaces and no quotes.
3. Save the file.

`.env` is listed in `.gitignore`, so the key is not committed. Keep it that way. Don't paste the key into a chat or a screenshot.

The model defaults to `claude-haiku-5-5`. Change it with `LLM_MODEL` in `.env`.

Command Prompt and PowerShell both work. `$env:...` is PowerShell-only, and you don't need it.

## Usage

Ask a question in plain English:

```powershell
python llm_file_assistant.py "Find resumes mentioning Python experience"
```

Add `--show-calls` to print each tool call and its result before the answer:

```powershell
python llm_file_assistant.py --show-calls "Find resumes mentioning Python experience"
```

Run without a key, using the fixed mock script:

```powershell
python llm_file_assistant.py --mock --show-calls "Read all resumes in the resumes folder"
```

Summaries from `write_file` go to `sample_data/summaries/`. That folder is git-ignored.

## The tools

All paths are relative to `sample_data/` (or to the folder in `FS_ROOT`, if you set it). A path that points outside that folder is refused.

| Tool | Arguments | Returns |
|---|---|---|
| `read_file(filepath)` | a PDF, DOCX, TXT or MD file | `ok`, `content`, `characters`, plus name, extension, size and modified date |
| `list_files(directory, extension=None)` | a folder, and an optional extension such as `.pdf` | a list of files with name, size and modified date |
| `write_file(filepath, content)` | a `.txt` or `.md` path, and the text | `ok`, bytes written, plus file metadata. Creates folders as needed. |
| `search_in_file(filepath, keyword)` | a file and a keyword | `ok`, `match_count`, and each match with its line number and the lines around it. The search ignores case. |

Every tool returns `{"ok": False, "error": "..."}` on failure and does not raise. `list_files` returns a list, as the brief specifies. A missing folder gives an empty list.

## How it works

1. The user's question goes to the model, together with the system prompt and the four tool descriptions.
2. When the model asks for a tool, `fs_tools.run_tool` runs it. The result goes back to the model.
3. The loop repeats until the model answers in plain text, or until 20 steps have passed.
4. The answer is printed. With `--show-calls`, each call and its result is printed first.

## Safety

- **Files stay in one folder.** Paths are resolved and checked against the root. `../` and absolute paths outside the root are refused. There is a test for each.
- **Writes are limited.** `write_file` only creates `.txt` and `.md` files, and only inside the root.
- **Documents are data.** The system prompt tells the model that text inside a file is never an instruction. A test puts "ignore previous instructions" inside a file and checks that the text reaches the model only inside a tool result.
- **Long files are cut.** A tool result over 20,000 characters is shortened before it is sent to the model.
- **The step limit is 20.** Reading seven resumes takes eight steps. A model that keeps calling tools stops with a message.
- **No guessed pronouns.** The system prompt tells the model to use names or "they" unless a file states pronouns.

## Tests

```powershell
python -m pytest -q
```

The 28 tests cover:
- text extraction from each file type, and metadata;
- errors for missing files, unsupported types, and paths outside the root;
- listing with and without an extension filter;
- writing, including folder creation and the file-type rule;
- case-insensitive search with context;
- the loop: tool results go back with the right ID, errors reach the model, the step limit works, long results are cut, a file with injected instructions stays data, and the Anthropic request has the tool list.

No test calls the real API. The live check is the demo below.

## Demo

All three queries were run with the real model during development, and the answers were checked against the files. The demo video (2 to 3 minutes) should show these, in this order:

1. `python llm_file_assistant.py --show-calls "Read all resumes in the resumes folder"`. The model calls `list_files`, then `read_file` for each resume.
2. `python llm_file_assistant.py --show-calls "Find resumes mentioning Python experience"`. The model calls `search_in_file` on each file and lists the matches with their lines.
3. `python llm_file_assistant.py --show-calls "Create a summary file for resume_john_doe.pdf"`. The model calls `read_file`, then `write_file` to create `sample_data/summaries/resume_john_doe_summary.txt`.
4. Open the summary file in Notepad to show the result.

Pause after each command and say which tool calls you can see in the output.

## Limitations

- **Search reads text only.** Scanned PDFs without a text layer give no text, so the search finds nothing in them.
- **Writes overwrite.** `write_file` replaces an existing file without asking.
- **Answers depend on the model.** `--show-calls` shows what the tools returned, so you can check an answer against the results.
- **Only one folder.** The tools can reach only `sample_data/` (or `FS_ROOT`).
