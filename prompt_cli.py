#!/usr/bin/env python3
"""Lightweight CLI for searching, managing, importing, and running AI prompts."""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_DB_FILE = Path(__file__).parent / "prompts_db.json"

DEFAULT_PROMPTS: list[dict[str, str]] = [
    {
        "title": "Python Code Reviewer",
        "prompt": (
            "Act as a senior Python engineer. Review the code below for bugs, "
            "edge cases, performance issues, and readability. Suggest concise fixes."
        ),
        "source": "builtin",
    },
    {
        "title": "Binary Analysis Assistant",
        "prompt": (
            "Explain the purpose of the following assembly snippet step by step. "
            "Highlight key function calls, control-flow branches, and potential hooks."
        ),
        "source": "builtin",
    },
    {
        "title": "Study Summarizer",
        "prompt": (
            "Summarize the lecture notes below into key concepts, formulas, "
            "and 5 practice quiz questions with answers."
        ),
        "source": "builtin",
    },
]


def get_db_path(db_override: str | None = None) -> Path:
    if db_override:
        return Path(db_override)
    env_path = os.environ.get("PROMPT_TOOLKIT_DB")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_FILE


def load_prompts(db_path: Path | None = None) -> list[dict[str, str]]:
    path = db_path or get_db_path()
    if not path.exists():
        return [dict(item) for item in DEFAULT_PROMPTS]
    return json.loads(path.read_text(encoding="utf-8"))


def save_prompts(prompts: list[dict[str, str]], db_path: Path | None = None) -> None:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(prompts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def find_prompt(prompts: list[dict[str, str]], selector: str) -> dict[str, str] | None:
    if selector.isdigit():
        idx = int(selector) - 1
        if 0 <= idx < len(prompts):
            return prompts[idx]
        return None
    lowered = selector.lower()
    for item in prompts:
        if item["title"].lower() == lowered:
            return item
    for item in prompts:
        if lowered in item["title"].lower():
            return item
    return None


def parse_prompts_csv(csv_text: str, source: str = "prompts.csv") -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(csv_text))
    imported: list[dict[str, str]] = []
    for row in reader:
        title = (row.get("act") or row.get("title") or "").strip()
        prompt = (row.get("prompt") or "").strip()
        if title and prompt:
            imported.append({"title": title, "prompt": prompt, "source": source})
    return imported


def call_chat_completion(system_prompt: str, user_input: str) -> str:
    """Call Azure OpenAI or OpenAI-compatible chat completions API via stdlib."""
    azure_endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
    azure_key = os.environ.get("AZURE_OPENAI_API_KEY", "")
    azure_deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "")
    azure_version = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21")

    if azure_endpoint and azure_key and azure_deployment:
        url = (
            f"{azure_endpoint}/openai/deployments/{azure_deployment}"
            f"/chat/completions?api-version={azure_version}"
        )
        headers = {"Content-Type": "application/json", "api-key": azure_key}
        payload: dict[str, Any] = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ]
        }
    else:
        api_key = os.environ.get("OPENAI_API_KEY", "")
        if not api_key:
            raise RuntimeError(
                "Missing API credentials. Set AZURE_OPENAI_ENDPOINT + "
                "AZURE_OPENAI_API_KEY + AZURE_OPENAI_DEPLOYMENT, or OPENAI_API_KEY."
            )
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        url = f"{base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ],
        }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"API error {exc.code}: {body}") from exc

    return data["choices"][0]["message"]["content"]


