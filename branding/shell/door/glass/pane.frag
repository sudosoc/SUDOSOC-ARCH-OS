#version 440
// A piece of frosted glass with round corners. Near its edge it bends what is
// behind it, as thick glass does; along the edge runs a line of light.
layout(location = 0) in vec2 uv;
layout(location = 1) in vec2 there;
layout(location = 0) out vec4 o;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix; float qt_Opacity;
    float radius; vec2 size; vec4 tint; vec4 hot;
    float press; float warm; float down; float rim;
};
layout(binding = 1) uniform sampler2D mist;
float grain(vec2 p) { return fract(sin(dot(floor(p), vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
    vec2 p = (uv - .5) * size, h = size * .5;
    float r = min(radius, min(h.x, h.y));
    vec2 q = abs(p) - h + r;
    float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r;
    float px = max(fwidth(d), 1e-4), shape = clamp(.5 - d / px, 0., 1.);
    if (shape <= 0.) { o = vec4(0.); return; }
    vec2 n = length(max(q, 0.)) > 0. ? normalize(max(q, 1e-4)) * sign(p) : (q.x > q.y ? vec2(sign(p.x), 0.) : vec2(0., sign(p.y)));
    float thick = clamp(r * .9, 7., 26.);
    float edge = smoothstep(-thick, 0., d);
    vec2 step_ = vec2(dFdx(there.x) / max(abs(dFdx(uv.x * size.x)), 1e-5), dFdy(there.y) / max(abs(dFdy(uv.y * size.y)), 1e-5));
    vec2 bend = n * edge * edge * thick * (1.5 + press) * abs(step_);
    vec3 c = texture(mist, there - bend).rgb;
    float up = 1. - uv.y;
    c = mix(c, tint.rgb, tint.a);
    c += vec3(.070 * up + .040) + .08 * edge * edge;                    // light from above, gathered at the edge
    c += (grain(gl_FragCoord.xy) - .5) * .022;                           // what makes it frosted
    c = mix(c, hot.rgb, min(1., warm * (.34 + .34 * edge)));
    c += (hot.rgb * .95 + .12) * press * (1. - .6 * length(p / max(h.x, h.y)));
    float line = smoothstep(-2.2 * px - .6, -.4 * px, d);
    vec2 l = normalize(vec2(-.55, -1.));
    float shine = pow(max(dot(n, l), 0.), 1.6) * .50 + pow(max(dot(n, -l), 0.), 3.) * .20 + .12;
    c += (vec3(shine) + hot.rgb * min(warm, 1.) * .9 + hot.rgb * press * .8) * line * rim;
    o = vec4(clamp(c, 0., 1.), 1.) * shape * qt_Opacity;
}
