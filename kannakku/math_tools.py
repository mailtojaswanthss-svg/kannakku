"""Read-only tools. References are one based. Never return a computed solution."""
from kannakku.checker import check, has_x, is_equal
from kannakku.moves import find_moves
from kannakku.slips import find_slip


def line(lines, n):
    if type(n) is not int or not 1 <= n <= len(lines):
        raise ValueError("Missing line")
    return lines[n - 1]["meaning"]


def compare(lines, a, b):
    left, right = line(lines, a), line(lines, b)
    verdict = check(left, right) if has_x(left) and has_x(right) else "unverified"
    return {"from": a, "to": b, "verdict": verdict}


def transformations(lines, a, b):
    if compare(lines, a, b)["verdict"] != "ok":
        return []
    # Possible descriptions only. Multiple operations can produce the same result.
    return sorted(find_moves(line(lines, a), line(lines, b)) - {"combine"})


def mistake(lines, a, b):
    if compare(lines, a, b)["verdict"] != "check":
        return None
    slip = find_slip(line(lines, a), line(lines, b))
    return slip[0] if slip else None


def previous(lines, n):
    # The notebook skips incorrect lines and side calculations.
    return next((i for i in range(n - 1, 0, -1) if lines[i - 1]["status"] in ("start", "ok")
                 and has_x(line(lines, i))), None)


def verify(lines, n, against=None):
    current = line(lines, n)
    if against is None and not has_x(current):
        verdict = {True: "ok", False: "check", None: "unverified"}[is_equal(current)]
        if lines[n - 1]["status"] == "unverified":
            verdict = "unverified"
        return {"to": n, "verdict": verdict, "kind": "arithmetic"}
    a = against or previous(lines, n)
    if a is None:
        return {"to": n, "verdict": "start" if check(current, current) == "ok" else "unverified"}
    a, b = sorted((a, n))
    result = compare(lines, a, b)
    if result["verdict"] == "ok":
        result["possible"] = transformations(lines, a, b)
    elif result["verdict"] == "check":
        result["possible_slip"] = mistake(lines, a, b)
    return result


def walkthrough(lines, start=1, end=None):
    end = len(lines) if end is None else end
    line(lines, start)
    line(lines, end)
    return [verify(lines, n) for n in range(min(start, end), max(start, end) + 1)]
