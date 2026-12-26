---
title: "Mock Interview Guide: Rehearsal, Evidence and Feedback"
created: 2026-02-09
modified: 2026-11-01
sources_checked: 2026-11-01
type: guide
status: published
tags:
  - topic/cs-fundamentals
  - type/guide
  - level/intermediate
  - interview
related:
  - "[[leetcode-roadmap]]"
  - "[[common-mistakes]]"
  - "[[problem-solving-framework]]"
prerequisites:
  - "[[problem-solving-framework]]"
  - "[[big-o-complexity]]"
reading_time: 25
difficulty: 3
---

# Mock Interview Guide: Rehearsal, Evidence and Feedback

A mock interview is a rehearsal with an agreed task, format and feedback process. It makes some normally hidden behavior observable: how you clarify an ambiguous requirement, recover from a mistaken assumption, explain a trade-off, and check a result while another person follows the work. Its value depends on what the session reveals and what you change afterward. The number of completed mocks is a poor substitute for that evidence.

Use [[leetcode-roadmap]] to select suitable algorithm practice and [[common-mistakes]] to investigate a recurring failure. You do not need to finish a fixed number of problems before trying a low-pressure rehearsal; an early session can reveal that the format itself is unfamiliar. Conversely, repeatedly attempting the same format without addressing its feedback can rehearse the same weakness. Choose the next activity from the observed obstacle.

## Agree on the format before practicing

A useful simulation resembles the assessment you expect, including its permitted tools and accommodations. Ask which language, editor, compiler, reference material, screen-sharing arrangement and AI assistance are allowed. A paper exercise, a shared executable editor and an AI-assisted engineering task assess overlapping but different capabilities. Do not turn one familiar format into a universal rule about software interviews.

