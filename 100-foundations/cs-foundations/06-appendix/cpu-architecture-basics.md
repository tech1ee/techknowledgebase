---
title: "CPU architecture: instructions, pipelines, prediction and locality"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 32
difficulty: 5
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/intermediate
related:
  - "[[memory-model-fundamentals]]"
  - "[[compilation-pipeline]]"
  - "[[os-scheduling]]"
prerequisites:
  - "[[cs-foundations-overview]]"
---

# CPU architecture: instructions, pipelines, prediction and locality

A CPU executes an instruction-set contract using a particular hardware implementation. The instruction set defines visible operations and state; the implementation determines how instructions move through pipelines, compete for resources, obtain data and overlap with other work. Understanding both levels helps explain why source-code size, instruction count, clock frequency and elapsed time can tell different stories.

This chapter develops that distinction through registers, instruction execution, branch prediction and memory locality. Its [cache and predictor models](examples/cpu_models.py) have deliberately small, explicit rules. The [native runner](examples/check_cpu_layout.py) checks actual data layout and compiler vectorization on the installed host. Model results and compiler artifacts answer useful questions without pretending to measure an undocumented processor's cache misses or prediction accuracy.

Read [[memory-model-fundamentals]] alongside this chapter for object lifetime and address spaces. [[compilation-pipeline]] explains how source operations become target instructions, while [[os-scheduling]] explains which runnable work receives processor time. These layers interact without becoming the same abstraction.

## Separate ISA, microarchitecture and ABI

An instruction set architecture, or ISA, specifies programmer-visible instructions, registers and associated behavior. Microarchitecture is the implementation: pipelines, execution units, physical registers, predictors, caches and related mechanisms. An ABI adds conventions used by independently compiled components, including calls and data representation.

Two processors implementing a compatible ISA can have different execution widths, cache arrangements, prediction behavior and power/performance characteristics. Two platforms using the same architecture family can also require different ABIs and operating-system interfaces. A CPU name alone does not determine whether a binary and its libraries will run correctly.

```mermaid
flowchart LR
    A[Language and memory rules] --> B[Compiler and ABI conventions]
    B --> C[ISA-visible instructions and registers]
    C --> D[Microarchitecture: scheduling and execution]
    D --> E[Caches, translation and memory system]
    C --> F[Several compatible implementations can differ internally]
```

The current [RISC-V RV32I specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) provides a concrete ISA example: 32 architectural integer registers with XLEN 32, with `x0` fixed to zero, plus the program counter. This is a statement about that base ISA, not a universal register count for all CPUs. Architectural register names also do not enumerate every physical storage entry used by an out-of-order implementation.

RISC and CISC describe instruction-set design traditions, not a direct energy-efficiency or throughput ranking. Instruction encodings, extensions, decoding and internal execution can differ. In particular, “RISC means every instruction in the entire architecture always has one fixed length” overlooks instruction-set extensions and the distinction between a base ISA and a complete implementation.

## Registers hold working state under a compiler's allocation decisions

An arithmetic instruction can consume values from registers rather than fetching each source operand from ordinary memory. The ISA distinguishes integer, floating-point, vector and control-related state in ways specific to the architecture. A source variable may be held in a register, spilled to memory, represented through another value or optimized away.

The compiler's allocation decision depends on live ranges, calling conventions, register classes and other constraints. A hundred temporaries need not be live simultaneously. Conversely, a small source expression can require many loads or intermediate operations. [[native-compilation-llvm]] connects this to target lowering and register allocation.

Calling registers “one-cycle memory” hides the difference between instruction latency, throughput, dependencies, execution ports and bypass paths. The useful question is which operations and dependencies limit the measured code on the target, rather than whether a named storage category has one universal access time.

## A pipeline improves overlap, not every instruction's latency

Fetch, decode, execute, memory access and completion form a useful teaching sequence. Real implementations can divide, combine, repeat or overlap such work in much richer ways. MIT's [pipelining unit](https://ocw.mit.edu/courses/6-004-computation-structures-spring-2017/pages/c15/) supplies a learning route through a five-stage teaching processor, data hazards and control hazards; it is not a claim that a current commercial CPU has exactly those stages.

