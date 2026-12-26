---
title: "Homogeneous coordinates and affine maps: points, clipping and interpolation"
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
  - "[[projections-perspective-orthographic]]"
  - "[[z-buffer-and-depth-testing]]"
  - "[[android-graphics-3d-moc]]"
prerequisites:
  - "[[vectors-in-3d-graphics]]"
  - "[[matrices-for-transformations]]"
primary_sources:
  - url: "https://gamemath.com/book/matrixmore.html"
    title: "Dunn and Parberry: homogeneous coordinates and transformations"
    accessed: 2026-10-31
  - url: "https://docs.vulkan.org/spec/latest/chapters/vertexpostproc.html"
    title: "Vulkan: clipping, perspective division and viewport"
    accessed: 2026-10-31
reading_time: 35
difficulty: 5
---

# Homogeneous coordinates and affine maps

A vertex shader often ends with `gl_Position = clipFromLocal * vec4(position, 1.0)`. The four numbers it writes are homogeneous **clip coordinates**. They are not yet screen coordinates, and the fourth component is not disposable metadata. Clipping and the later division use it to preserve the geometry of perspective.

[[vectors-in-3d-graphics]] established the difference between a position, a displacement and a normal; [[matrices-for-transformations]] made coordinate maps and multiplication conventions explicit. Here we explain the fourth coordinate, distinguish abstract projective equivalence from the GPU's clip contract, and derive the interpolation and unprojection rules that follow. The examples use column vectors, a right-handed camera looking down negative Z, and explicitly selected depth and viewport conventions. A different API configuration requires a corresponding conversion.

## Why translation needs an extra coordinate

An ordinary 3×3 matrix represents a linear map on three-component vectors. Linearity requires `L(0)=0`, so no such matrix can translate every point by a nonzero constant. An affine map combines a linear part `A` with a translation `t`: `p' = A*p+t`. Appending one lets us express it as

$$
\begin{pmatrix}A&t\\0&1\end{pmatrix}
\begin{pmatrix}p\\1\end{pmatrix}
=\begin{pmatrix}Ap+t\\1\end{pmatrix}.
$$

