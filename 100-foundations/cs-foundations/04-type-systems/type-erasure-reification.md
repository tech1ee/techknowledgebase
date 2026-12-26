---
title: "Type erasure and reification: runtime classes, descriptions and validation"
created: 2026-01-04
modified: 2026-10-30
type: deep-dive
area: cs-foundations
confidence: high
reading_time: 36
difficulty: 7
status: published
tags:
  - topic/cs-foundations
  - type/deep-dive
  - level/advanced
related:
  - "[[generics-parametric-polymorphism]]"
  - "[[variance-covariance]]"
  - "[[bytecode-virtual-machines]]"
prerequisites:
  - "[[generics-parametric-polymorphism]]"
  - "[[variance-covariance]]"
  - "[[bytecode-virtual-machines]]"
---

# Type erasure and reification: runtime classes, descriptions and validation

A type can be available to the compiler, recorded in a declaration's metadata, materialized as a runtime description, or established by checking actual values. These are different evidence sources. An ArrayList containing integers can share its runtime class with an ArrayList containing strings, while a declared field still advertises List-of-String and an explicitly constructed type description names a different nested argument.

Confusing those layers causes practical failures. A JSON helper passes only an outer class token and loses its element description. A generic method captures its own unresolved T in a token and assumes it captured the caller's String. An outer list test succeeds, and a later element access discovers an incompatible value. The repair depends on which information the operation actually needs.

[[generics-parametric-polymorphism]] introduces the static relationships, [[variance-covariance]] explains safe views, and [[bytecode-virtual-machines]] supplies the artifact model. This chapter inspects real JVM descriptors, signatures, bridges and Kotlin call sites, then builds a typed result from validated elements. The [complete runner](examples/check_erasure_contracts.py) executes the [Java metadata lab](examples/ErasureJava.java), [Kotlin contracts](examples/ErasureContracts.kt) and [Java-facing API client](examples/ErasureJavaClient.java).

## Ask which kind of type evidence is available

| Evidence | What it can tell you | What it does not establish alone |
|---|---|---|
| Static type argument | Which operations and relationships the checker accepts at that source location | A general runtime test of every nested argument on an arbitrary object. |
| JVM descriptor | Calling/storage types used by the class-file representation | The complete source-level generic declaration. |
| Generic Signature metadata | Type variables, bounds and arguments written in a declaration | A hidden argument supplied to every independently created instance. |
| Runtime class or array component class | Class identity, assignability and certain representation facts | Every generic payload constraint, nullability or business invariant. |
| Explicit KType or reflective Type description | The type selected or recorded by that description's construction | That an unrelated value has already been validated against it. |
| Value validation and construction | The particular constraints checked before producing a result | Authority, freshness or effects not included in those checks. |