For an ideal five-stage model with one cycle per stage, no hazards and one new instruction admitted per cycle, five independent instructions complete in nine cycles: five to fill the first instruction's path and four more completions. Without overlap, the same five stage sequences take 25 cycles in that model. The finite batch therefore gains less than the limiting fivefold throughput improvement.

| Property | Ideal five-stage example | Why it matters |
|---|---|---|
| Latency of one instruction | Five model cycles | Pipelining has not made its whole path one cycle. |
| Steady completion interval | One model cycle | Different instructions overlap. |
| Five-instruction batch | Nine model cycles | Fill and drain effects matter for finite work. |
| A dependency or unavailable resource | Can delay progress | The ideal completion interval requires its assumptions. |

A data hazard arises when an operation needs a result that is not ready. A structural hazard concerns competing use of a resource; a control hazard concerns which instructions should execute next. Forwarding, scheduling, prediction and other mechanisms can reduce stalls, so a dependency does not automatically stop the whole processor for a fixed number of cycles.

For a simplified fixed-frequency compute interval, time can be modeled as instruction count multiplied by average cycles per instruction, divided by clock frequency. Real elapsed time also reflects the workload, stalls, changing frequencies, scheduling and waiting. Increasing frequency or counting fewer source instructions does not alone establish an application speedup.

## Prediction follows patterns, not just outcome percentages

A branch predictor tries to keep useful work flowing before a branch outcome is resolved. A wrong prediction can require discarding speculative architectural results and continuing from the correct path. The cost depends on the processor and execution context. Speculative activity can still affect microarchitectural state, so “discarded” does not mean that no security-relevant trace can remain.

A two-bit saturating counter is a small teaching predictor. States 0 and 1 predict not-taken; states 2 and 3 predict taken. A taken outcome increments toward 3, while not-taken decrements toward 0:

```mermaid
flowchart LR
    A[0: strongly not-taken] -->|Taken| B[1: weakly not-taken]
    B -->|Taken| C[2: weakly taken]
    C -->|Taken| D[3: strongly taken]
    D -->|Not taken| C
    C -->|Not taken| B
    B -->|Not taken| A
    A -->|Not taken| A
    D -->|Taken| D
```

The “two errors are required to change the prediction” shorthand applies from a strong state under opposite outcomes. From weakly not-taken state 1, one taken outcome changes the state to 2 and flips the next prediction. That distinction is checked directly in the retained tests.

Outcome frequency alone cannot determine accuracy. Starting this model in state 1 and alternating taken/not-taken makes every prediction wrong: it oscillates between states 1 and 2. A modern predictor with history can behave differently on the same sequence. Neither a 50/50 outcome count nor a sorted array's shape is a substitute for the actual predictor and generated instruction stream.

The sorted transition also has a precise counterexample. Run the Python excerpts from this chapter's `examples` directory:

```python
from cpu_models import TwoBitPredictor

predictor = TwoBitPredictor(1)
events = [predictor.step(outcome) for outcome in [False] * 8 + [True] * 8]
assert sum(predicted != actual for predicted, actual, _ in events) == 2
```

In this model, the long not-taken run reaches state 0, so the transition to taken costs two mistakes. “Sorted data always causes exactly one misprediction” is false. Sorting also has a cost and may change required ordering; a compiler can transform a source condition into vector or branchless operations. Treat rearrangement and branchless code as measured alternatives, not universal readability or performance improvements.

## Caches exploit spatial and temporal locality

Spatial locality means useful accesses tend to be near one another; temporal locality means recently used information is likely to be needed again. A cache stores blocks or lines and decides where a block can reside and which block to replace. Capacity, associativity, replacement, write policy, prefetching and the surrounding hierarchy all influence the result.

MIT's [cache and memory-hierarchy unit](https://ocw.mit.edu/courses/6-004-computation-structures-spring-2017/pages/c14/) provides a structured learning route. The retained model is simpler: read-only accesses, power-of-two set/line counts, exact LRU within each set and no translation, prefetching or coherence. For abstract byte address `a`, its block is `a // line_bytes` and its set is `block % number_of_sets`.

