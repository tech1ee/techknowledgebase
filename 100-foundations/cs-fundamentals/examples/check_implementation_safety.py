"""Cached-only JVM17 execution and deterministic oracle checks for the guide."""
from pathlib import Path
import hashlib, importlib.util, json, os, re, subprocess, tempfile
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
CHAPTER = ROOT / "100-foundations/cs-fundamentals/competitive/implementation-tips.md"
SOURCE = HERE / "ImplementationSafety.kt"
CPP_SOURCE = HERE / "fast_io_cpp.cpp"
HELPER = HERE / "check_interview_contracts_kotlin.py"

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

spec = importlib.util.spec_from_file_location("cached_kotlin", HELPER)
compiler = importlib.util.module_from_spec(spec); spec.loader.exec_module(compiler)

def run(args, timeout=90):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise AssertionError({"args": list(map(str,args)), "stdout": result.stdout, "stderr": result.stderr})
    return result

HARNESS = r'''package implementationcheck
import implementation.*
import java.io.ByteArrayInputStream
import java.math.BigInteger
import kotlin.random.Random

fun main() {
    val scanner = FastScanner(ByteArrayInputStream(" \t-9\r\n0 7\n${Long.MIN_VALUE} ${Long.MAX_VALUE}".toByteArray()))
    check(listOf(scanner.nextLong(), scanner.nextLong(), scanner.nextLong(), scanner.nextLong(), scanner.nextLong()) == listOf(-9L,0L,7L,Long.MIN_VALUE,Long.MAX_VALUE))
    check(scanner.nextLongOrNull() == null)
    val blank = FastScanner(ByteArrayInputStream(" \r\n\t".toByteArray())).nextLongOrNull(); check(blank == null) { "blank input returned $blank" }
    for (bad in listOf("9223372036854775808", "-9223372036854775809", "--1", "1x")) {
        val reader = FastScanner(ByteArrayInputStream(bad.toByteArray()))
        check(runCatching { reader.nextLong() }.isFailure)
    }
    check(runCatching { FastScanner(ByteArrayInputStream("2147483648".toByteArray())).nextInt() }.isFailure)
    var bitChecks = 0
    for (mask in 0..255) {
        for (index in 0..30) { check(hasNonnegativeBit(mask,index) == ((mask ushr index and 1) != 0)); bitChecks++ }
        check(clearLowestSetBit(mask) == (mask and (mask - 1))); bitChecks++
        check(isPositivePowerOfTwo(mask) == (mask > 0 && Integer.bitCount(mask) == 1)); bitChecks++
        val actual = mutableListOf<Int>(); forEachNonemptySubset(mask,actual::add)
        val expected = (0..mask).filter { it != 0 && (it and mask) == it }.reversed()
        check(actual == expected); bitChecks++
    }
    check(runCatching { hasNonnegativeBit(1,-1) }.isFailure)
    check(runCatching { hasNonnegativeBit(-1,0) }.isFailure)
    check(1 shl 32 == 1)

    var modularChecks = 0
    val moduli = listOf(1L,2L,3L,7L,97L,1_000_000_007L,Long.MAX_VALUE-1,Long.MAX_VALUE)
    val values = listOf(Long.MIN_VALUE,Long.MIN_VALUE+1,-9_223_372_036_854L,-101L,-3L,-1L,0L,1L,3L,101L,9_223_372_036_854L,Long.MAX_VALUE-1,Long.MAX_VALUE)
    for (m in moduli) for (a in values) for (b in values) {
        val ma = BigInteger.valueOf(a).mod(BigInteger.valueOf(m))
        val mb = BigInteger.valueOf(b).mod(BigInteger.valueOf(m))
        check(floorMod(a,m) == ma.longValueExact())
        check(addMod(a,b,m) == ma.add(mb).mod(BigInteger.valueOf(m)).longValueExact())
        check(multiplyMod(a,b,m) == ma.multiply(mb).mod(BigInteger.valueOf(m)).longValueExact())
        modularChecks += 3
    }
    for (m in 1L..41L) for (a in -24L..24L) for (e in 0L..16L) {
        check(powerMod(a,e,m) == BigInteger.valueOf(a).modPow(BigInteger.valueOf(e),BigInteger.valueOf(m)).longValueExact())
        modularChecks++
    }
    check(runCatching { floorMod(0,0) }.isFailure)
    check(runCatching { powerMod(2,-1,7) }.isFailure)

    var dsuChecks = 0
    val random = Random(20261101)
    for (n in 0..22) repeat(18) {
        val dsu = DisjointSetUnion(n)
        val label = IntArray(n) { it }
        repeat(90) {
            if (n > 0) {
                val a = random.nextInt(n); val b = random.nextInt(n)
                val expectedUnion = label[a] != label[b]
                check(dsu.union(a,b) == expectedUnion)
                val old = label[b]; val replacement = label[a]
                if (expectedUnion) for (i in label.indices) if (label[i] == old) label[i] = replacement
            }
            for (a in 0 until n) for (b in 0 until n) {
                check(dsu.connected(a,b) == (label[a] == label[b])); dsuChecks++
            }
        }
    }
    check(DisjointSetUnion(0).let { runCatching { it.find(0) }.isFailure })

    var structureChecks = 0
    for (n in 0..34) {
        val values = LongArray(n) { random.nextInt(-100,101).toLong() }
        val fenwick = FenwickTree(n); val segment = SumSegmentTree(values.copyOf())
        for (i in values.indices) fenwick.add(i,values[i])
        fun naive(l:Int,r:Int) = (l until r).fold(0L) { sum,i -> Math.addExact(sum,values[i]) }
        for (l in 0..n) for (r in l..n) {
            check(fenwick.rangeSum(l,r) == naive(l,r)); check(segment.sum(l,r) == naive(l,r)); structureChecks += 2
        }
        repeat(80) {
            if (n > 0) {
                val i = random.nextInt(n); val value = random.nextInt(-100,101).toLong()
                val delta = value - values[i]
                values[i] = value; fenwick.add(i,delta); segment.assign(i,value)
            }
            for (l in 0..n) for (r in l..n) {
                check(fenwick.rangeSum(l,r) == naive(l,r)); check(segment.sum(l,r) == naive(l,r)); structureChecks += 2
            }
        }
    }
    println("scannerBoundaryCases=9 bitChecks=$bitChecks modularOracleChecks=$modularChecks dsuPairChecks=$dsuChecks structureRangeChecks=$structureChecks")
}
'''


