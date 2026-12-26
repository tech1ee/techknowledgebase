import itertools,unittest,unicodedata
from trie_models import *
class TrieContracts(unittest.TestCase):
 def test_empty_root_path_and_no_completion(self):
  t=Trie();self.assertTrue(t.has_prefix(''));self.assertEqual(t.count_prefix(''),0);self.assertEqual(t.completions(''),[]);self.assertFalse(t.contains(''));self.assertEqual(t.validate(),1)
 def test_terminal_is_not_just_a_path(self):
  t=Trie();t.insert('card');self.assertFalse(t.contains('car'));self.assertTrue(t.has_prefix('car'));self.assertTrue(t.contains('card'))
 def test_empty_key_insert_delete(self):
  t=Trie();self.assertTrue(t.insert(''));self.assertTrue(t.contains(''));self.assertEqual(t.completions(''),['']);self.assertTrue(t.delete(''));self.assertFalse(t.contains(''));self.assertEqual(t.validate(),1)
 def test_duplicate_insert_does_not_inflate_count(self):
  t=Trie();self.assertTrue(t.insert('car'));self.assertFalse(t.insert('car'));self.assertEqual(t.count_prefix('ca'),1);t.validate()
 def test_shared_prefix_node_count(self):
  t=Trie()
  for w in ['car','cat','card','care']:t.insert(w)
  self.assertEqual(t.validate(),7)
 def test_delete_prefix_returns_removal_not_prunability(self):
  t=Trie();t.insert('car');t.insert('card');self.assertTrue(t.delete('car'));self.assertTrue(t.contains('card'));self.assertFalse(t.contains('car'));self.assertEqual(t.validate(),5)
 def test_delete_longer_retains_shorter(self):
  t=Trie();t.insert('car');t.insert('card');self.assertTrue(t.delete('card'));self.assertTrue(t.contains('car'));self.assertEqual(t.validate(),4)
 def test_delete_last_prunes_to_root(self):
  t=Trie();t.insert('abc');self.assertTrue(t.delete('abc'));self.assertEqual(t.validate(),1);self.assertFalse(t.has_prefix('a'))
 def test_delete_absent_is_not_prefix_delete(self):
  t=Trie();t.insert('card');self.assertFalse(t.delete('car'));self.assertFalse(t.delete('cat'));self.assertTrue(t.contains('card'));t.validate()
 def test_bounded_set_operation_oracle(self):
  words=['','a','ab'];ops=[('add',w)for w in words]+[('del',w)for w in words]
  for sequence in itertools.product(ops,repeat=4):
   t=Trie();expected=set()
   for operation,word in sequence:
    if operation=='add':self.assertEqual(t.insert(word),word not in expected);expected.add(word)
    else:self.assertEqual(t.delete(word),word in expected);expected.discard(word)
    t.validate();self.assertEqual(t.completions(''),sorted(expected))
    for prefix in ['','a','ab','z']:self.assertEqual(t.count_prefix(prefix),sum(w.startswith(prefix)for w in expected))
 def test_case_sensitive(self):
  t=Trie();t.insert('Car');self.assertFalse(t.contains('car'));self.assertTrue(t.contains('Car'))
 def test_raw_canonical_forms_are_distinct(self):
  t=Trie();t.insert('é');self.assertFalse(t.contains('e\u0301'));t.insert('e\u0301');self.assertEqual(t.count_prefix(''),2)
 def test_normalization_is_callers_policy(self):
  t=Trie();t.insert(unicodedata.normalize('NFC','e\u0301'));self.assertTrue(t.contains(unicodedata.normalize('NFC','é')))
 def test_casefold_can_expand(self):self.assertEqual('Straße'.casefold(),'strasse')
 def test_supplementary_scalar_is_one_wildcard(self):
  t=Trie();t.insert('😀');self.assertTrue(t.matches('.'));self.assertFalse(t.matches('..'))
 def test_combining_sequence_is_two_scalars(self):
  t=Trie();t.insert('e\u0301');self.assertFalse(t.matches('.'));self.assertTrue(t.matches('..'))
 def test_lexicographic_scalar_order_not_utf16(self):
  t=Trie();t.insert('😀');t.insert('\ue000');self.assertEqual(t.completions(''),['\ue000','😀'])
 def test_invalid_surrogate_rejected_before_mutation(self):
  t=Trie()
  with self.assertRaises(ValueError):t.insert('a\ud800')
  self.assertEqual(t.validate(),1)
 def test_completion_prefix_order_limit(self):
  t=Trie()
  for w in ['cat','care','card','car','dog']:t.insert(w)
  self.assertEqual(t.completions('ca'),['car','card','care','cat']);self.assertEqual(t.completions('ca',2),['car','card']);self.assertEqual(t.completions('ca',0),[])
 def test_invalid_completion_limit(self):
  for v in [-1,True,1.5]:
   with self.assertRaises(ValueError):Trie().completions('',v)
 def test_long_word_iterative_core(self):
  t=Trie();word='a'*10000;t.insert(word);self.assertTrue(t.contains(word));self.assertEqual(t.completions(''),[word]);self.assertTrue(t.delete(word));self.assertEqual(t.validate(),1)
 def test_wildcard_requires_terminal_and_full_length(self):
  t=Trie();t.insert('card');self.assertFalse(t.matches('...'));self.assertTrue(t.matches('c..d'));self.assertFalse(t.matches('d...'))
 def test_wildcard_empty_matches_only_empty_key(self):
  t=Trie();self.assertFalse(t.matches(''));t.insert('');self.assertTrue(t.matches(''))
 def test_board_basic_ownership(self):
  board=[['a','b'],['c','d']];before=[r[:]for r in board];self.assertEqual(find_board_words(board,['ab','ac','ad','aba','']),['ab','ac']);self.assertEqual(board,before)
 def test_board_reuse_not_allowed(self):self.assertEqual(find_board_words([['a']],['a','aa']),['a'])
 def test_board_literal_marker_and_emoji(self):self.assertEqual(find_board_words([['#','😀']],['#😀','😀#']),['#😀','😀#'])
 def test_board_empty_and_ragged(self):
  self.assertEqual(find_board_words([],['a']),[]);self.assertEqual(find_board_words([[]],['a']),[])
  with self.assertRaises(ValueError):find_board_words([['a'],[]],['a'])
 def test_board_rejects_multi_scalar_cells(self):
  with self.assertRaises(ValueError):find_board_words([['ab']],['ab'])
 def test_board_independent_word_path_oracle(self):
  words=[''.join(x)for n in range(1,6)for x in itertools.product('ab',repeat=n)]
  def possible(board,word):
   def visit(r,c,i,seen):
    if not(0<=r<2 and 0<=c<2)or(r,c)in seen or board[r][c]!=word[i]:return False
    if i==len(word)-1:return True
    return any(visit(r+dr,c+dc,i+1,seen|{(r,c)})for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)])
   return any(visit(r,c,0,set())for r in range(2)for c in range(2))
  for cells in itertools.product('ab',repeat=4):
   board=[list(cells[:2]),list(cells[2:])];self.assertEqual(find_board_words(board,words),sorted(w for w in words if possible(board,w)))
 def test_prefix_suffix_basic_duplicates_latest_index(self):
  f=PrefixSuffixFilter(['apple','ample','apple']);self.assertEqual(f.query('a','le'),2);self.assertEqual(f.query('am','le'),1);self.assertEqual(f.query('z',''),-1)
 def test_prefix_suffix_empty_and_literal_separator(self):
  words=['','a#b','😀'];f=PrefixSuffixFilter(words)
  for pre,suf in [('',''),('a#','b'),('','😀'),('😀','')]:self.assertEqual(f.query(pre,suf),max((i for i,w in enumerate(words)if w.startswith(pre)and w.endswith(suf)),default=-1))
 def test_prefix_suffix_direct_filter_oracle(self):
  words=['','a','ab','ba','a#','😀a'];f=PrefixSuffixFilter(words)
  probes=['','a','b','ab','#','😀','😀a','z']
  for p in probes:
   for s in probes:self.assertEqual(f.query(p,s),max((i for i,w in enumerate(words)if w.startswith(p)and w.endswith(s)),default=-1))
 def test_cached_count_validator_rejects_corruption(self):
  t=Trie();t.insert('a');t.root.words=99
  with self.assertRaises(AssertionError):t.validate()

if __name__=='__main__':unittest.main()
