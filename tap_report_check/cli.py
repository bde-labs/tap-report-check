"""Check one saved TAP report."""
import re
import sys

BLANK = re.compile(r'^[ \t]*$')
COMMENT = re.compile(r'^[ \t]*#')
YAML = re.compile(r'^(?: {4})*  (?:---|\.\.\.)[ \t]*$')
SUBTEST = re.compile(r'^(?: {4})+(?:(?:ok|not ok|TAP version|pragma)(?:$| )|1\.\.|[Bb][Aa][Ii][Ll] [Oo][Uu][Tt](?:$|[ !]))')
BAIL = re.compile(r'^[Bb][Aa][Ii][Ll] [Oo][Uu][Tt]!(.*)$')
PRAGMA = re.compile(r'^pragma [+-][A-Za-z0-9_-]+$')
PLAN = re.compile(r'^1\.\.([0-9]+)(?: # (.+))?$')
POINT = re.compile(r'^(not ok|ok)(?:$| (.*))$')
ID = re.compile(r'^([0-9]+)(?:$| (.*))$')
HASH = re.compile(r'[ \t]#[ \t]+')
DIRECTIVE = re.compile(r'^([Tt][Oo][Dd][Oo]|[Ss][Kk][Ii][Pp])(?:$|[ \t])')


def norm_dec(digits):
    return digits.lstrip('0') or '0'


def dec_inc(number):
    digits = list(number)
    for index in range(len(digits) - 1, -1, -1):
        if digits[index] != '9':
            digits[index] = chr(ord(digits[index]) + 1)
            return ''.join(digits)
        digits[index] = '0'
    return '1' + ''.join(digits)


def check_report(data):
    if not data:
        return 1, 'fail: empty-file\n', ''
    try:
        text = data.replace(b'\r\n', b'\n').replace(b'\r', b'\n').decode('utf-8')
    except UnicodeDecodeError:
        return 1, 'fail: not-utf8\n', ''
    if text.endswith('\n'):
        text = text[:-1]
    lines = text.split('\n')
    if lines[0] != 'TAP version 14':
        return 1, 'fail: line 1: bad-version\n', ''

    invalid = []
    points = []
    plan_n = None
    plan_reason = None
    trailing = False
    counter = '1'

    def result(code, verdict):
        return code, verdict + '\n' + ''.join('invalid: line {}\n'.format(n) for n in invalid), ''

    for line_no, line in enumerate(lines[1:], 2):
        if BLANK.match(line) or COMMENT.match(line):
            continue
        if YAML.match(line):
            return result(1, 'fail: line {}: unsupported-yaml'.format(line_no))
        if SUBTEST.match(line):
            return result(1, 'fail: line {}: unsupported-subtest'.format(line_no))
        match = BAIL.match(line)
        if match:
            reason = match.group(1).strip(' \t')
            return result(1, 'fail: line {}: bail-out{}'.format(line_no, ': ' + reason if reason else ''))
        if PRAGMA.match(line):
            continue
        match = PLAN.match(line)
        if match:
            if plan_n is not None:
                return result(1, 'fail: line {}: duplicate-plan'.format(line_no))
            plan_n = norm_dec(match.group(1))
            plan_reason = match.group(2)
            trailing = bool(points)
            continue
        match = POINT.match(line)
        if match:
            if trailing:
                return result(1, 'fail: line {}: plan-mid-stream'.format(line_no))
            is_ok = match.group(1) == 'ok'
            rest = match.group(2) or ''
            id_match = ID.match(rest)
            if id_match:
                point_id = norm_dec(id_match.group(1))
                tail = id_match.group(2) or ''
            else:
                point_id = counter
                tail = rest
            counter = dec_inc(point_id)
            directive = None
            if tail:
                scan = ' ' + tail
                marker = HASH.search(scan)
                if marker:
                    directive_match = DIRECTIVE.match(scan[marker.end():])
                    if directive_match:
                        directive = directive_match.group(1).upper()
            points.append((line_no, is_ok, point_id, directive))
            continue
        invalid.append(line_no)

    if plan_n is None:
        return result(1, 'fail: missing-plan')
    if plan_n == '0':
        if points:
            return result(1, 'fail: line {}: test-in-empty-plan'.format(points[0][0]))
        reason = (plan_reason or '').strip(' \t')
        return result(0, 'skipped' + (': ' + reason if reason else ''))
    for line_no, _, point_id, _ in points:
        if point_id == '0' or (len(point_id), point_id) > (len(plan_n), plan_n):
            return result(1, 'fail: line {}: id-out-of-range: {}'.format(line_no, point_id))
    seen = set()
    for line_no, _, point_id, _ in points:
        if point_id in seen:
            return result(1, 'fail: line {}: duplicate-id: {}'.format(line_no, point_id))
        seen.add(point_id)
    if str(len(points)) != plan_n:
        return result(1, 'fail: plan-count-mismatch: expected {}, got {}'.format(plan_n, len(points)))
    for line_no, is_ok, point_id, directive in points:
        if not is_ok and directive not in ('TODO', 'SKIP'):
            return result(1, 'fail: line {}: failed-test: {}'.format(line_no, point_id))
    return result(0, 'ok')


def run(argv, read_path):
    if not isinstance(argv, list) or len(argv) != 2 or not isinstance(argv[1], str):
        return 2, '', 'usage: tap-report-check <path>\n'
    try:
        data = read_path(argv[1])
    except FileNotFoundError:
        return 2, '', 'not-found\n'
    except IsADirectoryError:
        return 2, '', 'not-file\n'
    except (OSError, ValueError):
        return 2, '', 'not-readable\n'
    if not isinstance(data, bytes):
        return 2, '', 'not-readable\n'
    return check_report(data)


def _read_path(path):
    with open(path, 'rb') as f:
        return f.read()


def main():
    code, stdout, stderr = run(sys.argv, _read_path)
    sys.stdout.write(stdout)
    sys.stderr.write(stderr)
    raise SystemExit(code)
