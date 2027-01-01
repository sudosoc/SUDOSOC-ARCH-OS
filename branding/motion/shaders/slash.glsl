vec4 look(vec2 uv, float p) {
    // The stroke of the mark goes across, and leaves the window behind it.
    float e = 1.0 - pow(1.0 - p, 2.2), at = e * 1.7 - .25, d = at - (uv.x + (uv.y - .5) * .32);
    vec4 c = pick(uv + vec2(smoothstep(.16, 0.0, abs(d)) * .018, 0.0));
    float show = smoothstep(0.0, .035, d), edge = smoothstep(.06, 0.0, abs(d - .01)) * (1.0 - smoothstep(.9, 1.0, p));
    return c * show + vec4(vec3(.82, .12, .18), 1.0) * edge * c.a * .9;
}
