---
title: "Matrices for transformations: composition, frames, storage and MVP"
created: 2026-04-20
modified: 2026-10-30
type: deep-dive
status: published
confidence: high
tags:
  - topic/cs-foundations
  - topic/3d-graphics
  - topic/graphics-math
  - type/deep-dive
  - level/intermediate
related:
  - "[[3d-graphics-math-overview]]"
  - "[[vectors-in-3d-graphics]]"
  - "[[homogeneous-coordinates-and-affine]]"
  - "[[quaternions-and-rotations]]"
  - "[[projections-perspective-orthographic]]"
  - "[[shader-programming-fundamentals]]"
  - "[[android-graphics-3d-moc]]"
prerequisites:
  - "[[3d-graphics-math-overview]]"
  - "[[vectors-in-3d-graphics]]"
primary_sources:
  - url: "https://developer.android.com/reference/android/opengl/Matrix"
    title: "Android Matrix contracts"
    accessed: 2026-10-30
  - url: "https://gamemath.com/book/matrixintro.html"
    title: "Dunn and Parberry: matrices and linear transformations"
    accessed: 2026-10-30
  - url: "https://raw.githubusercontent.com/romainguy/kotlin-math/0b38bdcc12c52dff4195e653995602cb61dae936/src/commonMain/kotlin/dev/romainguy/kotlin/math/Matrix.kt"
    title: "kotlin-math 1.8.0: exact implementation"
    accessed: 2026-10-30
reading_time: 35
difficulty: 5
---

# Matrices for transformations

A model has its own coordinates. A scene places that model in the world, a camera expresses the world relative to its pose, and a projection prepares coordinates for clipping. Matrices let us describe these maps precisely and compose them. The familiar shader expression `P * V * M * position` is useful because each factor has a defined input and output space. Multiplying arbitrary arrays of sixteen numbers has no such guarantee.

Start with [[vectors-in-3d-graphics]] and the coordinate route in [[3d-graphics-math-overview]]. This chapter builds matrix multiplication from basis vectors, works through a complete object placement, and follows the result across library and shader boundaries. [[homogeneous-coordinates-and-affine]] develops the fourth coordinate further; [[projections-perspective-orthographic]] derives projection rather than treating it as a recipe.

## A convention that makes the equations readable

Throughout the worked mathematics, vectors are columns, `m[r][c]` denotes row `r`, column `c`, and `p_destination = M * p_source`. Coordinates use a right-handed basis, positive Y is up, and a conventional camera looks down its negative Z axis. Angles in the Python examples are radians. The Kotlin library and Android rotation helpers discussed later take degrees. Storage order is a separate choice.

For a three-dimensional linear map `A`, its columns are the images of the source basis vectors. If `e_x`, `e_y` and `e_z` are the unit axes, then `A * e_x` selects the first column. Because a vector is `x*e_x + y*e_y + z*e_z`, linearity gives

$$
A\begin{pmatrix}x\\y\\z\end{pmatrix}
=x A e_x+y A e_y+z A e_z.
$$

This explains matrix–vector multiplication geometrically: the source components weight the transformed basis vectors. The equivalent row calculation takes a dot product of each row with the input. A matrix can rotate, scale, shear or collapse space. It does not need to preserve lengths or angles, and a singular map can lose information.

A translation is not a linear map on ordinary 3D vectors: a linear map must send zero to zero, whereas translation sends the origin to its displacement. Homogeneous coordinates let us write an affine map as a linear calculation in four components:

$$
M=\begin{pmatrix}A&t\\0&1\end{pmatrix},\qquad
M\begin{pmatrix}p\\1\end{pmatrix}=\begin{pmatrix}Ap+t\\1\end{pmatrix},\qquad
M\begin{pmatrix}d\\0\end{pmatrix}=\begin{pmatrix}Ad\\0\end{pmatrix}.
$$

