from __future__ import annotations
import re

def valid_test_database(name: str) -> bool:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,62}", name):
        return False
    normalized = name.lower()
    return normalized not in {"datamining", "mysql", "sys", "information_schema", "performance_schema"} and normalized.endswith(("_test", "_tests"))


def sh_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def valid_domain(domain: str) -> bool:
    pattern = r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
    return bool(re.fullmatch(pattern, domain))