For example, [Microsoft's published technical-interview guidance](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing) describes planning, coding and testing in a tool that can run and compile code. It also describes role-dependent subjects, including systems and AI/ML. This directly contradicts a blanket assumption that a technical interview always forbids execution or uses only a whiteboard. The actual invitation and interviewer instructions should determine your rehearsal settings.

| Format | What the session should make observable | A useful follow-up |
|---|---|---|
| Coding | Clarification, an algorithmic argument, implementation, testing and cost analysis | Change an output convention or expose an untested boundary |
| System design | Requirements, workload assumptions, component boundaries, failure behavior and trade-offs | Examine one dependency, bottleneck or failure scenario more deeply |
| Behavioral | A concrete account of responsibilities, decisions, collaboration and outcomes | Ask what the candidate personally did and what evidence supports the result |

Here is an illustrative coding rehearsal budget, not a claim about every employer's timing. Reserve five minutes for the task and contract, ten for a baseline and plan, twenty for implementation, five for testing, and five for evaluation and questions. Those allocations total forty-five minutes. Put a separate fifteen-minute debrief after the exercise, making a sixty-minute appointment; otherwise feedback quietly disappears when the problem runs long.

For a forty-five-minute design rehearsal, a different allocation might be five minutes of requirements, ten of the initial design, twenty of a selected deep dive, and ten of trade-offs and questions. For a thirty-minute behavioral rehearsal, allow five minutes for context, twenty for questions and probes, and five for closing. These examples demonstrate budget accounting. Adjust them to the assessment rather than forcing every task through the same phases.

## Give each participant a useful job

The candidate works on the agreed problem and makes consequential decisions understandable. The interviewer knows the contract, prepares representative cases and follow-up questions, and observes without silently changing the task. They should also prepare hints in increasing specificity, because a question about a missing assumption is different assistance from naming the complete algorithm.

Choose a problem the candidate has not recently memorized, or openly label it as a familiar rehearsal. A known solution can still be useful for practicing communication, but it supplies different evidence from an unfamiliar reasoning task. Define the answer convention, numeric domain and legal input cases before judging whether the implementation is wrong. Record hints and changing requirements so the debrief can distinguish independent work from assisted recovery.

Swap roles periodically when both people can give useful feedback. Preparing a problem forces the interviewer to understand its invariant and counterexamples, while observing another implementation can expose unclear instructions. A peer may be an excellent partner without knowing a particular employer's hiring rubric; keep those two roles separate.

```mermaid
flowchart LR
  A["Agree on task, tools and observation"] --> B["Candidate attempts; interviewer records evidence"]
  B --> C["Compare explanation, code and tests"]
  C --> D["Choose a focused practice change"]
  D --> E["Retest with an altered or unfamiliar task"]
```

## Communicate decisions rather than every keystroke

Think aloud enough for a partner to follow the contract, representation and reasoning. Useful narration explains why a move is valid or what uncertainty remains. Reading out a map initialization and every loop increment can obscure the argument and consume attention without helping either participant understand the solution.

At the start, say what the output means: “I will return two different original indices whose values sum to the target.” When clarifying, make the ambiguity concrete: “May I change the input order, and what should I return if no pair exists?” Before implementation, explain the invariant: “The map contains only earlier positions, so lookup before insertion prevents a value from matching its own index.” These statements let a partner detect a misunderstanding before it becomes many lines of code.

A quiet interval is not a universal failure signal. You can say, “I need a short pause to trace this boundary case, then I will explain the result.” If progress stops, identify the obstacle: “The quadratic baseline works, but I do not yet see how to avoid repeating the complement search.” That request gives the interviewer something precise to respond to; it is more useful than guessing whether the interviewer secretly wants a particular pattern.

When a bug appears, state the failing input, compare expected and actual behavior, and make the smallest justified correction. A hint can be evidence of collaboration and adaptation, while an unaided solution provides a different signal. Neither a hint nor a follow-up question reveals the interviewer's motives or final decision by itself.

## A constructed coding rehearsal

The following exchange is an invented teaching example. The task is to return one pair of distinct increasing indices whose values sum exactly to a `Long` target, or `null` if absent. Several valid pairs are allowed, and the function makes no global tie-breaking promise. The input contains Kotlin `Int` values and keeps its original order.

The candidate begins with a pair-enumeration baseline. After noticing that it repeatedly searches for a complement, they propose storing prior values in a map. The interviewer asks how duplicate values behave. The candidate traces `[3, 3]` and explains why searching the existing map before storing the current position allows `(0, 1)` but prevents `(0, 0)`.

This is the complete implementation used by the other interview guides. It widens before subtraction, rejects targets outside the possible sum domain, and narrows a complement only after checking its range. The actual function lives in [InterviewContracts.kt](../examples/InterviewContracts.kt); reusing it keeps the three guides' answer conventions consistent.

```kotlin
fun twoSumIndices(values: IntArray, target: Long): Pair<Int, Int>? {
    if (target < 2L * Int.MIN_VALUE || target > 2L * Int.MAX_VALUE) return null
    val firstIndex = HashMap<Int, Int>()
    for (right in values.indices) {
        val complement = target - values[right].toLong()
        if (complement in Int.MIN_VALUE.toLong()..Int.MAX_VALUE.toLong()) {
            val left = firstIndex[complement.toInt()]
            if (left != null) return left to right
        }
        firstIndex.putIfAbsent(values[right], right)
    }
    return null
}
```

For `[1, 2, 3]` and target `5L`, the review trace is small enough to inspect by hand. The map states below describe the end of each unsuccessful iteration, not an imagined snapshot from before lookup.

| Current index and value | Complement | Previously stored index | Resulting action |
|---|---:|---|---|
| 0, value 1 | 4 | None | Store `1 → 0` |
| 1, value 2 | 3 | None | Store `2 → 1` |
| 2, value 3 | 2 | 1 | Return indices `(1, 2)` |

The final row does not insert the third value because the function has already returned. A scalar `-1` would not satisfy this function's optional-pair return type, and `[2, 3]` would confuse values with indices. A dry run should verify the meaning and type of an answer, not merely recognize that two numbers add up.

Add this entry point after the function to run concrete checks:

```kotlin
fun main() {
    check(twoSumIndices(intArrayOf(1, 2, 3), 5L) == (1 to 2))
    check(twoSumIndices(intArrayOf(3, 3), 6L) == (0 to 1))
    check(twoSumIndices(intArrayOf(), 0L) == null)
    check(twoSumIndices(intArrayOf(1, 2), 9L) == null)
    check(twoSumIndices(intArrayOf(Int.MIN_VALUE, Int.MIN_VALUE), 0L) == null)
    println("Five constructed rehearsal checks passed")
}
```

The last case distinguishes exact arithmetic from wrapped `Int` arithmetic. It belongs to our explicitly broad study contract, rather than a claim about the bounds of every platform's Two Sum task. The local [verification companion](../examples/check_mock_interview_guide.py) compiles the actual function and entry point and executes these five checks; it does not simulate or certify a real candidate's interview performance.

The candidate then explains expected O(n) time under ordinary fixed-width hash-table assumptions and O(n) additional storage. They should qualify an alternative based on sorting: returning original indices requires preserving their association with the values, and sorting has its own workspace contract. “One loop means O(n)” and “sorting means constant space” are shortcuts that omit the operations and representation that determine the cost.

A productive final question changes the contract: “What if we need every valid pair, including repeated values at different positions?” The existing single-index map and early return no longer produce the requested output. This probes understanding of the state and result size rather than asking the candidate to repeat the same code faster.

## Practice the medium you will actually use

For a paper or whiteboard exercise, keep the contract and example visible while reserving room for the evolving implementation. A useful layout separates three kinds of information:

| Contract and examples | Working representation | Validation |
|---|---|---|
| Output is an optional index pair; positions must differ | Map means “an earlier occurrence of this value” | Duplicate values, no answer, empty input and numeric boundaries |
| Input order must remain available | A complement is computed in the wider numeric type | The returned positions point back into the original array |

Leave room for revisions and keep variable names readable. If code execution is unavailable, trace both a normal case and a case that threatens the invariant. If execution is available, use it to test a hypothesis and inspect a failure. A compiler run is valuable feedback, not a substitute for explaining why the algorithm works.

Use a currently available shared editor or drawing surface that both participants can access, or simply use paper and a camera. The former Jamboard recommendation is obsolete: [Google's published transition timeline](https://workspaceupdates.googleblog.com/2023/09/the-next-phase-of-digital-whiteboarding-for-google-workspace.html) ended app access on December 31, 2024. Test the tool, keyboard layout and screen sharing before the session instead of discovering access problems during the exercise.

## Use STAR to organize concrete experiences

[STAR](https://nationalcareers.service.gov.uk/careers-advice/interview-advice/the-star-method) stands for Situation, Task, Action and Result. It is a structure for answering experience-based questions, not a mandatory shape for every conversation. A career introduction may need a concise narrative; a design question needs requirements and reasoning. For a behavioral question, the structure helps separate context from your responsibility, actions and supported outcome.

| Part | What to make clear | A common weakness |
|---|---|---|
| Situation | Enough context to understand the difficulty | A long project history that leaves little room for decisions |
| Task | Your responsibility and the relevant constraint | Describing the whole team's goal without identifying your role |
| Action | What you did, why, and how you worked with others | Claiming a team achievement as an individual implementation |
| Result | The observed outcome, limitations and what changed afterward | Invented metrics, unsupported attribution or an unfinished story presented as success |

Consider this constructed answer to a disagreement question. A team needed to choose a storage technology for a new service. The candidate was responsible for comparing migration effort, consistency requirements and the team's operational experience. They prepared a small representative experiment, documented its workload and limitations, and learned that their preferred option imposed a maintenance burden they had initially underestimated.

In the example, the team kept its existing system and recorded a condition under which a later migration would become worth investigating. The candidate can explain the comparison and the decision without inventing a thirty-percent improvement or promising that a future migration already happened. A real answer should use only events and measurements the speaker can support. A qualitative result can be informative when its observable consequence is clear.

Prepare a few experiences that cover collaboration, a difficult decision, a failure and a change of direction. Reuse an experience only when it answers the actual question. Practice follow-up probes such as “Which part was yours?”, “What alternative did you reject?” and “How do you know the result improved?”; those probes reveal whether the account contains enough causal detail to be understood.

## Turn observations into a useful debrief

The [Tech Interview Handbook's rubric discussion](https://www.techinterviewhandbook.org/coding-interview-rubrics/) separates communication, problem solving, implementation and testing. Those dimensions are useful prompts for observation. Its descriptions of company evaluation should not be promoted into a universal scoring formula or treated as proof of how a specific interview will be decided.

Give feedback in the form observation, consequence and next action. “You are weak at communication” is too broad. A more useful note is: “At the duplicate-value example, you changed the map update order without explaining it; we could no longer tell whether distinct indices were preserved. Trace lookup before insertion on `[3, 3]`, then explain the same invariant on a new problem.” The next session can test whether that particular gap has changed.

| Dimension | Evidence worth recording | A targeted next activity |
|---|---|---|
| Contract | The candidate distinguished values from original indices after one clarification | Practice restating output conventions before planning |
| Reasoning | A counterexample exposed an unsupported sliding-window assumption | Compare signed prefix sums with nonnegative-window repair |
| Implementation | A trace found that the current position was inserted before lookup | Rebuild the loop and state the invariant at its boundary |
| Testing | Only the supplied example was considered | Choose a case that would falsify the proposed invariant |
| Collaboration | A hint was incorporated and its consequence explained | Attempt an altered task and record whether that hint is still needed |

A small ordinal rubric can help two partners use similar language, but a numerical average is not a calibrated hiring probability. Mark an unobserved skill as unobserved; do not silently score it as either excellent or absent. Distinguish a candidate who needed a hint from one who independently derived the method, while still recording whether either candidate produced and checked a correct result.

```mermaid
flowchart TD
  A["A mock reveals a difficulty"] --> B{"What was actually observed?"}
  B -->|Assumption or proof gap| C["Study an invariant and counterexample"]
  B -->|Implementation error| D["Trace a small adversarial case"]
  B -->|Unclear explanation| E["Rehearse the decision and its reason"]
  C --> F["Retest the specific skill in a new task"]
  D --> F
  E --> F
```

Close the debrief by choosing a focused change and an observable way to check it. Reserve time to practice that change before adding another full rehearsal. There is no universal requirement for one mock every week, several mocks immediately before an interview, or a particular number of prior solved problems. The useful frequency depends on available feedback, the complexity of the gap and the time needed to address it.

## Choose partners and tools by the feedback you need

As checked on November 1, 2026, [Pramp's public site](https://www.pramp.com/) directs new sessions to Aced Practice, and the former [Exponent practice URL](https://www.tryexponent.com/practice) redirects to an Aced page describing peer practice and AI feedback. The page advertises a free starting route; that does not establish unrestricted access to every feature or a permanent price. Treat Pramp and Exponent as historical entry points to the current service rather than two independent promises about old plans.

[interviewing.io](https://interviewing.io/) currently advertises human technical mocks and an AI interviewer for coding and system design. [Prepfully](https://prepfully.com/) advertises interview coaching and practice. These are descriptions of what their own pages offer, not independent verification of interviewer employment, hiring outcomes, anonymity guarantees, question representativeness or coaching quality. Examine the current booking terms and a feedback example before paying; old fixed dollar figures in a note are not a reliable quote.

A peer session is often enough to expose a missing explanation or an incorrect boundary case. Expert feedback can be useful when a partner understands the role and can explain what evidence is missing. An AI partner can provide an always-available prompt or challenge an explanation, but its feedback can misjudge correct code or invent an employer policy. Run executable claims, inspect the reasoning, and keep actual hiring predictions separate from practice suggestions.

For solo rehearsal, choose a suitable unfamiliar task, set an activity-specific time budget, and explain the major decisions aloud. Afterward, compare the explanation with the code and tests. Recording yourself can make a missed assumption easier to notice; when another participant is involved, agree on recording and sharing before starting, and use sample problems rather than confidential interview content. A recording is optional, and a partner's focused notes may supply the evidence you need.

## Prepare the logistics, then close the loop

In the days before an interview, choose activities from unresolved gaps: a targeted coding reconstruction, a design deep dive if relevant, a spoken experience-based answer, and a lighter review near the appointment. A seven-day checklist is only an example of organization. Adding unfamiliar Hard problems at the last moment may create work without resolving the issue that prior feedback identified.

Check the appointment time and time zone, connection details, camera, microphone, editor access and screen sharing. Arrange a workable environment, keep the permitted reference material ready, and prepare questions about the role. Ask about access needs or format uncertainty early enough for the organizer to respond. Rest and a familiar routine are sensible preparations without a universal sleep-hour or meal prescription in a technical guide.

Immediately afterward, record what happened, which assumptions changed, what feedback was actually given, and what you would investigate next. Distinguish the partner's statement from your interpretation. Do not preserve restricted questions or another person's private information merely to make a detailed study log.

If a follow-up is appropriate to the recruiting process, a short message can thank the interviewer, name a specific discussion and express continued interest. For example: “Thank you for discussing the backend role with me today. I appreciated the explanation of the team's reliability work and enjoyed our discussion of request retries. Please let me know if further information would be useful.” This is a writing example, not an instruction to send a message or a claim that a thank-you changes a decision.

## Check your own assessment

> [!question]- A partner solves a familiar problem quickly but cannot explain a changed output convention. What should the debrief record?
> Familiar reconstruction succeeded; transfer to the new contract was not demonstrated. Choose a task that changes the state or output requirement and observe the next argument rather than averaging the two into a vague readiness score.

> [!question]- The candidate asks for a quiet minute and then finds a correct boundary case. Is the pause itself a failure?
> No fixed silence threshold establishes that. Judge whether the participant made the work understandable, responded to questions and used the agreed format; a stated pause can be part of an effective process.

> [!question]- A behavioral answer ends with “we improved performance,” but no measurement is available. What probe is useful?
> Ask what changed observably, what comparison was made, and which part the speaker can attribute to their own work. Do not encourage a fabricated percentage merely to fill the Result slot.

## Sources and connections

Use [[problem-solving-framework]] for a complete reasoning process, [[leetcode-roadmap]] for choosing and reviewing work, and [[common-mistakes]] for precise code contracts and counterexamples. [[contest-strategy]] shares some time-allocation concerns, but a contest's scoring and permitted collaboration differ from an interview. System-design practice should connect to actual backend, database and deployment mechanisms rather than treating an architecture diagram as a complete answer.

The primary employer guidance linked above supports that employer's published preparation advice. Authored rubric and mock guides supply practical frameworks; commercial platform pages establish their current advertised offerings. They are different sources from a controlled study of transfer or a representative survey of hiring outcomes.

Ericsson, Krampe and Tesch-Römer's [1993 deliberate-practice paper](https://doi.org/10.1037/0033-295X.100.3.363) and Baumeister's [1984 *Choking Under Pressure* paper](https://doi.org/10.1037/0022-3514.46.3.610) are historical research references. Their publication identities do not prove a numerical benefit for mock coding interviews, a diagnosis of a particular candidate's difficulty, or a universal cure through automation. Likewise, a book such as Gayle Laakmann McDowell's [*Cracking the Coding Interview*](https://www.crackingthecodinginterview.com/) can offer preparation context without establishing that its author invented STAR or every employer uses one forty-five-minute script. Keep the next practice decision tied to the evidence a session actually produced.
