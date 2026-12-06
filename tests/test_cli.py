import unittest

from tap_report_check.cli import run


class ReportTests(unittest.TestCase):
    def check_data(self, data, code, stdout, stderr=""):
        self.assertEqual(run(["tap-report-check", "x"], lambda path: data), (code, stdout, stderr))

    def test_usage_missing_arg(self):
        self.assertEqual(run(["tap-report-check"], lambda path: b""), (2, "", "usage: tap-report-check <path>\n"))

    def test_usage_extra_arg(self):
        self.assertEqual(run(["tap-report-check", "x", "y"], lambda path: b""), (2, "", "usage: tap-report-check <path>\n"))

    def test_usage_non_string(self):
        self.assertEqual(run(["tap-report-check", 1], lambda path: b""), (2, "", "usage: tap-report-check <path>\n"))

    def test_usage_not_list(self):
        self.assertEqual(run(("tap-report-check", "x"), lambda path: b""), (2, "", "usage: tap-report-check <path>\n"))

    def test_not_found(self):
        def reader(path):
            self.assertIn(path, ['x'])
            raise FileNotFoundError()
        self.assertEqual(run(["tap-report-check", 'x'], reader), (2, "", 'not-found\n'))

    def test_empty_path_not_found(self):
        def reader(path):
            self.assertIn(path, [''])
            raise FileNotFoundError()
        self.assertEqual(run(["tap-report-check", ''], reader), (2, "", 'not-found\n'))

    def test_dash_and_help_are_paths(self):
        def reader(path):
            self.assertIn(path, ['--help', '-'])
            raise FileNotFoundError()
        self.assertEqual(run(["tap-report-check", '--help'], reader), (2, "", 'not-found\n'))
        self.assertEqual(run(["tap-report-check", '-'], reader), (2, "", 'not-found\n'))

    def test_not_file(self):
        def reader(path):
            self.assertIn(path, ['x'])
            raise IsADirectoryError()
        self.assertEqual(run(["tap-report-check", 'x'], reader), (2, "", 'not-file\n'))

    def test_not_readable_permission(self):
        def reader(path):
            self.assertIn(path, ['x'])
            raise PermissionError()
        self.assertEqual(run(["tap-report-check", 'x'], reader), (2, "", 'not-readable\n'))

    def test_not_readable_oserror(self):
        def reader(path):
            self.assertIn(path, ['x'])
            raise OSError()
        self.assertEqual(run(["tap-report-check", 'x'], reader), (2, "", 'not-readable\n'))

    def test_not_readable_valueerror(self):
        def reader(path):
            self.assertIn(path, ['x'])
            raise ValueError()
        self.assertEqual(run(["tap-report-check", 'x'], reader), (2, "", 'not-readable\n'))

    def test_not_readable_non_bytes(self):
        self.assertEqual(run(["tap-report-check", "x"], lambda path: "text"), (2, "", "not-readable\n"))

    def test_empty_file(self):
        self.check_data(b'', 1, 'fail: empty-file\n')

    def test_not_utf8(self):
        self.check_data(b'\xff\xfe', 1, 'fail: not-utf8\n')

    def test_version_13_fails(self):
        self.check_data(b'TAP version 13\n1..0\n', 1, 'fail: line 1: bad-version\n')

    def test_version_leading_blank_fails(self):
        self.check_data(b'\nTAP version 14\n1..0\n', 1, 'fail: line 1: bad-version\n')

    def test_version_only_newline_fails(self):
        self.check_data(b'\n', 1, 'fail: line 1: bad-version\n')

    def test_version_trailing_space_fails(self):
        self.check_data(b'TAP version 14 \n1..0\n', 1, 'fail: line 1: bad-version\n')

    def test_version_lowercase_fails(self):
        self.check_data(b'tap version 14\n1..0\n', 1, 'fail: line 1: bad-version\n')

    def test_version_bom_fails(self):
        self.check_data(b'\xef\xbb\xbfTAP version 14\n1..0\n', 1, 'fail: line 1: bad-version\n')

    def test_crlf_ok(self):
        self.check_data(b'TAP version 14\r\n1..1\r\nok 1\r\n', 0, 'ok\n')

    def test_cr_only_ok(self):
        self.check_data(b'TAP version 14\r1..1\rok 1\r', 0, 'ok\n')

    def test_no_trailing_newline_ok(self):
        self.check_data(b'TAP version 14\n1..1\nok 1', 0, 'ok\n')

    def test_double_trailing_newline_ok(self):
        self.check_data(b'TAP version 14\n1..1\nok 1\n\n', 0, 'ok\n')

    def test_u2028_does_not_split_line(self):
        self.check_data(b'TAP version 14\n1..1\nok 1 - a\xe2\x80\xa8b\n', 0, 'ok\n')

    def test_form_feed_line_is_invalid(self):
        self.check_data(b'TAP version 14\n1..1\n\x0c\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_later_version_line_is_invalid(self):
        self.check_data(b'TAP version 14\nTAP version 14\n1..1\nok 1\n', 0, 'ok\ninvalid: line 2\n')

    def test_missing_plan(self):
        self.check_data(b'TAP version 14\nok 1\n', 1, 'fail: missing-plan\n')

    def test_missing_plan_version_only(self):
        self.check_data(b'TAP version 14\n', 1, 'fail: missing-plan\n')

    def test_plan_leading_ok(self):
        self.check_data(b'TAP version 14\n1..2\nok 1\nok 2\n', 0, 'ok\n')

    def test_plan_trailing_ok(self):
        self.check_data(b'TAP version 14\nok 1\nok 2\n1..2\n', 0, 'ok\n')

    def test_plan_trailing_then_comment_ok(self):
        self.check_data(b'TAP version 14\nok 1\n1..1\n# done\n\n', 0, 'ok\n')

    def test_plan_mid_stream(self):
        self.check_data(b'TAP version 14\nok 1\n1..2\nok 2\n', 1, 'fail: line 4: plan-mid-stream\n')

    def test_duplicate_plan(self):
        self.check_data(b'TAP version 14\n1..1\nok 1\n1..1\n', 1, 'fail: line 4: duplicate-plan\n')

    def test_plan_nonzero_with_comment_ok(self):
        self.check_data(b'TAP version 14\n1..1 # smoke\nok 1\n', 0, 'ok\n')

    def test_plan_zero_bare_skipped(self):
        self.check_data(b'TAP version 14\n1..0\n', 0, 'skipped\n')

    def test_plan_zero_with_reason_skipped(self):
        self.check_data(b'TAP version 14\n1..0 # no database\n', 0, 'skipped: no database\n')

    def test_plan_zero_whitespace_reason_skipped(self):
        self.check_data(b'TAP version 14\n1..0 #   \t \n', 0, 'skipped\n')

    def test_plan_zero_leading_zeros_skipped(self):
        self.check_data(b'TAP version 14\n1..00\n', 0, 'skipped\n')

    def test_plan_zero_with_leading_test_fails(self):
        self.check_data(b'TAP version 14\n1..0\nok 1\n', 1, 'fail: line 3: test-in-empty-plan\n')

    def test_plan_zero_with_trailing_plan_fails(self):
        self.check_data(b'TAP version 14\nok 1\n1..0\n', 1, 'fail: line 2: test-in-empty-plan\n')

    def test_plan_missing_space_before_hash_invalid(self):
        self.check_data(b'TAP version 14\n1..0# no space\n', 1, 'fail: missing-plan\ninvalid: line 2\n')

    def test_plan_start_not_one_invalid(self):
        self.check_data(b'TAP version 14\n5..8\n', 1, 'fail: missing-plan\ninvalid: line 2\n')

    def test_plan_unicode_digit_invalid(self):
        self.check_data(b'TAP version 14\n1..\xd9\xa1\n', 1, 'fail: missing-plan\ninvalid: line 2\n')

    def test_plan_count_too_few(self):
        self.check_data(b'TAP version 14\n1..3\nok 1\nok 2\n', 1, 'fail: plan-count-mismatch: expected 3, got 2\n')

    def test_extra_test_point_fails_id_out_of_range(self):
        self.check_data(b'TAP version 14\n1..2\nok 1\nok 2\nok 3\n', 1, 'fail: line 5: id-out-of-range: 3\n')

    def test_omitted_ids_ok(self):
        self.check_data(b'TAP version 14\n1..3\nok\nok - second\nok # SKIP\n', 0, 'ok\n')

    def test_mixed_explicit_and_omitted_ids_ok(self):
        self.check_data(b'TAP version 14\n1..5\nok\nok 4\nok\nok 2\nok\n', 0, 'ok\n')

    def test_out_of_order_explicit_ids_ok(self):
        self.check_data(b'TAP version 14\n1..3\nok 3\nok 1\nok 2\n', 0, 'ok\n')

    def test_explicit_id_zero_out_of_range(self):
        self.check_data(b'TAP version 14\n1..1\nok 0\n', 1, 'fail: line 3: id-out-of-range: 0\n')

    def test_explicit_id_above_plan_out_of_range(self):
        self.check_data(b'TAP version 14\n1..2\nok 1\nok 3\n', 1, 'fail: line 4: id-out-of-range: 3\n')

    def test_omitted_id_overflows_plan(self):
        self.check_data(b'TAP version 14\n1..3\nok 2\nok\nok\n', 1, 'fail: line 5: id-out-of-range: 4\n')

    def test_duplicate_explicit_id(self):
        self.check_data(b'TAP version 14\n1..2\nok 1\nok 1\n', 1, 'fail: line 4: duplicate-id: 1\n')

    def test_duplicate_leading_zero_id(self):
        self.check_data(b'TAP version 14\n1..2\nok 1\nok 01\n', 1, 'fail: line 4: duplicate-id: 1\n')

    def test_duplicate_from_counter_collision(self):
        self.check_data(b'TAP version 14\n1..3\nok 2\nok 1\nok\n', 1, 'fail: line 5: duplicate-id: 2\n')

    def test_out_of_range_before_duplicate(self):
        self.check_data(b'TAP version 14\n1..2\nok 5\nok 5\n', 1, 'fail: line 3: id-out-of-range: 5\n')

    def test_two_spaces_before_digits_omits_id(self):
        self.check_data(b'TAP version 14\n1..1\nok  9\n', 0, 'ok\n')

    def test_digits_with_suffix_omits_id(self):
        self.check_data(b'TAP version 14\n1..1\nok 9a\n', 0, 'ok\n')

    def test_case_sensitive_ok_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\nOK 1\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_case_sensitive_not_ok_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\nNot ok 1\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_okay_word_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\nokay\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_leading_space_ok_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\n ok 1\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_huge_4500_digit_zero_padded_plan_ok(self):
        self.check_data(b'TAP version 14\n1..' + b'0' * 4500 + b'1\nok 1\n', 0, 'ok\n')

    def test_huge_4500_digit_plan_mismatch_no_crash(self):
        self.check_data(b'TAP version 14\n1..' + b'9' * 4500 + b'\nok 1\n', 1, 'fail: plan-count-mismatch: expected ' + "9" * 4500 + ', got 1\n')

    def test_huge_4500_digit_id_out_of_range_no_crash(self):
        self.check_data(b'TAP version 14\n1..1\nok ' + b'9' * 4500 + b'\n', 1, 'fail: line 3: id-out-of-range: ' + "9" * 4500 + '\n')

    def test_not_ok_without_directive_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - broken\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_bare_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_todo_reason_ok(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - pending # TODO fix later\n', 0, 'ok\n')

    def test_not_ok_todo_bare_lowercase_ok(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 # todo\n', 0, 'ok\n')

    def test_not_ok_ends_in_skip_ok(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - omitted # SKIP\n', 0, 'ok\n')

    def test_not_ok_mixed_case_skip_reason_ok(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - win # SkIp windows only\n', 0, 'ok\n')

    def test_not_ok_omitted_id_skip_ok(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok # SKIP\n', 0, 'ok\n')

    def test_not_ok_escaped_hash_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc \\# SKIP\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_escaped_hash_then_real_todo_ok(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc \\# a # TODO later\n', 0, 'ok\n')

    def test_not_ok_double_backslash_hash_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc \\\\# SKIP\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_unrecognized_hash_stops_directive(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc # other # TODO\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_issue_ref_then_skip_ok(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - #' + b'23 bug # SKIP\n', 0, 'ok\n')

    def test_not_ok_no_space_after_hash_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc #SKIP\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_no_space_before_hash_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc# SKIP\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_prefix_word_skipping_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc # SKIPPING\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_not_ok_kelvin_sign_skip_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1 - desc # S\xe2\x84\xaaIP\n', 1, 'fail: line 3: failed-test: 1\n')

    def test_bailout_with_reason(self):
        self.check_data(b'TAP version 14\n1..2\nBail out! db offline\n', 1, 'fail: line 3: bail-out: db offline\n')

    def test_bailout_bare_case_insensitive(self):
        self.check_data(b'TAP version 14\nbAiL oUt!\n', 1, 'fail: line 2: bail-out\n')

    def test_bailout_wins_over_earlier_not_ok(self):
        self.check_data(b'TAP version 14\n1..5\nnot ok 1 - db\nBail out! cannot connect\n', 1, 'fail: line 4: bail-out: cannot connect\n')

    def test_bailout_keeps_prior_invalid_lines(self):
        self.check_data(b'TAP version 14\nnoise\nBail out! stop\nmore noise\n', 1, 'fail: line 3: bail-out: stop\ninvalid: line 2\n')

    def test_bailout_missing_bang_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\nBail out no bang\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_yaml_start_marker_fails(self):
        self.check_data(b'TAP version 14\n1..1\nnot ok 1\n  ---\n  msg: hi\n  ...\n', 1, 'fail: line 4: unsupported-yaml\n')

    def test_yaml_end_marker_fails(self):
        self.check_data(b'TAP version 14\n1..1\nok 1\n  ...\t\n', 1, 'fail: line 4: unsupported-yaml\n')

    def test_yaml_nested_6_space_marker_fails(self):
        self.check_data(b'TAP version 14\n1..1\nok 1\n      ---\n', 1, 'fail: line 4: unsupported-yaml\n')

    def test_col0_dashes_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\n---\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_subtest_4_spaces_ok_fails(self):
        self.check_data(b'TAP version 14\n1..1\n    ok 1\nok 1\n', 1, 'fail: line 3: unsupported-subtest\n')

    def test_subtest_8_spaces_not_ok_fails(self):
        self.check_data(b'TAP version 14\n1..1\n        not ok 1\nok 1\n', 1, 'fail: line 3: unsupported-subtest\n')

    def test_subtest_plan_fails(self):
        self.check_data(b'TAP version 14\n1..1\n    1..1\nok 1\n', 1, 'fail: line 3: unsupported-subtest\n')

    def test_subtest_version_fails(self):
        self.check_data(b'TAP version 14\n1..1\n    TAP version 14\nok 1\n', 1, 'fail: line 3: unsupported-subtest\n')

    def test_subtest_bailout_ci_fails(self):
        self.check_data(b'TAP version 14\n1..1\n    bail out! oops\nok 1\n', 1, 'fail: line 3: unsupported-subtest\n')

    def test_subtest_pragma_fails(self):
        self.check_data(b'TAP version 14\n1..1\n    pragma +strict\nok 1\n', 1, 'fail: line 3: unsupported-subtest\n')

    def test_subtest_4_spaces_okay_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\n    okay\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_subtest_5_spaces_ok_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\n     ok 1\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_subtest_tab_ok_is_invalid_line(self):
        self.check_data(b'TAP version 14\n1..1\n\tok 1\nok 1\n', 0, 'ok\ninvalid: line 3\n')

    def test_pragma_valid_ignored(self):
        self.check_data(b'TAP version 14\npragma +strict_1-a\npragma -bail\n1..1\nok 1\n', 0, 'ok\n')

    def test_pragma_malformed_is_invalid_line(self):
        self.check_data(b'TAP version 14\npragma +bad!\n1..1\nok 1\n', 0, 'ok\ninvalid: line 2\n')

    def test_blank_and_comments_ignored(self):
        self.check_data(b'TAP version 14\n  \t \n# head\n  # indented\n1..1\nok 1\n', 0, 'ok\n')

    def test_invalid_lines_reported_with_skipped(self):
        self.check_data(b'TAP version 14\nnoise one\n1..0\nnoise two\n', 0, 'skipped\ninvalid: line 2\ninvalid: line 4\n')

    def test_sample_clean(self):
        self.check_data(__import__('pathlib').Path('samples/clean.tap').read_bytes(), 0, 'ok\n')

    def test_sample_skipped(self):
        self.check_data(__import__('pathlib').Path('samples/skipped.tap').read_bytes(), 0, 'skipped: no database\n')

    def test_sample_bad(self):
        self.check_data(__import__('pathlib').Path('samples/bad.tap').read_bytes(), 1, 'fail: line 4: failed-test: 2\n')

