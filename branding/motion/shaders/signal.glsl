vec4 look(vec2 uv, float p) {
    // A picture that finds its signal: torn in strips, red and blue apart, then still.
    float k = pow(1.0 - p, 1.6), row = floor(uv.y * 42.0), t = floor(p * 14.0), jump = (rnd(vec2(row, t)) - .5) * .22 * k * step(.45, rnd(vec2(t, row * 1.7)));
    vec2 u = uv + vec2(jump, 0.0);
    vec4 r = pick(u + vec2(.016 * k, 0.0)), g = pick(u), b = pick(u - vec2(.016 * k, 0.0));
    vec4 c = vec4(r.r, g.g, b.b, max(g.a, max(r.a, b.a) * .6));
    float line = 1.0 - .28 * k * step(.5, fract(uv.y * 160.0)), there = step(rnd(vec2(row, 3.0)), p * 1.6);
    return c * line * there * smoothstep(0.0, .25, p);
}
