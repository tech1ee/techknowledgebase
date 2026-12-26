---
title: "Quaternions and rotations: conventions, composition and interpolation"
created: 2026-04-20
modified: 2026-10-31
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
  - "[[matrices-for-transformations]]"
  - "[[homogeneous-coordinates-and-affine]]"
  - "[[android-graphics-3d-moc]]"
  - "[[arcore-fundamentals]]"
prerequisites:
  - "[[vectors-in-3d-graphics]]"
  - "[[matrices-for-transformations]]"
primary_sources:
  - url: "https://gamemath.com/book/orient.html"
    title: "Dunn and Parberry: orientation representations"
    accessed: 2026-10-31
  - url: "https://raw.githubusercontent.com/romainguy/kotlin-math/0b38bdcc12c52dff4195e653995602cb61dae936/src/commonMain/kotlin/dev/romainguy/kotlin/math/Quaternion.kt"
    title: "kotlin-math 1.8.0 exact quaternion implementation"
    accessed: 2026-10-31
  - url: "https://developers.google.com/ar/reference/java/com/google/ar/core/Pose"
    title: "ARCore Pose and quaternion convention"
    accessed: 2026-10-31
reading_time: 35
difficulty: 6
---

# Quaternions and rotations

A three-dimensional orientation can be stored as a rotation matrix, an axis and angle, Euler angles or a unit quaternion. Each representation describes the same physical rotations while making different operations convenient. Quaternions are particularly useful for composing orientation changes and interpolating between poses. They do not remove the need to choose coordinate frames, component order, numerical policies or an animation path.

Begin with [[vectors-in-3d-graphics]] for dot and cross products and [[matrices-for-transformations]] for composition and coordinate maps. This chapter derives quaternion rotation, works through a complete 90-degree example, explains Euler singularities without blaming the resulting matrix, and develops interpolation and integration policies. [[homogeneous-coordinates-and-affine]] explains how the resulting rotation fits into a complete affine transform.

## State the convention before the components

The mathematical derivations and Python examples use scalar-first tuples `q=(w,x,y,z)`, Hamilton multiplication, right-handed active rotations and column vectors. An active rotation moves a vector in a fixed basis. A passive coordinate change describes the same geometry in a different basis and may use the inverse. The scalar-first notation is a choice for this explanation, not a universal storage standard.

In contrast, kotlin-math **1.8.0**, ARCore Pose and glTF use **`x,y,z,w`** at the interfaces inspected here. The Kotlin constructor's positional parameters are `x,y,z,w`, and `toFloatArray()` exports that order. Consequently a correctly interpreted ARCore quaternion does not require the scalar-first permutation claimed in the old chapter. Named arguments can make an adapter easier to read, but an adapter must follow the actual receiving signature. [Exact Kotlin implementation](https://raw.githubusercontent.com/romainguy/kotlin-math/0b38bdcc12c52dff4195e653995602cb61dae936/src/commonMain/kotlin/dev/romainguy/kotlin/math/Quaternion.kt), [ARCore Pose reference](https://developers.google.com/ar/reference/java/com/google/ar/core/Pose), [glTF specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html).

A boundary contract needs more than component order: identify the source and destination frames, whether the action is active or passive, the multiplication convention, angle units and normalization requirements. Copying four components between two XYZW interfaces can still be wrong if one represents world-from-camera and the other expects camera-from-world. Test a known basis rotation and a composition of two different axes; identity alone cannot expose most convention errors.

## Quaternion algebra from dot and cross products

Write `q=w+xi+yj+zk`, with basis rules `i²=j²=k²=ijk=-1`. The products `ij=k`, `jk=i` and `ki=j` change sign when reversed. In scalar/vector notation `q=(w,v)`, the Hamilton product is

$$
(w_1,v_1)(w_2,v_2)=
(w_1w_2-v_1\cdot v_2,\enspace 
 w_1v_2+w_2v_1+v_1\times v_2).
$$

