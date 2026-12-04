"""Allow only literal read commands; never execute the submitted command."""

import json
import re
import sys


def literal_arguments(command: str) -> list[str] | None:
    """Accept separated literal words, never PowerShell expression syntax."""
    if any(ord(char) < 32 and char != "\t" for char in command):
        return None
    if any(char in command for char in "\u2018\u2019\u201c\u201d"):
        return None
    word = re.compile(r'''(?:'[^']*'|"[^"$`]*"|[^\s'"`$;|&<>(){}@#\[\],]+)''')
    result = []
    position = 0
    while position < len(command):
        if command[position] in " \t":
            position += 1
            continue
        match = word.match(command, position)
        if match is None:
            return None
        token = match.group()
        position = match.end()
        # Adjacent quoted/unquoted fragments are PowerShell concatenation.
        if position < len(command) and command[position] not in " \t":
            return None
        if not result and token[0] in "'\"":
            return None
        result.append(token[1:-1] if token[0] in "'\"" else token)
    return result


def search_refusal(arguments: list[str]) -> str | None:
    if not arguments or arguments[0] != "--no-config":
        return "rg requires --no-config as its first argument."
    flags = {
        "--no-config", "--files", "--hidden", "--no-ignore", "-n", "-l",
        "-i", "-F", "-w", "-x", "-s", "-S", "-c", "--count",
        "--fixed-strings", "--line-number", "--files-with-matches",
        "--files-without-match", "--ignore-case", "--smart-case", "--json",
        "--no-heading", "--heading", "--only-matching", "-o",
    }
    values = {"-g", "--glob", "--iglob", "-e", "--regexp", "-t", "--type", "-T", "--type-not"}
    numbers = {"-A", "-B", "-C", "-m", "--after-context", "--before-context", "--context", "--max-count", "--max-depth"}
    index = 1
    while index < len(arguments):
        argument = arguments[index]
        if argument == "--":
            return None
        if argument in values or argument in numbers:
            index += 1
            if index == len(arguments):
                return "Missing search option value."
            if argument in numbers and not re.fullmatch(r"[0-9]+", arguments[index]):
                return "Search limits must be nonnegative integers."
        elif argument.startswith("-") and argument not in flags:
            if not re.fullmatch(r"-[ABCm][0-9]+", argument):
                return "Search option is outside the read-only allowlist."
        index += 1
    return None


GIT_DIFF_PREFIX = (
    "--no-pager", "--no-optional-locks", "--no-lazy-fetch",
    "-c", "core.fsmonitor=false", "diff", "--no-ext-diff",
    "--no-textconv", "--ignore-submodules=all",
)


def git_diff_refusal(arguments: list[str]) -> str | None:
    """Allow blob/index or file comparisons, never worktree clean filters."""
    if tuple(arguments[:len(GIT_DIFF_PREFIX)]) != GIT_DIFF_PREFIX:
        return "Use git " + " ".join(GIT_DIFF_PREFIX) + " (--cached [HEAD] | --no-index -- file1 file2)."
    remaining = arguments[len(GIT_DIFF_PREFIX):]
    if not remaining or remaining[0] not in ("--cached", "--no-index"):
        return "Only --cached and --no-index diff modes are allowed."
    mode, *remaining = remaining
    flags = {"--stat", "--numstat", "--shortstat", "--name-only", "--name-status", "--check", "--exit-code", "--no-color", "--patch", "--no-patch"}
    while remaining and remaining[0] in flags:
        remaining.pop(0)
    if mode == "--cached" and remaining and remaining[0] == "HEAD":
        remaining.pop(0)
    if mode == "--cached" and not remaining:
        return None
    if not remaining or remaining.pop(0) != "--":
        return "Diff paths must follow --; other options and revisions are forbidden."
    if mode == "--no-index" and len(remaining) != 2:
        return "--no-index requires exactly two paths."
    if not remaining or any(not path or path.startswith("-") for path in remaining):
        return "Invalid diff paths."
    return None


def refusal(tool_input: object) -> str | None:
    if not isinstance(tool_input, dict):
        return "Cannot inspect shell input."
    if tool_input.get("sandbox_permissions", "use_default") != "use_default":
        return "Shell escalation is forbidden. Submit edits with apply_patch."
    if tool_input.get("login") is not False:
        return "Read-only shell calls must set login=false to skip profiles."
    if tool_input.get("tty"):
        return "Interactive shell sessions are forbidden."
    shell = tool_input.get("shell")
    if shell is not None:
        return "Use the default PowerShell; shell overrides are forbidden."
    command = tool_input.get("command", tool_input.get("cmd"))
    if not isinstance(command, str) or not command.strip():
        return "Cannot inspect shell command."
    tokens = literal_arguments(command)
    if not tokens:
        return "Only separated literal arguments in a single read command are allowed."
    name = tokens[0].lower()
    arguments = tokens[1:]
    if name == "rg":
        return search_refusal(arguments)
    if name == "git":
        return git_diff_refusal(arguments)
    allowed = {
        "get-content": {"-literalpath", "-path", "-totalcount", "-tail", "-raw", "-encoding"},
        "get-item": {"-literalpath", "-path", "-force"},
        "get-childitem": {"-literalpath", "-path", "-force", "-recurse", "-file", "-directory", "-name", "-filter", "-depth"},
        "test-path": {"-literalpath", "-path", "-pathtype"},
    }
    if name not in allowed:
        return "Command is outside the read-only allowlist. Submit edits with apply_patch."
    for argument in arguments:
        if argument.startswith("-") and argument not in allowed[name]:
            return "Option is outside the read-only allowlist."
        if ":" in argument and not re.match(r"^[A-Za-z]:[/\\]", argument):
            return "Only filesystem paths are allowed."
    return None


def main() -> None:
    try:
        reason = refusal(json.load(sys.stdin)["tool_input"])
    except (ValueError, KeyError, TypeError):
        reason = "Cannot inspect shell input."
    if reason is None:
        return

    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    sys.exit(2)


if __name__ == "__main__":
    main()
