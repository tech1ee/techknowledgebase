---
title: "Computational Geometry"
created: 2026-02-09
modified: 2026-10-31
type: deep-dive
status: published
tags:
  - topic/cs-fundamentals
  - type/deep-dive
  - level/expert
related:
  - "[[divide-and-conquer]]"
  - "[[sorting-algorithms]]"
prerequisites:
  - "[[sorting-algorithms]]"
  - "[[divide-and-conquer]]"
  - "[[binary-search-pattern]]"

reading_time: 55
difficulty: 8
---

# Computational Geometry

A delivery robot receives a route as line segments and a map as obstacle polygons. Before choosing a faster path, it needs answers to smaller questions: does a segment touch an obstacle, does a waypoint lie inside a restricted region, and what clearance does the route leave? A wrong sign near a corner can change a valid route into a collision. Geometry therefore begins with the meaning of the input and the reliability of a decision.

Starting with vectors, the chapter develops hull construction and distance optimization before using inequalities and support sets to solve region and circle problems. Read [[sorting-algorithms]] for ordering and [[divide-and-conquer]] for the closest-pair recurrence. Determinants are derived below; [[number-theory]] provides useful background on exact division and large integers. [[binary-search-pattern]] becomes relevant when a geometric feasibility test is embedded in an optimization search.

The complete [Python implementation](../examples/geometry_models.py) accompanies every construction developed here, from segment intersections through the randomized enclosing-circle algorithm. The [Kotlin kernel](../examples/GeometryKernel.kt) builds Andrew's hull on `BigInteger` vector operations. It also exposes exact segment membership and signed area. Rational intersections and the other advanced algorithms are executed in Python. All displayed Python examples run with the companion directory on `PYTHONPATH`; Kotlin examples import the compiled kernel. Run [check_geometry.py](../examples/check_geometry.py) to reproduce the chapter checks.

## Coordinates, vectors, and exact decisions

Treat a point as a location and the difference of two points as a displacement. If $u=(u_x,u_y)$ and $v=(v_x,v_y)$, their dot product is $u_xv_x+u_yv_y$. It measures alignment and gives squared length through $u\cdot u$. Their planar cross product is the scalar $u_xv_y-u_yv_x$, the signed area of the parallelogram spanned by them. A positive cross product means a counterclockwise turn in Cartesian coordinates where $y$ increases upwards. Screen coordinates often reverse the vertical axis and therefore reverse that interpretation.

For three points, subtract the first point before taking the determinant:

$$
\mathrm{orient}(a,b,c)=(b_x-a_x)(c_y-a_y)-(b_y-a_y)(c_x-a_x).
$$

The sign classifies left turn, right turn, or collinearity. Translation cancels in the differences, so moving the entire scene cannot change the result. Multiplying all coordinates by a nonzero scale multiplies this determinant by the square of the scale. These invariants are useful both in proofs and in tests.

