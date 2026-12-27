"""PSP translations keep ordered controls but can omit Japanese ruby."""
import re

_CONTROL = re.compile(r"<[^>]*>|\$[A-Za-z0-9_]+|%(?:\d+\$)?[sdif]")


def non_ruby_controls(text: str) -> list[str]:
    return [token for token in _CONTROL.findall(text) if not token.startswith("<R=")]