The last column holds translation under this convention. A point uses `w=1`; an ordinary displacement uses `w=0`, so translation drops out. A normal also has three components, but its transformation rule comes from perpendicularity rather than from treating it as an ordinary displacement. A general 4×4 matrix can represent a projective map, too; its bottom row need not be `(0,0,0,1)`. [Dunn and Parberry develop the basis interpretation and transformation classes in their authored text.](https://gamemath.com/book/matrixintro.html)

## Composition: follow the spaces, then the order

For `C = A * B`, each coefficient is

$$
c_{ij}=\sum_{k=0}^{3}a_{ik}b_{kj}.
$$

With column vectors, `A * B * p` applies `B` first and `A` second. The identity `I` leaves every value unchanged. Matrix multiplication is associative over exact arithmetic, so a chain can be grouped for reuse, but it is generally not commutative. Floating-point regrouping can also change rounding; see [[cpu-architecture-basics]] for why an algebraic identity does not guarantee identical machine results.

Suppose `M_parent_from_child` places a child relative to its parent and `M_world_from_parent` places that parent in the world. Then

$$
M_{world\leftarrow child}=M_{world\leftarrow parent}M_{parent\leftarrow child}.
$$

The adjoining spaces match. This notation exposes an error that a bare `Mat4` type cannot catch. Moving an object, changing the coordinates used to describe it, and changing the camera are related calculations with different semantic directions. Labeling source and destination is more reliable than guessing whether a transpose is needed.

```mermaid
flowchart TB
  L["Child-local point"] -->|"parent from child"| C["Point in parent coordinates"]
  C -->|"world from parent"| W["World point"]
  W -->|"view: camera from world"| V["Camera point"]
  V -->|"projection"| P["Homogeneous clip coordinates"]
  P --> K["Clipping, then divide and viewport"]
  Pose["Camera pose: world from camera"] -->|"inverse"| View["View matrix"]
  View -. "supplies world-to-camera map" .-> V
```

A common placement is `M = T * R * S`: scale around the local origin, rotate around that origin, then translate into the parent frame. This is a useful representation, not a law requiring every model matrix to have that form. A shear, a projective map, or a hierarchy combining rotated nonuniform scales may not be representable by one translation, one proper rotation and one diagonal scale. A zero scale destroys invertibility. [The broader affine constructions are covered in the next authored matrix chapter.](https://gamemath.com/book/matrixmore.html)

Pre- and postmultiplication express different editing operations. If `M` maps local coordinates to world coordinates, `T_world * M` applies an increment in world axes, while `M * T_local` applies an increment in the object's local axes. For a 90-degree Y rotation, a local positive-X step points along world negative Z. A world positive-X step still points along world positive X, so both orders can be correct depending on the intended editing frame.

![Computed comparison of T times R and R times T in the world X-Z plane](figures/matrix-order.svg)

Here a positive 90-degree Y rotation and a translation of two units along X act on the same square. In `T*R`, its local origin ends at `(2,0,0)`; in `R*T`, that origin ends at `(0,0,-2)` because the translation is rotated too. The red arrow shows transformed local positive X. The [plot source](examples/plot_matrix_order.py) computes both maps with the checked algebra, using the shared [pinned plotting requirements](examples/plot-requirements.txt).

Rotating about an arbitrary pivot `c` requires `T(c) * R * T(-c)` because the rotation must act after moving that pivot to zero and before moving it back. Omitting either translation changes the operation. For a scene editor, a useful check is to apply the resulting matrix to the pivot itself: that point should remain fixed. The test suite includes this check and the two distinct incremental-translation cases.

## A complete placement, with numbers you can check

Place a generic furniture model at `(2,0,3)` metres, rotate it 45 degrees about positive Y, and scale it uniformly by 1.2. These are declared example inputs, not a claim about any commercial application's implementation. For `c = cos(45°)` and `s = sin(45°)`, the factors are

$$
T=\begin{pmatrix}1&0&0&2\\0&1&0&0\\0&0&1&3\\0&0&0&1\end{pmatrix},\quad
R_y=\begin{pmatrix}c&0&s&0\\0&1&0&0\\-s&0&c&0\\0&0&0&1\end{pmatrix},\quad
S=\mathrm{diag}(1.2,1.2,1.2,1).
$$

Multiplication gives

$$
M=TR_yS=\begin{pmatrix}
0.848528\ldots&0&0.848528\ldots&2\\
0&1.2&0&0\\
-0.848528\ldots&0&0.848528\ldots&3\\
0&0&0&1
\end{pmatrix}.
$$

The local point `(0.5,0.8,0,1)` becomes approximately `(2.424264,0.96,2.575736,1)`. The scale first changes the point to `(0.6,0.96,0,1)`; rotation distributes its X component across positive X and negative Z; translation adds the final position. The stored matrix retains full floating-point precision rather than the six decimal places displayed here.

The runnable [matrix example](examples/matrix_geometry.py) uses explicit rows internally and packs them separately for an API. Its multiplication routine is intentionally visible:

```python
import math
from matrix_geometry import apply, inverse, multiply, pack, rotation_y, scale, translation, unpack

model = multiply(translation(2, 0, 3),
                 multiply(rotation_y(math.pi / 4), scale(1.2, 1.2, 1.2)))
local = (0.5, 0.8, 0, 1)
world = apply(model, local)
assert all(math.isclose(a, b, abs_tol=1e-12)
           for a, b in zip(world, (2.4242640687119286, 0.96, 2.5757359312880714, 1)))
assert all(math.isclose(a, b, abs_tol=1e-12)
           for a, b in zip(apply(inverse(model), world), local))
assert unpack(pack(model, "column"), "column") == model
print(world)
```

Run the complete example from the examples directory. The inverse check is valuable because it tests the return path, but a round trip alone cannot establish the intended convention: two mutually consistent mistakes can cancel. The independently calculated world point, basis directions and storage offsets supply additional checks.

## Storage is a boundary contract

For the same mathematical coefficients, a column-major packed array uses `a[4*c+r] = m[r][c]`, while a row-major array uses `a[4*r+c] = m[r][c]`. Under this chapter's column-vector convention, translation occupies indices 12, 13 and 14 in the first packing and 3, 7 and 11 in the second. These indices are not universal locations for translation under every vector convention.

Changing packing preserves the mathematical matrix. Transposing a matrix changes its coefficients. If you read a row-packed array as columns without conversion, the consumer sees the transpose; that mistake explains why an apparently helpful `transpose()` sometimes repairs an upload. It does not mean transposition converts arbitrary coordinate systems or fixes a wrong camera inverse.

| Contract | What it determines | What it does not determine |
|---|---|---|
| Row- or column-major storage | Which coefficients are contiguous in an array or buffer | The world's handedness |
| Column-vector `M*v` or row-vector `v*M` | Which side receives a vector and how composition is written | The buffer's packing |
| Source/destination frame | The meaning and direction of a coordinate map | The numeric element type |
| Clip/depth convention | Accepted homogeneous coordinates and later depth mapping | The model's local axes |

To express the same map with row vectors, use the transposed mathematical matrix: `(M*p)^T = p^T*M^T`. Consequently the row-vector equivalent of `P*V*M*p` is `p^T*M^T*V^T*P^T`. This equivalence follows from transposing a product; merely reversing factor names while retaining their coefficients is insufficient. HLSL's `mul(v,m)` treats `v` as a row vector, while `mul(m,v)` treats it as a column vector. [Microsoft specifies these operand semantics independently of packing.](https://learn.microsoft.com/en-us/windows/win32/direct3dhlsl/dx-graphics-hlsl-mul)

The distinction matters when moving between shader toolchains. HLSL documents column-major default uniform packing unless a qualifier or compiler setting changes it; its `*` operator on matrices also differs from the linear-algebra `mul` intrinsic. Slang documents a row-major session default but a legacy column-major `slangc` default, and notes that CPU/CUDA targets ignore the layout setting. Set and verify the contract explicitly rather than assigning a single convention to an entire language or engine. [HLSL packing and arithmetic](https://learn.microsoft.com/en-us/windows/win32/direct3dhlsl/dx-graphics-hlsl-per-component-math), [Slang matrix layout](https://docs.shader-slang.org/en/stable/external/slang/docs/user-guide/a1-01-matrix-layout.html).

```mermaid
flowchart TB
  Math["Define map, vector side and units"] --> Host["Compute mathematical coefficients"]
  Host --> Pack["Pack for the receiving API"]
  Pack --> Shader["Shader reads declared layout and applies map"]
  Shader --> Check["Check origin, basis points and an asymmetric point"]
  Check --> Good{"Expected coordinates?"}
  Good -->|Yes| Done["Keep explicit boundary contract"]
  Good -->|No| Diagnose["Inspect map direction, packing, vector side and depth separately"]
  Diagnose --> Math
```

For OpenGL ES matrix uniforms, upload a compatible column-packed array and use `transpose = false`; the ES API requires that flag to be false. Buffer blocks add alignment and stride rules beyond a bare sixteen-value example. A `mat3` buffer layout cannot be inferred by deleting seven floats from a `mat4`, and a JVM object containing columns is not itself a contiguous native matrix buffer. [The ES uniform reference states the upload contract.](https://registry.khronos.org/OpenGL-Refpages/es3.0/html/glUniform.xhtml) See [[memory-layout-marshalling]] for why value semantics and binary representation must be checked separately.

## Read the actual library contract

`android.opengl.Matrix` documents column-major arrays and column-vector multiplication. Starting with identity, its in-place translate, rotate and scale helpers postmultiply the current matrix, so calls in the order translate, rotate, scale construct `T*R*S`. The point encounters scale first. Android rotations use degrees; `invertM` returns a success flag that must be checked. Observe each method's overlap and offset requirements rather than extrapolating one method's behavior to the whole API. [Android API reference](https://developer.android.com/reference/android/opengl/Matrix), [current AOSP implementation](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/opengl/java/android/opengl/Matrix.java?format=TEXT).

For kotlin-math **1.8.0**, `Mat4` has column properties `x`, `y`, `z`, `w`, but `toFloatArray()` exports **row-major** values. `toFloatArrayColumn()` supplies column-major values, and `Mat4.of(...)` accepts row-major coefficients. This distinction is observable even for a translation. The following complete program uses the public JVM artifact and an explicit unit rotation axis:

```kotlin
import dev.romainguy.kotlin.math.*
import kotlin.math.abs

fun main() {
    val model = translation(Float3(2f, 0f, 3f)) *
        rotation(axis = Float3(0f, 1f, 0f), angle = 45f) *
        scale(Float3(1.2f))
    val world = model * Float4(0.5f, 0.8f, 0f, 1f)
    require(abs(world.x - 2.424264f) < 1e-5f)
    require(abs(world.z - 2.575736f) < 1e-5f)
    require(model.toFloatArrayColumn()[12] == 2f)
    println(world)
}
```

Two further implementation details prevent subtle mistakes. In the inspected 1.8.0 source, `lookAt(eye,target,up)` delegates to `lookTowards`, which places camera basis vectors in columns and `eye` in the last column. Despite the documentation's “view matrix” wording, that implementation returns a **world-from-camera pose**. With eye `(0,0,3)` looking at zero and Y-up, it maps camera zero to world `(0,0,3)`; its inverse maps world zero to camera `(0,0,-3)`. Do not substitute its result directly for this chapter's world-to-camera `V`.

Likewise, the axis-angle constructor says its axis should be normalized and uses the supplied components directly. Passing `(0,2,0)` does not silently produce the same pure rotation as passing `(0,1,0)`. The fixture checks both behavior and the default array exports against the actual jar. Its published JVM classes require Java 21; the local checks use the existing Android Studio JBR21 rather than the machine's default Java 17. [Exact library implementation inspected for this review](https://raw.githubusercontent.com/romainguy/kotlin-math/0b38bdcc12c52dff4195e653995602cb61dae936/src/commonMain/kotlin/dev/romainguy/kotlin/math/Matrix.kt).

GLM's transform helpers also document multiplication and angle conventions; use radians for the referenced rotation helper and explicit configuration for coordinate/depth choices. Filament has its own transform and camera interfaces. A project already using one of these engines should follow its contract and avoid an unnecessary second representation at every boundary. Selecting a library cannot replace deciding what each matrix means. [GLM transform reference](https://glm.g-truc.net/0.9.9/api/a00668.html).

## View, inverse and numerical failure

Let a rigid camera pose be `C = [R e; 0 1]`, where the columns of `R` are the camera axes in world coordinates and `e` is the eye position. Because an orthogonal `R` satisfies `R^-1 = R^T`, its view matrix is

$$
V=C^{-1}=\begin{pmatrix}R^T&-R^Te\\0&1\end{pmatrix}.
$$

The inverse of the view matrix is therefore useful: it recovers the camera pose. Inverting a view matrix is not inherently an error; using the resulting pose as if it were still world-to-camera is the error. Transposing a complete rigid 4×4 pose is generally not its inverse because the translation must also change.

For a negative-Z camera, construct `f = unit(target-eye)`, `r = unit(cross(f,up))` and `u = cross(r,f)`. The world-to-camera rows are `(r,-dot(r,eye))`, `(u,-dot(u,eye))`, `(-f,dot(f,eye))`, followed by `(0,0,0,1)`. The eye must differ from the target, and the up vector must not be parallel to the viewing direction. The example refuses these degenerate inputs instead of returning a matrix containing NaNs.

In general, `(A*B)^-1 = B^-1*A^-1`. An inverse exists mathematically only for a nonsingular matrix, but finite-precision inversion also depends on conditioning and representable intermediates. A determinant merely “close to zero” is not a scale-independent diagnosis: a uniformly tiny but nonzero 3×3 scale has a tiny determinant while its relative condition number is one. A nonuniform scale with an extreme ratio can be ill-conditioned even if its determinant is ordinary. [Dunn and Parberry discuss inverses and their geometric meaning.](https://gamemath.com/book/matrixmore.html)

The teaching inverse uses Gauss–Jordan elimination with scaled partial pivot selection, rejects exact zero pivots and refuses nonfinite calculations. It does not estimate a condition number or prove a useful forward-error bound. For production solves, use a numerical library suited to the problem, assess conditioning and residuals, and avoid explicitly forming an inverse when solving a linear system is sufficient. A residual check helps detect failure but should be interpreted relative to the matrix and input scale.

Repeated rotation updates can drift away from orthogonality through rounding; the visible error depends on the update sequence, precision and acceptable tolerance. Store semantic pose parameters and rebuild transforms when appropriate, normalize accumulated quaternions, or restore a rotation through a suitable orthogonalization method. Applying Gram–Schmidt indiscriminately to a matrix containing deliberate scale or shear changes the intended map. [[quaternions-and-rotations]] explains orientation representations and interpolation; a valid rotation matrix itself does not suffer Euler gimbal lock.

## Normals, reflections and nonuniform scale

For a tangent `t` and a normal `n`, perpendicularity means `n^T*t = 0`. If tangents transform by a nonsingular linear part `A`, choose the normal map `A^-T` because

$$
(A^{-T}n)^T(At)=n^TA^{-1}At=n^Tt=0.
$$

Normalize afterward when the lighting model needs a unit normal. For `A = diag(2,1,1)`, tangent `(1,1,0)` and normal `(1,-1,0)`, naively multiplying both by `A` gives a dot product of `3`. The correct normal `(0.5,-1,0)` remains perpendicular to tangent `(2,1,0)`. Translation is excluded from this calculation. A singular linear map has no inverse normal matrix; choose an explicit degeneracy policy rather than inventing an inverse.

For `A = sR` with nonzero uniform scale, `A^-T = R/s`, which is **not** numerically equal to `A = sR` except in special cases. After normalization they give the same normal direction, including a common negative scalar sign. This conditional directional equivalence is why a shortcut may appear to work. It does not establish that the matrices are equal or justify the shortcut under nonuniform scale.

The 1.8.0 library's `normal(m)` shortcut deserves its own test. Its implementation left-multiplies `m` by a diagonal derived from squared column lengths. For a rotated nonuniform scale, the retained fixture finds that the resulting normal is not perpendicular to the transformed tangent, while `transpose(inverse(A))` is. Use the general mathematical rule with a checked nonsingular linear part rather than assuming this helper handles arbitrary affine matrices. This is a versioned implementation observation, not a prediction about future releases.

A negative determinant reverses orientation. Reflecting an X axis changes a triangle's winding, which can require a front-face/culling adjustment. Normal transformation and winding are related geometrically but occupy different parts of the rendering pipeline; changing a normal alone cannot repair a wrongly culled triangle. When changing coordinate basis with an invertible basis map `B`, an endomorphism becomes `B*M*B^-1`; a simple Z flip at one side of an arbitrary chain is not a complete conversion strategy. [The authored matrix chapter develops coordinate maps and their transformation rules.](https://gamemath.com/book/matrixmore.html)

## From algebra to a rendering pipeline

`clip = P*V*M*local` produces homogeneous clip coordinates. Clipping comes before the perspective divide and viewport mapping; MVP does not directly yield a pixel or its color. Perspective makes this especially clear because `w` varies. The next chapters explain the projective step and API depth ranges. Retain model/world or view-space positions separately when lighting requires them, with normals transformed into the same space as the light and view directions.

For a static object, computing an unchanged matrix every frame wastes work; for an animated hierarchy, invalidation must propagate to affected descendants. A renderer may precompute a combined MVP per object, compute several factors in a shader, or use a different batching strategy. Skinning uses weighted bone transforms, and a weighted blend of rigid matrices need not remain rigid. One global affine matrix cannot express a general spatially varying bend, although projective transformations and piecewise/weighted matrix methods extend beyond a single rigid pose.

Performance follows the actual workload and data path. A textbook 4×4 matrix–vector multiply has sixteen scalar multiplications and twelve scalar additions before optimization. Those arithmetic counts do not specify SIMD instructions, shader instruction count, latency or throughput. A uniform buffer read is not guaranteed to be one instruction per column, and an inverse has no portable fixed ALU cost. Benchmark the actual compiled pipeline, update traffic and scene rather than assigning a universal millisecond figure to a named GPU.

Push constants are one Vulkan mechanism for small frequently changed data. `maxPushConstantsSize` is a queried device limit; Vulkan Core guarantees at least 128 bytes, rather than imposing 128 bytes as a universal maximum. A four-column, four-component 32-bit matrix can occupy 64 bytes under a compatible layout, but surrounding members, alignment, ranges and stage visibility still matter. Push constants are not universally faster than UBOs. [The current Vulkan limits specification defines the limit and minimum.](https://docs.vulkan.org/spec/latest/chapters/limits.html) See [[gpu-memory-management-mobile]] for the buffer and update tradeoffs.

Instancing can reduce draw submission when objects share compatible geometry and pipeline state. A per-instance matrix attribute advances once per instance, not once per vertex unless its divisor/input rate says so. Buffer arrays and indexed instance data are other options. Choosing among them depends on supported limits, batching, update frequency and measured bottlenecks; “one draw instead of a thousand” is a conditional batching example, not a guaranteed frame-time improvement.

Three applications help connect these choices. In a floor-plan editor, convert a screen point through a declared viewport/depth convention, unproject suitable near/far points, divide by each homogeneous `w`, form a world ray, and intersect the floor; one inverse-MVP multiplication of raw screen coordinates is insufficient. In an AR scene, compose `world_from_anchor * anchor_from_object` and derive view from the current camera pose, while respecting the SDK's update and tracking contract. In a top-down versus walkthrough editor, changing view and projection can preserve model transforms, though clipping, visibility and interaction policies may also change. These are design examples rather than claims about particular products' internals.

## Practice, checks and further study

The [38 named Python tests](examples/test_matrix_geometry.py) cover independent expected coordinates, local/world increments, pivot invariance, row/column packing, inverse order, singularity, finite-result refusal, camera degeneracy, winding and normal counterexamples. The [native-library fixture](examples/MatrixLibraryContracts.kt) adds twelve actual JVM conditions, including the camera-pose and normal-helper observations. The [runner](examples/check_matrix_library.py) uses the caller-supplied immutable 1.8.0 jar and Java 21; it starts no Gradle daemon and changes no global Java setting. The [dated evidence record](../../../900-system/_audits/matrix-transform-checks-2026-10-30.json) distinguishes these executions from source-only Android, HLSL, Slang, GLM and Vulkan contracts.

To check your understanding, predict the origin and positive-X basis endpoint after `T*R` and after `R*T` before running either expression. Then pack a translation both ways and identify the wrong consumer's result. Finally, explain why transposition fixes that packing mistake but cannot turn a camera pose into its inverse in the presence of translation. Each exercise isolates a different contract instead of treating every wrong image as one matrix-order problem.

For a deeper foundation, read Fletcher Dunn and Ian Parberry's *3D Math Primer for Graphics and Game Development*, especially the matrix and coordinate-space chapters cited above. Eric Lengyel's authored books develop transformation mathematics further, while *Real-Time Rendering* by Tomas Akenine-Möller and coauthors places it in a complete renderer; the [[3d-graphics-math-overview|learning map]] records their publication routes. Bibliographic recommendations do not imply the entire books were read for this review. Continue into [[homogeneous-coordinates-and-affine]], then choose [[quaternions-and-rotations]] for orientation or [[projections-perspective-orthographic]] for camera projection. [[shader-programming-fundamentals]], [[frustum-culling]] and [[memory-layout-marshalling]] connect the mathematics to shader stages, visibility and binary boundaries.
