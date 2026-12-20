"""A console helper called only by an agent configured by this Windows user."""
import sys
from whatsapp_setup import header_json

if __name__ == "__main__":
    if sys.argv[1:] != ["--headers"] or not sys.stdout or sys.stdout.isatty():
        sys.exit("Use Agent setup in WA MCP.")
    try:
        print(header_json())
    except (OSError, ValueError):
        sys.exit("Open WA MCP once in your Windows account.")
