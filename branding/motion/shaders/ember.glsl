vec4 look(vec2 uv, float p) {
    float n = cloud(uv * vec2(5.0, 4.0)) * .75 + (1.0 - uv.y) * .25, at = p * 1.3 - .12, d = at - n;
    vec4 c = pick(uv);
    float show = smoothstep(0.0, .05, d), hot = smoothstep(.13, .0, abs(d - .02)) * (1.0 - smoothstep(.92, 1.0, p));
    return c * show + vec4(1.0, .28, .10, .9) * hot * hot * c.a + vec4(.55, .03, .05, .5) * hot * c.a * .6;
}
