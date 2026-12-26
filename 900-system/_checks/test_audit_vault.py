from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from audit_vault import audit

HEADER = '---\ntitle: Test\ncreated: 2026-10-21\nmodified: 2026-10-21\ntype: concept\ntags: [topic/test, type/concept]\n'


class AuditTests(unittest.TestCase):
    def test_links_aliases_and_code_exclusion(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'a.md').write_text(HEADER+'---\n[[alias]] [[missing]]\n```md\n[[example]]\n```\n')
            (root / 'b.md').write_text(HEADER+'aliases: [alias]\n---\n# B\n')
            issues = audit(root)['issues']
            self.assertEqual([(x['kind'], x['detail']) for x in issues], [('unresolved_wikilink', 'missing')])

    def test_ambiguous_stems_and_missing_relative_file(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for directory in ['x', 'y']:
                (root / directory).mkdir()
                (root / directory / 'b.md').write_text(HEADER+'---\n')
            (root / 'a.md').write_text(HEADER+'---\n[[b]]\n[code](missing.py)\n')
            self.assertEqual(set(audit(root)['issue_counts']), {'ambiguous_wikilink', 'missing_local_link'})

    def test_relative_wikilink_prefers_its_actual_directory(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for directory in ['x', 'y']:
                (root / directory / '_meta').mkdir(parents=True)
                (root / directory / '_meta' / 'learning-path.md').write_text(HEADER+'---\n')
            (root / 'x' / 'overview.md').write_text(HEADER+'---\n[[_meta/learning-path]]\n')
            self.assertEqual(audit(root)['issues'], [])

    def test_invalid_yaml_and_selected_scope(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            a, b = root/'a.md', root/'b.md'
            a.write_text('---\ntitle: [\n---\n')
            b.write_text(HEADER+'---\n')
            self.assertIn('invalid_frontmatter',audit(root)['issue_counts'])
            self.assertEqual(audit(root,[b])['issues'],[])

    def test_math_delimiters_operatorname_and_mermaid_duplicate_nodes(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            bad = root / 'bad.md'
            bad.write_text(
                HEADER
                + '---\n'
                + 'Inline \\(x\\) and \\operatorname{softmax}(x).\n'
                + '```mermaid\nflowchart TD\nA[Start] --> O[Reject]\nB[Run] --> O[Record]\n```\n'
            )
            good = root / 'good.md'
            good.write_text(
                HEADER
                + '---\n'
                + 'Inline $x$ and $\\mathrm{softmax}(x)$.\n'
                + '```mermaid\nflowchart TD\nA[Start] --> R[Reject]\nB[Run] --> O[Record]\n```\n'
            )
            bad_kinds = set(audit(root, [bad])['issue_counts'])
            self.assertEqual(
                bad_kinds,
                {'unsupported_math_delimiter', 'github_operatorname_math', 'mermaid_duplicate_node_label'},
            )
            self.assertEqual(audit(root, [good])['issues'], [])

    def test_github_math_anchors_and_end_node_mermaid(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            doc = root / 'doc.md'
            doc.write_text(
                HEADER
                + '---\n'
                + '# Real Heading\n'
                + '1. Step:\n'
                + '   $$\n'
                + '   \\|a\\| \\, 5\\% \\text{a\\_b}\n'
                + '   $$\n'
                + 'See [bad](#missing-anchor) and [ok](#real-heading).\n'
                + '```mermaid\nflowchart TD\nA --> endNode["First"]\nB --> endNode["Second"]\n```\n'
            )
            kinds = set(audit(root, [doc])['issue_counts'])
            self.assertEqual(
                kinds,
                {
                    'indented_display_math_no_blank_line',
                    'github_math_escaped_punctuation',
                    'github_math_text_underscore',
                    'missing_heading_anchor',
                    'mermaid_duplicate_node_label',
                },
            )
            good = root / 'good_math.md'
            good.write_text(
                HEADER
                + '---\n'
                + '# Clean Heading\n'
                + 'Price is <span>$</span>5 and \\$10 to \\$20 (not math: $10 to $20).\n'
                + '1. Step:\n\n'
                + '   $$\n'
                + '   \\lVert a \\rVert \\thinspace x\n'
                + '   $$\n'
                + 'See [ok](#clean-heading).\n'
                + '```mermaid\nsequenceDiagram\nparticipant S3 as sum(3)\nparticipant S2 as sum(2)\nS3->>S2: call\n```\n'
            )
            self.assertEqual(audit(root, [good])['issues'], [])
            nested = root / 'nested_text.md'
            nested.write_text(HEADER + '---\n$$\n\\text{a_{b}\\_c}\n$$\n')
            self.assertEqual(set(audit(root, [nested])['issue_counts']), {'github_math_text_underscore'})


if __name__ == '__main__': unittest.main()
