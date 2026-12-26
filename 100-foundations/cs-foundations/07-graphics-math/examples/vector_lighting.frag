#version 450
#extension GL_GOOGLE_include_directive : require
#include "vector_helpers.glsl"
layout(location=0) in vec3 normalWS;
layout(location=1) in vec3 positionWS;
layout(location=0) out vec4 color;
layout(set=0,binding=0) uniform Lighting {
    vec4 lightPositionWS;
    vec4 cameraPositionWS;
    vec4 baseColor;
} scene;
void main() {
    vec3 N = safeUnit(normalWS);
    vec3 L = safeUnit(scene.lightPositionWS.xyz - positionWS);
    vec3 V = safeUnit(scene.cameraPositionWS.xyz - positionWS);
    float diffuse = max(dot(N, L), 0.0);
    vec3 R = reflect(-L, N); // L points to light; -L is incident toward surface.
    float specular = diffuse > 0.0 ? pow(max(dot(R, V), 0.0), 32.0) : 0.0;
    // Teaching Lambert/Phong factors; no attenuation, shadows, PBR or tone map.
    color = vec4(scene.baseColor.rgb * diffuse + vec3(specular), scene.baseColor.a);
}
