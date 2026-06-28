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
import threading
from pathlib import Path

CLAUDE_BIN = os.environ.get('CLAUDE_BIN', 'claude')
REAL_CONFIG = Path(os.environ.get('CLAUDE_REAL_CONFIG', str(Path.home() / '.claude')))

# Process-wide usage accumulator (thread-safe — the harness runs calls concurrently).
# claude -p reports `total_cost_usd` as the EQUIVALENT pay-per-token API cost; actual
# spend is a flat subscription. duration_ms is per-call wall time (sums across
# concurrent calls exceed real wall-clock). Use reset_usage()/usage_totals() around a run.
_usage_lock = threading.Lock()
_usage = {'calls': 0, 'cost_usd': 0.0, 'input_tokens': 0, 'output_tokens': 0, 'cache_read_tokens': 0, 'duration_ms': 0}


def reset_usage() -> None:
    with _usage_lock:
        _usage.update(calls=0, cost_usd=0.0, input_tokens=0, output_tokens=0, cache_read_tokens=0, duration_ms=0)


def usage_totals() -> dict:
    with _usage_lock:
        return dict(_usage)


def _record(data: dict) -> None:
    u = data.get('usage') or {}
    with _usage_lock:
        _usage['calls'] += 1
        _usage['cost_usd'] += data.get('total_cost_usd') or 0.0
        _usage['input_tokens'] += u.get('input_tokens') or 0
        _usage['output_tokens'] += u.get('output_tokens') or 0
        _usage['cache_read_tokens'] += u.get('cache_read_input_tokens') or 0
        _usage['duration_ms'] += data.get('duration_ms') or 0


def run_claude(
    prompt: str,
    *,
    system_prompt: str | None = None,
    model: str | None = None,
    allowed_tools: list[str] | None = None,
    add_dirs: list[str] | None = None,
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
        # Raise the per-response output-token budget so a long records array fits in ONE
        # message. Without this, verbose many-record / many-field domains (synergy 29 cols,
        # cytotoxicity 21) overflow the default cap mid-array: the model emits a "the prior
        # JSON was truncated — append these objects" continuation that, under --max-turns 1,
        # comes back as the (non-JSON) result and the whole paper is lost to []. It also ends
        # the truncation-spiral calls that otherwise run to the 900s timeout. Overridable.
        env.setdefault('CLAUDE_CODE_MAX_OUTPUT_TOKENS', '32000')

        # NOTE: no --bare — it strips auth ("Not logged in"). Isolation comes from
        # the creds-only CLAUDE_CONFIG_DIR + the cwd sandbox + --setting-sources ""
        # + --strict-mcp-config (verified: the global skill-activation hook does not leak in).
        # Prompt goes via STDIN, not argv. Passing it as an argv string caps usable paper
        # size at the kernel's MAX_ARG_STRLEN (~128 KiB) → large papers raise OSError
        # "[Errno 7] Argument list too long" before claude even runs, and the whole paper is
        # lost to [] (diagnosed on synergy's 131 KB paper 72_...s12951-020-0588-6). `claude -p`
        # with no positional prompt reads the prompt from stdin. stdin has no such size limit.
        cmd = [
            CLAUDE_BIN, '-p',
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
        for d in (add_dirs or []):
            cmd += ['--add-dir', d]
        if mcp_config:
            cmd += ['--mcp-config', mcp_config]

        proc = subprocess.run(cmd, input=prompt, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        if proc.returncode != 0 and not proc.stdout.strip():
            raise RuntimeError(f'claude -p failed (exit {proc.returncode}): {proc.stderr[:500]}')
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as e:
            raise RuntimeError(f'claude -p returned non-JSON: {proc.stdout[:500]}') from e
        if data.get('is_error'):
            raise RuntimeError(f'claude -p error: {data.get("result")!r}')
        _record(data)
        return data


def result_text(prompt: str, **kw) -> str:
    """Convenience: run_claude and return just the `result` text."""
    return run_claude(prompt, **kw).get('result', '')
