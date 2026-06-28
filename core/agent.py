"""Hermetic `claude -p` runner — the shared substrate every experiment calls.

Isolates the extraction agent from BOTH the developer's global `~/.claude/` and
this project's `.claude/` + `CLAUDE.md` (see CLAUDE.md → "the extraction claude -p
runs hermetically"), so global hooks/skills/MCP and our orchestration instructions
can't leak in, and runs are reproducible. Auth is preserved by copying ONLY the
credentials file into the temp config dir.

Shared infra, not the frozen ruler — it may be refined (isolation, parsing) without
invalidating past metrics. Experiments call run_claude(); they never shell out to
`claude` themselves.
"""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CLAUDE_BIN = os.environ.get('CLAUDE_BIN', 'claude')
REAL_CONFIG = Path(os.environ.get('CLAUDE_REAL_CONFIG', str(Path.home() / '.claude')))


def run_claude(
    prompt: str,
    *,
    system_prompt: str | None = None,
    model: str | None = None,
    allowed_tools: list[str] | None = None,
    mcp_config: str | None = None,
    max_turns: int = 1,
    permission_mode: str = 'bypassPermissions',
    timeout: int = 900,
) -> dict:
    """Run one hermetic `claude -p` call and return the parsed JSON envelope
    (keys include `result` — the agent's final text). Raises on nonzero exit,
    timeout, or unparseable output.
    """
    # Strip NUL bytes: some docling-parsed PDFs contain \x00, which makes
    # subprocess.run raise "ValueError: embedded null byte" before the call.
    prompt = prompt.replace('\x00', '')
    if system_prompt is not None:
        system_prompt = system_prompt.replace('\x00', '')

    with tempfile.TemporaryDirectory(prefix='cc-cfg-') as cfg, tempfile.TemporaryDirectory(prefix='cc-cwd-') as cwd:
        cred = REAL_CONFIG / '.credentials.json'
        if cred.exists():
            shutil.copy(cred, Path(cfg) / '.credentials.json')

        env = {**os.environ, 'CLAUDE_CONFIG_DIR': cfg}

        # NOTE: no --bare — it strips auth ("Not logged in"). Isolation comes from
        # the creds-only CLAUDE_CONFIG_DIR + the cwd sandbox + --setting-sources ""
        # + --strict-mcp-config (verified: the global skill-activation hook does not leak in).
        cmd = [
            CLAUDE_BIN, '-p', prompt,
            '--output-format', 'json',
            '--setting-sources', '',
            '--strict-mcp-config',
            '--permission-mode', permission_mode,
            '--max-turns', str(max_turns),
        ]
        if model:
            cmd += ['--model', model]
        if system_prompt:
            cmd += ['--system-prompt', system_prompt]
        if allowed_tools:
            cmd += ['--allowedTools', ','.join(allowed_tools)]
        if mcp_config:
            cmd += ['--mcp-config', mcp_config]

        proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0 and not proc.stdout.strip():
            raise RuntimeError(f'claude -p failed (exit {proc.returncode}): {proc.stderr[:500]}')
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as e:
            raise RuntimeError(f'claude -p returned non-JSON: {proc.stdout[:500]}') from e
        if data.get('is_error'):
            raise RuntimeError(f'claude -p error: {data.get("result")!r}')
        return data


def result_text(prompt: str, **kw) -> str:
    """Convenience: run_claude and return just the `result` text."""
    return run_claude(prompt, **kw).get('result', '')