A **predicate** answers a discrete question such as orientation. A **construction** creates an object such as the intersection point of two supporting lines. Integer input permits exact orientation using integer arithmetic, but its line intersection can have rational coordinates. Exact predicates alone do not make a subsequent calculation on rounded constructed points exact. CGAL explicitly separates these choices in its [kernel documentation](https://doc.cgal.org/latest/Kernel_23/index.html); Shewchuk's [robust predicates](https://www.cs.cmu.edu/~quake/robust.html) explain adaptive evaluation of orientation and incircle signs.

```mermaid
flowchart LR
    A[Integer or rational coordinates] --> B[Exact determinant sign]
    B --> C[Turn and boundary decisions]
    A --> D[Line intersection construction]
    D --> E[Rational point]
    E --> B
    E --> F[Approximate display coordinates]
```

Fixed-width arithmetic needs an overflow proof. With coordinates bounded by absolute value $M$, a coordinate difference can reach $2M$, and the absolute determinant is at most $8M^2$. This is a conservative bound, sufficient to show why merely switching from `Int` to `Long` cannot guarantee safety for every input. Convert coordinates to `BigInteger` **before** subtraction and multiplication; converting an already overflowed result cannot repair it. Squared distances have the same kind of growth.

The Python `Point` accepts only integers and `Fraction` values, rejecting floats and booleans. This makes the input model explicit. A decimal measurement of `0.1`, an exact rational tenth, and the exact value represented by a binary float are different models. `Fraction("0.1")` and `Fraction.from_float(0.1)` deliberately express two of those choices. Read the official [Fraction semantics](https://docs.python.org/3/library/fractions.html) before crossing that boundary.

A geometric epsilon depends on the quantity and scale. A length scales linearly, whereas a determinant or an area scales quadratically. Worse, defining comparator equality by $|a-b|<\varepsilon$ is nontransitive: $0$ can be close to $0.75\varepsilon$, and that value close to $1.5\varepsilon$, while the endpoints are not close. A sorting algorithm needs a consistent order. Exact lexicographic ordering or a documented quantization model supplies one; an epsilon comparator does not.

Physical uncertainty belongs in the model: a sensor may report an interval, or a collision rule may require a positive safety margin. Floating-point roundoff is a different issue. Robust predicates can determine the sign for the supplied coordinates; they cannot recover an unknown true measurement. Choose a library's arithmetic together with the application's uncertainty policy, so exact signs have a clear meaning at every decision.

Lengths and angles can remain approximate presentation values after discrete decisions are complete. Normalize a nonzero vector by dividing by its norm. For two vectors, use $\mathrm{atan2}(u\times v,u\cdot v)$ for a signed angle; its absolute value is an unsigned angle in $[0,\pi]$. The companion `angle` normalizes finite vectors first and rejects zero or nonfinite norms. It does not silently turn an invalid vector into an angle. Python's [math documentation](https://docs.python.org/3/library/math.html) documents these operations and their floating-point behavior. Avoid converting enormous exact coordinates to float just to compare two squared distances.

```kotlin
import geometrystudy.*
import java.math.BigInteger

fun main() {
    val origin = GPoint(0, 0)
    val n = BigInteger.TEN.pow(100)
    val b = GPoint(n, BigInteger.ONE)
    val c = GPoint(n - BigInteger.ONE, BigInteger.ONE)
    check(turn(origin, b, c) == BigInteger.ONE)
    check(distanceSquared(origin, GPoint(3, 4)) == BigInteger.valueOf(25))
}
```

![Exact rational intersection, rectangle diameter and width, an unbounded strip, and a three-point enclosing circle](../figures/ge-coordinate-contracts.png)

The coordinate panels show the four distinct constructions used below. The strip is cropped only for display; its arrow represents unlimited vertical motion. Circle coordinates and squared radii remain exact in the algorithms, even though the plotted rendering uses floating-point coordinates. The [plot source](../examples/plot_geometry.py) reproduces the figure.

## Segments: contact is a result type

An infinite line and a closed segment have different intersection contracts. Two nonparallel lines intersect, but their intersection can lie beyond either segment. Parallel segments can be disjoint, share one endpoint, overlap along a positive-length segment, or collapse to points. A Boolean hides information needed by polygon clipping and arrangement construction.

Represent the result as `empty`, `point`, or `overlap`. For nonparallel segments $a+tr$ and $c+us$, where $r=b-a$ and $s=d-c$, take cross products to eliminate one parameter:

$$
t=\frac{(c-a)\times s}{r\times s},\qquad
u=\frac{(c-a)\times r}{r\times s}.
$$

Both parameters must lie in $[0,1]$. Exact rational division preserves a nonintegral intersection. For parallel directions, test which endpoints lie on both segments and take the extremes of their common interval. A collinear overlap is a segment, so returning an arbitrary endpoint would lose part of the answer. The same endpoint-membership method handles zero-length segments without dividing by zero. The authored [segment-intersection derivation](https://cp-algorithms.com/geometry/segments-intersection.html) provides further discussion of bounding intervals and degeneracy.

```python
from fractions import Fraction as F
from geometry_models import Point, intersect

hit = intersect(Point(0, 0), Point(3, 3), Point(0, 2), Point(3, 0))
assert hit.kind == "point"
assert hit.points == (Point(F(6, 5), F(6, 5)),)
overlap = intersect(Point(0, 0), Point(4, 0), Point(2, 0), Point(7, 0))
assert overlap.kind == "overlap"
assert overlap.points == (Point(2, 0), Point(4, 0))
```

For a Boolean test on nondegenerate segments, opposite orientation signs on each supporting line detect a proper crossing; zero signs require explicit membership checks. Strictly multiplying orientation values and comparing against zero misses endpoint contact unless these cases are added. In fixed-width arithmetic, the multiplication can overflow even when each orientation value fits. Compare signs directly when the actual product is unnecessary.

## Polygon area, membership, and topology

A polygon boundary is an ordered cycle. Sorting its vertices destroys that cycle and can create a different polygon. The shoelace formula sums signed edge contributions, including the edge from the last vertex back to the first:

$$
2A_{\mathrm{signed}}=\sum_{i=0}^{n-1}(x_i y_{i+1}-y_i x_{i+1}),\qquad p_n=p_0.
$$

One derivation splits each oriented edge into a triangle with the origin. Contributions outside the polygon cancel, leaving its oriented interior. Reversing the cycle reverses the sign. Taking the absolute value gives the area of a **simple** polygon; for a self-intersecting walk the same sum is algebraic area and need not equal the area of the filled drawing. A bow tie can have zero signed area despite visibly enclosing regions. See the authored [polygon-area explanation](https://cp-algorithms.com/geometry/area-of-simple-polygon.html).

Before exposing polygon operations, `SimplePolygon` rejects repeated vertices and zero area, then validates the boundary through segment intersections. Adjacent edges must share exactly their common vertex; nonadjacent edges must be disjoint. This reference validation costs $O(n^2)$. Each subsequent operation scans the validated boundary in $O(n)$ time. The constructor accepts an optional repeated closing vertex and stores the cycle once. CGAL's [polygon package](https://doc.cgal.org/latest/Polygon/index.html) documents the preconditions of its area and bounded-side queries.

A point-location answer should distinguish `boundary` from `inside` and `outside`. First check exact membership on each boundary segment. Then count oriented crossings of a horizontal ray. An upward crossing contributes $+1$ when the query lies to the left of the directed edge; a downward crossing contributes $-1$ with the opposite sign. The vertical interval is half open, so a ray passing through a vertex does not count both adjacent edges by accident. Horizontal edges contribute no crossing after the boundary test.

For a simple polygon, nonzero winding and odd crossing parity agree on membership. For a general closed walk they define different fill rules. Walking around the same square twice in the same direction gives winding two: the nonzero rule fills the square, while the even–odd rule leaves its interior unfilled. Neither convention is universally correct for every application. `locate_walk` takes the rule explicitly. Franklin's [PNPOLY discussion](https://wrfranklin.org/Research/Short_Notes/pnpoly.html) explains why inequalities and boundary conventions matter.

```mermaid
flowchart LR
    A[Query point] --> B{On any boundary segment?}
    B -->|yes| C[Boundary]
    B -->|no| D[Count oriented half-open crossings]
    D --> E[Nonzero winding rule]
    D --> F[Odd crossing parity rule]
    E --> G[Twice-traced square is filled]
    F --> H[Twice-traced square is unfilled]
```

For a validated nondegenerate simple polygon, convexity means that all nonzero consecutive orientation signs agree. Zero turns allow extra vertices along a straight boundary edge. Without the simplicity precondition, a local sign test alone is not a general topology validator. A list of collinear points is a segment-shaped degenerate object, not a two-dimensional convex polygon under this chapter's API.

```python
from geometry_models import Point, SimplePolygon, locate_walk

square = (Point(0, 0), Point(4, 0), Point(4, 2), Point(0, 2))
polygon = SimplePolygon(square)
assert polygon.area() == 8
assert polygon.locate(Point(0, 1)) == "boundary"
assert polygon.locate(Point(2, 1)) == "inside"
assert locate_walk(square * 2, Point(2, 1), "nonzero") == "inside"
assert locate_walk(square * 2, Point(2, 1), "evenodd") == "outside"
```

Polygons with holes need a ring convention or an explicit fill rule across all rings. Geographic coordinates also need a coordinate reference system: longitude and latitude are not Cartesian distances on a flat plane. These planar routines become useful after the application's geometry and coordinate model have been chosen.

## Convex hulls: discard what cannot support the boundary

The convex hull is the smallest convex set containing the input. Imagine a taut elastic loop around nails: interior nails do not affect the loop. The hull of no points is empty; one unique point remains a point; a collinear collection becomes a segment. Decide whether the output should retain every point on a straight boundary edge or only its extremes.

Andrew's monotone chain sorts unique points lexicographically, builds a lower chain from left to right, and builds an upper chain in reverse order. When a new point makes a right turn, the previous chain endpoint lies inside the convex envelope and is popped. If only extreme vertices are requested, a zero turn also pops the middle point. Each point is pushed and popped at most once per chain, giving linear work after sorting and $O(n\log n)$ total comparison operations.

The implementation returns counterclockwise extreme vertices starting at the lexicographically smallest point, with no repeated closing vertex. With `keep_collinear=True`, all unique boundary input points are retained once. The all-collinear case is handled separately: concatenating two collinear chains otherwise duplicates interior points. These output conventions matter when the hull feeds another algorithm. See the [authored hull algorithms](https://cp-algorithms.com/geometry/convex-hull.html) and CGAL's [convex hull interface](https://doc.cgal.org/latest/Convex_hull_2/index.html).

Graham's scan uses a different ordering and the same turn invariant. Pick the lowest point, breaking ties by $x$, sort the other points by polar direction around it, and process them with a stack. All directions lie in an upper half-plane, so exact cross-product comparison orders them without `atan2`. Sort equal directions by increasing squared distance; popping zero turns then leaves the farthest point on that ray. A polar comparator around an arbitrary interior pivot would need a half-plane split before comparing cross-product signs.

Both algorithms are implemented and compared over every subset of a $3\times3$ grid. The enumeration exercises empty and collinear sets while checking the output's orientation and canonical start vertex. Separate cases introduce duplicates. Agreement alone could hide a common error, so the checks also require strict counterclockwise turns and containment of every original point in each nondegenerate hull.

```kotlin
import geometrystudy.*
import java.math.BigInteger

fun main() {
    val points = listOf(GPoint(0, 0), GPoint(4, 0), GPoint(4, 2),
        GPoint(0, 2), GPoint(2, 1), GPoint(0, 0))
    val boundary = hull(points)
    check(boundary.size == 4)
    check(twiceArea(boundary) == BigInteger.valueOf(16))
    check(hull(listOf(GPoint(0, 0), GPoint(1, 0), GPoint(2, 0))).size == 2)
}
```

Hull construction connects [[sorting-algorithms]] to geometry through an elimination proof: a removed point cannot be an extreme vertex of that chain. It also reduces many optimization problems from $n$ input points to $h$ boundary vertices. That reduction preserves farthest-pair distance but does not preserve closest-pair distance, because the nearest pair can lie entirely in the interior.

## Closest pair: divide by rank, merge by height

Checking all unordered pairs costs $\Theta(n^2)$. The planar divide-and-conquer method sorts points by $x$, splits that sequence by **index**, recursively solves each half, and considers cross-boundary pairs in a strip of width determined by the better recursive distance. The strip is scanned in $y$ order. A packing argument bounds the number of relevant successors: each half already has no pair closer than its own optimum.

With a linear merge of the two height-sorted results, the recurrence is $T(n)=2T(n/2)+O(n)$, giving $O(n\log n)$. Sorting each strip from scratch instead changes that recurrence and generally gives $O(n\log^2 n)$. The actual squared-distance comparison can remain exact; the strip need not compute a square root. The [closest-pair derivation](https://cp-algorithms.com/geometry/nearest_points.html) develops the packing argument.

Equal $x$ coordinates expose a subtle partition bug. If the recursive halves were formed by index but the height-sorted view is later split using `x <= middle.x`, points on the dividing coordinate can all migrate into one side. The recursive representations no longer describe the same sets. Preserve ranks or point identities when partitioning, or return and merge the height order from the actual recursive halves.

The already reviewed [divide-and-conquer implementation](../examples/divide_models.py) uses rank-based halves and a height-order merge. This chapter reuses it without claiming another implementation or another reviewed chapter. Duplicate locations imply distance zero; fewer than two input points need a documented no-pair answer. Consult [[divide-and-conquer]] for the complete executable contract.

```python
from divide_models import closest_squared

# Equal x coordinates must not change the recursive split's membership.
points = [(0, 9), (0, 1), (0, 2), (0, 20), (3, 10)]
answer, statistics = closest_squared(points)
assert answer == 1
assert closest_squared([(7, 7), (7, 7)])[0] == 0
```

## Rotating calipers: farthest pair and minimum width

A convex polygon has supporting lines that leave the whole polygon on one side. As one supporting line rotates around the hull, its opposite support point advances around the boundary in the same cyclic direction. This monotonic movement lets a second pointer be reused across edges rather than restarted. These **antipodal** contacts are the basis of rotating calipers.

For a directed counterclockwise edge $ab$, the farthest support vertex maximizes $(b-a)\times(q-a)$. Advance the opposite pointer while this quantity strictly increases. Equal values mean that an opposite edge is parallel to the current edge; both endpoints can matter for farthest-pair candidates. The implementation checks both tied contacts. Across the entire cycle the pointer advances only a linear number of times.

Diameter is the greatest **Euclidean distance between points**, attained by an antipodal pair of hull vertices. Width is the smallest distance between parallel supporting lines. For the current edge, squared width is

$$
w_{ab}^2=\frac{\left(\max_q\mathrm{orient}(a,b,q)\right)^2}{\lVert b-a \rVert^2}.
$$

Take the minimum of this expression over hull edges, while taking the maximum squared distance over antipodal candidates for diameter. These are different objectives. A $4\times2$ rectangle has diameter squared $20$ and minimum width squared $4$; its diameter is not its vertical support gap. Keeping both quantities squared avoids unnecessary square roots and permits exact rational comparisons.

```mermaid
flowchart LR
    A[Strict counterclockwise hull] --> B[Choose next hull edge]
    B --> C[Advance opposite support while area increases]
    C --> D[Check both contacts on an area tie]
    D --> E[Maximize vertex distance squared]
    D --> F[Minimize support gap squared]
    E --> G[Diameter squared]
    F --> H[Minimum width squared]
```

The public `calipers` function first constructs the hull, so its total cost is $O(n\log n)$, followed by an $O(h)$ scan. It returns `None` for no points, two zeros for a singleton, and segment length squared with zero width for a collinear set. An interior point cannot improve the diameter, which justifies the hull reduction. Toussaint's [rotating-calipers paper](https://www-cgrl.cs.mcgill.ca/~godfried/publications/calipers.pdf) develops the broader support-line method. A minimum enclosing rectangle needs further maintained contacts. The paper also develops polygon-distance and Minkowski-sum applications beyond this kernel.

## Half-plane intersections: a polygon is only one possible answer

Write a closed half-plane as $ax+by+c\le0$. Multiplying all coefficients by a **positive** constant preserves it; multiplying by a negative constant reverses the inequality. When $a=b=0$, the constraint is either always satisfied or impossible. A boundary representative derived as $(-ac,-bc)$ lies on the line only under special normalization, so algebraic constraints are safer than an unexplained point-and-direction conversion.

The intersection of half-planes is convex but can be empty, a point, a segment, a bounded polygon, a ray, a line, a wedge, a strip, a half-plane, or the whole plane. Parallel opposing boundaries do not automatically mean emptiness: $0\le x\le1$ defines a valid infinite strip. An empty vertex list cannot distinguish that strip from the empty set or the whole plane.

The companion's `Region` distinguishes emptiness from boundedness. A nonempty answer carries a feasible witness and its finite extreme vertices; an unbounded answer also carries a nonzero recession direction. A bounded point or segment remains feasible. Vertices alone are insufficient to reconstruct an arbitrary unbounded region; keep its original inequalities as the complete description.

```mermaid
flowchart LR
    A[Exact closed inequalities] --> B{Feasible witness exists?}
    B -->|no| C[Empty region]
    B -->|yes| D{Nonzero feasible recession direction?}
    D -->|yes| E[Unbounded: witness plus direction]
    D -->|no| F[Bounded: point, segment or polygon]
    E --> G[A strip can have no vertices]
```

The exact reference first eliminates $y$. Constraints with positive $b$ give upper bounds $y\le u(x)$; negative $b$ gives lower bounds $y\ge l(x)$. Every lower–upper pair imposes $l(x)\le u(x)$, a linear constraint on $x$. Combine these with the original constraints whose $b$ is zero to obtain an interval. An empty interval proves infeasibility. Otherwise choose an exact point in it, then choose a $y$ between its lower and upper bounds. This two-dimensional Fourier–Motzkin elimination also handles equality lines and singleton intervals.

To obtain finite extreme vertices, intersect each pair of nonparallel boundary lines and retain feasible intersections. For boundedness, examine the recession inequalities $a d_x+b d_y\le0$. If a nonzero direction satisfies all of them, a feasible point $p$ yields an infinite feasible ray $p+td$ for $t\ge0$. In two dimensions a nontrivial proper cone has a boundary ray parallel to some constraint boundary; testing both perpendicular directions of every nonzero normal suffices, with coordinate axes covering the unconstrained plane. The reported direction is itself a checkable certificate.

Pairwise intersections followed by all-constraint filtering cost $O(m^3)$ arithmetic operations. This is a correctness reference for moderate inputs, not an implementation of the angular-sort deque algorithm. The [authored half-plane algorithm](https://cp-algorithms.com/geometry/halfplane-intersection.html) describes the faster $O(m\log m)$ method: sort boundary directions, remove redundant parallel constraints, and maintain active lines in a deque while discarding infeasible end intersections. The faster method still needs explicit contracts for degeneracy and unboundedness.

Clipping against a large artificial rectangle answers the **clipped** problem. Unless the rectangle is part of the specification or a proven bound contains the whole region, its corners can be artificial and its apparent boundedness meaningless. Use an actual viewport for rendering, and retain the distinction between the mathematical region and what is visible through that viewport.

```python
from geometry_models import Point, HalfPlane, halfplanes, calipers

strip = halfplanes([HalfPlane(-1, 0, 0), HalfPlane(1, 0, -1)])
assert strip.kind == "unbounded" and strip.vertices == ()
assert strip.recession.x == 0
point = halfplanes([HalfPlane(1, 0, 0), HalfPlane(-1, 0, 0),
                    HalfPlane(0, 1, 0), HalfPlane(0, -1, 0)])
assert point.kind == "bounded" and point.vertices == (Point(0, 0),)
assert calipers([Point(0, 0), Point(4, 0), Point(4, 2), Point(0, 2)]) == (20, 4)
```

## Smallest enclosing circle: support, construction, and verification

The smallest enclosing circle minimizes radius while containing all input points. Its center need not be an input point. A singleton needs radius zero; an empty collection returns no circle in this API. A nonempty optimum is supported by at most three boundary points: either an antipodal pair defines a diameter, or three points define a circumcircle. Collinear triples have no unique circumcircle and need no division by their zero determinant.

For $u=b-a$, $v=c-a$, write the circumcenter as $a+w$. Equal squared distances imply $2w\cdot u=\lVert u \rVert^2$ and $2w\cdot v=\lVert v \rVert^2$. Solving these two linear equations gives an exact rational center when $u\times v\ne0$. Its squared radius is rational too, even though the radius itself may involve a square root.

The reference `enclosing_circle` enumerates every candidate defined by at most three input points, retaining the smallest one that contains the full set. It performs $O(n^4)$ arithmetic operations in the worst case and supplies a small-input oracle. An obtuse triangle illustrates why “take the circumcircle of any three points” fails: its minimum enclosing circle is determined by its longest side, and the third point lies strictly inside.

Welzl's randomized algorithm replaces exhaustive support enumeration with constrained subproblems. Let $D(P,R)$ enclose the remaining points while respecting the boundary set $R$, whose size is at most three. Remove a point $p$ and solve without it. If the resulting disk contains $p$, it already solves the larger problem. Otherwise $p$ must join the boundary set, and the algorithm solves the smaller input under that additional constraint. The empty-input or three-boundary-point base case has constant size.

The executable `welzl_circle` evaluates this recursion with explicit continuation frames rather than Python call-stack recursion. An `enter` frame solves the smaller prefix; a `resume` frame tests its removed point and creates the boundary-constrained branch only if necessary. It shuffles a private copy with a local random generator, preserving caller order and global random state. Exact boundary predicates and rational circle constructions keep containment decisions consistent.

For fixed dimension and a uniformly randomized input order, the expected number of geometric operations is linear: only a constant-size support set can make a randomly last point require boundary repair. That expectation is over permutations, not a guarantee for each chosen seed. The implementation uses $O(n)$ explicit stack space; the conservative unrestricted recursion-tree bound is exponential, so the expectation must not be presented as a worst-case bound. Rational numerator growth adds bit costs beyond the geometric-operation model. Welzl's [publication record](https://api.crossref.org/works/10.1007/BFb0038202), CGAL's [minimum-circle documentation](https://doc.cgal.org/latest/Bounding_volumes/classCGAL_1_1Min__circle__2.html), and Nayuki's [algorithm discussion](https://www.nayuki.io/page/smallest-enclosing-circle) provide complementary starting points. Nayuki's [floating-point implementation](https://www.nayuki.io/res/smallest-enclosing-circle/smallestenclosingcircle.py) uses a different iterative boundary-repair organization; its source was inspected, not copied into this exact implementation.

Containment alone does not prove minimality: an unnecessarily large circle can contain everything. The companion certificate also checks whether the center lies in the convex hull of the input points on its boundary. If their convex combination is the center, the weighted average squared distance to any other center equals the current squared radius plus the squared displacement. Some boundary point must therefore be at least that far away, giving a lower bound that matches the reported circle. This is an independent optimality argument, separate from the recursive construction.

```python
from fractions import Fraction as F
from geometry_models import Point, enclosing_circle, welzl_circle, circle_certificate

points = [Point(0, 0), Point(4, 0), Point(2, 3)]
reference = enclosing_circle(points)
actual = welzl_circle(points, seed=19)
assert actual == reference
assert actual.center == Point(2, F(5, 6))
assert actual.radius2 == F(169, 36)
assert circle_certificate(points, actual)
```

## Sweeps and duality: organize many geometric questions

A sweep line converts a static planar problem into ordered events. For segment processing, endpoint events insert and remove active segments; the status structure orders their crossings with the current sweep line. For intersection reporting, neighboring segments can create future intersection events. This organization connects [[binary-search-pattern]] and balanced search structures to geometry, but a moving comparator is not a routine dictionary key: its order changes at intersections.

The statement of the problem determines event semantics. Finding any crossing, reporting every crossing point, reporting intersecting segment pairs, and representing collinear overlaps have different output sizes and degeneracies. Coincident events must be grouped with explicit endpoint-contact rules. Vertical segments need an interval query or a dedicated event treatment. A comparison routine cannot divide by a segment's zero horizontal extent and hope an epsilon repairs it. The authored [segment-sweep discussion](https://cp-algorithms.com/geometry/intersecting_segments.html) explains a detection algorithm under stated assumptions; it is not a complete implementation of every reporting variant.

Under suitable isolated-intersection and nonoverlap assumptions, Bentley–Ottmann-style reporting takes $O((n+k)\log n)$ time for $k$ reported events. Quadratically many intersections make output alone expensive. This chapter implements the exact segment primitive and validates simple polygons by the quadratic reference; it does not claim an executed sweep implementation. A production arrangement library must preserve incidence and overlap topology as well as point coordinates.

Point–line duality offers another change of viewpoint. Choose the convention mapping the primal point $(a,b)$ to the dual line $y=ax-b$, and the primal nonvertical line $y=mx+c$ to the dual point $(m,-c)$. Incidence is preserved because $b=ma+c$ is equivalent to $-c=am-b$. Thus primal points on one nonvertical line correspond to dual lines passing through one point. Points on a vertical primal line instead map to parallel dual lines; ignoring this exception makes the usual collinearity slogan false.

Above–below relations reverse with this convention. If $b>ma+c$, then at $x=m$ the dual line has height $am-b<-c$, below the dual point. This simple algebra explains why lower and upper envelopes connect to convex hulls and optimization. Voronoi diagrams partition the plane by nearest site; their boundaries arise from equal-distance constraints. Delaunay triangulations and arrangements build on related predicates; geometric linear programming offers another application beyond this kernel.

## Choosing an algorithm and checking its promises

| Task | Executed method | Arithmetic-operation cost | Important contract |
|---|---|---|---|
| Segment intersection | Parametric rational construction and interval overlap | $O(1)$ | Closed segments; typed overlap result |
| Simple-polygon preparation | Pairwise edge validation | $O(n^2)$ | Distinct vertices; nonzero area; no crossings |
| Area, convexity, location | Edge scan after validation | $O(n)$ | Boundary and fill-rule semantics explicit |
| Convex hull | Andrew and Graham | $O(n\log n)$ | Duplicate and collinear policy explicit |
| Closest pair | Reused rank-split divide and conquer | $O(n\log n)$ | Integer inputs; actual halves preserved |
| Diameter and width | Hull, then antipodal scan | $O(n\log n)+O(h)$ | Strict CCW hull built internally |
| Half-plane region | Exact elimination and pair filtering | $O(m^3)$ | Empty, bounded, and unbounded distinguished |
| Enclosing circle reference | Enumerate supports and test containment | $O(n^4)$ | Rational center and squared radius |
| Enclosing circle randomized | Explicit-stack Welzl | Expected $O(n)$ | Expectation over randomized order |

These bounds count arithmetic operations, not constant-time work on unbounded integers. Large-coordinate determinants and rational constructions can dominate runtime and memory. Measure the actual coordinate sizes and workload before choosing an exact kernel for a large application. An adaptive predicate library can provide a faster common path while retaining exact sign guarantees for its supported input model.

The [test suite](../examples/test_geometry_models.py) contains 34 named Python cases. Independent supporting-line equations check all 6,561 segment quadruples from nine grid points. All 512 point subsets compare two hull constructions and validate calipers against brute-force distances and support gaps. They also check circle certificates and compare randomized circles with exhaustive support enumeration across three seeds. Additional cases exercise rational intersections and huge determinants, along with twice-traced fill rules. Region cases cover zero constraints and positive coefficient scaling; they distinguish strips and lines from rays and bounded degeneracies. Other cases reject nonminimal circles. A 1,500-point collinear case checks the explicit stack without relying on Python's recursion limit. The Kotlin checks execute sixteen named conditions, including the same 512 hull subsets.

Practice by changing the contracts before changing the algorithm. Allowing endpoint contact in collision detection changes which segment results count as a collision. Requiring clearance adds a geometric offset problem. Retaining collinear hull points changes output size and caliper preconditions. Accepting holes changes polygon membership representation. Work through a reference calculation and a counterexample for each extension before optimizing it.

For deeper study, Graham's [1972 publication record](https://api.crossref.org/works/10.1016/0020-0190(72)90045-2), Andrew's [1979 record](https://api.crossref.org/works/10.1016/0020-0190(79)90072-3), and Shamos and Hoey's [1975 closest-point record](https://api.crossref.org/works/10.1109/SFCS.1975.8) establish the chronology of these particular contributions. These metadata records verify attribution, not full-paper review. Preparata and Shamos's [*Computational Geometry*](https://api.crossref.org/works/10.1007/978-1-4612-1098-6) and [*Computational Geometry: Algorithms and Applications*](https://api.crossref.org/works/10.1007/978-3-540-77974-2) by de Berg and his coauthors are established book-length study routes; the linked publication records identify the 1985 book and the 2008 volume respectively, rather than implying that either full book was read during this review.

The route onward is to use [[dynamic-programming]] for state-based optimization and revisit [[divide-and-conquer]] for recurrence and merge invariants. Geometry adds a further habit: define the arithmetic model and the objects it represents, then explain how the answer will be proved even when those objects degenerate. Those choices determine whether an elegant diagram becomes a reliable algorithm.
