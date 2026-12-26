---
title: "Projection: perspective, orthographic, depth conventions and reversed Z"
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
  - "[[homogeneous-coordinates-and-affine]]"
  - "[[matrices-for-transformations]]"
  - "[[z-buffer-and-depth-testing]]"
  - "[[rendering-pipeline-overview]]"
  - "[[android-graphics-3d-moc]]"
prerequisites:
  - "[[matrices-for-transformations]]"
  - "[[homogeneous-coordinates-and-affine]]"
primary_sources:
  - url: "https://gamemath.com/book/matrixmore.html"
    title: "Dunn and Parberry: projection through homogeneous coordinates"
    accessed: 2026-10-31
  - url: "https://docs.vulkan.org/spec/latest/chapters/vertexpostproc.html"
    title: "Vulkan vertex postprocessing and viewport contracts"
    accessed: 2026-10-31
  - url: "https://developer.nvidia.com/blog/visualizing-depth-precision/"
    title: "Nathan Reed: Visualizing Depth Precision"
    accessed: 2026-10-31
reading_time: 35
difficulty: 6
---

# Projection: perspective, orthographic and reversed Z

Projection decides how camera-space geometry maps into a clip volume. A perspective camera makes a fixed-size object occupy a smaller image as its distance increases; an orthographic camera preserves transverse scale with depth. Both can feed a rendering pipeline with clipping and depth testing. Neither alone defines the camera pose, material, lighting or final pixel color.

Read [[matrices-for-transformations]] for frame direction and multiplication, then [[homogeneous-coordinates-and-affine]] for clip coordinates, division and viewport mapping. This chapter derives the matrices from explicit geometric and depth-endpoint constraints, compares actual API conventions, and measures a small, declared depth-storage model. [[z-buffer-and-depth-testing]] carries the depth-test and storage discussion into rendering practice.

## Declare the camera and clipping contract

The derivations use column vectors, a right-handed coordinate basis, a camera looking down negative Z, and positive near/far **distances** `n` and `f`, with `0<n<f`. A view-space point in front of the camera has `z=-d`, where `d>0`. Perspective field of view is vertical and measured in radians in the Python helper. The viewport's aspect ratio is width divided by height.

Clip-depth range, projection endpoint order and viewport depth mapping are separate choices. Conventional OpenGL clips Z against `-w<=z<=w`, while default Vulkan clips against `0<=z<=w`. Reversed Z swaps which depth endpoint receives near and far; it does not change Vulkan's allowed NDC interval into a new interval named “one to zero.” API state can modify defaults, as discussed below. Do not infer handedness, matrix storage or camera direction from the clip-depth interval alone.

A near clipping plane is not an optical focus plane, and a far clipping plane is not necessarily the visible horizon. They delimit the camera volume under a chosen projection. Depth values also need not equal physical distance. Naming them as distances in the constructor prevents a common shadow-camera error: passing signed light-space Z coordinates directly into an interface expecting positive distances.

## Derive the transverse perspective scale

Consider a point `(x,y,-d)` and a near plane at `z=-n`. Similar triangles give the corresponding near-plane point `(n*x/d,n*y/d)`. If vertical field of view is `theta`, the near-plane half-height is `n*tan(theta/2)`; with aspect `a`, its half-width is `a*n*tan(theta/2)`. Dividing by those half-extents yields

$$
x_{ndc}=\frac{s}{a}\frac{x}{d},\qquad
y_{ndc}=s\frac{y}{d},\qquad
s=\frac{1}{\tan(\theta/2)}.
$$

The near distance cancels from the X/Y scale for a fixed FOV. Moving the near plane changes clipping and depth distribution, not the ideal angular field of view. The horizontal FOV is `2*atan(a*tan(theta/2))`, so it follows from both the vertical FOV and the aspect ratio. Resizing a viewport therefore requires an explicit framing policy: keep vertical FOV, keep horizontal FOV, crop, letterbox or choose another behavior.

