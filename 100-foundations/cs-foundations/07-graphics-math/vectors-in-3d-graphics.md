---
title: "Vectors in 3D Graphics: Geometry, Conventions and Stable Computation"
created: 2026-04-20
modified: 2026-10-30
type: deep-dive
status: published
tags:
  - topic/cs-foundations
  - topic/3d-graphics
  - topic/graphics-math
  - type/deep-dive
  - level/beginner
related:
  - "[[3d-graphics-math-overview]]"
  - "[[matrices-for-transformations]]"
  - "[[quaternions-and-rotations]]"
  - "[[shader-programming-fundamentals]]"
  - "[[lighting-models-lambert-phong-blinn]]"
  - "[[android-graphics-3d-moc]]"
prerequisites:
  - "[[3d-graphics-math-overview]]"
reading_time: 32
difficulty: 3
---

# Vectors in 3D Graphics: Geometry, Conventions and Stable Computation

A surface normal, a direction toward a light and a displacement between objects can each be stored as three numbers. The numbers alone do not say which role they play, which coordinates they use, or whether they have unit length. A dot product can be arithmetically correct while combining values that should never have been compared.

We begin with arrows and component arithmetic, derive the useful geometric operations, then examine the preconditions that make them reliable in code. The goal is to construct a normal, interpret lighting and reflection directions, solve a ray-plane intersection and recognize when numerical representation has lost the geometry. [[3d-graphics-math-overview]] establishes the coordinate conventions; [[matrices-for-transformations]] explains how those coordinates change.

## A position and a vector answer different questions

A **position** identifies a point relative to a chosen origin and basis. A **displacement vector** describes a change of position. If a point moves from `A = (1,2,3)` to `B = (4,6,3)`, the displacement is `B - A = (3,4,0)`. Adding that displacement to A recovers B. Adding two positions without a defined construction, such as an affine average, has no equally automatic geometric meaning.

A vector can be drawn with its tail anywhere without changing the displacement it represents. Its coordinates still depend on the basis: `(1,0,0)` along one frame's X axis need not point along another's. Add or compare values only after expressing them in a shared frame and compatible units. A variable name such as `lightDirectionWS` helps document that contract; a typed CPU wrapper can enforce part of it. The [executable helper](examples/vector_geometry.py) includes a small `FramedVector` example that refuses a dot product across differently named frames. The tag records a convention; it cannot prove that the caller attached the right coordinates. [[type-erasure-reification]] explores the same distinction between a description and the values it describes.

The component formulas in this chapter assume an orthonormal Cartesian basis and Euclidean geometry. In a stretched or skew basis, a component sum of squares is not automatically physical length: a basis axis twice as long changes the metric. Nor does a triple used for RGB color become a spatial direction merely because its container is named `Float3`.

Fletcher Dunn and Ian Parberry's authored [vector chapter](https://gamemath.com/book/vectors.html) develops this relationship between points, displacements and coordinates. That distinction is the foundation for the formulas below.

## Addition, scale and length

Vector addition and scalar multiplication act component by component:

$$
a+b=(a_x+b_x,a_y+b_y,a_z+b_z),\qquad
ka=(ka_x,ka_y,ka_z).
$$

Geometrically, `a + b` applies one displacement after another. A positive scale changes magnitude while preserving direction, a negative scale reverses direction, and zero scale produces the zero vector. The zero vector has length zero and no unique direction; a request to normalize it needs an application policy.

In our declared basis, Pythagoras gives the Euclidean length:

$$
\lVert a\rVert=\sqrt{a_x^2+a_y^2+a_z^2}.
$$

Thus `(3,4,0)` has length five. If its components describe metres, its length is in metres. If the components describe velocity in metres per second, the length is speed in the same units. Normalizing removes that magnitude, which is useful when the intended value is direction alone and destructive when the magnitude carries needed information.

For nonnegative real magnitudes, comparing squared lengths preserves their order and can avoid a square root. Floating-point arithmetic adds a condition: squaring huge components can overflow, and squaring tiny components can underflow. Two different vectors can then both appear to have infinite or zero squared length. A saved square root does not imply a fixed speedup, and an implementation must preserve the required numerical range. [[cpu-architecture-basics]] explains why an algebraic operation count is not a hardware timing measurement.

## Normalize with a declared numerical policy

Mathematically, a nonzero vector's unit direction is `a / |a|`. The straightforward computation first squares its components, which can fail even when a perfectly usable unit direction exists. For example, `(1e308,1e308,0)` has finite components, but their squares overflow binary64 arithmetic.