The dot term supplies the scalar component; the cross term makes multiplication noncommutative. The operation is associative over exact arithmetic, so chains can be grouped, but swapping factors generally changes the rotation. A quaternion is also a four-dimensional real vector for addition and scaling; its additional multiplication is what makes it an algebra rather than merely an array of four values. [Dunn and Parberry's authored orientation chapter develops the representations and algebra.](https://gamemath.com/book/orient.html)

The conjugate is `q*=(w,-v)`, and `q*q*=(|q|²,0)`, with `|q|²=w²+x²+y²+z²`. A nonzero quaternion has inverse `q^-1=q*/|q|²`. Only for a unit quaternion does the conjugate equal the inverse. The zero quaternion has no inverse and cannot encode an orientation. A finite nonzero quaternion can be normalized, but directly summing component squares can overflow or underflow; the Python helper scales by the largest absolute component first.

For a unit axis `u` and an angle `theta`, the rotation quaternion is

$$
q=(\cos(\theta/2),u\sin(\theta/2)).
$$

A spatial vector `v` is temporarily represented as the pure quaternion `(0,v)`, then rotated by `q*(0,v)*q*` for unit `q`. More generally `q*(0,v)*q^-1` cancels a nonzero quaternion's magnitude. Substituting the axis-angle components into this sandwich recovers Rodrigues' rotation formula, with `cos(theta)` and `sin(theta)`. That derivation explains the half angle: the two-sided quaternion action yields the full spatial angle.

The [Python implementation](examples/quaternion_geometry.py) normalizes its rotation input before using the conjugate sandwich, making its nonzero-input policy explicit. Other APIs may require unit inputs or use a true inverse. In kotlin-math 1.8.0, the quaternion–vector operator actually uses `inverse(this)`, while the matrix conversion normalizes the quaternion in the inspected implementation. These are versioned observations, not permission to feed NaNs, zeros or arbitrarily extreme values to every helper.

## Work through a 90-degree rotation

Rotate positive X to positive Y by a positive 90-degree rotation about Z. The scalar-first quaternion is `q=(c,0,0,c)`, where `c=sqrt(1/2)`, and the pure input is `p=(0,1,0,0)`. Multiplication gives `q*p=(0,c,c,0)`. Multiplying by `q*=(c,0,0,-c)` gives `(0,0,1,0)`, whose vector part is `(0,1,0)`.

The intermediate result is useful: its scalar component is zero, and both X and Y components equal `c`. Substituting into the Hamilton formula checks the signs independently of a library overload. The corresponding column-vector rotation matrix is

$$
R(q)=\begin{pmatrix}
1-2(y^2+z^2)&2(xy-wz)&2(xz+wy)\\
2(xy+wz)&1-2(x^2+z^2)&2(yz-wx)\\
2(xz-wy)&2(yz+wx)&1-2(x^2+y^2)
\end{pmatrix}.
$$

For a unit quaternion, this matrix is orthogonal with determinant one. Its transpose is its inverse. It does not include translation or nonuniform scale; those belong in a larger transform. The tests compare matrix action against the quaternion sandwich, check length preservation and verify orthogonality at the orientation used in the Euler singularity example.

This complete Kotlin main runs against the published 1.8.0 JVM artifact with Java 21:

```kotlin
import dev.romainguy.kotlin.math.*
import kotlin.math.abs

fun main() {
    val q = Quaternion.fromAxisAngle(Float3(0f, 0f, 1f), 90f)
    val result = q * Float3(1f, 0f, 0f)
    require(abs(result.x) < 1e-5f)
    require(abs(result.y - 1f) < 1e-5f)
    require(q.toFloatArray()[3] == q.w)
    println(result)
}
```

The constructor takes degrees here, whereas the Python helper takes radians. It also normalizes the supplied axis internally in this version, unlike the matrix axis-angle helper discussed in [[matrices-for-transformations]]. Similar function names do not establish identical preconditions; zero-axis handling still needs an application policy. The [native-library fixture](examples/QuaternionLibraryContracts.kt) checks this behavior and the actual XYZW exports.

## Composition, frame choice and the sign ambiguity

With the declared active Hamilton convention, applying `q1` first and `q2` afterward is represented by `q_total=q2*q1`. Expanding the sandwich shows the order:

$$
(q_2q_1)p(q_2q_1)^*=q_2(q_1pq_1^*)q_2^*.
$$

If `q` maps body coordinates into world coordinates, a world-axis increment premultiplies: `q_new=delta_world*q`. A body-axis increment postmultiplies: `q_new=q*delta_body`. This is the same frame distinction as local versus world matrix editing. “Multiply on the left” is therefore incomplete advice unless the represented map and increment frame are named.

Negating all four quaternion components leaves the rotation unchanged because both signs cancel in the sandwich. Thus `q` and `-q` are two representatives of the same orientation. Unit quaternions lie on the three-sphere `S³`, which doubly covers `SO(3)`. This is not a fourth angular degree of freedom: four components subject to a unit-length constraint have three local degrees of freedom, with the additional two-to-one sign relationship.

An orientation comparison should account for that sign equivalence. The helper computes angular distance from a relative unit quaternion as `2*atan2(length(relative.xyz),abs(relative.w))`, yielding the shortest orientation difference in `[0,pi]`. Raw component equality can reject equivalent signs, and an unclamped `acos(dot)` can fail after rounding. Comparing normalized actions or an appropriately bounded angular error is usually more meaningful than exact component equality.

## Gimbal lock is an Euler-coordinate singularity

Euler angles are useful when an editing interface or constrained motion naturally asks for yaw, pitch and roll. Their axis order, intrinsic/extrinsic interpretation and units must be stated. For the explicit column-vector convention `R=Rz(yaw)*Ry(pitch)*Rx(roll)`, pitch `pi/2` makes the resulting orientation depend on a combination of yaw and roll rather than on both independently.

For example, `(yaw,pitch,roll)=(0.4,pi/2,0.1)` and `(0.7,pi/2,0.4)` in radians give the same rotation: both have the same yaw-minus-roll combination. The test applies both to a nonsymmetric vector and verifies the equality. The resulting rotation matrices retain orthogonal, independent columns and determinant one. The redundant coordinates, or the rank loss of the angle-to-rotation parameter map, create the singularity; the matrix does not become singular.

A quaternion representation avoids that Euler chart singularity, but converting back to Euler angles reintroduces branch and singularity choices. It also cannot repair a controller that insists on using the same problematic Euler increments internally. A planar turntable often needs only one Euler angle, while a free orientation controller benefits from a representation and update rule suited to its motion.

```mermaid
flowchart TB
  Intent["Specify orientation or motion intent"] --> Fixed{"Motion constrained to one axis?"}
  Fixed -->|Yes| Angle["An angle may be sufficient"]
  Fixed -->|No| Pose["Choose rotation representation and frame contract"]
  Angle --> Edit
  Pose --> Edit["State whether increments use world or body axes"]
  Edit --> Compose["Compose in the corresponding order"]
  Compose --> Validate["Validate finite inputs and maintain unit orientation"]
  Validate --> Output["Apply quaternion or convert to matrix as required"]
```

## Slerp: a path and a parameterization

For normalized endpoints `a` and `b`, first choose a sign for `b` so their dot product is nonnegative when the desired motion is the shortest orientation path. Let `cos(Omega)=dot(a,b_adjusted)`, with the value clamped against roundoff. Spherical interpolation is

$$
\mathrm{slerp}(a,b,t)=
\frac{\sin((1-t)\Omega)}{\sin\Omega}a+
\frac{\sin(t\Omega)}{\sin\Omega}b.
$$

On the nondegenerate chosen arc, linear progress `t` in time gives constant angular speed. Easing `t`, chaining segments with changing axes or moving endpoints changes that motion. Slerp alone does not produce a globally smooth cinematic trajectory, continuous acceleration across keyframes or a desired orbit of the camera's **position**. Those are additional animation decisions. The [[3d-graphics-math-overview|learning map]] records Ken Shoemake's 1985 quaternion-curve paper and its matched bibliographic metadata; the operational derivation here is also supported by the authored orientation text.

For nearly identical endpoints, the direct sine quotient loses numerical accuracy. A declared dot threshold can switch to normalized linear interpolation, giving a small-angle approximation rather than exact constant-speed slerp. The familiar `0.9995` is an implementation choice in the inspected Kotlin helper, not a universal perceptual boundary. At a shortest orientation separation of exactly 180 degrees, two equally short routes exist; endpoints alone do not identify the intended one.

Normalized linear interpolation is `normalize((1-t)*a+t*b)`, with a consistent sign choice first. For distinct nonantipodal endpoints and `0<=t<=1`, the normalized chord lies in the same two-dimensional quaternion plane and traverses the **same great-circle arc** as slerp. Its parameterization has nonconstant angular speed; the path is not a different curved arc. In the fixed-axis example plotted below, nlerp moves more slowly near the ends and faster near the middle than constant-speed slerp.

![Computed slerp and nlerp angle and speed for the same 120-degree rotation](figures/quaternion-interpolation.svg)

The [plot](examples/plot_quaternion_interpolation.py) evaluates the checked wrappers at 101 equally spaced time parameters. Its speed panel uses angle differences over 0.01-wide intervals, so it illustrates parameterization rather than measuring execution time. Both methods reach the same midpoint orientation and endpoints; their intermediate timing differs. The shared [plotting requirements](examples/plot-requirements.txt) pin the plotting environment.

Sign correction is essential for nlerp too. Directly interpolating `q` and `-q` at `t=0.5` produces zero, which cannot be normalized into an orientation. The actual kotlin-math 1.8.0 `slerp` adjusts the sign, while its standalone `nlerp` simply normalizes `lerp` and does not. The fixture observes NaN components for raw `nlerp(q,-q,0.5)` and a valid orientation from `slerp`. The teaching wrappers normalize finite nonzero endpoints, select the shortest sign and validate `t` in `[0,1]`; the library documents extrapolation outside that interval, so the wrapper is intentionally stricter.

```mermaid
flowchart TB
  Q["Validate finite nonzero endpoints"] --> U["Normalize endpoints"]
  U --> D{"Dot product negative?"}
  D -->|Yes| Flip["Negate one endpoint for a shortest lift"]
  D -->|No| Keep["Keep endpoint signs"]
  Flip --> Near{"Chosen endpoints nearly equal?"}
  Keep --> Near
  Near -->|Yes| N["Normalized chord approximation"]
  Near -->|No| S["Sine-weighted great-circle interpolation"]
  N --> Result["Unit orientation; parameterization policy explicit"]
  S --> Result
```

Shortest-path interpolation intentionally discards extra turns. Identity and a full 360-degree endpoint encode the same orientation, so their shortest interpolation stays put. To animate a full spin, retain an unwrapped angle, angular velocity or intermediate keyframes. Similarly, maintaining sign continuity in sampled orientation data prevents arbitrary representative flips, but an intended path through 180 degrees may still need explicit motion information.

The complete Python main uses scalar-first tuples and the checked wrappers:

```python
import math
from quaternion_geometry import angular_distance, axis_angle, rotate, slerp

quarter_turn = axis_angle((0, 0, 1), math.pi/2)
rotated = rotate(quarter_turn, (1, 0, 0))
assert all(math.isclose(a, b, abs_tol=1e-12)
           for a, b in zip(rotated, (0, 1, 0)))
assert math.isclose(angular_distance((1, 0, 0, 0), quarter_turn), math.pi/2)
assert math.isclose(angular_distance(slerp(quarter_turn, tuple(-x for x in quarter_turn), 0.5),
                                   quarter_turn), 0, abs_tol=1e-12)
print(rotated)
```

## Angular velocity and updates

For a unit quaternion `q` mapping body to world, a world-frame angular velocity `omega_world` satisfies `q_dot=0.5*(0,omega_world)*q`. A body-frame angular velocity instead satisfies `q_dot=0.5*q*(0,omega_body)`. Multiplication side follows the frame, not a universal derivative formula. Angular velocity is measured in radians per unit time; a quaternion component derivative is not an Euler-angle derivative.

For constant angular velocity over one step, form an axis-angle increment with axis `omega/|omega|` and angle `|omega|*dt`, then multiply on the appropriate side. Zero angular velocity gives identity increment. The [advance helper](examples/quaternion_geometry.py) implements this finite rotation, while a simple Euler step `q+q_dot*dt` is only a first-order integration method requiring error control and renormalization. Time-varying dynamics can require a more suitable integrator.

Repeated floating-point composition can drift from unit length. Normalize based on the chosen algorithm, error tolerance and workload; a universal “every sixteen frames” schedule or a fixed GPU ALU budget is unsupported. A scaled finite normalization protects against intermediate square overflow, but it cannot recover orientation information already lost through invalid sensor data or a mistaken frame conversion. Filtered sensor estimates and rigid-body simulation also carry uncertainty and dynamics beyond the quaternion representation itself.

A shortest rotation from vector `a` to vector `b` offers another useful edge case. Normalize both directions; for ordinary distinct directions, normalize `(1+dot(a,b),cross(a,b))` in scalar-first order. Opposite vectors make this expression zero, so choose a perpendicular axis for a 180-degree rotation. The teaching helper selects a deterministic least-aligned basis axis. That choice is not globally continuous near the antipodal case, and aligning one direction does not determine a unique complete orientation or roll.

## Storage, compression and application tradeoffs

A unit quaternion needs four scalar components, while a 3×3 matrix stores nine. Those counts do not guarantee object or buffer sizes: representation, padding, alignment and surrounding members matter. Four packed 32-bit components occupy sixteen bytes in a compatible wire format; a JVM object is not automatically that wire format. See [[memory-layout-marshalling]] and [[gpu-memory-management-mobile]] for the binary boundary and resource layout.

A technique often called “smallest three” stores the three smaller-magnitude components and omits the **largest-magnitude** one. Make the omitted component nonnegative by choosing a global quaternion sign, transmit its index and quantize the remaining values. The missing component is reconstructed as `sqrt(1-sum(kept²))`. Choosing the largest makes it at least one half in magnitude, and bounds every retained component by `1/sqrt(2)`, which improves the quantizer's useful range.

The example implements a declared seven-byte format: one index byte plus three big-endian signed 16-bit values, with the retained range scaled to `[-1/sqrt(2),1/sqrt(2)]`. A more compact bit pack could use two index bits plus forty-eight component bits; an aligned representation might use eight bytes instead. These are format choices, not a claim about Filament or another engine. Tests check sign equivalence, length, malformed indices and an angular error below `1e-4` radians for one hundred deterministic sampled unit quaternions. That sample result is not a universal perceptual guarantee or a proof of a global error bound.

A renderer can store quaternion poses, build matrices for batches, or apply quaternions directly in shaders. Matrix reuse, instance count, bandwidth, interpolation, compiler output and hardware decide the tradeoff. Neither a fixed “matrix is thirty percent faster” rule nor a universal CPU-quaternion/GPU-matrix split follows from scalar arithmetic counts. Benchmark the actual update and draw path. For 2D motion a single angle or unit complex number may be sufficient; for free 3D orientation, choose the representation according to its operations and interfaces rather than an imagined ban on large rotations.

In an object editor, distinguish a gesture delta measured since the last event from a total angle measured since the gesture began. Multiplying the same growing total into the previous orientation every frame over-rotates; instead apply each incremental delta once or apply the total to a saved start orientation. For an AR object, compose anchor orientation with the user offset in the declared frame, and handle translation through the full pose. For a camera transition, animate position, orientation and projection coherently; slerp supplies only the orientation part. These are generic design examples, not private product implementation claims.

## Checks and further study

The [38 named Python cases](examples/test_quaternion_geometry.py) cover the worked rotation, sign equivalence, scaled normalization, composition, matrix agreement and Euler redundancy, shortest interpolation and antipodal signs, world/body integration, direction alignment and the declared compression format. One hundred quantization samples belong to one bounded test case. The [Kotlin runner](examples/check_quaternion_library.py) checks sixteen actual library conditions against the immutable published JVM jar using the existing Java 21 runtime. The [dated record](../../../900-system/_audits/quaternion-rotation-checks-2026-10-31.json) separates those executions, complete main examples, sources and visuals; it makes no GPU or device-performance claim.

For self-checking, derive why negating all components leaves the rotation unchanged while conjugating a unit quaternion reverses it. Then show why two Euler settings can represent the same orientation without making the matrix singular. Finally, explain why sign-corrected nlerp and slerp share an arc yet produce different angular speeds, and why neither endpoint pair specifies a full revolution. Those distinctions are more useful than memorizing a four-component constructor.

Read Fletcher Dunn and Ian Parberry's orientation chapter for a broader comparison of representations, taking care to translate its declared conventions into the ones used here. Ken Shoemake's *Animating Rotation with Quaternion Curves* provides the foundational animation reading route recorded in the [[3d-graphics-math-overview|learning map]]; bibliography is distinct from a claim that an unavailable full paper was inspected. Continue to [[projections-perspective-orthographic]] for the camera's projection, and use [[arcore-fundamentals]] and [[shader-programming-fundamentals]] for applications whose own review status is independent of this chapter.
