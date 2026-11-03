"""Fixed local prompt sources; no provider-selected files or paths."""
from functools import lru_cache
from pathlib import Path

PROMPT_VERSION='vector-harness-1'
DIRECTORY=Path(__file__).with_name('prompts')


@lru_cache(maxsize=2)
def instructions(managed=True):
    names=('system.md','managed-changes.md' if managed else 'legacy-changes.md')
    return '\n\n'.join((DIRECTORY/name).read_text().strip() for name in names)


@lru_cache(maxsize=1)
def finalization():return (DIRECTORY/'finalize.md').read_text().strip()