Write `x_clip=(s/a)*x`, `y_clip=s*y`, and `w_clip=-z=d`. The perspective divide supplies the required `1/d`; no shader needs to manually divide a conventional `gl_Position` before handing it to the rasterization pipeline. The depth row remains to be determined. [Dunn and Parberry derive homogeneous projection from the same geometric construction.](https://gamemath.com/book/matrixmore.html)

For an asymmetric frustum, define near-plane bounds `l,r,b,t`. The first two matrix rows become `(2n/(r-l),0,(r+l)/(r-l),0)` and `(0,2n/(t-b),(t+b)/(t-b),0)`. This permits a shifted principal point or asymmetric eye frustum without pretending that the image center must lie on the optical axis. An off-axis frustum differs from an oblique near-plane modification, which changes a clipping plane's orientation. [The OpenGL frustum reference specifies the conventional construction.](https://registry.khronos.org/OpenGL-Refpages/gl2.1/xhtml/glFrustum.xml)

## Derive depth from its endpoints

Let the depth row be `(0,0,A,B)`, so after division

$$
z_{ndc}=\frac{Az+B}{-z}=-A+\frac{B}{d}.
$$

Choose desired near and far NDC values `z_n` and `z_f`. Requiring `z_n=-A+B/n` and `z_f=-A+B/f` gives

$$
A=\frac{z_n n-z_f f}{f-n},\qquad
B=\frac{(z_n-z_f)nf}{f-n}.
$$

This one derivation covers the common conventions without memorizing unrelated sign tables:

| Clip-depth choice | Near NDC `z_n` | Far NDC `z_f` | `A` | `B` |
|---|---:|---:|---|---|
| Negative-one-to-one, standard | −1 | 1 | `-(f+n)/(f-n)` | `-2nf/(f-n)` |
| Zero-to-one, standard | 0 | 1 | `-f/(f-n)` | `-nf/(f-n)` |
| Zero-to-one, reversed | 1 | 0 | `n/(f-n)` | `nf/(f-n)` |
| Negative-one-to-one, reversed | 1 | −1 | `(f+n)/(f-n)` | `2nf/(f-n)` |

The complete perspective matrix is

$$
P=\begin{pmatrix}
s/a&0&0&0\\0&s&0&0\\0&0&A&B\\0&0&-1&0
\end{pmatrix}.
$$

The [checked constructors](examples/projection_geometry.py) compute the finite-far coefficients using the ratio `n/f`, avoiding an unnecessary intermediate product `n*f` that can overflow even when the coefficients are representable. They reject invalid FOV, aspect, near/far order, nonfinite input and unrepresentable results. Such checks define an educational implementation's domain; they do not certify conditioning for every possible camera parameter.

For vertical FOV 60 degrees, aspect `16/9`, near `0.1`, far `100`, and standard zero-to-one depth, `s=sqrt(3)`, `s/a≈0.974278579`, `A≈-1.001001001` and `B≈-0.1001001001`. Near maps approximately to zero and far to one. Keep full precision internally: inserting rounded displayed coefficients into a boundary equality can create an apparent failure. The tests compare independently derived endpoints with a declared tolerance.

```python
import math
from projection_geometry import ndc, perspective

projection = perspective(math.radians(60), 16/9, 0.1, 100,
                         depth="zero_to_one", reverse=False)
assert math.isclose(ndc(projection, (0, 0, -0.1))[2], 0, abs_tol=1e-12)
assert math.isclose(ndc(projection, (0, 0, -100))[2], 1, abs_tol=1e-12)
near_side = (0, 0.1 * math.tan(math.radians(30)), -0.1)
assert math.isclose(ndc(projection, near_side)[1], 1)
print(projection)
```

This complete main runs from the examples directory. A useful additional check doubles a point's camera distance while keeping X fixed: its perspective X extent halves. Checking only the center point cannot reveal an incorrect transverse scale or aspect ratio.

## Orthographic projection and a meaningful camera switch

An orthographic camera maps a rectangular camera-space volume into clip coordinates while keeping canonical point W equal to one. For X bounds `l,r` and Y bounds `b,t`, use scales `2/(r-l)`, `2/(t-b)` and offsets `-(r+l)/(r-l)`, `-(t+b)/(t-b)`. Depth is affine: with the same near/far distance notation and desired endpoints,

$$
z_{ndc}=Cz+D,\qquad
C=\frac{z_n-z_f}{f-n},\qquad D=z_n+Cn.
$$

The bottom row is `(0,0,0,1)`, so the pipeline's division by W still exists but divides canonical points by one. The volume-to-clip matrix can be invertible even though the final **2D image** drops depth information. Calling orthographic projection simply a singular flattening matrix misses the retained clip-depth coordinate. [The conventional orthographic reference provides the corresponding mapping.](https://registry.khronos.org/OpenGL-Refpages/gl2.1/xhtml/glOrtho.xml)

In a plan editor, orthographic projection supports consistent world-units-per-screen-unit scaling. Perspective supports distance-dependent apparent size. Switching between a top-down plan and a walkthrough often changes the view pose as well as projection, and may also change interaction, clipping and overlay policies. A view mode is not universally implemented by replacing one matrix while everything else stays fixed.

To preserve apparent scale at a selected focus distance `d0`, choose orthographic half-height `d0*tan(theta/2)` and half-width equal to aspect times that height. The two projections then agree on transverse scale at that depth, while behaving differently away from it. This gives a principled transition target rather than an unexplained pair of FOV and orthographic bounds.

For directional shadows, fit a light-space volume to the relevant receivers and casters rather than always to the entire scene. If visible light-space Z ranges from `z_min` to `z_max`, entirely in front of a negative-Z light camera, the corresponding positive distances are `n=-z_max` and `f=-z_min`. Expand the volume and account for clipping, stabilization and cascades as needed. Passing `z_min,z_max` directly as positive distances reverses or misplaces the depth volume.

## Infinite far is a limit, not an unchecked infinity argument

Taking `f` to infinity in the endpoint derivation yields `A=-z_f` and `B=(z_n-z_f)*n`. For reversed zero-to-one depth, `A=0` and `B=n`, so the depth row is `(0,0,0,n)` and `z_ndc=n/d`. A finite forward point never reaches the far endpoint zero mathematically; it approaches it as distance grows.

The [helper](examples/projection_geometry.py) uses `far=None` to select this derived limit. It rejects a literal infinite numeric far argument, because an arbitrary finite-far formula can otherwise evaluate infinity divided by infinity. Side and near clipping remain. The infinite-far projection does not eliminate scene culling, shadow ranges, floating-point error or visibility policies; an engine may deliberately use a separate finite culling frustum.

At the far NDC endpoint, inverse projection can yield an ideal direction with homogeneous `w=0`, as [[homogeneous-coordinates-and-affine]] demonstrated. A picking routine must handle that result or choose a finite interior depth for its second unprojection point. Caching an inverse is useful while its inputs stay unchanged; update it after a resize, display-geometry change, FOV change, projection jitter or another relevant camera modification.

## What reversed Z improves, and what the model measures

Perspective maps distance through `a+b/d`. In standard zero-to-one depth, far values cluster near one. Fixed-point formats distribute their representable depth values uniformly in the stored interval, while binary floating-point spacing changes with exponent and becomes much finer in absolute terms near zero. It is incorrect to say that a float32 value near one has simply “one bit of mantissa left”; the issue is how depth quantization translates back into distance error.

Reversed zero-to-one depth maps far distances toward zero, allowing floating-point spacing to compensate much of the perspective mapping's unfavorable distance sensitivity. This can greatly improve usable depth precision, especially over large ranges, but it does not guarantee uniform absolute distance error or eliminate all z-fighting. Coplanar geometry, transform rounding, rasterization rules, bias and other factors remain. Reversing a fixed-point interval alone does not add representable levels. [Nathan Reed's authored depth analysis develops these mechanisms.](https://developer.nvidia.com/blog/visualizing-depth-precision/)

The [storage model](examples/projection_geometry.py) isolates one step: compute an ideal infinite-far mapping in Python float64, round the scalar depth to binary32 using `struct`, then reconstruct distance in float64. For this experiment, the forward mapping is `1-n/d`, while the reversed mapping is `n/d`. The model excludes float32 matrix arithmetic, interpolation, hardware depth formats, compression, sample coverage and actual GPU execution. Its plotted error is a reproducible quantization example, not a named device's performance or complete rendering accuracy.

![Computed perspective versus orthographic extent and isolated float32 depth storage error](figures/projection-geometry.svg)

The [plot source](examples/plot_projection_geometry.py) uses the checked constructors and scalar storage model with the [pinned plotting requirements](examples/plot-requirements.txt). The extent panel makes the two projections agree at distance five. The depth panels use near 0.1 and infinite far; exact zero-error samples are retained in the output data but omitted from the logarithmic error curve. No device or timing measurement is implied.

If standard depth rounds to exactly one, its infinite-far inverse reconstructs infinity. The tests retain such a saturation case at a selected large distance and verify a finite reversed result for that same input. Other selected distances demonstrate smaller relative error under the reversed floating-storage model. Exact zero errors at some samples are possible and are not evidence of exact arithmetic throughout the pipeline.

```mermaid
flowchart TB
  Scene["Choose camera geometry and visible range"] --> Contract["Declare forward axis, clip depth and viewport convention"]
  Contract --> Matrix["Construct matching projection"]
  Matrix --> Storage["Choose supported depth format"]
  Storage --> Reverse{"Use reversed depth?"}
  Reverse -->|Yes| R["Near maps high; clear low; matching greater comparison"]
  Reverse -->|No| S["Near maps low; clear high; matching less comparison"]
  R --> Passes["Keep all passes, reconstruction and shadow comparisons consistent"]
  S --> Passes
  Passes --> Check["Verify endpoints, clipping and measured error under stated scope"]
```

A reversed-depth setup needs matching projection, depth range, clear value, comparison and reconstruction logic. Choose strict or inclusive comparisons according to the pass; “greater-or-equal everywhere” is not a universal requirement. Validate interactions with shadow maps, early depth passes, sky rendering, occlusion and depth-based effects. A partial conversion can invert visibility while preserving apparently sensible matrix coefficients.

## API defaults and library boundaries

| Interface inspected | Relevant contract | Practical consequence |
|---|---|---|
| Android `Matrix.perspectiveM` | Column-major array; FOV in degrees; conventional negative-Z perspective | Convert radians at the call boundary and use the corresponding clip-depth convention |
| kotlin-math 1.8.0 `perspective` | Degrees; inspected implementation gives positive-Z-forward, negative-one-to-one depth | Do not insert it unchanged into this chapter's negative-Z chain |
| kotlin-math 1.8.0 `ortho` | Inspected depth row maps negative-Z near/far to −1/1 | Do not assume both helpers share a forward-axis convention |
| Filament custom projection | Public API requires OpenGL-style NDC on all three axes | Backend Vulkan use does not imply a zero-to-one matrix at this public boundary |
| ARCore camera projection | Column-major output reflecting current display geometry and rotation | Avoid rebuilding it from only one focal length and an assumed centered image |

The actual [Kotlin fixture](examples/ProjectionLibraryContracts.kt) checks fourteen conditions against the published JVM jar. For `perspective(90,1,1,9)`, a positive-Z near point produces positive W and NDC Z −1; a negative-Z near point produces negative W. Postmultiplying by a Z-axis basis flip yields this chapter's negative-Z perspective convention, but a real integration must account for the rest of the coordinate and winding contract too. The helper does not reject equal near and far: the fixture observes nonfinite coefficients, while the teaching constructors reject that input. [Exact versioned matrix source](https://raw.githubusercontent.com/romainguy/kotlin-math/0b38bdcc12c52dff4195e653995602cb61dae936/src/commonMain/kotlin/dev/romainguy/kotlin/math/Matrix.kt).

Android's degree contract is documented in the [API reference](https://developer.android.com/reference/android/opengl/Matrix) and visible as `tan(fovy*pi/360)` in the [AOSP implementation](https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/opengl/java/android/opengl/Matrix.java?format=TEXT), so interpreting that argument as radians produces a drastically different camera. Filament's public header also distinguishes its rendering and culling projections and documents internal far-plane behavior; use the contract of the specific API rather than copying an internal backend matrix into a public setter. [Filament Camera header](https://raw.githubusercontent.com/google/filament/main/filament/include/filament/Camera.h).

Vulkan viewport Y behavior is a viewport mapping choice, not proof that clip-space Y itself points down. Negative viewport height, when supported by the relevant API version or extension, provides one way to invert the mapping; projection conversion is another. Keep viewport origin and front-face/winding behavior consistent with the selected mapping; Vulkan does not define a `VK_VIEWPORT_Y_NEGATIVE_ONE` enum. [Current Vulkan viewport specification](https://docs.vulkan.org/spec/latest/chapters/vertexpostproc.html).

Desktop OpenGL provides clip control for zero-to-one depth where supported. OpenGL ES also has the **`EXT_clip_control`** extension; check extension availability and entry points on the actual device. Changing only `glDepthFunc` does not select zero-to-one clipping or reproduce every floating-depth precision advantage. The extension is documented as complete, with a 2017 revision, so an older article's blanket “ES has no clip control” statement is not a current capability inventory. [Official ES extension specification](https://registry.khronos.org/OpenGL/extensions/EXT/EXT_clip_control.txt), [desktop clip control](https://registry.khronos.org/OpenGL-Refpages/gl4/html/glClipControl.xhtml).

## Calibrated cameras and depth resources

ARCore's camera API supplies separate unrotated intrinsics for CPU images and GPU textures, while its projection method accounts for display geometry and rotation. A focal length `fy` and image height can describe a vertical angular span under a centered pinhole assumption, but that reconstruction omits a noncentral principal point, image crop, display rotation and other calibration choices. Use the API's intended rendering route and verify the receiving renderer's matrix contract. A projection alone cannot guarantee real-world registration; pose, timestamps, background geometry and tracking state also matter. [Camera reference](https://developers.google.com/ar/reference/java/com/google/ar/core/Camera), [CameraIntrinsics reference](https://developers.google.com/ar/reference/java/com/google/ar/core/CameraIntrinsics).

For a declared ideal pinhole model with image X right and Y down, focal lengths `fx,fy`, principal point `cx,cy`, image dimensions `W,H` and a negative-Z camera, near-plane bounds can be `l=-cx*n/fx`, `r=(W-cx)*n/fx`, `b=(cy-H)*n/fy`, `t=cy*n/fy`. The test projects the optical axis through an asymmetric example and recovers the chosen image principal point. This demonstrates why “just FOV and aspect” cannot represent every calibration; it is not a replacement for the AR SDK's distortion, cropping or display contract.

Depth attachment format and shader precision qualifiers are different mechanisms. `VK_FORMAT_D32_SFLOAT`, `VK_FORMAT_D24_UNORM_S8_UINT` and `VK_FORMAT_D16_UNORM` name formats with different precision/storage properties; query actual format features and usage support. D32 is not a universal best choice independent of bandwidth, stencil, hardware and workload. A shader's `mediump` does not automatically imply the depth attachment is float16 or that z-fighting begins one metre away. Use suitable arithmetic precision in the projection path and validate the complete pipeline. [Vulkan format specification](https://docs.vulkan.org/spec/latest/chapters/formats.html).

Very wide rectilinear perspective produces strong edge stretching, but it does not become a fisheye model at a universal 90-degree threshold. Fisheye and panoramic images require a corresponding nonlinear projection or multiple views and reconstruction. Stereo rendering often uses asymmetric per-eye frusta supplied by a runtime; avoid inventing a toe-in/convergence rule. Reflection rendering may use an oblique clipping plane. These are geometric models and integration contracts, not reasons to prescribe one default FOV for every mobile application.

## Verification and the next learning step

The [35 named Python tests](examples/test_projection_geometry.py) cover both clip-depth intervals, both endpoint orders, finite and infinite limits, FOV/aspect geometry, perspective versus orthographic extent, off-axis calibration, clip-depth conversion, unprojection, scalar binary32 storage and invalid input. The [library runner](examples/check_projection_library.py) adds fourteen actual JVM conditions with explicit source and dependency hashes. Complete code mains repeat subsets rather than adding test counts. The [dated record](../../../900-system/_audits/projection-checks-2026-10-31.json) keeps those results separate from source-only Android, ARCore, Filament, Vulkan and OpenGL behavior.

For self-checking, derive the depth coefficients for near mapped to one and far to zero, then take the far-distance limit. Explain why decreasing near does not change the ideal X/Y field of view, why a float32 depth near one does not “lose mantissa bits,” and why a Vulkan backend does not determine a public engine setter's matrix convention. Finally, build an asymmetric frustum whose optical axis lands away from the image center and verify the resulting window coordinate.

Continue into [[rendering-pipeline-overview]] to follow vertices through clipping, rasterization and fragment operations. [[z-buffer-and-depth-testing]] deepens depth formats, comparison and precision; [[frustum-culling]] connects the same volumes to visibility; [[arcore-fundamentals]] supplies calibrated-camera context. The [[android-graphics-3d-moc|Android graphics map]] records the broader learning route, while [[3d-graphics-math-overview]] links the authored mathematical books and the conventions used throughout this foundation.
