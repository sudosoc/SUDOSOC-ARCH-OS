vec4 look(vec2 uv, float p) {
    float k = pow(1.0 - p, 2.0) * .032;
    vec2 u = (uv - .5) * (1.0 + k * 2.0) + .5;
    vec4 c = vec4(0.0);
    for (int i = 0; i < 16; i++) {
        float a = float(i) * 2.39996, r = sqrt((float(i) + .5) / 16.0);
        c += pick(u + vec2(cos(a), sin(a)) * r * k);
    }
    return c / 16.0 * smoothstep(0.0, .6, p);
}
