"""Independent full-suffix, substring, palindrome and dictionary references."""
import itertools,unittest
from dataclasses import FrozenInstanceError
from string_index_models import SuffixIndex,AhoCorasick,Match,manacher,SuffixAutomaton

def words(alpha,limit):return [''.join(x)for n in range(limit+1)for x in itertools.product(alpha,repeat=n)]
def starts(s,p):return tuple(i for i in range(len(s)+1)if s.startswith(p,i))
def substrings(s):return {s[i:j]for i in range(len(s))for j in range(i+1,len(s)+1)}
def common(a,b):
    i=0
    while i<min(len(a),len(b))and a[i]==b[i]:i+=1
    return i

def ac_reference(text,patterns):return sorted(Match(i+len(p),pid,i)for pid,p in enumerate(patterns)for i in starts(text,p))
def palindrome_reference(s):
    spans=[(i,j-i)for i in range(len(s))for j in range(i+1,len(s)+1)if s[i:j]==s[i:j][::-1]]
    longest=min(spans,key=lambda p:(-p[1],p[0]))if spans else(0,0)
    return spans,longest

class IndexChecks(unittest.TestCase):
    def test_suffix_all_ternary7_sorted_full_suffix_reference(self):
        for s in words('abc',7):self.assertEqual(SuffixIndex(s).sa,tuple(sorted(range(len(s)),key=lambda i:s[i:])))
    def test_kasai_all_binary8_direct_adjacent_prefixes(self):
        for s in words('ab',8):
            x=SuffixIndex(s);want=(0,)+tuple(common(s[a:],s[b:])for a,b in zip(x.sa,x.sa[1:]))if s else();self.assertEqual(x.lcp,want)
    def test_suffix_search_all_binary6_patterns4(self):
        for s in words('ab',6):
            x=SuffixIndex(s)
            for p in words('ab',4):self.assertEqual(x.find_all(p,text_order=True),starts(s,p))
    def test_suffix_lex_order_interval_not_earliest_text_hit(self):
        x=SuffixIndex('banana');self.assertEqual(x.interval('ana'),(1,3));self.assertEqual(x.find_all('ana'),(3,1));self.assertEqual(x.find_all('ana',text_order=True),(1,3))
    def test_suffix_distinct_and_repeat_all_binary7(self):
        for s in words('ab',7):
            x=SuffixIndex(s);actual=substrings(s);self.assertEqual(x.distinct_count(),len(actual));repeat=[p for p in actual if len(starts(s,p))>=2];length=max(map(len,repeat),default=0);self.assertEqual(len(x.longest_repeated()),length)
    def test_suffix_pair_lcp_all_binary5_empty_boundary(self):
        for s in words('ab',5):
            x=SuffixIndex(s)
            for i in range(len(s)+1):
                for j in range(len(s)+1):self.assertEqual(x.lcp_suffixes(i,j),common(s[i:],s[j:]))
    def test_suffix_unicode_nul_and_hash_no_reserved_symbols(self):
        for s in ['\0$#\0','😀a😀','é\u0301a','\ud800x\ud800']:
            x=SuffixIndex(s);self.assertEqual(x.sa,tuple(sorted(range(len(s)),key=lambda i:s[i:])));self.assertEqual(x.distinct_count(),len(substrings(s)))
    def test_suffix_empty_single_snapshot_and_invalid_domains(self):
        x=SuffixIndex('');self.assertEqual((x.sa,x.lcp,x.find_all(''),x.distinct_count()),((),(),(0,),0));self.assertEqual(SuffixIndex('x').sa,(0,))
        with self.assertRaises(FrozenInstanceError):x.text='a'
        with self.assertRaises(ValueError):SuffixIndex(b'a')
        with self.assertRaises(ValueError):x.lcp_suffixes(-1,0)
        with self.assertRaises(ValueError):x.find_all('a',text_order=1)
    def test_suffix_deep10000_repeated_no_suffix_copies(self):
        x=SuffixIndex('a'*10000);self.assertEqual(x.sa[0],9999);self.assertEqual(x.sa[-1],0);self.assertEqual(x.lcp[-1],9999);self.assertEqual(x.distinct_count(),10000)
    def test_aho_all_small_dictionary_subsets_vs_direct(self):
        pool=['','a','b','aa','ab','ba','bb']
        for mask in range(128):
            patterns=[p for i,p in enumerate(pool)if mask>>i&1];x=AhoCorasick(patterns)
            for s in words('ab',4):self.assertEqual(sorted(x.search(s)),ac_reference(s,patterns))
    def test_aho_she_he_hers_failure_path(self):
        pats=['he','she','his','hers'];x=AhoCorasick(pats);self.assertEqual(sorted(x.search('ushers')),ac_reference('ushers',pats));self.assertEqual([(m.pattern_id,m.start,m.end)for m in x.search('ushers')],[(1,1,4),(0,2,4),(3,2,6)])
    def test_aho_stream_all256_partitions_overlap_empty_outputs(self):
        pats=['','ababa','aba','ba',''];s='ababababa';x=AhoCorasick(pats)
        for mask in range(256):
            matcher=x.matcher();out=matcher.feed('');start=0
            for end in range(1,len(s)+1):
                if end==len(s)or mask>>(end-1)&1:out+=matcher.feed(s[start:end])+matcher.feed('');start=end
            self.assertEqual(sorted(out),ac_reference(s,pats));self.assertEqual(matcher.offset,len(s))
    def test_aho_duplicate_ids_not_map_coalesced(self):
        pats=['a','a',''];x=AhoCorasick(pats);self.assertEqual(sorted(x.search('aa')),ac_reference('aa',pats));self.assertEqual(len(x.search('aa')),7)
    def test_aho_empty_dictionary_alphabet_and_text(self):
        self.assertEqual(AhoCorasick([]).search('xyz'),());self.assertEqual(AhoCorasick(['']).search(''),(Match(0,0,0),));self.assertEqual(len(AhoCorasick(['','']).search('x')),4)
    def test_aho_unknown_tokens_reset_and_unicode_offsets(self):
        pats=['😀','a😀','\0','#'];s='a😀x😀\0#';self.assertEqual(sorted(AhoCorasick(pats).search(s)),ac_reference(s,pats))
    def test_aho_no_inherited_output_copies_for_suffix_dictionary(self):
        patterns=['a'*i for i in range(1,101)];x=AhoCorasick(patterns);self.assertEqual(sum(map(len,x.outputs)),100);self.assertEqual(len(x.transitions),101);self.assertEqual(len(x.search('a'*100)),5050)
    def test_aho_freeze_fresh_search_and_matcher_isolation(self):
        pats=['a'];x=AhoCorasick(pats);pats.append('b');self.assertEqual(x.patterns,('a',));self.assertEqual(x.search('aa'),x.search('aa'))
        a=x.matcher();b=x.matcher();self.assertEqual(a.feed('a'),b.feed('a'))
        with self.assertRaises(FrozenInstanceError):x.patterns=('x',)
        with self.assertRaises(TypeError):x.alphabet['x']=2
        with self.assertRaises(ValueError):AhoCorasick([b'a'])
    def test_manacher_all_ternary7_complete_palindrome_reference(self):
        for s in words('abc',7):
            r=manacher(s);spans,longest=palindrome_reference(s);self.assertEqual(r.longest,longest);self.assertEqual(r.count,len(spans))
            radii_spans={(i-k+1,2*k-1)for i,d in enumerate(r.odd)for k in range(1,d+1)}|{(i-k,2*k)for i,d in enumerate(r.even)for k in range(1,d+1)};self.assertEqual(radii_spans,set(spans))
    def test_manacher_explicit_odd_even_boundary_and_tie(self):
        self.assertEqual(manacher('abba').even,(0,0,2,0));self.assertEqual(manacher('abacaba').odd,(1,2,1,4,1,2,1));self.assertEqual(manacher('babad').longest,(0,3));self.assertEqual(manacher('').longest,(0,0))
    def test_manacher_separator_characters_and_unicode_tokens(self):
        for s in ['#a#a#','\0$$\0','😀a😀','e\u0301e']:
            r=manacher(s);spans,longest=palindrome_reference(s);self.assertEqual((r.count,r.longest),(len(spans),longest))
    def test_manacher_10000_equal_compact_quadratic_count(self):
        r=manacher('a'*10000);self.assertEqual(r.longest,(0,10000));self.assertEqual(r.count,10000*10001//2);self.assertEqual(len(r.odd)+len(r.even),20000)
    def test_sam_all_binary7_membership_occurrences_distinct_and_suffixes(self):
        for s in words('ab',7):
            x=SuffixAutomaton(s);self.assertEqual(x.distinct_count(),len(substrings(s)))
            if len(s)>=2:self.assertLessEqual(len(x.length),2*len(s)-1)
            if len(s)>=3:self.assertLessEqual(sum(map(len,x.transitions)),3*len(s)-4)
            for p in words('ab',4):self.assertEqual(x.contains(p),bool(starts(s,p)));self.assertEqual(x.count_occurrences(p),len(starts(s,p)));self.assertEqual(x.is_suffix(p),s.endswith(p))
    def test_sam_clone_zero_seeds_occurrences_all_ternary5(self):
        clone_seen=False
        for s in words('abc',5):
            x=SuffixAutomaton(s);clone_seen|=x.clones>0
            for p in substrings(s):self.assertEqual(x.count_occurrences(p),len(starts(s,p)))
        self.assertTrue(clone_seen)
    def test_sam_endpos_class_intervals_and_count_identity(self):
        for s in words('ab',6):
            x=SuffixAutomaton(s);endpos={};by_state={}
            for p in substrings(s):
                state=x._state(p);by_state.setdefault(state,[]).append(p);endpos[p]=frozenset(i+len(p)-1 for i in starts(s,p))
            for state,ps in by_state.items():
                self.assertEqual(len({endpos[p]for p in ps}),1);self.assertEqual(sorted(map(len,ps)),list(range(x.length[x.link[state]]+1,x.length[state]+1)))
    def test_sam_lcs_all_binary_pairs_through4_direct_substrings(self):
        for a in words('ab',4):
            x=SuffixAutomaton(a);left=substrings(a)
            for b in words('ab',4):r=x.longest_common_substring(b);want=max(map(len,left&substrings(b)),default=0);self.assertEqual(len(r),want);self.assertIn(r,a);self.assertIn(r,b)
    def test_sam_suffix_language_differs_from_all_substring_paths(self):
        x=SuffixAutomaton('ababa');self.assertTrue(x.contains('bab'));self.assertFalse(x.is_suffix('bab'));self.assertEqual(x.count_occurrences('aba'),2);self.assertEqual(x.count_occurrences(''),6)
    def test_sam_repeated_queries_do_not_reaggregate(self):
        x=SuffixAutomaton('abbb');before=x.occurrences
        for _ in range(5):self.assertEqual(x.count_occurrences('b'),3);self.assertEqual(x.distinct_count(),7)
        self.assertEqual(x.occurrences,before)
        with self.assertRaises(FrozenInstanceError):x.text='a'
        with self.assertRaises(TypeError):x.transitions[0]['x']=1
    def test_sam_unicode_empty_and_unknown(self):
        for s in ['','😀a😀','\0#\0','\ud800\ud800']:
            x=SuffixAutomaton(s);self.assertEqual(x.distinct_count(),len(substrings(s)));self.assertEqual(x.count_occurrences(''),len(s)+1);self.assertEqual(x.count_occurrences('!'),0)
    def test_sam_deep10000_state_edge_bounds_and_counts(self):
        x=SuffixAutomaton('a'*10000);self.assertLessEqual(len(x.length),20000);self.assertLessEqual(sum(map(len,x.transitions)),30000);self.assertEqual(x.count_occurrences('aaa'),9998);self.assertEqual(x.distinct_count(),10000)
    def test_suffix_and_sam_agree_with_independent_distinct_set(self):
        for s in words('abc',5):self.assertEqual(SuffixIndex(s).distinct_count(),len(substrings(s)));self.assertEqual(SuffixAutomaton(s).distinct_count(),len(substrings(s)))

if __name__=='__main__':unittest.main()
