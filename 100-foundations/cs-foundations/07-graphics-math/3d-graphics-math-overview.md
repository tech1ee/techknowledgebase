---
title: "3D Graphics Mathematics: A Learning Map and Coordinate Walkthrough"
created: 2026-04-20
modified: 2026-10-30
type: overview
status: published
tags:
  - topic/cs-foundations
  - topic/3d-graphics
  - topic/graphics-math
  - type/overview
  - level/beginner
related:
  - "[[android-graphics-3d-moc]]"
  - "[[vectors-in-3d-graphics]]"
  - "[[matrices-for-transformations]]"
  - "[[homogeneous-coordinates-and-affine]]"
  - "[[quaternions-and-rotations]]"
  - "[[projections-perspective-orthographic]]"
  - "[[cs-foundations-overview]]"
prerequisites: []
reading_time: 23
difficulty: 2
---

# 3D Graphics Mathematics: A Learning Map and Coordinate Walkthrough

A furniture editor must answer questions that look different on the screen but share a mathematical foundation. Where does a touch on the screen meet the floor? Which direction is a surface facing after its object has been scaled? How does the same room appear from another camera? The application represents these relationships through coordinates, transformations and geometric tests.

This map introduces the five mathematics chapters in [[android-graphics-3d-moc]]. You can begin with arithmetic, triangles and a willingness to draw coordinate axes; the vector chapter develops the first formal tools. Familiarity with sine, cosine and radians helps with rotations, while derivatives and integration become more relevant later in shaders, sampling and light transport. You do not need to complete an entire university linear-algebra course before tracing one point through a scene.

Mathematics does not reduce a whole renderer to one matrix multiplication. Meshes, curves, point clouds, volumes and implicit surfaces use different representations, and shading, visibility and sampling introduce further work. Triangle meshes are a common starting point because they make the relationship between geometry and rasterization concrete. The purpose here is to learn that foundation well enough to predict and debug a renderer's conventions.

## Learn the concepts in dependency order

Start with [[vectors-in-3d-graphics]]. Distinguish a position from a displacement or direction, then learn addition, length, normalization, dot products and cross products. Their uses are geometric: subtract positions to obtain a displacement, use a dot product to test alignment, and construct a surface direction from independent edges. A zero-length vector has no direction to normalize, so the useful implementation includes a policy for that case.

Continue into [[matrices-for-transformations]] for linear transformations, composition and inverses. A matrix can describe a change of coordinates or an operation on an object; the interpretation depends on its source and destination spaces. Composition order matters. Rotating a translated object around the world origin and rotating it around its own origin are different operations.

[[homogeneous-coordinates-and-affine]] explains why affine translation fits naturally into a 4×4 matrix. A point represented with `w = 1` responds to translation, while a direction represented with `w = 0` does not. General projective coordinates need more care than simply appending one to every triple. In particular, the projection stage produces a `w` that must be used in a later division.

After matrices and homogeneous coordinates, [[projections-perspective-orthographic]] develops the camera frustum, field of view, clipping, depth mapping and viewport. [[quaternions-and-rotations]] is a related branch that can follow vectors and matrices: it compares rotation representations and interpolation. You do not need quaternions to understand the first perspective projection, and you do not need a perspective camera to study an object's orientation.

```mermaid
flowchart TD
  M["This map: values, spaces and conventions"] --> V["Vectors and geometric operations"]
  V --> A["Matrices and composition"]
  A --> H["Homogeneous and affine coordinates"]
  H --> P["Perspective, orthographic and depth"]
  V --> Q["Quaternion rotation representations"]
  A --> Q
  P --> R["Rendering pipeline and camera setup"]
  Q --> R
```

All five linked deep dives now have their own substantive review records. Their shared 216-case CPU geometry suite passes; library, shader and source-only checks retain the scope stated in each record. This map's verified example does not certify every linked chapter, library or renderer. [[cs-foundations-overview]] records the broader review status.

## Know which space each value belongs to

An object's **local space** describes its geometry relative to an object coordinate system. A **model transformation** places it in a shared world space. A **view transformation** expresses world coordinates relative to the camera. A **projection transformation** produces homogeneous clip coordinates, after which clipping, perspective division and viewport mapping have separate roles.

