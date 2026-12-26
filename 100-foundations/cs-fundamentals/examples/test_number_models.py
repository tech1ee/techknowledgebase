"""Independent exact arithmetic, residue enumeration and Pascal references."""
import math,itertools,unittest
from dataclasses import FrozenInstanceError
from number_models import gcd,lcm,extended_gcd,canonical,mod_mul,mod_pow,inverse,mod_divide,Congruence,linear_congruence,crt,trial_prime,prime64,sieve,factorize,totient,PrimeBinomial

def direct_prime(n):return n>=2 and all(n%d for d in range(2,math.isqrt(n)+1))
def pascal(limit):
    rows=[[1]]
    for n in range(1,limit+1):rows.append([1]+[rows[-1][i-1]+rows[-1][i]for i in range(1,n)]+[1])
    return rows

class NumberChecks(unittest.TestCase):
    def test_gcd_all_signed_pairs_and_zeros(self):
        for a in range(-30,31):
            for b in range(-30,31):self.assertEqual(gcd(a,b),math.gcd(a,b));self.assertGreaterEqual(gcd(a,b),0)
    def test_bezout_all_signed_pairs_identity(self):
        for a in range(-40,41):
            for b in range(-40,41):z=extended_gcd(a,b);self.assertEqual(z.gcd,math.gcd(a,b));self.assertEqual(a*z.x+b*z.y,z.gcd)
    def test_long_minimum_and_arbitrary_exact_coefficients(self):
        a=-2**63;b=2**100+123;z=extended_gcd(a,b);self.assertEqual(a*z.x+b*z.y,math.gcd(a,b));self.assertEqual(gcd(a,0),2**63)
    def test_lcm_all_signed_pairs_matches_exact_reference(self):
        for a in range(-20,21):
            for b in range(-20,21):self.assertEqual(lcm(a,b),math.lcm(a,b))
        self.assertEqual(lcm(2**100,3**80),2**100*3**80)
    def test_normalized_modulus_and_invalid_domains(self):
        self.assertEqual(canonical(-10,7),4);self.assertEqual(canonical(123,1),0)
        for fn,args in [(gcd,(True,1)),(lcm,(1.0,2)),(extended_gcd,(1,False)),(canonical,(1,0)),(canonical,(1,-1))]:
            with self.assertRaises(ValueError):fn(*args)
    def test_modular_products_all_signed_small_residues(self):
        for a,b,m in itertools.product(range(-12,13),range(-12,13),range(1,15)):self.assertEqual(mod_mul(a,b,m),(a*b)%m)
    def test_overflow_counterexample_and_beyond_long_products(self):
        self.assertLess(10**18,2**63-1);m=2**63-1;expected=((m-1)*(m-1))%m;self.assertEqual(expected,1);wrapped=(((m-1)*(m-1)+2**63)%2**64)-2**63;self.assertNotEqual(wrapped%m,expected);self.assertEqual(mod_mul(m-1,m-1,m),1)
    def test_binary_power_all_small_values_against_builtin(self):
        for a,e,m in itertools.product(range(-8,9),range(21),range(1,20)):self.assertEqual(mod_pow(a,e,m),pow(a,e,m))
    def test_power_huge_exponent_and_zero_zero_modulus_one(self):
        a=2**120+7;e=2**100+13;m=2**127-1;self.assertEqual(mod_pow(a,e,m),pow(a,e,m));self.assertEqual(mod_pow(0,0,1),0);self.assertEqual(mod_pow(0,0,7),1)
        for args in [(2,-1,7),(2,2,0),(2,True,7)]:
            with self.assertRaises(ValueError):mod_pow(*args)
    def test_inverse_all_small_units_and_nonunits(self):
        for m in range(2,40):
            for a in range(-40,41):
                want=[x for x in range(m)if a*x%m==1]
                if want:self.assertEqual(inverse(a,m),want[0])
                else:
                    with self.assertRaises(ValueError):inverse(a,m)
    def test_division_is_unique_inverse_not_integer_quotient(self):
        self.assertEqual(mod_divide(10,3,7),1);self.assertNotEqual((10//3)%7,1);self.assertEqual(inverse(3,10),7);self.assertNotEqual(pow(3,8,10),7)
        with self.assertRaises(ValueError):mod_divide(8,6,14)
        with self.assertRaises(ValueError):inverse(1,1)
    def test_linear_congruence_all_small_residue_solutions(self):
        for a,b,m in itertools.product(range(-8,9),range(-8,9),range(1,15)):
            result=linear_congruence(a,b,m);want=[x for x in range(m)if (b*x-a)%m==0];actual=[]if result is None else[x for x in range(m)if result.contains(x)];self.assertEqual(actual,want)
    def test_crt_all_moduli_through9_pairs_bruteforce(self):
        for m,n in itertools.product(range(1,10),repeat=2):
            period=math.lcm(m,n)
            for a,b in itertools.product(range(m),range(n)):
                want=[x for x in range(period)if x%m==a and x%n==b];r=crt([(a,m),(b,n)])
                self.assertEqual(None if r is None else(r.residue,r.period),None if not want else(want[0],period))
    def test_crt_three_constraints_negative_redundant_and_incompatible(self):
        self.assertEqual(crt([(2,3),(3,5),(2,7)]),Congruence(23,105));self.assertEqual(crt([(2,6),(8,14)]),Congruence(8,42));self.assertIsNone(crt([(1,2),(0,4)]));self.assertEqual(crt([(-1,5),(4,5),(99,1)]),Congruence(4,5));self.assertEqual(crt([]),Congruence(0,1))
    def test_crt_large_result_period_and_canonical_witness(self):
        moduli=[2**40,3**30,5**25];wanted=2**150+7;r=crt([(wanted,m)for m in moduli]);self.assertEqual(r.period,math.prod(moduli));self.assertTrue(all(r.residue%m==wanted%m for m in moduli));self.assertTrue(0<=r.residue<r.period)
    def test_congruence_and_crt_invalid_domains(self):
        for args in [(-1,3),(3,3),(0,0),(True,2)]:
            with self.assertRaises(ValueError):Congruence(*args)
        for equations in [[(1,0)],[(1,-1)],[(1,True)],[(1,)]]:
            with self.assertRaises(ValueError):crt(equations)
    def test_trial_primality_signed_small_reference(self):
        for n in range(-20,2000):self.assertEqual(trial_prime(n),direct_prime(n))
    def test_miller_rabin_all_small_against_trial_division(self):
        for n in range(10000):self.assertEqual(prime64(n),direct_prime(n))
    def test_miller_rabin_carmichael_and_strong_pseudoprimes(self):
        for n in [341,561,1105,1729,2465,2821,6601,3215031751,341550071728321,3825123056546413051,2**64-1]:self.assertFalse(prime64(n))
        for n in [2,3,37,97,2**61-1,18446744073709551557]:self.assertTrue(prime64(n))
    def test_miller_rabin_explicit_unsigned64_domain(self):
        for n in [-1,2**64,2**100,True,3.0]:
            with self.assertRaises(ValueError):prime64(n)
    def test_sieve_every_small_limit_and_known_count(self):
        for n in range(101):self.assertEqual(sieve(n),tuple(i for i in range(n+1)if direct_prime(i)))
        self.assertEqual(len(sieve(100000)),9592)
        with self.assertRaises(ValueError):sieve(-1)
    def test_factorization_all_positive_through2000_reconstruct(self):
        for n in range(1,2001):
            factors=factorize(n);self.assertEqual(math.prod(p**e for p,e in factors),n);self.assertTrue(all(direct_prime(p)and e>0 for p,e in factors));self.assertEqual(tuple(p for p,e in factors),tuple(sorted({p for p,e in factors})))
    def test_factorization_zero_negative_one_and_huge_smooth(self):
        self.assertEqual(factorize(1),());self.assertEqual(factorize(2**100*3**40),((2,100),(3,40)))
        for n in [0,-1,True]:
            with self.assertRaises(ValueError):factorize(n)
    def test_totient_all_small_by_coprime_count(self):
        for n in range(1,400):self.assertEqual(totient(n),sum(math.gcd(i,n)==1 for i in range(1,n+1)))
        with self.assertRaises(ValueError):totient(0)
    def test_euler_theorem_only_units_and_coprime_multiplicativity(self):
        for m in range(2,40):
            for a in range(m):
                if math.gcd(a,m)==1:self.assertEqual(mod_pow(a,totient(m),m),1)
        self.assertNotEqual(mod_pow(2,totient(4),4),1);self.assertEqual(totient(8*9),totient(8)*totient(9));self.assertNotEqual(totient(4*4),totient(4)*totient(4))
    def test_prime_factorial_tables_all_small_pascal_and_permutations(self):
        rows=pascal(50)
        for p in [2,3,5,7,11,17,31,53]:
            table=PrimeBinomial(min(50,p-1),p)
            for n in range(table.limit+1):
                for r in range(-1,n+2):
                    self.assertEqual(table.choose(n,r),0 if not 0<=r<=n else rows[n][r]%p);self.assertEqual(table.permutations(n,r),0 if not 0<=r<=n else math.perm(n,r)%p)
    def test_factorial_tables_reject_nonprime_zero_factorial_and_bad_query(self):
        for limit,p in [(7,7),(2,4),(-1,7),(0,1)]:
            with self.assertRaises(ValueError):PrimeBinomial(limit,p)
        t=PrimeBinomial(5,7)
        for n,r in [(-1,0),(6,0),(True,0)]:
            with self.assertRaises(ValueError):t.choose(n,r)
        with self.assertRaises(ValueError):t.lucas(10,3)
        with self.assertRaises(FrozenInstanceError):t.limit=6
    def test_lucas_all_n150_small_primes_against_pascal(self):
        rows=pascal(150)
        for p in [2,3,5,7,11,13]:
            t=PrimeBinomial(p-1,p)
            for n in range(151):
                for r in range(n+2):self.assertEqual(t.lucas(n,r),rows[n][r]%p if r<=n else 0)
    def test_lucas_corrected_ten_choose_three_and_huge_digits(self):
        t=PrimeBinomial(6,7);self.assertEqual(t.lucas(10,3),1);self.assertEqual(math.comb(10,3)%7,1);self.assertEqual(math.factorial(7)%7,0)
        n=7**100+7**50+3;self.assertEqual(t.lucas(n,1),n%7);self.assertEqual(t.lucas(n,n),1);self.assertEqual(t.lucas(n,7**100),1);self.assertEqual(t.lucas(7,1),0)
    def test_binomial_large_prime_table_and_zero_query_policies(self):
        p=1_000_000_007;t=PrimeBinomial(100,p);self.assertEqual(t.choose(100,50),math.comb(100,50)%p);self.assertEqual(t.choose(0,0),1);self.assertEqual(t.choose(5,6),0);self.assertEqual(t.permutations(0,0),1)
        with self.assertRaises(ValueError):PrimeBinomial(1,2).lucas(-1,0)

if __name__=='__main__':unittest.main()