The [JVM Signature attribute specification](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-4.html#jvms-4.7.9) distinguishes generic signatures from ordinary descriptors. The native lab observes both: a field's raw reflective type is List, while its generic signature describes a String argument. Its Box instances with different source arguments still share one runtime class.

Erasure does not make bytecode typeless. Classes, method descriptors, array component classes, verifier types and runtime checks remain. For a Java type variable bounded by CharSequence, the erased method result can be CharSequence rather than Object. The [Java type specification](https://docs.oracle.com/javase/specs/jls/se27/html/jls-4.html) defines erasure through the applicable bound; the lab checks a real `get()Ljava/lang/CharSequence;` descriptor and separately reads the retained variable/bound metadata.

## Declaration metadata can survive without tracking every instance argument

Java [ParameterizedType](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/reflect/ParameterizedType.html) and [TypeVariable](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/reflect/TypeVariable.html) describe generic declarations through reflection. An anonymous subclass can record a concrete parameterized superclass, which is the basis of common type-token patterns. That is a declaration created at the concrete type location, rather than a discovery of arbitrary instance payloads.

This complete Java 17 example compares a raw field type with its generic signature and captures a concrete nested description. The small TypeRef helper deliberately handles its immediate anonymous-subclass shape; it is not a general-purpose resolver for arbitrary inheritance.

```java
import java.lang.reflect.*;
import java.util.List;

public final class TypeEvidence {
    List<String> names;
    abstract static class TypeRef<T> {
        Type description() {
            return ((ParameterizedType)getClass().getGenericSuperclass())
                .getActualTypeArguments()[0];
        }
    }
    public static void main(String[] args) throws Exception {
        Field field = TypeEvidence.class.getDeclaredField("names");
        if (field.getType() != List.class) throw new AssertionError("raw type");
        ParameterizedType declared = (ParameterizedType)field.getGenericType();
        if (declared.getActualTypeArguments()[0] != String.class) {
            throw new AssertionError("declared argument");
        }
        TypeRef<List<String>> token = new TypeRef<List<String>>() {};
        ParameterizedType captured = (ParameterizedType)token.description();
        if (captured.getActualTypeArguments()[0] != String.class) {
            throw new AssertionError("captured argument");
        }
        System.out.println("declaration and captured description retain String");
    }
}
```

Now move the anonymous subclass into a generic helper that declares T. Its signature can record List-of-T, but the caller's inferred String is not substituted into that already compiled helper declaration. The lab invokes such a helper with a String type argument and observes that the captured nested argument remains a TypeVariable belonging to the method. Passing a concrete token or constructing a description from explicit arguments is a different operation.

Metadata can also be transformed or removed by packaging tools. Gson's [troubleshooting guide](https://google.github.io/gson/Troubleshooting.html) discusses generic-signature retention with ProGuard/R8 and warns against capturing an unresolved type variable in TypeToken. Inspect the deployed artifact and follow the library's targeted keep guidance; a source declaration alone does not show what a shrinker retained.

## Bridge methods adapt erased interfaces to concrete overrides

A Java Receiver-of-T interface can declare `accept(T)`, while a StringReceiver implementation declares `accept(String)`. The erased interface call uses an Object argument. The compiler needs an adapter so that calls through that interface reach the overriding method correctly.

The lab inspects a method marked `ACC_BRIDGE` and `ACC_SYNTHETIC` that accepts Object, checks/casts it to String, and invokes the concrete override. A reflective call with String reaches the override. A call with Integer fails with a wrapped ClassCastException before the override's counter changes. A separate null call reaches that Java override: the bridge cast does not impose a non-null contract. The [checkcast instruction](https://docs.oracle.com/javase/specs/jvms/se27/html/jvms-6.html#jvms-6.5.checkcast) permits null without a class-cast failure. The [Method API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/reflect/Method.html) exposes bridge/synthetic status, and javap shows the actual checkcast instruction.

```mermaid
flowchart LR
    I[Erased Receiver call accepts Object descriptor] --> B[Synthetic bridge applies String checkcast]
    B -->|String or null supplied| S[Concrete accept String override]
    B -->|Integer supplied| X[Checked failure before override]
    D[Generic Signature metadata] --> M[Describes original type-variable contract]
```

A bridge preserves dispatch across the translated signatures; it does not validate an entire application object graph or make every unchecked cast safe. Separate the dispatch adaptation, the runtime cast and the static warnings or escape hatches that allowed a questionable value to reach it.

## Arrays and primitive class tokens retain different information

JVM arrays retain component-class information. String-array and Object-array classes are different, and an Integer-array differs from a primitive int-array. The Java and Kotlin fixtures inspect those actual component classes. A generic element argument inside an array component can still have its own erasure limits; component-class information is not a universal nested schema.

Class tokens also distinguish primitive classes from object classes. In the [Java Class API](https://docs.oracle.com/en/java/javase/27/docs/api/java.base/java/lang/Class.html), a primitive Class does not recognize boxed objects through `isInstance`. The native Java check observes that `int.class.isInstance(Integer.valueOf(1))` is false while Integer.class recognizes the object.

Kotlin `Int::class.java` can denote the primitive int class. Its [javaObjectType mapping](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.jvm/java-object-type.html) supplies the corresponding object class when an object-oriented Class operation needs it. Kotlin's reified `value is Int` language operation and an arbitrary Class-token API therefore need not use identical token mechanics. The fixtures test both rather than substituting one explanation for the other. A nullable reified String check also accepts null while Class.isInstance(null) returns false, so a raw class token does not encode the same nullable language operation.

## Reified parameters enable operations at a Kotlin call site

A Kotlin inline function can declare reified type parameters and use operations such as `value is T`, `T::class` or `typeOf<T>()` when the caller supplies suitable type information. The [inline-function guide](https://kotlinlang.org/docs/inline-functions.html) describes these capabilities. A normal erased parameter cannot independently support the same operation, and forwarding an ordinary unresolved parameter into a reified operation is refused.

This does not require the compiler to create one named specialized method for every call. The compiled operation can be inlined, simplified or otherwise lowered according to the backend. The native lab tests selected scalar checks and inspects the actual generated API; the explanation does not present invented `isType_String` methods as universal compiler output.

The preceding [[generics-parametric-polymorphism]] chapter demonstrates the nested limit: a reified outer List test can succeed while a contained element later fails a String-specific use. Reification is meaningful, but each operation exposes particular information. A runtime outer-class test, an explicit nested type description and recursive value validation are not interchangeable.

## KType can describe nested arguments without validating a value

Kotlin [typeOf](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.reflect/type-of.html) constructs a [KType](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.reflect/-k-type/) for the requested reified type. The lab distinguishes descriptions for List-of-String and List-of-Int, inspects a String argument, records nullable versus non-null String, and observes the unspecified argument of a star projection. These basic operations run with the ordinary standard-library runtime used by the fixture.

A description can preserve nested arguments and nullability even when an ordinary list instance does not retain those arguments as runtime identity. It still describes what was requested or declared. Constructing a List-of-String description next to a list containing an integer does not change the list or inspect its contents. Current JVM typeOf documentation also states that the created type's annotations are empty; it should not be advertised as preserving every possible source annotation.

The [reflection guide](https://kotlinlang.org/docs/reflection.html) distinguishes the wider reflection facilities and their dependency setup. This chapter's successful basic KType inspection is not a claim that every reflective operation is available without the appropriate reflection module.

```mermaid
flowchart LR
    T[Call site requests List of String description] --> K[KType carries selected nested argument]
    V[Existing value contains an integer] --> C[Outer class is still a List]
    K --> R[No automatic link proves this value matches the description]
    C --> R
    R --> E[Inspect elements or use an appropriate decoding contract]
```

Libraries can use descriptions to choose a decoder. The current [kotlinx.serialization serializer API](https://kotlinlang.org/api/kotlinx.serialization/kotlinx-serialization-core/kotlinx.serialization/serializer.html) supports full requested type arguments and nullability through its reified/type-description overloads, subject to available serializers. It explicitly rejects star-projected serializer arguments and does not use variance as a serialization policy. This is more informative than passing only `T::class.java` for every possible nested generic result.

Gson's current troubleshooting guidance recommends appropriate TypeToken overloads and explicit parameterized descriptions when arguments are known only dynamically. Its warning about a generic helper capturing T is the same declaration-versus-call-site issue observed by the Java lab. The library's actual decoding, coercion, adapter and validation policies still determine which data is accepted; a type description alone does not perform those steps.

## Construct a typed result from checked values

When receiving an already materialized untrusted value, a small validator can establish a declared payload contract explicitly. For a list of strings, check the outer structure, item count, each element's type and any chosen length bound, then construct a new typed list. The new list avoids promising that an aliased mutable input has somehow acquired a permanent String argument.

This complete Kotlin example also materializes the requested nested type description. The validator's proof comes from inspecting elements and constructing the result, not from possessing that description.

```kotlin
import kotlin.reflect.typeOf

fun validatedStrings(value: Any?, maxItems: Int = 4,
                     maxCodeUnits: Int = 12): List<String> {
    require(maxItems >= 0 && maxCodeUnits >= 0)
    require(value is List<*>)
    require(value.size <= maxItems)
    return value.mapIndexed { index, item ->
        require(item is String) { "item $index must be string" }
        require(item.length <= maxCodeUnits) { "item $index too long" }
        item
    }
}

fun main() {
    val expected = typeOf<List<String>>()
    check(expected.arguments.single().type?.classifier == String::class)
    val raw = mutableListOf<Any?>("a", "b")
    val checked = validatedStrings(raw)
    raw[0] = 42
    check(checked == listOf("a", "b"))
    try {
        validatedStrings(listOf("a", 1))
        error("nested element should fail validation")
    } catch (expectedFailure: IllegalArgumentException) {
        println("description supplied; actual nested values checked")
    }
}
```

The native fixture also rejects null or non-list input, null elements, too many items, excessive string length and invalid limit configuration. On the JVM, this particular length limit counts UTF-16 code units; a supplementary character can occupy two. The [Kotlin string documentation](https://kotlinlang.org/docs/strings.html) supplies the representation context. Choose a separate grapheme or application-specific rule when the product's meaning of a character differs.

These checks apply to a materialized collection under the fixture's single-thread ownership. They do not bound memory already spent by a JSON parser or make a concurrently changing input into an atomic snapshot. Parsing limits, collection ownership and downstream resource use need their own contracts. An empty list passes the declared element rules without proving which generic argument its creator originally selected.

A validated string also need not identify an authorized customer, a current configuration or trustworthy content. [[authentication-authorization]] explains authority, while [[synchronization-primitives]] explains shared-state obligations. Keep value shape, domain validation, provenance and effects separate even when their checks happen near one another.

## Design ordinary interfaces for callers outside Kotlin inlining

The lab's generated reified method is synthetic, and javac does not resolve it as an ordinary callable API. A concrete wrapper such as a String-specific test, an explicit Class parameter, or another ordinary description parameter gives Java an appropriate entry point. The fixture's Java client compiles and runs those alternatives.

Ordinary inline functions are a different case: the Java client successfully calls a non-reified inline transform accepting a function argument. “Java does not support Kotlin inlining” is therefore not a sufficient explanation for hiding every inline declaration. Distinguish the callable method emitted for an ordinary inline function from the compiler-managed operations of a reified parameter.

Erasure can also cause binary-name collisions. Two source overloads whose parameters differ only as List-of-String and List-of-Int can have the same JVM name and erased descriptor. The lab verifies that collision, then uses distinct `@JvmName` names while retaining distinct Kotlin source overloads. Both renamed entry points are callable from Java. The [Java-to-Kotlin interop guide](https://kotlinlang.org/docs/java-to-kotlin-interop.html) explains the naming mechanism.

A Class token does not guarantee a public no-argument constructor or an appropriate lifecycle. The Java fixture obtains a class whose constructor requires an argument and observes NoSuchMethodException for a no-argument lookup. An explicit factory is often a clearer value-construction contract than assuming a reflective `new T()` operation exists.

Android [Intent](https://developer.android.com/reference/android/content/Intent) supplies typed Class-accepting extra overloads introduced at API level 33, with older untyped counterparts deprecated there. Select the version-appropriate API or compatibility layer instead of hiding an unchecked cast behind a generic helper. These APIs still do not prove arbitrary nested payload rules or caller authority. [[android-intent-internals]] and [[android-bundle-parcelable]] connect this runtime evidence to platform lifecycle and serialization.

## Compatibility is a specific design promise

Bracha, Odersky, Stoutamire and Wadler's [1998 GJ paper](https://homepages.inf.ed.ac.uk/wadler/gj/Documents/gj-oopsla.pdf) explains translation using erasure, bounds, casts and bridges, with explicit attention to existing libraries and their migration. It also discusses an extension retaining runtime type information. Its compatibility goals concern the stated translation and library-migration setting.

Source compatibility, binary linkage, class-file version support, reflection metadata and library migration are different requirements. The current [Java binary-compatibility specification](https://docs.oracle.com/javase/specs/jls/se27/html/jls-13.html) defines a particular binary model. The fixtures target JVM 17 and actually emit major version 61 for both Java and Kotlin; erasing generic arguments does not make those artifacts acceptable to every older VM. Current descriptors and verifier types remain present.

For another historical design, the [2001 Kennedy–Syme publication record](https://api.crossref.org/works/10.1145/381694.378797) identifies their CLR generics paper; the full paper was not read here. Microsoft's [current runtime explanation](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/generics/generics-in-the-run-time) describes retained generic type information and code sharing/specialization. Runtime type identity and machine-code duplication are separate dimensions, so neither erasure nor reification alone predicts a universal binary-size or speed ranking.

## Practice and verification

The local runner passes **25 Kotlin assertions, 18 Java metadata/runtime conditions and five Java API-client conditions**, plus **five specific Kotlin compiler refusals and one Java compiler refusal**. Artifact inspection separately checks bounded descriptors, generic metadata, a checked bridge, the synthetic reified method and both major version 61 headers. Basic KType inspection, primitive/object tokens, arrays, constructive validation, Unicode code-unit bounds, renamed overloads and Java-callable ordinary inline functions all execute under Kotlin 2.4.21/JVM 17. The [verification record](../../../900-system/_audits/erasure-checks-2026-10-30.json) retains exact artifacts and source scope.

Both complete chapter examples compile and run independently as overlapping checks. Gson, kotlinx.serialization, Android and CLR behavior above is documented from their current primary sources; those engines are not executed by this chapter's fixtures. Existing compiler jars remain unchanged and temporary outputs are removed. The reflection example is a narrow teaching implementation, and the list validator declares its input, concurrency and parsing boundaries.

To practice, predict the descriptor and generic return metadata of a bound-constrained method before running javap. Then move a concrete anonymous type-token declaration into a generic helper and inspect which variable remains unresolved. Finally, give the validator a type-correct description beside an invalid value, and identify which element-level check establishes the usable result.

> [!question]- Does instance erasure mean all generic information disappears from a class file?
> No. Descriptors and Signature metadata have different roles, and declarations can retain variables, bounds and arguments even when ordinary instances do not retain each use-site argument.

> [!question]- Why can Class.isInstance fail for a primitive token and a boxed number?
> Primitive classes do not have object instances in that API's sense. Use the appropriate object token when checking a boxed object, or the language operation whose semantics you need.

> [!question]- Why does typeOf List-of-String not validate an unrelated list?
> It constructs the requested description. Establishing a relationship with actual contents requires an appropriate decoder or explicit value checks.

> [!question]- What does a bridge prove about an override?
> It adapts an erased calling signature to the concrete overriding method, including the needed checked conversion in this fixture. It does not prove the entire application's value or behavioral invariants.

Continue through [[abi-calling-conventions]], [[ffi-foreign-function-interface]] and [[memory-layout-marshalling]] to examine runtime evidence across language boundaries. Return to [[cs-foundations-overview]] for that dependency route and to [[generics-parametric-polymorphism]] for the static contracts behind these artifacts.