def main():
    paths = [Path(d["dependency_path"]) for d in compiler.CACHED_DEPENDENCIES]
    assert all(digest(d["dependency_path"]) == d["sha256"] for d in compiler.CACHED_DEPENDENCIES)
    chapter = CHAPTER.read_text(); source = SOURCE.read_text()
    snippets = re.findall(r"```kotlin\n(.*?)```", chapter, re.S)
    exact = sum(snippet in source for snippet in snippets)
    cpp_snippets = re.findall(r"```cpp\n(.*?)```", chapter, re.S)
    assert len(snippets) == 4 and exact == 2 and len(cpp_snippets) == 1 and cpp_snippets[0] in CPP_SOURCE.read_text(), {"kotlin_snippets":len(snippets),"exact_kotlin_matches":exact,"cpp_snippets":len(cpp_snippets)}
    cp = os.pathsep.join(str(p) for p in paths if p.name in ("kotlin-stdlib-2.4.21.jar","annotations-13.0.jar"))
    tool = ["/usr/bin/java","-Xmx768m","-cp",os.pathsep.join(map(str,paths)),"org.jetbrains.kotlin.cli.jvm.K2JVMCompiler"]
    before = {str(p.relative_to(ROOT)):digest(p) for p in [CHAPTER,SOURCE,CPP_SOURCE,Path(__file__).resolve(),HELPER]}
    with tempfile.TemporaryDirectory(prefix="tech-implementation-safety-") as td:
        td=Path(td); harness=td/"ImplementationSafetyCases.kt"; harness.write_text(HARNESS)
        jar=td/"implementation.jar"
        compile_result=run([*tool,"-Werror","-no-stdlib","-no-reflect","-jvm-target","17","-classpath",cp,"-d",jar,SOURCE,harness])
        assert not compile_result.stdout and not compile_result.stderr
        runtime_cp=str(jar)+os.pathsep+cp
        checks=run(["/usr/bin/java","-cp",runtime_cp,"implementationcheck.ImplementationSafetyCasesKt"],30).stdout.strip()
        # Exercise the actual console program with multiple cases and CRLF.
        result=subprocess.run(["/usr/bin/java","-cp",runtime_cp,"implementation.ImplementationSafetyKt"],input="3\r\n0\n3 -1 2 5\n2 100 -50",text=True,capture_output=True,check=True,timeout=20)
        assert result.stdout == "0\n6\n50\n", result.stdout
        runtime=run(["/usr/bin/java","-version"])
        version=run([*tool,"-version","-no-stdlib","-no-reflect"])
        cpp_binary=td/"fast_io_cpp"
        cpp_version=run(["/usr/bin/clang++","--version"])
        run(["/usr/bin/clang++","-std=c++20","-Wall","-Wextra","-Werror","-pedantic",CPP_SOURCE,"-o",cpp_binary])
        cpp_result=subprocess.run([str(cpp_binary)],input="3\n0\n3 -1 2 5\n2 100 -50",text=True,capture_output=True,check=True,timeout=10)
        assert cpp_result.stdout == "0\n6\n50\n", cpp_result.stdout
    assert all(digest(k)==v for k,v in before.items())
    assert all(digest(d["dependency_path"])==d["sha256"] for d in compiler.CACHED_DEPENDENCIES)
    record={"compiler":version.stdout+version.stderr,"java_runtime":runtime.stderr,"target":17,"compiled_with_warnings_as_errors":True,"published_kotlin_excerpts":exact,"published_cpp_excerpts":1,"actual_native_console_cases_per_language":3,"cxx_compiler":cpp_version.stdout.splitlines()[0],"native_independent_oracle":checks,"scope":"Actual Kotlin code tests signed Long parsing boundaries and rejection, modular operations against Java BigInteger, DSU against a slow relabeling model, and Fenwick/segment-tree ranges against direct sums. Deterministic bounded cases; no judge, throughput claim, or proof beyond the tested domains.","new_named_suites":0,"inputs":[{"path":k,"sha256":v} for k,v in before.items()],"immutable_dependencies":compiler.CACHED_DEPENDENCIES,"cleanup":"Compiler and JVM children exited; temporary harness and jar removed; cached compiler jars unchanged."}
    print(json.dumps(record,indent=2))

if __name__ == "__main__": main()
