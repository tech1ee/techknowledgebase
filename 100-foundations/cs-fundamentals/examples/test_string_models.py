"""Exhaustive direct matching and forced-collision references for string contracts."""
import itertools,unittest
from string_models import prefix_function,z_function,KMPMatcher,naive_search,kmp_search,z_search,polynomial_hash,window_hashes,rabin_karp,multi_rabin_karp,borders,repetition_period

def words(alphabet,limit):
    return [''.join(s)for n in range(limit+1)for s in itertools.product(alphabet,repeat=n)]
def direct(text,pattern):return tuple(i for i in range(len(text)+1)if text.startswith(pattern,i))
def brute_prefix(s):return tuple(max([0]+[j for j in range(1,i+1)if s[:j]==s[i-j+1:i+1]])for i in range(len(s)))
def brute_z(s):
    out=[]
    for i in range(len(s)):
        j=0
        while i+j<len(s)and s[j]==s[i+j]:j+=1
        out.append(j)
    return tuple(out)

class StringChecks(unittest.TestCase):
    def test_all_binary_texts6_patterns4_match_direct(self):
        for text in words('ab',6):
            for p in words('ab',4):
                want=direct(text,p)
                self.assertEqual(naive_search(text,p).positions,want);self.assertEqual(kmp_search(text,p).positions,want);self.assertEqual(z_search(text,p),want);self.assertEqual(rabin_karp(text,p).positions,want)
    def test_prefix_all_ternary_strings7_against_all_borders(self):
        for s in words('abc',7):self.assertEqual(prefix_function(s),brute_prefix(s))
    def test_z_all_ternary_strings7_against_direct_prefixes(self):
        for s in words('abc',7):self.assertEqual(z_function(s),brute_z(s))
    def test_prefix_corrected_AABAAAB_trace(self):
        self.assertEqual(prefix_function('AABAAAB'),(0,1,0,1,2,2,3));self.assertEqual(z_function('AABAAAB'),(7,1,0,2,3,1,0))
    def test_decrement_fallback_invents_nonborder(self):
        s='ababaa';pi=[0]*len(s)
        for i in range(1,len(s)):
            j=pi[i-1]
            while j and s[i]!=s[j]:j-=1
            if s[i]==s[j]:j+=1
            pi[i]=j
        self.assertEqual(pi[-1],3);self.assertEqual(prefix_function(s)[-1],1)
    def test_all_small_stream_chunk_splits(self):
        for text in words('ab',5):
            for p in ['a','b','aa','ab','aba']:
                for split in range(len(text)+1):
                    matcher=KMPMatcher(p);hits=matcher.feed(text[:split])+matcher.feed('')+matcher.feed(text[split:]);self.assertEqual(hits,direct(text,p));self.assertEqual(matcher.offset,len(text))
    def test_stream_all_partitions_cross_boundaries_and_overlap(self):
        text='ababababa';p='ababa'
        for mask in range(1<<(len(text)-1)):
            ends=[i+1 for i in range(len(text)-1)if mask>>i&1]+[len(text)];matcher=KMPMatcher(p);hits=();start=0
            for end in ends:hits+=matcher.feed(text[start:end]);start=end
            self.assertEqual(hits,(0,2,4))
    def test_stream_refuses_empty_and_nonstring_chunks(self):
        for p in ['',b'a',None]:
            with self.assertRaises(ValueError):KMPMatcher(p)
        matcher=KMPMatcher('a')
        with self.assertRaises(ValueError):matcher.feed(b'a')
        self.assertEqual((matcher.offset,matcher.comparisons),(0,0))
    def test_empty_matches_all_boundaries_and_pattern_longer(self):
        for text,p,want in [('', '',(0,)),('ab','',(0,1,2)),('','a',()),('ab','abc',())]:
            for fn in [naive_search,kmp_search,rabin_karp]:self.assertEqual(fn(text,p).positions,want)
            self.assertEqual(z_search(text,p),want)
    def test_separator_hash_dollar_nul_all_strings(self):
        for text in words('#$\0',4):
            for p in words('#$\0',2):self.assertEqual(z_search(text,p),direct(text,p))
    def test_unicode_codepoints_offsets_supplementary(self):
        text='😀a😀a';p='a';want=(1,3)
        self.assertEqual(kmp_search(text,p).positions,want);self.assertEqual(z_search(text,p),want);self.assertEqual(rabin_karp(text,p).positions,want)
    def test_canonical_equivalence_is_not_raw_equality(self):
        self.assertEqual(kmp_search('e\u0301','é').positions,());self.assertEqual(kmp_search('é','é').positions,(0,));self.assertEqual(kmp_search('🇰🇿','🇿').positions,(1,))
    def test_search_comparisons_include_failed_equality(self):
        self.assertEqual(naive_search('AAAAAB','AAAB').comparisons,12);self.assertEqual(kmp_search('AAAAAB','AAAB').comparisons,8)
        self.assertEqual(naive_search('ABCABCABD','ABCABD').comparisons,14)
    def test_kmp_comparison_aggregate_linear_not_per_character(self):
        for text in words('ab',6):
            for p in words('ab',4)[1:]:self.assertLessEqual(kmp_search(text,p).comparisons,2*len(text))
    def test_rolling_hash_all_small_windows_independent_polynomial(self):
        for text in words('a\0😀',4):
            for width in range(6):
                for i,value in window_hashes(text,width,31,101):self.assertEqual(value,sum((ord(c)+1)*31**(width-1-j)for j,c in enumerate(text[i:i+width]))%101)
    def test_rolling_corrected_numerical_CAT_ATS(self):
        self.assertEqual(polynomial_hash('CAT'),67479);self.assertEqual(polynomial_hash('ATS'),66145)
        self.assertEqual(list(window_hashes('CATS',3)),[(0,67479),(1,66145)])
    def test_forced_collisions_verified_without_false_hits(self):
        self.assertEqual(polynomial_hash('ab',1,2),polynomial_hash('ba',1,2));r=rabin_karp('aba','ab',1,2)
        self.assertEqual(r.positions,(0,));self.assertEqual(r.candidates,2)
    def test_verified_hash_quadratic_from_real_matches(self):
        r=rabin_karp('a'*100,'a'*50);self.assertEqual(len(r.positions),51);self.assertEqual(r.comparisons,2550);self.assertEqual(kmp_search('a'*100,'a'*50).comparisons,100)
    def test_arbitrary_precision_hash_parameters_and_negative_removal(self):
        base=2**100+1;mod=2**127-1;text='\uffff\0😀a'
        for i,h in window_hashes(text,2,base,mod):self.assertEqual(h,polynomial_hash(text[i:i+2],base,mod));self.assertGreaterEqual(h,0)
        self.assertEqual(rabin_karp(text,'\0😀',base,mod).positions,(1,))
    def test_invalid_hash_domains(self):
        for base,mod in [(0,7),(-1,7),(7,7),(1,1),(True,7),(1,2.5)]:
            with self.assertRaises(ValueError):polynomial_hash('a',base,mod)
        for width in [-1,True,1.5]:
            with self.assertRaises(ValueError):list(window_hashes('abc',width))
    def test_multi_all_small_patterns_mixed_lengths_against_direct(self):
        patterns=words('ab',3)+['a','', '#']
        for text in words('ab',5):self.assertEqual(multi_rabin_karp(text,patterns,1,2),{p:direct(text,p)for p in patterns})
    def test_multi_duplicate_pattern_keys_do_not_duplicate_hits(self):
        self.assertEqual(multi_rabin_karp('aaaa',['aa','aa','a','aa']),{'aa':(0,1,2),'a':(0,1,2,3)});self.assertEqual(multi_rabin_karp('a',[]),{})
    def test_borders_and_exact_period_all_small_strings(self):
        for s in words('ab',7):
            self.assertEqual(borders(s),tuple(i for i in range(1,len(s))if s[:i]==s[-i:]))
            valid=[i for i in range(1,len(s)+1)if len(s)%i==0 and s[:i]*(len(s)//i)==s];self.assertEqual(repetition_period(s),min(valid)if valid else 0)
    def test_period_candidate_requires_divisibility(self):
        self.assertEqual(5-prefix_function('ababa')[-1],2);self.assertEqual(repetition_period('ababa'),5);self.assertEqual(repetition_period('ababab'),2);self.assertEqual(borders('aaaa'),(1,2,3))

if __name__=='__main__':unittest.main()