For a displacement `d`, append zero instead. The same affine matrix then gives `(A*d,0)`, because the translation column is multiplied by zero. This is why moving a coordinate origin affects point coordinates but not the displacement between two points. The difference `(p,1)-(q,1)=(p-q,0)` makes that relationship visible in the arithmetic. [Dunn and Parberry develop this embedding and its use in transformation chains.](https://gamemath.com/book/matrixmore.html)

The construction also works in other dimensions. A 3×3 homogeneous matrix can translate ordinary **2D** points, whereas a 4×4 matrix is used for ordinary 3D points. Saying “a 3×3 matrix cannot translate” without naming the underlying space misses that distinction. Homogeneous coordinates do not add another physical axis to the scene; they add an algebraic representation that makes more maps composable.

An affine map preserves affine combinations: if weights sum to one, `F(sum(alpha_i*p_i)) = sum(alpha_i*F(p_i))`. Midpoints and ratios along a line therefore survive unless the relevant geometry collapses. A singular affine map can flatten a line or plane, so it is too broad to claim that every affine matrix maps distinct parallel lines to distinct parallel lines. An invertible affine transformation preserves that structure without collapse.

## A projective point is an equivalence class

In real projective three-space, a point is represented by a **nonzero** four-vector `h=(x,y,z,w)`, with `h` and `k*h` equivalent for any nonzero real `k`. The equivalence class is a one-dimensional subspace through zero in four-dimensional vector space. It includes both signs, so an undirected line through zero is a more precise picture than an oriented ray.

If `w != 0`, intersect that subspace with the affine chart `w=1` by dividing all four components by `w`. Its ordinary coordinates are `(x/w,y/w,z/w)`. Thus `(2,4,6,2)`, `(1,2,3,1)` and `(-2,-4,-6,-2)` represent the same finite projective point. A finite point need not arrive with `w=1`; that is a convenient representative, not its definition.

If `w=0` and `(x,y,z)` is nonzero, the representative describes an ideal point, often called a point at infinity. It has no finite coordinates in this chart. Under an affine map, ideal points remain ideal because the bottom row leaves `w` unchanged. A general projective transformation can move an ideal point into the finite chart or send a finite point out of it. This is one way parallel lines acquire a finite vanishing point under perspective.

```mermaid
flowchart TB
  H["Four finite components"] --> Z{"All zero?"}
  Z -->|Yes| Invalid["Not a projective point"]
  Z -->|No| W{"w is zero?"}
  W -->|No| Chart["Divide x, y, z by w"]
  Chart --> Finite["Finite point in the selected affine chart"]
  W -->|Yes| Ideal["Ideal point: no finite chart coordinate"]
  Ideal --> Map["A projective map can change which chart contains it"]
```

Two distinctions keep this abstraction useful in code. First, the zero four-vector is a valid result of some vector arithmetic but is not a projective point. Second, encoding an affine displacement as `(d,0)` does **not** mean that every multiple is the same displacement: magnitude and orientation matter for velocity, force and ray parameterization. Identifying `(d,0)` with `(-d,0)` is appropriate for an unoriented ideal point, not for a directed velocity. Keep the semantic type even when the component representation is shared.

Adding two canonical finite point representatives produces `(p+q,2)`, whose chart coordinate is their midpoint. This does not make arbitrary homogeneous addition an invariant operation on projective points: rescaling either input changes the result. Weighted point combinations must specify representatives and weights, as affine barycentric coordinates do. Treating every `vec4` operation as meaningful geometry is as unsafe as treating every triple as the same coordinate frame.

## Affine and projective matrices

An affine matrix in the normalized representation has bottom row `(0,0,0,1)` and keeps a canonical point's `w` equal to one. A general 4×4 matrix can mix the original coordinates into the new `w`. For an invertible matrix, the induced map is a projective transformation; it maps projective lines to projective lines. A singular matrix may collapse points or send a nonzero representative to zero, so it does not define an invertible transformation of all projective space.

A conventional negative-Z perspective matrix has bottom row `(0,0,-1,0)`. Applied to a canonical view-space point, this gives `w_clip=-z_view`. A point ten units forward therefore has `w_clip=10`, and its X/Y clip components are divided by ten. An object twice as far away has half the projected extent if its transverse size and the other projection parameters remain the same. This is a statement about the chosen camera matrix, not a universal meaning of the sign of an arbitrary homogeneous `w`.

| Map or representation | Typical bottom row or `w` | Consequence |
|---|---|---|
| Canonical finite point | `w=1` | Affine translation contributes |
| Affine displacement | `w=0` | Translation contributes zero |
| Normalized affine matrix | `(0,0,0,1)` | Preserves canonical `w=1` |
| Conventional perspective matrix here | `(0,0,-1,0)` | Produces `w=-z_view` |
| Orthographic volume-to-clip map | `(0,0,0,1)` | No distance-dependent perspective division |
| General projective map | Varies | A selected finite chart may no longer contain every point |

Normals need an additional rule. A homogeneous plane can be written `pi^T*h=0`, where `pi=(n_x,n_y,n_z,d)`. Under an invertible map `h'=M*h`, incidence is preserved by `pi'=M^-T*pi`, since `(M^-T*pi)^T*(M*h)=pi^T*h`. The affine 3D normal rule is the corresponding inverse-transpose of the linear part. Merely appending `w=0` to a normal removes translation but does not repair nonuniform scale. See the [[matrices-for-transformations#Normals, reflections and nonuniform scale|worked normal counterexample]].

## Clip representatives carry more information than the divided point

The mathematical equivalence of `h` and `-h` does not authorize replacing a shader's clip output by either sign. Under the conventional OpenGL clip volume,

$$
-w_c\le x_c\le w_c,\qquad
-w_c\le y_c\le w_c,\qquad
-w_c\le z_c\le w_c.
$$

Under default Vulkan depth clipping, the X/Y inequalities are the same but depth is `0 <= z_c <= w_c`. Supported state such as Vulkan's negative-one-to-one depth control or disabled depth clipping changes the contract. Desktop OpenGL also exposes clip-control state; neither API's defaults should be generalized to every configuration. [Vulkan vertex postprocessing](https://docs.vulkan.org/spec/latest/chapters/vertexpostproc.html), [OpenGL clip control](https://registry.khronos.org/OpenGL-Refpages/gl4/html/glClipControl.xhtml).

For example, `(0.2,0.3,0.4,1)` satisfies both default volumes. Negating all four components produces the same divided XYZ, but the negative `w` makes the clip inequalities fail. Positive uniform rescaling of a representative preserves the inequalities mathematically; negative rescaling reverses their orientation. Per-vertex rescaling can also affect interpolation inputs, so projective equivalence alone is not a complete rendering-equivalence guarantee.

For the declared perspective matrix, `w>0` corresponds to points in front of the eye plane. It does not mean they lie beyond the near plane, within the far plane or inside the image. Conversely, a negative `w` can be entirely legitimate in abstract projective calculations. Calling every `w<=0` “invalid geometry” confuses a particular camera's clip convention with a mathematical definition.

Clipping is a **primitive** operation. A triangle with all three vertices outside the image can still cover it; a triangle crossing the near plane can become a four-vertex polygon after clipping. Rejecting every triangle with an outside vertex discards visible geometry, while accepting any triangle whose divided endpoints look plausible mishandles eye-plane crossings. Clipping constructs boundary intersections before the perspective divide, preserving a finite visible portion when possible.

For a clip plane function `f(h)>=0` and an edge from `a` to `b`, write `h(t)=(1-t)*a+t*b`. Linearity gives `f(h(t))=(1-t)*f(a)+t*f(b)`, so the crossing parameter is `t=f(a)/(f(a)-f(b))`. The [teaching clipper](examples/homogeneous_geometry.py) applies these half-spaces successively to convex polygon positions. It is not a rasterizer: it omits varying generation, fill rules, guard bands, implementation precision and pipeline state beyond the selected six planes. [The Vulkan specification describes clipping and the newly generated vertices.](https://docs.vulkan.org/spec/latest/chapters/vertexpostproc.html)

```mermaid
flowchart TB
  V["Vertex stage writes homogeneous clip coordinates"] --> A["Assemble primitives"]
  A --> C["Clip primitives against the configured half-spaces"]
  C --> D["Divide surviving coordinates by w"]
  D --> N["Normalized device coordinates"]
  N --> W["Viewport and depth mapping"]
  W --> R["Rasterization and attribute interpolation"]
  R --> F["Fragment inputs and later fragment operations"]
```

These are logical API stages, not a promise about a GPU's instruction scheduling. Depth clamp, user clip distances, interpolation qualifiers and extensions expose configurable behavior. Software renderers can implement the same mathematical stages. Describing clipping and rasterization as immutable hardware that applications can never affect obscures the actual programming contract.

## A complete projection and depth calculation

Take view-space point `(2,3,-10,1)`, vertical field of view 90 degrees, aspect ratio `16/9`, near distance `1` and far distance `100`. With conventional OpenGL negative-one-to-one clip depth, the matrix is

$$
P=\begin{pmatrix}
9/16&0&0&0\\0&1&0&0\\
0&0&-101/99&-200/99\\0&0&-1&0
\end{pmatrix}.
$$

The clip result is `(9/8,3,90/11,10)`. Dividing by ten gives NDC `(9/80,0.3,9/11)`, approximately `(0.1125,0.3,0.818182)`. These coordinates satisfy the chosen volume. At a 1920×1080 viewport with a top-left presentation origin, continuous window coordinates are `(1068,378)`. With depth range `[0,1]`, window depth is `(z_ndc+1)/2=10/11`, approximately `0.909091`.

The distinction between NDC Z and stored depth is essential: `0.818182` is not the default OpenGL window-depth value in this example. Nor does a continuous coordinate identify a uniquely covered pixel sample or its final color. The viewport convention, sample positions, coverage, depth/stencil state and later operations still apply. [[projections-perspective-orthographic]] derives the matrix; [[z-buffer-and-depth-testing]] develops depth storage and comparison.

The complete main below runs from the examples directory and checks independently calculated values:

```python
import math
from matrix_geometry import apply
from homogeneous_geometry import cartesian, clip_polygon, inside, perspective_scalar, viewport

projection = ((9/16, 0, 0, 0), (0, 1, 0, 0),
              (0, 0, -101/99, -200/99), (0, 0, -1, 0))
clip = apply(projection, (2, 3, -10, 1))
assert inside(clip)
window = viewport(cartesian(clip), 1920, 1080)
assert all(math.isclose(a, b, abs_tol=1e-12)
           for a, b in zip(window, (1068, 378, 10/11)))
assert not inside(tuple(-x for x in clip))
polygon = clip_polygon([(0, 0, 0, 1), (2, 0, 0, 1), (0, 0.5, 0, 1)])
assert len(polygon) == 4
assert math.isclose(perspective_scalar((0.5, 0.5), (1, 4), (0, 1)), 0.2)
print(window)
```

The finite-coordinate helper allows a negative nonzero `w` mathematically, refuses ideal points when a finite coordinate is requested, and checks representable results. The clip classifier uses exact inequalities on the supplied floating values. A matrix-computed boundary can differ from its ideal value by a rounding error; the tests therefore distinguish exact supplied boundaries, approximately computed endpoints and points strictly inside the volume. The clipper's generated boundary residuals are checked at a declared scale rather than hidden behind a universal world-space epsilon.

## Why perspective-correct interpolation uses reciprocal w

Let `lambda_i` be barycentric weights in screen space and `a_i` a scalar varying at each vertex. Smooth perspective-correct interpolation evaluates

$$
a=\frac{\sum_i\lambda_i a_i/w_i}{\sum_i\lambda_i/w_i}.
$$

Both numerator and denominator matter. Dividing the weights by `1/w`, as the old explanation suggested, would multiply them by `w` and move in the wrong direction. For the screen midpoint of an edge, weights `(0.5,0.5)`, clip W values `(1,4)` and attributes `(0,1)`, the result is `(0.5/4)/(0.5+0.5/4)=0.2`. Plain screen-linear interpolation gives `0.5`. When all W values are equal, the common factor cancels and the two formulas agree.

Geometrically, projection changes the relationship between a position along a spatial edge and a position along its screen image. The rational expression reconstructs the spatially consistent attribute using the homogeneous denominator. It affects texture coordinates, positions and other smooth varyings; it is not a model of blur or a texture-filtering guarantee. Interpolated normals generally still need normalization for lighting.

![Computed clipping and reciprocal-W interpolation examples](figures/homogeneous-geometry.svg)

The left panel clips a triangle whose three vertices are all outside the square; a visible polygon survives. Its input W values are all one, so the chart drawing isolates clipping without an eye-plane crossing. The right panel computes the interpolation formula above for W values one and four. The [plot source](examples/plot_homogeneous_geometry.py) uses the checked geometry helpers and [pinned plotting environment](examples/plot-requirements.txt); it models neither raster coverage nor filtering.

GLSL ES specifies `smooth` perspective-correct interpolation as the default when no interpolation qualifier is present, while `flat` selects a provoking-vertex value. Desktop GLSL also has a screen-linear `noperspective` qualifier; support must be checked against the actual shader-language version and target rather than assumed from a desktop example. [The desktop GLSL 4.60 specification](https://registry.khronos.org/OpenGL/specs/gl/GLSLangSpec.4.60.pdf) defines the additional qualifier; integer varyings have further qualifier requirements. [The GLSL ES 3.20 specification defines interpolation qualifiers and fragment built-ins.](https://registry.khronos.org/OpenGL/specs/es/3.2/GLSL_ES_Specification_3.20.pdf)

The `perspective_scalar` helper multiplies every reciprocal weight by the same positive scale before normalization, which avoids directly overflowing `1/w` for uniformly tiny positive W values. This algebraic cancellation is safe for the declared attribute reconstruction; it is not permission to rescale individual shader positions independently and expect unchanged interpolation. The helper validates its input weights and refuses a zero or unrepresentable denominator.

## Unprojection and projective texturing

To form a world-space picking ray, first convert the input position into NDC using the active viewport and Y-origin convention. Choose near and far NDC depth endpoints appropriate to the projection, apply `inverse(P*V)` to `(x_ndc,y_ndc,z_ndc,1)`, and dehomogenize each finite result. Subtract the two world points to obtain a ray direction. If instead you invert `P*V*M`, the result is in the model's local space. Matrix names should state this destination explicitly.

A finite far projection gives two finite points when the inverse is well-defined. An infinite-far projection can map its far NDC endpoint to `w=0`, which is an ideal direction rather than a finite position. Do not divide that endpoint by zero. Use the ideal direction appropriately or choose a finite interior depth for the second point, then validate the resulting ray under the application's convention. The fixture checks both ordinary round trips and this infinite-far endpoint counterexample.

For shadow mapping, transform a world point with **light-clip-from-world**, retain the full homogeneous result as a varying, then divide in the fragment calculation. A light MVP already containing model must instead receive a local point; applying it to an already world-space point can apply the model twice. Map the divided X/Y into the texture's coordinate convention and map divided Z into the shadow map's actual stored depth convention. Check the light volume and the behavior at `w=0` before sampling.

A full shadow system must also decide filtering, comparison direction, bias, outside-map behavior and resource transitions. A hard-coded bias such as `0.005` has no universal meaning across scenes or depth formats. Perspective projection requires the divide; an orthographic light usually has constant W, but keeping the full coordinate representation can still simplify shared code. These requirements explain why a plausible-looking three-line UV calculation is not a complete shadow renderer.

## Depth precision, infinite far and anchor frames

For an ordinary perspective projection, depth has the form `a+b/z_view`. Uniformly spaced fixed-point depth values correspond to increasingly separated view-space distances farther away. Moving the near plane unnecessarily close to zero can severely worsen the distribution. The near distance should follow scene scale, visible geometry and precision requirements rather than a universal “0.1 indoors, 1 outdoors” rule.

With floating-point depth and a suitable zero-to-one depth pipeline, reversed Z maps near to one and far toward zero, taking advantage of floating-point spacing. It requires a matching projection, clear value and comparison direction throughout all passes. Reversing a fixed-point depth range alone does not create additional representable depth levels, and changing only the depth comparison is insufficient. [Nathan Reed's authored depth-precision article derives the mapping and analyzes these distinctions.](https://developer.nvidia.com/blog/visualizing-depth-precision/) Its historical platform comments should not replace current API capability checks.

Taking a suitable projection's far-distance limit produces an infinite-far matrix. This removes a finite far clipping plane for forward points under that construction; side and near clipping still apply, and finite precision does not disappear. The limit is a derived matrix, not an instruction to pass infinity into an arbitrary helper whose arithmetic may generate NaNs. [[projections-perspective-orthographic]] and [[z-buffer-and-depth-testing]] carry the detailed projection/depth choices further.

AR anchor placement provides a separate example of coordinate-frame discipline. Compose `world_from_anchor * anchor_from_object`, follow tracking updates, and keep nearby content associated with appropriate anchors. ARCore's guidance recommends keeping objects within about eight metres of their anchor to avoid unexpected rotational movement as world coordinates update. That is an anchoring guideline, not a universal floating-point failure distance or a 65-metre camera limit. [ARCore anchor guidance](https://developers.google.com/ar/develop/anchors).

## Practice and evidence

The [40 named tests](examples/test_homogeneous_geometry.py) cover projective scale and sign, zero/ideal-point refusals, affine point/direction behavior, inverse-transpose plane incidence, a complete projection/viewport/depth calculation, two clip-depth conventions, clipped polygons including all-outside and eye-plane-crossing cases, reciprocal-W interpolation, finite unprojection and an ideal far endpoint. They exercise a small CPU model, not a GPU or complete graphics API. The [dated record](../../../900-system/_audits/homogeneous-coordinate-checks-2026-10-31.json) retains execution, numerical-boundary decisions, source receipts and visual inspection separately.

To test your understanding, explain why the same divided XYZ can have different clip acceptance after a sign change. Next, predict the difference between adding two canonical points and subtracting them, including the resulting W values. Finally, derive the `0.2` interpolation result and explain why a normal transformed with `w=0` still needs inverse-transpose handling under nonuniform scale. Each answer connects an operation to its assumptions rather than memorizing that the fourth coordinate is “usually one.”

For deeper study, follow Dunn and Parberry's authored homogeneous-coordinate treatment cited above and the books linked from [[3d-graphics-math-overview]]. Keep [[matrices-for-transformations]] nearby for map direction and library boundary behavior; continue into [[projections-perspective-orthographic]] for projection derivations and [[quaternions-and-rotations]] for orientation. [[shader-programming-fundamentals]], [[rendering-pipeline-overview]] and [[z-buffer-and-depth-testing]] connect the coordinate representation to actual shader stages and stored depth.