A scaled normalization avoids those raw squares. Let `m` be the largest absolute component, divide the vector by `m`, then normalize the scaled vector. Its components have magnitude at most one, so their squared sum is bounded by three. A zero `m` means that no direction exists; nonfinite inputs are refused before this calculation. The [Python implementation](examples/vector_geometry.py) uses `math.hypot` for the scaled length, following the [documented norm operation](https://docs.python.org/3/library/math.html).

```mermaid
flowchart TD
  V["Three vector components"] --> F{"All finite?"}
  F -->|No| E["Refuse or apply an explicit fallback policy"]
  F -->|Yes| M["m = largest absolute component"]
  M --> Z{"m is zero?"}
  Z -->|Yes| E
  Z -->|No| S["Divide each component by m"]
  S --> U["Divide scaled vector by its bounded norm"]
  U --> D["Unit direction; original magnitude is separate"]
```

This solves a numerical problem, not every semantic one. An almost-zero displacement caused by tracking noise may be meaningless even if it can be normalized accurately. Choose any distance threshold from scene units and the application's error budget. Machine epsilon describes relative rounding near a scale; it is not a universal distance of `1e-6` metres. For nearly collinear triangle edges, an angular criterion such as the sine between normalized edges is dimensionless and answers a different question.

The fixture refuses zero and nonfinite directions rather than inventing a world-up vector. An application may instead retain its previous direction, mark a result invalid or apply a documented fallback. The shaders linked later use zero as an explicit signal for an absent direction. Neither choice is the mathematical normalization of zero, and neither implies that every GPU's unchecked `normalize(0)` returns the same bits. [GLSL normalize](https://registry.khronos.org/OpenGL-Refpages/gl4/html/normalize.xhtml) specifies the intended unit-direction operation.

A separate limitation occurs before normalization: at a sufficiently large floating-point position, adding one may leave the stored position unchanged. Subtracting those two stored positions then yields zero, and normalization cannot recover the lost displacement. Higher-precision world coordinates, a local origin or another representation may be required upstream. The tests include `1e20 + 1 == 1e20` as a representation counterexample.

## Dot product: alignment, signed components and angles

The dot product produces a scalar:

$$
a\cdot b=a_xb_x+a_yb_y+a_zb_z
          =\lVert a\rVert\lVert b\rVert\cos\theta.
$$

The geometric identity follows by expanding `|a-b|²` componentwise and comparing it with the cosine rule for the triangle formed by `a` and `b`. For nonzero inputs it connects arithmetic with the angle between them. If both inputs are unit vectors, their dot product is the cosine directly. Without that precondition, magnitude also affects the result.

A positive dot product means an acute angle, not that the vectors are parallel. A negative result means an obtuse angle, not necessarily exact opposition. Zero indicates perpendicular nonzero directions, but a zero vector has a zero dot product with everything without possessing a defined angle. For example, unit X and the normalized direction `(1,1,0)` have a positive dot product of about 0.707 and differ by 45 degrees.

To project a onto a unit axis u, its **signed component** is `a·u`, and the projection vector is `(a·u)u`. A negative component lies opposite the axis; the projection's magnitude is the absolute component. With `a = (-2,1,0)` and `u = (1,0,0)`, the component is -2, the projection is `(-2,0,0)`, and its length is two. For a general nonzero b, the equivalent formula is `proj_b(a) = (a·b)/(b·b) b`.

The usual unsigned angle formula is `acos((a·b)/(|a||b|))`. A numerically computed cosine can land just outside [-1,1], so a well-defined implementation clamps the normalized cosine before `acos`. That clamp does not fix mismatched frames or a missing normalization precondition. Another useful formula, used by the helper, is `atan2(|u×v|, u·v)` for unit directions u and v. It gives an angle in [0,π] and behaves well near parallel endpoints.

Often the angle itself is unnecessary. To test alignment with an angular tolerance, compare a unit-vector dot product with the cosine of the allowed angle. The magnitude and frame requirements still apply. See [GLSL dot](https://registry.khronos.org/OpenGL-Refpages/gl4/html/dot.xhtml) for the operation's shader-language contract.

## Cross product: perpendicular direction, area and orientation

In a right-handed Cartesian basis, the [three-dimensional cross product](https://registry.khronos.org/OpenGL-Refpages/gl4/html/cross.xhtml) is:

$$
a\times b=(a_yb_z-a_zb_y,\ a_zb_x-a_xb_z,\ a_xb_y-a_yb_x).
$$

Its result is perpendicular to both inputs, with magnitude `|a||b|sin(theta)`. That magnitude is the area of their parallelogram. Consequently, the triangle with edges `e1 = P1-P0` and `e2 = P2-P0` has area `|e1×e2|/2`. If the edges are in metres, this area is in square metres.

The order fixes orientation: `X×Y = Z`, while `Y×X = -Z`. Cross product is also not associative, so parentheses cannot be changed as though it were scalar multiplication. Parallel inputs or a zero input produce zero, which cannot supply a unique unit normal.

For `P0=(0,0,0)`, `P1=(2,0,0)` and `P2=(0.5,1.5,0)`, the ordered cross product is `(0,0,3)`. The area is 1.5 and the corresponding unit normal is positive Z. Swapping P1 and P2 preserves the area and reverses the normal. The helper's triangle-normal function normalizes edges before its angular degeneracy check; it does not substitute an arbitrary normal for an unresolved triangle.

Cross products can help construct a local perpendicular frame, but an approximate up vector parallel to the chosen normal causes degeneracy. A fallback axis needs a stated rule, and an arbitrary orthonormal frame is not automatically the correct tangent frame for texture coordinates. Normal mapping must respect the mesh's UV-derived tangent convention and handedness. The scalar triple product `a·(b×c)` further gives a signed volume, connecting these operations to orientation and geometric predicates.

![Computed signed projection, reflection and triangle orientation](figures/vector-geometry.svg)

The [exportable SVG](figures/vector-geometry.svg) and [PNG](figures/vector-geometry.png) come from the actual helper calculations. Panel A distinguishes signed projection from length. Panel B declares the incident-vector direction. Panel C shows the ordered triangle normal; it does not claim to measure rasterizer front-facing state.

## Reflection and refraction require direction conventions

For an incident vector I pointing **toward** a surface and a unit normal N, reflection is

$$
R=I-2(N\cdot I)N.
$$

Decompose I into its normal and tangential components: reflection reverses the normal component while preserving the tangent component. The incident vector need not have unit length for this formula to preserve its magnitude; the normal must be unit length for the expression as written. With `I=(1,-1,0)` and `N=(0,1,0)`, the result is `(1,1,0)`. Substituting the unnormalized normal `(0,2,0)` into the same expression gives `(1,7,0)`, which is a different operation.

Our Python convenience wrapper normalizes N, whereas [GLSL reflect](https://registry.khronos.org/OpenGL-Refpages/gl4/html/reflect.xhtml) uses the supplied normal directly. A lighting variable L often points from the surface toward the light, so its corresponding incident direction is `-L`. Getting that sign wrong can aim an environment reflection or highlight in the wrong direction.

Refraction introduces the index ratio `eta = n_incident/n_transmitted`. Orient N toward the incident medium and use the ratio for that crossing; the function cannot infer the two media from the triples alone. GLSL's [refract operation](https://registry.khronos.org/OpenGL-Refpages/gl4/html/refract.xhtml) expects normalized I and N and tests a discriminant `k = 1 - eta²(1-(N·I)²)`. If k is negative, total internal reflection means that this model has no transmitted ray. GLSL returns a zero vector in that case; the Python wrapper returns `None` to make absence explicit. Blindly normalizing the zero result would turn that domain outcome into another invalid-direction problem.

These formulas describe geometric reflection/refraction directions. They do not by themselves calculate material roughness, Fresnel weights, visibility or complete energy transport. [[lighting-models-lambert-phong-blinn]] and the rendering material topics extend the model.

## A ray does not always need a unit direction

Write a ray as `P(t) = O + tD`, with `t >= 0`, and a plane as `N·P = h`. Substitution gives

$$
t=\frac{h-N\cdot O}{N\cdot D}.
$$

A nonzero direction D need not be normalized to solve this intersection. With origin `(0,2,0)`, direction `(0,-2,0)` and plane `y=0`, the hit has t=1. Normalizing the direction changes t to two, but the hit point remains `(0,0,0)`. Parameter t is a world-space distance when D is a unit direction; an API using a different parameterization must interpret bounds consistently.

A denominator near zero describes a parallel or nearly parallel ray, requiring a declared angular policy. A negative t lies behind the ray origin. A ray lying wholly in the plane does not have one unique intersection point. The helper returns no hit for its parallel/behind cases, refuses zero directions, and distinguishes a numerical denominator failure from the geometric parallel test. Scaling the plane's N and h together preserves the same plane and is checked too.

This explains a furniture-editor example more accurately than “all rays must be normalized.” Construct the ray in one world frame, intersect with the floor, preserve the grab offset, and interpret the returned parameter according to the ray contract. Unit direction is useful when comparing t with a physical distance; it is not a prerequisite of every ray equation.

The following complete Python example runs from the chapter's `examples` directory:

```python
import math
from vector_geometry import unit, angle, project, reflect, ray_plane, triangle_area
u = unit((1e308, 1e308, 0))
assert math.isclose(sum(x*x for x in u), 1.0, abs_tol=1e-15)
assert math.isclose(angle((1,0,0), (0,1,0)), math.pi/2)
assert project((-2,1,0), (1,0,0)) == (-2,0,0)
assert reflect((1,-1,0), (0,1,0)) == (1,1,0)
t, hit = ray_plane((0,2,0), (0,-2,0), (0,1,0), 0)
assert t == 1 and hit == (0,0,0)
assert triangle_area((0,0,0), (2,0,0), (.5,1.5,0)) == 1.5
try:
    unit((0,0,0))
except ValueError:
    pass
else:
    raise AssertionError("zero has no unit direction")
print("Geometry contracts passed")
```

The Python module is a checked teaching implementation. Scaled normalization handles the demonstrated huge and subnormal inputs, but other operations deliberately refuse nonrepresentable intermediates/results rather than promise arbitrary-range exact dot or cross products. Geometry tolerance, representation limits and application validity remain separate decisions.

## Shading normals and rasterizer front faces are different inputs

A simple diffuse factor is `max(dot(N,L),0)` for unit N and L in the same frame, with L pointing toward the light. This cosine factor is one part of a lighting model. It does not alone decide whether a material looks like suede or plastic, and a dark triangle has more possible causes than an invalid normal.

Interpolating unit normals does not generally preserve their length. The midpoint of `(1,0,0)` and `(0,1,0)` is `(0.5,0.5,0)`, whose length is about 0.707. When a fragment lighting formula requires a unit normal, normalize or otherwise establish that precondition at the point of use. If the normal is already known to be constant/unit, another normalization may be redundant; if interpolation produces a zero vector, a policy for an absent direction is still needed.

Rasterizer front-facing classification follows projected vertex winding and configured state. [OpenGL `glFrontFace`](https://registry.khronos.org/OpenGL-Refpages/gl4/html/glFrontFace.xhtml) specifies clockwise/counterclockwise winding in window coordinates. Flipping a shading normal does not change those vertex positions, so it cannot by itself repair a culled triangle. Reflection transforms and asset conversions can reverse winding; handle that separately from lighting-normal conventions. [glTF's specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) is an example of a format with explicit coordinate and primitive conventions.

```mermaid
flowchart TD
  P["Vertex positions"] --> W["Projected window winding and front-face state"]
  W --> C["Culling selects retained primitives"]
  C --> F["Fragments to shade"]
  N["Shading normal attributes"] --> I["Interpolation"]
  F --> I
  I --> U["Normalize or handle an absent normal"]
  U --> L["Lighting calculation"]
  S["Light/view directions in the same frame"] --> L
```

The complete [fragment example](examples/vector_lighting.frag) uses world-space positions/normals, recomputes directions toward the point light and camera, and declares `-L` for reflection. Its [shared direction helper](examples/vector_helpers.glsl) applies a scaled calculation and an explicit zero fallback. Its Lambert/Phong output is a teaching model without distance attenuation, shadows, PBR or tone mapping. The [compute example](examples/vector_normal.comp) constructs an ordered triangle normal and reports a validity flag instead of fabricating an up vector for missing geometry.

Both shaders compile offline for Vulkan 1.1 with the installed NDK compiler. Their SPIR-V is inspected for the expected stage and semantic instructions, including core dot products and `GLSL.std.450` Cross/Reflect operations. The [extended instruction specification](https://registry.khronos.org/SPIR-V/specs/unified1/GLSL.std.450.html) describes those operations. Such an instruction is not proof of a dedicated physical GPU instruction or a fixed cycle cost; no driver pipeline or GPU execution is claimed.

## Check an actual Kotlin library and its runtime target

[kotlin-math 1.8.0's tagged source](https://raw.githubusercontent.com/romainguy/kotlin-math/v1.8.0/src/commonMain/kotlin/dev/romainguy/kotlin/math/Vector.kt) supplies `Float3`, dot, cross, length, normalize, reflect and refract. The fixture uses the [published JVM variant](https://repo.maven.apache.org/maven2/dev/romainguy/kotlin-math-jvm/1.8.0/kotlin-math-jvm-1.8.0.pom), verifies its public checksum and inspects class-file major version 65. This artifact targets Java 21. Its inline calls fail in the test that targets Java 17; the successful fixture uses an existing local Java 21 runtime explicitly. The tested [Maven jar](https://repo.maven.apache.org/maven2/dev/romainguy/kotlin-math-jvm/1.8.0/kotlin-math-jvm-1.8.0.jar) and [published checksum](https://repo.maven.apache.org/maven2/dev/romainguy/kotlin-math-jvm/1.8.0/kotlin-math-jvm-1.8.0.jar.sha256) identify the artifact.

That is a JVM artifact compatibility fact, not a minimum Android device API level or a claim about Native/JS/Wasm variants. Those builds have their own contracts. A `Float3` object or collection on a JVM is also not automatically the byte layout of a shader buffer.

The [Kotlin client](examples/VectorLibraryContracts.kt) checks ordinary identities and edge cases. On this published JVM implementation, direct normalization of a maximal two-component float vector produces zero after the raw squared norm overflows, while normalization of zero produces NaN components. The local scaled helper produces a unit direction for the huge/subnormal cases and refuses absent/nonfinite direction. These are observations of this version and runtime, not predictions about every GPU or future implementation.

This complete bounded-input Kotlin example is compiled for JVM 21 in the independent example check:

```kotlin
import dev.romainguy.kotlin.math.*
fun main() {
    val x = Float3(1f, 0f, 0f)
    val y = Float3(0f, 1f, 0f)
    require(dot(x, y) == 0f)
    require(cross(x, y) == Float3(0f, 0f, 1f))
    require(reflect(Float3(1f,-1f,0f), y) == Float3(1f,1f,0f))
    println("Kotlin vector contracts passed")
}
```

## Representation and optimization follow the geometry

A shader `vec3` has three components at the language level; physical registers, memory layout and SIMD execution are separate matters. A common std140 array of float `vec3` values has 16-byte element stride, while a vertex-buffer format can declare another stride. Scalar-layout extensions and other buffer models add further rules. Consult the [GLSL ES specification](https://registry.khronos.org/OpenGL/specs/es/3.2/GLSL_ES_Specification_3.20.pdf) and [[memory-layout-marshalling]], rather than assuming every three-component value occupies either 12 or 16 bytes everywhere.

Likewise, source dot/cross/normalize operations can be lowered through different instructions, fused arithmetic and scheduling on different targets. Counting screen pixels times frame rate is not a measured dot-product rate: coverage, overdraw, shading rate, lights, compiler transformations and other work intervene. Compute expensive quantities where their values and required interpolation permit it, then measure the actual renderer. Moving a varying point-light direction to vertices changes the approximation and is not merely a free optimization.

The same dot-product algebra appears in [[embeddings-complete-guide]] and [[vector-databases-guide]], where dimensions, encoder identity and normalization define another coordinate contract. A high cosine similarity is a ranking signal rather than proof of semantic truth. Three-dimensional cross-product intuition does not extend unchanged to arbitrary embedding dimensions.

Run `python3 -m unittest discover -s . -p test_vector_geometry.py -v` from `examples` for the 43 named standard-library cases. The library runner additionally needs the verified kotlin-math JVM jar, the existing Kotlin compiler dependencies and a Java 21 executable; shader compilation needs the supplied NDK `glslc`, the [core SPIR-V grammar](https://raw.githubusercontent.com/KhronosGroup/SPIRV-Headers/main/include/spirv/unified1/spirv.core.grammar.json) and the [GLSL extended-instruction grammar](https://raw.githubusercontent.com/KhronosGroup/SPIRV-Headers/main/include/spirv/unified1/extinst.glsl.std.450.grammar.json). Plot reproduction uses the [pinned private plotting requirements](examples/plot-requirements.txt). The [evidence record](../../../900-system/_audits/vector-geometry-checks-2026-10-30.json) separates these executions, repeats, source checks and artifact-only inspections.

Before continuing, predict what changes when you swap cross-product inputs, double a ray direction, reverse an incident-light convention or combine two frames. Each change has a different explanation. Carry those explicit meanings into [[matrices-for-transformations]], where the next task is to transform the values without losing their roles.
