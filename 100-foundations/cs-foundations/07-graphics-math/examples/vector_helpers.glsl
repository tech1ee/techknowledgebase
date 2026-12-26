// Policy: return zero for absent/nonfinite direction; caller decides its meaning.
vec3 safeUnit(vec3 v) {
    if (any(isnan(v)) || any(isinf(v))) return vec3(0.0);
    float m = max(abs(v.x), max(abs(v.y), abs(v.z)));
    if (!(m > 0.0)) return vec3(0.0);
    vec3 scaled = v / m;
    return scaled * inversesqrt(dot(scaled, scaled));
}
