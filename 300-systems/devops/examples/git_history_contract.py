"""Real Git exercises in owned temporary repositories; no account or network use."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

ENV = dict({key: value for key, value in os.environ.items() if not key.startswith('GIT_')},
           GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
           GIT_TERMINAL_PROMPT='0', GIT_AUTHOR_NAME='Fixture',
           GIT_AUTHOR_EMAIL='fixture@example.invalid', GIT_COMMITTER_NAME='Fixture',
           GIT_COMMITTER_EMAIL='fixture@example.invalid', GIT_EDITOR='true')


def git(path, *args, ok=True):
    result = subprocess.run(['git', '-C', str(path), *args], env=ENV,
                            text=True, capture_output=True)
    if ok and result.returncode:
        raise AssertionError((args, result.stdout, result.stderr))
    return result


class HistoryContracts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='git-contract-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        git(self.repo, 'init', '--template=', '-b', 'main')
        self.commit('note.txt', 'base\n', 'initial')
        self.base = self.sha()

    def sha(self, ref='HEAD', repo=None):
        return git(repo or self.repo, 'rev-parse', ref).stdout.strip()

    def commit(self, file, text, message, repo=None):
        repo = repo or self.repo
        (repo / file).write_text(text)
        git(repo, 'add', '--', file)
        git(repo, 'commit', '-m', message)
        return self.sha(repo=repo)

    def topic(self):
        git(self.repo, 'switch', '-c', 'topic')
        return self.commit('feature.txt', 'feature\n', 'feature')

    def ancestor(self, a, b):
        return git(self.repo, 'merge-base', '--is-ancestor', a, b, ok=False).returncode == 0

    def diverge(self):
        tip = self.topic()
        git(self.repo, 'switch', 'main')
        self.commit('main.txt', 'main\n', 'main evolves')
        return tip

    def conflict(self):
        git(self.repo, 'switch', '-c', 'topic')
        self.commit('note.txt', 'topic\n', 'topic edit')
        git(self.repo, 'switch', 'main')
        self.commit('note.txt', 'main\n', 'main edit')

    def test_branch_is_a_reference_not_a_copy(self):
        git(self.repo, 'branch', 'topic')
        self.assertEqual(self.sha('topic'), self.base)
        self.commit('note.txt', 'main\n', 'advance')
        self.assertEqual(self.sha('topic'), self.base)

    def test_fast_forward_has_no_merge_commit(self):
        tip = self.topic(); git(self.repo, 'switch', 'main')
        git(self.repo, 'merge', '--ff-only', 'topic')
        self.assertEqual(self.sha(), tip)
        self.assertEqual(self.sha('HEAD^'), self.base)

    def test_merge_preserves_both_parents(self):
        tip = self.diverge(); previous = self.sha()
        git(self.repo, 'merge', '--no-ff', 'topic', '-m', 'merge')
        self.assertEqual(self.sha('HEAD^1'), previous)
        self.assertEqual(self.sha('HEAD^2'), tip)

    def test_squash_retains_content_not_topic_ancestry(self):
        tip = self.diverge()
        git(self.repo, 'merge', '--squash', 'topic')
        git(self.repo, 'commit', '-m', 'squashed feature')
        self.assertTrue((self.repo/'feature.txt').exists())
        self.assertFalse(self.ancestor(tip, 'HEAD'))

    def test_textual_merge_success_can_break_behavior(self):
        self.commit('app.py', 'def denominator(): return 1\n', 'helper')
        git(self.repo, 'switch', '-c', 'topic')
        self.commit('use.py', 'from app import denominator\nvalue = 10 / denominator()\n', 'new use')
        git(self.repo, 'switch', 'main')
        self.commit('app.py', 'def denominator(): return 0\n', 'new behavior')
        git(self.repo, 'merge', 'topic', '-m', 'merge without text conflict')
        result = subprocess.run(['python3', 'use.py'], cwd=self.repo, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('ZeroDivisionError', result.stderr)

    def test_merge_abort_restores_premerge_commit(self):
        self.conflict(); previous = self.sha()
        self.assertNotEqual(git(self.repo, 'merge', 'topic', ok=False).returncode, 0)
        self.assertIn('UU note.txt', git(self.repo, 'status', '--short').stdout)
        git(self.repo, 'merge', '--abort')
        self.assertEqual(self.sha(), previous)
        self.assertEqual((self.repo/'note.txt').read_text(), 'main\n')

    def test_rebase_rewrites_commit_and_replays_content(self):
        tip = self.diverge(); parent = self.sha()
        git(self.repo, 'switch', 'topic'); git(self.repo, 'rebase', 'main')
        self.assertNotEqual(self.sha(), tip)
        self.assertEqual(self.sha('HEAD^'), parent)
        self.assertEqual((self.repo/'feature.txt').read_text(), 'feature\n')

    def test_rebase_abort_restores_original_topic(self):
        self.conflict(); git(self.repo, 'switch', 'topic'); previous = self.sha()
        self.assertNotEqual(git(self.repo, 'rebase', 'main', ok=False).returncode, 0)
        git(self.repo, 'rebase', '--abort')
        self.assertEqual(self.sha(), previous)
        self.assertEqual((self.repo/'note.txt').read_text(), 'topic\n')

    def test_revert_adds_history_instead_of_removing_commit(self):
        bad = self.commit('feature.txt', 'feature\n', 'feature')
        git(self.repo, 'revert', '--no-edit', bad)
        self.assertTrue(self.ancestor(bad, 'HEAD'))
        self.assertFalse((self.repo/'feature.txt').exists())

    def test_merge_revert_uses_explicit_first_parent(self):
        self.diverge(); git(self.repo, 'merge', '--no-ff', 'topic', '-m', 'merge')
        merged = self.sha(); git(self.repo, 'revert', '--no-edit', '-m', '1', merged)
        self.assertTrue((self.repo/'main.txt').exists())
        self.assertFalse((self.repo/'feature.txt').exists())
        self.assertTrue(self.ancestor(merged, 'HEAD'))

    def test_soft_reset_preserves_staged_content(self):
        self.commit('note.txt', 'new\n', 'new')
        git(self.repo, 'reset', '--soft', 'HEAD^')
        self.assertEqual(self.sha(), self.base)
        self.assertIn('M\tnote.txt', git(self.repo, 'diff', '--cached', '--name-status').stdout)
        self.assertEqual(git(self.repo, 'diff').stdout, '')

    def test_mixed_reset_unstages_without_discarding_worktree(self):
        self.commit('note.txt', 'new\n', 'new')
        git(self.repo, 'reset', '--mixed', 'HEAD^')
        self.assertEqual(git(self.repo, 'diff', '--cached').stdout, '')
        self.assertEqual((self.repo/'note.txt').read_text(), 'new\n')
        self.assertTrue(git(self.repo, 'diff').stdout)

    def test_head_reflog_can_recover_owned_deleted_topic(self):
        tip = self.topic(); git(self.repo, 'switch', 'main')
        git(self.repo, 'branch', '-D', 'topic')
        self.assertIn(tip, git(self.repo, 'reflog', '--format=%H', 'HEAD').stdout)
        git(self.repo, 'branch', 'recovered', tip)
        self.assertEqual(self.sha('recovered'), tip)

    def test_cherry_pick_copies_change_with_new_parent(self):
        tip = self.diverge(); parent = self.sha()
        git(self.repo, 'cherry-pick', tip)
        self.assertNotEqual(self.sha(), tip)
        self.assertEqual(self.sha('HEAD^'), parent)
        self.assertTrue((self.repo/'feature.txt').exists())

    def remote_pair(self):
        remote = self.root/'remote.git'
        git(self.root, 'init', '--bare', '--template=', '-b', 'main', str(remote))
        git(self.repo, 'remote', 'add', 'origin', str(remote))
        git(self.repo, 'push', '-u', 'origin', 'main')
        peer = self.root/'peer'; git(self.root, 'clone', '--template=', str(remote), str(peer))
        return remote, peer

    def test_fetch_updates_tracking_ref_not_local_main(self):
        remote, peer = self.remote_pair()
        new = self.commit('peer.txt', 'peer\n', 'peer update', peer)
        git(peer, 'push', 'origin', 'main'); git(self.repo, 'fetch', 'origin')
        self.assertEqual(self.sha('origin/main'), new)
        self.assertEqual(self.sha('main'), self.base)

    def test_pinned_force_lease_refuses_unobserved_remote_update(self):
        remote, peer = self.remote_pair(); observed = self.sha('origin/main')
        self.commit('local.txt', 'local\n', 'local')
        git(self.repo, 'commit', '--amend', '-m', 'rewritten local')
        new = self.commit('peer.txt', 'peer\n', 'peer update', peer)
        git(peer, 'push', 'origin', 'main')
        result = git(self.repo, 'push', '--force-with-lease=refs/heads/main:'+observed,
                     'origin', 'HEAD:refs/heads/main', ok=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.sha('main', remote), new)


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(HistoryContracts)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps({'git': subprocess.check_output(['git','--version'], text=True).strip(),
                      'checks': result.testsRun, 'passed': result.wasSuccessful(),
                      'scope': 'Owned temporary working/bare repositories, local peers and fictional identity; global/system configuration excluded. No hosted PR, merge queue, feature provider, CI or production rollback execution.'}))
    raise SystemExit(not result.wasSuccessful())
