"""Validate the program and argv shape at pack load and again before execution."""
from __future__ import annotations

import ipaddress
import re

_TEMPLATE = re.compile(r"\{[a-z][a-z0-9_]*\}")
_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", re.I)
_NET_FILE = re.compile(r"/sys/class/net/(?:\{dev\}|[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,14})/speed")
_FILTER = re.compile(r"sport = :(?:\{port\}|[0-9]{1,5})")
_HTTPS = re.compile(r"https://(?:\{host\}|[a-z0-9.-]+)(?:/[A-Za-z0-9_./?=+&%-]*)?", re.I)
_NM_FIELDS = {"ACTIVE", "BARS", "CHAN", "DEVICE", "FREQ", "RATE", "SIGNAL", "SSID", "STATE", "TYPE"}


def _number(value: str, upper: int) -> bool:
    return value.isascii() and value.isdecimal() and len(value) <= len(str(upper)) and 1 <= int(value) <= upper


def _host(value: str) -> bool:
    if _TEMPLATE.fullmatch(value):
        return True
    try:
        return bool(ipaddress.ip_address(value))
    except ValueError:
        return bool(_HOST.fullmatch(value))


def _cat(args: list[str]) -> bool:
    return len(args) == 1 and (args[0] == "/etc/resolv.conf" or bool(_NET_FILE.fullmatch(args[0])))


def _nmcli(args: list[str]) -> bool:
    return (len(args) >= 4 and args[:2] == ["-t", "-f"] and set(args[2].split(",")) <= _NM_FIELDS
            and args[3:] in (["dev"], ["dev", "wifi"], ["dev", "wifi", "list"]))


def _curl(args: list[str]) -> bool:
    if len(args) == 4 and args[:2] == ["-s", "--max-time"]:
        return _number(args[2], 30) and bool(_HTTPS.fullmatch(args[3]))
    return (len(args) == 8 and args[:4] == ["-s", "-o", "/dev/null", "-w"]
            and args[4] in {"%{http_code}", "%{speed_download}"} and args[5] == "--max-time"
            and _number(args[6], 30) and bool(_HTTPS.fullmatch(args[7])))


def _openssl(args: list[str]) -> bool:
    return (len(args) == 8 and args[:2] == ["s_client", "-servername"] and _host(args[2])
            and args[3:7] == ["-verify_hostname", args[2], "-verify_return_error", "-connect"]
            and args[7] == f"{args[2]}:443")


def _ping(args: list[str]) -> bool:
    if len(args) == 7 and args[2:4] == ["-i", "0.2"]:
        args = args[:2] + args[4:]
    return (len(args) == 5 and args[0] == "-c" and args[2] == "-W"
            and _number(args[1], 30) and _number(args[3], 10) and _host(args[4]))


def _trace(args: list[str]) -> bool:
    return len(args) == 4 and args[:2] == ["-n", "-m"] and _number(args[2], 30) and _host(args[3])


def _systemctl(args: list[str]) -> bool:
    return (len(args) == 2 and args[0] in {"is-active", "is-enabled", "is-failed"}
            and bool(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.@-]*", args[1])))


def _socket_status(args: list[str]) -> bool:
    if len(args) != 2 or args[0] != "-ltnpH" or not _FILTER.fullmatch(args[1]):
        return False
    port = args[1].removeprefix("sport = :")
    return port == "{port}" or _number(port, 65535)


CHECK = {
    "ip": lambda a: a in (["neigh"], ["-br", "link"], ["-4", "-br", "addr"], ["route", "show", "default"]),
    "nmcli": _nmcli,
    "resolvectl": lambda a: a in (["status"], ["statistics"], ["dns"], ["domain"]),
    "systemctl": _systemctl,
    "cat": _cat,
    "curl": _curl,
    "openssl": _openssl,
    "ping": _ping,
    "getent": lambda a: len(a) == 2 and a[0] in {"hosts", "ahosts", "ahostsv4"} and _host(a[1]),
    "ss": _socket_status,
    "lpstat": lambda a: a == ["-v"],
    "tracepath": _trace,
    "traceroute": _trace,
    "sleep": lambda a: len(a) == 1 and _number(a[0], 30),
}

ACTION = {
    **CHECK,
    "nmcli": lambda a: _nmcli(a) or a in (["radio", "wifi", "off"], ["radio", "wifi", "on"],
                                         ["networking", "off"], ["networking", "on"]),
    "resolvectl": lambda a: CHECK["resolvectl"](a) or a == ["flush-caches"],
}


def allowed(argv: list[str], mode: str) -> str | None:
    """Return a rejection reason unless both the mode and the full argv form are allowed."""
    if mode not in {"check", "action"} or not argv or not all(isinstance(a, str) and a for a in argv):
        return "invalid execution mode or argv"
    prog, args = argv[0], argv[1:]
    table = ACTION if mode == "action" else CHECK
    rule = table.get(prog)
    if rule is None:
        return f"{prog!r} is not on the {mode} allowlist (czengine/policy.py)"
    if not rule(args):
        return f"{' '.join(argv)!r} is not an allowed {mode} form of {prog}"
    return None
