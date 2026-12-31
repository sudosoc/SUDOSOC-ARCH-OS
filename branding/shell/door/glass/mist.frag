#version 440
// The picture behind frosted glass, and what a touch does to it. Each drop is
// (x, y, age from 0 to 1, strength); below zero the strength pulls inwards.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 o;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix; float qt_Opacity;
    float aspect; float grey; float dim; float light;
    vec4 tint; vec4 glow;
    vec4 d0; vec4 d1; vec4 d2; vec4 d3; vec4 d4; vec4 d5;
};
layout(binding = 1) uniform sampler2D source;
vec2 pull = vec2(0.); float crest = 0.;
void drop(vec4 d, vec2 p) {
    if (d.z >= 1.) return;
    vec2 v = p - vec2(d.x * aspect, d.y);
    float r = length(v) + 1e-4, front = pow(d.z, .72) * 1.25, fade = pow(1. - d.z, 1.7);
    float x = (r - front) / (.055 + d.z * .075);
    float wave = exp(-x * x) * fade * d.w;
    pull += v / r * wave * sin(x * 2.6) * .05;
    crest += wave * .42 + exp(-r * r * 26.) * pow(1. - d.z, 3.) * abs(d.w) * .5;
}
void main() {
    vec2 p = vec2(qt_TexCoord0.x * aspect, qt_TexCoord0.y);
    drop(d0, p); drop(d1, p); drop(d2, p); drop(d3, p); drop(d4, p); drop(d5, p);
    vec3 c = texture(source, qt_TexCoord0 - vec2(pull.x / aspect, pull.y)).rgb;
    c = mix(c, vec3(dot(c, vec3(.299, .587, .114))), grey);
    c = mix(c, tint.rgb, dim);
    c += c * light;
    crest = max(crest, 0.); crest = crest / (1. + crest * .7);
    c += glow.rgb * vec3(1., .72, .72) * crest * .60;
    o = vec4(c, 1.) * qt_Opacity;
}
