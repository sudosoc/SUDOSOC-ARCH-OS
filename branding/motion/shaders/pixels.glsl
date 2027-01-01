vec4 look(vec2 uv, float p) {
    vec2 n = vec2(34.0, 22.0), cell = floor(uv * n);
    float turn = rnd(cell) * .55 + length(cell / n - .5) * .45, q = clamp((p * 1.35 - turn) / .35, 0.0, 1.0);
    vec2 in_ = abs(fract(uv * n) - .5) * 2.0;
    float show = step(max(in_.x, in_.y), q * 1.02);
    vec4 c = pick(uv);
    return c * show + vec4(.75, .10, .16, 1.0) * show * c.a * (1.0 - q) * .8;
}