A hit refreshes the modeled block's recency. A miss inserts it and may evict another block in that set. Two alternating addresses can conflict even when other sets are empty; increasing associativity can change that trace. A working set larger than available capacity creates a different pressure. These mechanisms explain more than a universal table of L1/L2/L3 sizes and cycle counts.

The native host reports a 128-byte cache-line value through a read-only OS query. The teaching model below deliberately uses 16-byte lines so four-element groups fit on a small diagram. Neither that model nor one OS metadata value specifies the complete cache topology of all cores. Cache levels and sharing arrangements vary, so an L3 row should not be assumed for every processor.

## Follow a layout through a declared cache

Consider a packed row-major 4×4 array of four-byte elements. With an initially empty model containing two sets, one line per set and 16-byte lines, row-first traversal incurs four misses. Column-first traversal incurs sixteen because the repeated stride conflicts with the small available storage.

![Visit order and hits or misses for two traversals under the declared cache model](figures/cache-traversal-model.png)

The [standalone SVG](figures/cache-traversal-model.svg) and [figure generator](examples/plot_cache_trace.py) preserve the model and visit data. The numbers inside cells are visit order, not timing. The calculation is executable:

```python
from cpu_models import matrix_addresses, trace_cache

row = trace_cache(matrix_addresses(4, 4, "row"))
column = trace_cache(matrix_addresses(4, 4, "column"))
assert (row["misses"], column["misses"]) == (4, 16)
assert trace_cache(matrix_addresses(4, 4, "column"), sets=4)["misses"] == 4
```

The final line is the counterexample to “every column access always misses.” Once all four lines fit under the declared mapping, the cold traversal needs only four misses. Hardware prefetching, different cache geometry, tiled loops or another matrix size can change the tradeoff again. Also verify the language's actual layout: a nested managed collection is not automatically the same packed matrix as a C array.

An array of structures keeps each entity's fields together. A structure of arrays separates fields into streams. In another retained model trace, reading one four-byte field from eight 16-byte records needs eight misses, while eight packed field values need two. If an operation needs all fields of one entity, or follows a different update pattern, the tradeoff changes. Choose the layout from the actual field-use pattern.