| Stage | Meaning of the coordinates | Common mistake |
|---|---|---|
| Local/object | Geometry in an object's chosen frame | Assuming every asset uses the same origin, scale or axes |
| World | A shared scene frame | Combining a world-space light with a local-space normal |
| View/camera | Coordinates relative to the camera's frame | Using the camera pose where its inverse is needed |
| Clip | Homogeneous output of projection | Treating it as an already normalized cube |
| NDC | Coordinates after division by clip `w` | Dividing behind-camera or invalid points without a policy |
| Window/viewport | Continuous coordinates mapped to a viewport | Confusing coordinate origin and pixel/sample conventions |

A camera pose maps camera coordinates into the world; the view matrix maps in the opposite direction. For a rigid camera transform, that is the inverse pose, not merely the negative of its position when a rotation is also present. [[matrices-for-transformations]] derives the inverse and composition rules.

With the column-vector convention used by this chapter, the familiar expression is `clip = P * V * M * local`. The rightmost operation acts first. A row-vector convention can express the same geometric operation with a different written order. **Storage order** is another choice: a flattened array can be stored row-major or column-major. It must match the API consuming it, but the memory layout alone does not determine whether your mathematics uses row or column vectors. Dunn and Parberry's [matrix chapter](https://gamemath.com/book/matrixintro.html) discusses the conventions.

Clip space is not NDC. In the usual OpenGL-style depth convention, a homogeneous point is inside the clip volume when `-w <= x,y,z <= w`. Vulkan's default depth inequality is `0 <= z <= w`, with features and state that can alter the convention. Division by `w` comes afterwards. A partially visible triangle may be clipped into retained geometry rather than discarded because one vertex lies outside. The [OpenGL ES 3.2 specification](https://registry.khronos.org/OpenGL/specs/es/3.2/es_spec_3.2.pdf) and [Vulkan vertex post-processing specification](https://docs.vulkan.org/spec/latest/chapters/vertexpostproc.html) define the applicable operations.

```mermaid
flowchart LR
  subgraph A["Affine coordinate spaces"]
    direction TB
    L["Local point"] -->|Model M| W["World"]
    W -->|View V| E["View"]
  end
  subgraph B["Projection and viewport"]
    direction TB
    C["Clip x,y,z,w"] --> K["Clip with w"]
    K --> D["NDC x/w,y/w,z/w"]
    D --> S["Window coordinates"]
  end
  A -->|After view: P| B
```

## Trace one point before building a camera controller

The [runnable walkthrough](examples/convention_walkthrough.py) declares its conventions explicitly: a right-handed view frame, a camera looking along negative Z, a vertical field of view of 90 degrees, aspect ratio 4/3, near distance one, far distance nine, and OpenGL-style clip depth. Its viewport is 800×600 with a bottom-left origin. These are teaching choices, not requirements for every graphics API.

Take local point `(1, 1, -2, 1)`. Translating the object by one along X gives world point `(2, 1, -2, 1)`. The camera itself is translated by one along X with no rotation, so the inverse camera translation gives view point `(1, 1, -2, 1)`. Projection produces clip coordinates `(0.75, 1, 0.25, 2)`. Dividing by two gives NDC `(0.375, 0.5, 0.125)`, and viewport mapping gives continuous window coordinates `(550, 450)`.

Notice that the clip coordinates and NDC are different values. Also notice that window coordinates do not by themselves determine a pixel's final color: rasterization, coverage, depth and shading still matter. If a UI uses a top-left origin, this example's corresponding continuous Y coordinate is 150. An actual integration must follow its viewport and sample rules rather than append an unexplained Y flip.

Run this complete example from the chapter's `examples` directory:

```python
from convention_walkthrough import walkthrough, translate
trace = walkthrough()
assert trace["world"] == (2, 1, -2, 1)
assert trace["clip"] == (0.75, 1, 0.25, 2)
assert trace["ndc"] == (0.375, 0.5, 0.125)
assert trace["window_bottom_left"] == (550, 450)
assert translate((1, 0, 0, 0), (10, 20, 30)) == (1, 0, 0, 0)
for space, value in trace.items():
    print(space, value)
```