def cmd_list(args: argparse.Namespace) -> int:
    db_path = get_db_path(args.db)
    prompts = load_prompts(db_path)
    if args.json:
        print(json.dumps(prompts, indent=2, ensure_ascii=False))
        return 0
    for i, item in enumerate(prompts, start=1):
        source = item.get("source", "local")
        print(f"{i}. {item['title']} [{source}]\n   {item['prompt']}\n")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    db_path = get_db_path(args.db)
    query = args.query.lower()
    matches = [
        p for p in load_prompts(db_path)
        if query in p["title"].lower() or query in p["prompt"].lower()
    ]
    if not matches:
        print(f"No prompts matched '{args.query}'.")
        return 1
    for item in matches:
        print(f"- {item['title']}\n  {item['prompt']}\n")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    db_path = get_db_path(args.db)
    prompts = load_prompts(db_path)
    prompts.append({"title": args.title, "prompt": args.prompt, "source": "custom"})
    save_prompts(prompts, db_path)
    print(f"Added prompt: {args.title}")
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    db_path = get_db_path(args.db)
    prompts = load_prompts(db_path)
    target = find_prompt(prompts, args.selector)
    if not target:
        print(f"Prompt not found: {args.selector}", file=sys.stderr)
        return 1
    prompts.remove(target)
    save_prompts(prompts, db_path)
    print(f"Removed prompt: {target['title']}")
    return 0


def cmd_import_csv(args: argparse.Namespace) -> int:
    db_path = get_db_path(args.db)
    source = args.source
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source, timeout=30) as resp:
            csv_text = resp.read().decode("utf-8")
    else:
        csv_text = Path(source).read_text(encoding="utf-8")

    incoming = parse_prompts_csv(csv_text, source="prompts.chat")
    if args.limit and args.limit > 0:
        incoming = incoming[: args.limit]

    prompts = load_prompts(db_path)
    existing_titles = {p["title"].lower() for p in prompts}
    added = 0
    for item in incoming:
        if item["title"].lower() not in existing_titles:
            prompts.append(item)
            existing_titles.add(item["title"].lower())
            added += 1

    save_prompts(prompts, db_path)
    print(f"Imported {added} new prompts ({len(incoming)} parsed).")
    return 0


def cmd_export_md(args: argparse.Namespace) -> int:
    db_path = get_db_path(args.db)
    prompts = load_prompts(db_path)
    lines = ["# Saved Prompts\n"]
    for item in prompts:
        lines.append(f"## {item['title']}\n")
        lines.append(f"{item['prompt']}\n")
    out_path = Path(args.output)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Exported {len(prompts)} prompts to {out_path}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    db_path = get_db_path(args.db)
    prompts = load_prompts(db_path)
    target = find_prompt(prompts, args.selector)
    if not target:
        print(f"Prompt not found: {args.selector}", file=sys.stderr)
        return 1
    user_input = args.input if args.input is not None else sys.stdin.read()
    reply = call_chat_completion(target["prompt"], user_input)
    print(reply)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage, import, and run local AI prompts.")
    parser.add_argument("--db", help="Path to JSON prompt database", default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List all prompts")
    p_list.add_argument("--json", action="store_true", help="Output as JSON")
    p_list.set_defaults(func=cmd_list)

    p_search = sub.add_parser("search", help="Search prompts by keyword")
    p_search.add_argument("query", help="Keyword to search")
    p_search.set_defaults(func=cmd_search)

    p_add = sub.add_parser("add", help="Add a new prompt")
    p_add.add_argument("title", help="Prompt title")
    p_add.add_argument("prompt", help="Prompt text")
    p_add.set_defaults(func=cmd_add)

    p_remove = sub.add_parser("remove", help="Remove a prompt by 1-based index or title")
    p_remove.add_argument("selector", help="Index (1-based) or prompt title")
    p_remove.set_defaults(func=cmd_remove)

    p_import = sub.add_parser("import-csv", help="Import prompts from prompts.chat CSV file or URL")
    p_import.add_argument("source", help="Local CSV path or HTTP(S) URL")
    p_import.add_argument("--limit", type=int, default=0, help="Max prompts to import")
    p_import.set_defaults(func=cmd_import_csv)

    p_export = sub.add_parser("export-md", help="Export saved prompts to Markdown")
    p_export.add_argument("output", help="Output Markdown path")
    p_export.set_defaults(func=cmd_export_md)

    p_run = sub.add_parser("run", help="Run a saved prompt against Azure OpenAI / OpenAI API")
    p_run.add_argument("selector", help="Index (1-based) or prompt title")
    p_run.add_argument("--input", help="User message (defaults to stdin)", default=None)
    p_run.set_defaults(func=cmd_run)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