Randal E. Bryant and David R. O'Hallaron's [cache-blocking web aside](https://csapp.cs.cmu.edu/3e/waside/waside-blocking.pdf) explains improving temporal locality by completing useful work on blocks. Its examples are teaching material, not current hardware measurements. Their [Computer Systems: A Programmer's Perspective site](https://csapp.cs.cmu.edu/3e/home.html) connects representation, processors, memory, linking and concurrency into a deeper textbook route.

## Use average-cost formulas with compatible units

A cache-hit percentage is insufficient without the cost of misses and the conditional behavior of later levels. In an additive two-cache teaching model, let L1 lookup cost be `t1`, its miss probability `m1`, additional L2 lookup cost `t2`, conditional L2 miss probability `m2` and additional memory cost `tm`. Average cost is `t1 + m1 * (t2 + m2 * tm)`.

The word additional matters: mixing an end-to-end L2 latency with a formula that already counted L1 can double-count work. Likewise, an overall memory-miss rate is different from the conditional miss rate among requests that reached L2. Real overlap, queuing and memory-level parallelism make this serial model an approximation.

For hypothetical costs 1, 10 and 100, with miss rates 1/10 and 1/5, the model yields 4 in the same cost units. This is checked with exact rational arithmetic; it is not a measured four-cycle average on the native host.

Gene M. Amdahl's [1967 bibliographic record](https://api.crossref.org/works/10.1145/1465482.1465560) identifies the root of another useful bound. For fixed work with parallelizable fraction `p`, ideal speedup on `N` workers is `1 / ((1-p) + p/N)` under the model's assumptions. With `p = 0.8` and four workers it is 2.5; even an arbitrarily large worker count approaches a limit of 5 when the remaining fraction stays serial. Communication, imbalance and memory bottlenecks can reduce actual gains.

## Coherence, consistency and synchronization answer different questions

Coherence concerns agreement about a memory location across participating caches. Memory consistency concerns permitted ordering observations across operations. A coherent system does not automatically provide sequential consistency for all code, and independent instructions can execute out of order while retirement preserves the required architectural contract.

The [RISC-V RVWMO specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/rvwmo.html) explicitly defines a weakly ordered memory model. The [Linux memory-barrier guide](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) distinguishes compiler and CPU barriers and warns that its explanatory document is not the complete formal specification. Its kernel primitives should not be copied into application code as substitutes for the language's synchronization API.

For application reasoning, use the relevant language memory model and synchronization contracts. [[os-synchronization]] connects publication and happens-before relations to threads; [[memory-safety-ownership]] distinguishes ownership from synchronization. A CPU ordering rule does not make a racy C program defined, and a compiler barrier alone does not establish every inter-core ordering property.

False sharing occurs when independent data updated by different workers shares a coherence granule and causes unnecessary ownership traffic under that access pattern. It does not require both workers to modify the same language variable. Padding, partitioning work or changing layout may help after measurement, but can increase memory use or harm locality elsewhere. Not every write to a shared line causes an identical invalidation cost.

An OS context switch also does not inherently erase every data cache. Different work can compete for cache capacity, and translation state or mitigation behavior has its own rules. Distinguish those effects from a universal cache-flush story; [[os-memory-management]] and [[os-scheduling]] develop the relevant OS boundaries.

## SIMD is another kind of parallel work

Single-instruction multiple-data operations process several lanes under an instruction model. They differ from assigning tasks to multiple threads or cores. The compiler can vectorize a loop when its legality and cost analysis support the transformation; [LLVM's vectorizer guide](https://llvm.org/docs/Vectorizers.html) explains dependencies, alias checks and cost decisions.

The native lab compiles this actual function:

```c
void scale_nonoverlap(const float * restrict input, float * restrict output, size_t count) {
    for (size_t i = 0; i < count; ++i) output[i] = input[i] * 2.0f + 1.0f;
}
```

The caller supplies separate arrays that satisfy the relevant non-overlap promise. The installed Apple Clang 21 run emits vectorization remarks and `<4 x float>` operations within this function's LLVM body. Small exactly representable inputs and disabled floating-point contraction make the result check straightforward. The runner checks all outputs as one aggregate array condition and preserves sentinels on both sides.

This establishes actual compiler vectorization for the fixture. It does not measure native SIMD throughput, physical cache behavior or a speedup over scalar code. Passing overlapping storage while making an invalid `restrict` promise would change the correctness question; it is not a safe performance experiment. Other loops may require runtime alias checks or remain scalar.

## Inspect evidence before choosing an optimization

The native C lab also reports actual sizes, alignment and field offsets. Both matrix traversal functions produce 120 for the same elements, and the tested particle structure occupies 16 bytes on this ABI. Optimized native output does not prove that source-level loads occurred in their written order or that a timing difference exists: the compiler can transform or eliminate work.

Run the retained checks from this chapter's directory with Python 3 and, for native evidence, the tested macOS/Xcode command-line environment:

```bash
python3 -m unittest discover -s examples -p test_cpu_models.py -v
python3 examples/check_cpu_layout.py
python3 examples/plot_cache_trace.py
```

The [chapter record](../../../900-system/_audits/cpu-architecture-checks-2026-10-30.json) identifies the 27 named model cases, five aggregate native conditions, actual vector IR, read-only OS metadata and inspected figure. No timing, cache flush, affinity change, frequency tuning or shared VM operation is involved.

Before optimizing application code, identify the measured bottleneck: CPU execution, dependencies, memory traffic, synchronization, allocation, I/O or work that should not have been done. [[performance-optimization]] connects that reasoning to service-level evidence. Continue with [[concurrency-vs-parallelism]] to distinguish task structure, overlapping progress and simultaneous execution, then follow the remaining runtime learning route in [[cs-foundations-overview]].