The final assertion is a direction, not a position: translation leaves its `w = 0` representation unchanged. The companion suite has 22 named tests for the declared walk, near/far depth boundaries, behind-camera and invalid points, parameter and nonfinite-result refusals, and a normal-transform counterexample. Its point inclusion function is an educational diagnostic, not a general primitive-clipping implementation or a GPU experiment.

## Rotations, normals and precision need different explanations

**Gimbal lock belongs to an Euler-angle parameterization**, not to rotation matrices themselves. At certain Euler configurations, changes to two parameters describe the same instantaneous rotational direction, so the local parameter mapping becomes singular. It does not mean that the orientation cannot be represented at all. A valid rotation matrix has no Euler-angle singularity, although repeatedly updating it numerically can introduce drift or break orthonormality.

Unit quaternions offer another orientation representation, with four components and a unit-length constraint. They avoid an Euler chart's gimbal-lock problem, but do not eliminate every numerical or animation decision. Opposite signs `q` and `-q` represent the same rotation; interpolation must account for that equivalence and the intended path. Normalization, endpoint handling and motion semantics remain relevant. Dunn and Parberry's [orientation chapter](https://gamemath.com/book/orient.html) develops the tradeoffs; [[quaternions-and-rotations]] supplies the dedicated route.

Normals are also more than arbitrary direction triples. Under an invertible nonuniform scale, the normal's inverse-transpose rule preserves perpendicularity to transformed surface tangents. For example, tangent `(1,-1,0)` and normal `(1,1,0)` are perpendicular. Scaling X by two gives tangent `(2,-1,0)`. Applying the same scale to the normal gives `(2,1,0)`, whose dot product with that tangent is three; applying the inverse transpose gives `(0.5,1,0)`, whose dot product is zero. The [graphics chapter's normal discussion](https://gamemath.com/book/graphics.html) explains why the distinction matters.

Depth artifacts have another set of causes. Near/far choices, depth format, projection mapping, coplanar surfaces and numerical precision can all matter. Reversed depth is a useful technique under suitable projection, depth-format and comparison conventions; it is not a universal mobile switch that guarantees better results regardless of state. Follow [[projections-perspective-orthographic]] into [[z-buffer-and-depth-testing]] and verify the renderer's actual setup.

## Three application problems connect the mathematics

For **dragging an object onto a floor**, begin with a window coordinate, map it into the declared normalized coordinates, and use the inverse projection/view relationship to construct a world-space ray. Intersect that ray with the floor plane, then update the object's placement while preserving its chosen grab offset and orientation. A ray parallel to the plane needs an explicit refusal or fallback; division by a nearly zero denominator is not a valid placement policy.

For **placing virtual content in an AR scene**, connect the model frame, anchor/world frame, current camera frame and camera projection. Depth-based occlusion additionally requires matching depth-image coordinates, units and calibration. ARCore's [Pose reference](https://developers.google.com/ar/reference/java/com/google/ar/core/Pose) describes its pose transformations, while its [Depth guide](https://developers.google.com/ar/develop/java/depth/developer-guide) distinguishes camera-axis depth from distance along a viewing ray and explains image-coordinate mapping. Depth does not live in a surface's tangent space. This is an integration example, not a claim about the private implementation of a named furniture application.

For **switching between a floor plan and a walkthrough**, the scene's world coordinates can remain unchanged while the camera and projection change. An orthographic view can preserve apparent size with depth, while a perspective view gives distance-dependent scale. Picking, culling and screen overlays must use the active camera conventions. The related case studies [[case-planner-5d]], [[case-ikea-place-ar]] and [[case-sweet-home-3d-android]] supply application context; their own review status is independent of this mathematical example.

## Choose an implementation by its contracts

A graphics library is not just an interchangeable spelling of the same four formulas. Target support, scalar types, storage and multiplication conventions, angle units, projection depth and supported operations differ. Begin with the renderer or platform already in the application and make its conventions explicit before adding another mathematics package.

| Implementation | Useful setting | Verify before connecting it to another API |
|---|---|---|
| [`android.opengl.Matrix`](https://developer.android.com/reference/android/opengl/Matrix) | Android float-array transformations using its OpenGL ES conventions | Column-vector/column-major layout, offsets, multiplication order and angle units |
| [Compose `Matrix`](https://developer.android.com/reference/kotlin/androidx/compose/ui/graphics/Matrix) | UI transformations and mapping Compose points/rectangles | UI coordinate conventions, pivots and perspective behavior; it is not a complete scene renderer |
| [GLM](https://raw.githubusercontent.com/g-truc/glm/master/manual.md) | C++ graphics code, including native mobile code | Configuration macros, handedness, depth convention, precision and alignment settings |
| [Filament](https://google.github.io/filament/Filament.md.html) | Applications already using that renderer | Its documented world/camera conventions and API-specific projection behavior |
| [kotlin-math](https://raw.githubusercontent.com/romainguy/kotlin-math/main/README.md) | Kotlin graphics mathematics across supported targets | Published version, actual target variants and operator/API semantics |

Android's Matrix reference explicitly describes 4×4 column-vector matrices stored in column-major arrays. It supplies matrix operations, axis-angle rotation and Euler conversion functions; do not invent a first-class quaternion object API for that class. Filament documents a Y-up, right-handed world and cameras looking along their local negative Z axes. Those are precise contracts, not conventions forced on every renderer.

The latest kotlin-math release reported by the [official release API](https://api.github.com/repos/romainguy/kotlin-math/releases/latest) at the October 30, 2026 check is **v1.8.0**, published March 19, 2026. Its [tagged build file](https://raw.githubusercontent.com/romainguy/kotlin-math/v1.8.0/build.gradle.kts) uses Kotlin Multiplatform with a common source set and declared JVM, JS, Wasm and Native targets; the [published POM](https://repo.maven.apache.org/maven2/dev/romainguy/kotlin-math/1.8.0/kotlin-math-1.8.0.pom) matches the coordinate `dev.romainguy:kotlin-math:1.8.0`. This confirms multiplatform support while replacing the old 1.6.0 recommendation. No Gradle build, library API execution or device test is claimed here.

## Read the roots, then connect to rendering

Fletcher Dunn and Ian Parberry's [*3D Math Primer for Graphics and Game Development*](https://gamemath.com/book/) provides an authored online route through coordinates, vectors, matrices, orientation and graphics. Selected relevant chapters are checked for this map; the entire book is not claimed read. It is a useful companion when you want a derivation alongside an implementation exercise.

For a broader rendering reference, the [publisher's *Real-Time Rendering*, fourth edition](https://www.routledge.com/Real-Time-Rendering-Fourth-Edition/Akenine-Moller-Haines-Hoffman-Pesce-Iwanicki-Hillaire/p/book/9781138627000) supplies edition, 2018 copyright and chapter information. Tomas Akenine-Möller and coauthors connect transformations to visibility, shading and real-time rendering techniques. Eric Lengyel's [author/publisher site](https://terathon.com/) offers additional mathematics book routes. Those catalog pages establish reading choices and metadata, not that every book's contents have been reviewed.

Ken Shoemake's 1985 *Animating Rotation with Quaternion Curves* and James Kajiya's 1986 *The Rendering Equation* are useful historical pointers into orientation interpolation and light transport. Their [matched Shoemake metadata](https://api.crossref.org/works/10.1145/325165.325242) and [matched Kajiya metadata](https://api.crossref.org/works/10.1145/15886.15902) establish the bibliographic identities; no complete-paper reading is claimed. For the mathematical explanations here, use the inspected authored chapters and graphics specifications.

The next layer adds [[gpu-architecture-fundamentals]], [[rendering-pipeline-overview]] and [[shader-programming-fundamentals]]. Sampling and signal processing explain antialiasing; reflectance and light transport explain material response; numerical analysis explains precision and conditioning. These topics extend the route rather than replacing the need to track frames, units and representation.

The [map's evidence record](../../../900-system/_audits/graphics-map-checks-2026-10-30.json) retains source identities and failed retrievals, the 22-test walkthrough, complete example and inspected diagrams. Continue with [[vectors-in-3d-graphics]], then predict a result before running its example. If your predicted geometry and the numbers disagree, inspect the declared spaces and conventions before changing signs until the picture happens to look right.
