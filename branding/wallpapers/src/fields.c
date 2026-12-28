/* Pictures that are a formula per pixel: cloth, smoke, a planet's edge.
 *   gcc -O3 -march=native -ffast-math -fopenmp fields.c -o fields -lm
 *   fields silk|smoke|planet W H out.ppm */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float r, g, b; } V;
static float hash(int x, int y) { unsigned n = x * 374761393u + y * 668265263u; n = (n ^ (n >> 13)) * 1274126177u; return ((n ^ (n >> 16)) & 0xffffff) / 16777215.f; }
static float noise(float x, float y) {
    int i = floorf(x), j = floorf(y); float f = x - i, g = y - j;
    f = f * f * f * (f * (f * 6 - 15) + 10); g = g * g * g * (g * (g * 6 - 15) + 10);
    float a = hash(i, j), b = hash(i + 1, j), c = hash(i, j + 1), d = hash(i + 1, j + 1);
    return a + (b - a) * f + (c - a) * g + (a - b - c + d) * f * g;
}
static float fbm(float x, float y, int o) { float s = 0, a = .5; while (o--) { s += a * noise(x, y); float t = x * 1.6f - y * 1.2f; y = x * 1.2f + y * 1.6f + 7.3f; x = t + 3.1f; a *= .5f; } return s; }
static float n3(float x, float y, float z) { int k = floorf(z); float f = z - k; f = f * f * (3 - 2 * f); float a = noise(x + k * 37.7f, y + k * 17.3f), b = noise(x + (k + 1) * 37.7f, y + (k + 1) * 17.3f); return a + (b - a) * f; }
static float f3(float x, float y, float z, int o) { float s = 0, a = .5; while (o--) { s += a * n3(x, y, z); x = x * 2.03f + 1.7f; y = y * 2.03f + 9.2f; z = z * 2.03f + 3.4f; a *= .5f; } return s; }
static float cl(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float ss(float a, float b, float x) { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); }
static V mixv(V a, V b, float t) { return (V){a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; }
static V add(V a, V b, float k) { return (V){a.r + b.r * k, a.g + b.g * k, a.b + b.b * k}; }

/* Folded cloth: height is a warped set of long waves, light grazes it. */
static float clothH(float x, float y) {
    float w = .55f * sinf(x * 1.25f + .7f) + .22f * sinf(x * 2.6f + 1.9f) + .5f * (fbm(x * .55f + 2, y * .5f + 5, 3) - .45f);
    float u = y * 1.05f + w;
    return .30f * sinf(u * 5.2f + .8f * sinf(x * .9f)) + .10f * sinf(u * 11.f + x * 1.3f) + .035f * sinf(u * 27.f - x * 2.f);
}
static V silk(float x, float y) {
    float e = .0016f, h = clothH(x, y), nx = (clothH(x + e, y) - h) / e, ny = (clothH(x, y + e) - h) / e;
    float l = 1 / sqrtf(nx * nx + ny * ny + 1); nx *= -l; ny *= -l; float nz = l;
    float d = cl(nx * -.35f + ny * -.72f + nz * .42f), s = powf(cl(nx * -.20f + ny * -.52f + nz * .82f), 26);
    float u = y * 1.05f + .55f * sinf(x * 1.25f + .7f) + .22f * sinf(x * 2.6f + 1.9f);
    float red = ss(.10f, .16f, sinf(u * 2.55f + 1.1f) - .52f + .10f * sinf(x * 2));
    V dark = {.050f, .053f, .062f}, blood = {.62f, .045f, .065f};
    V c = mixv(dark, blood, red); float k = .05f + 1.0f * d * d;
    V o = {c.r * k, c.g * k, c.b * k};
    V sp = mixv((V){.30f, .32f, .37f}, (V){1.f, .28f, .27f}, red);
    return add(o, sp, s * (.34f + .30f * red));
}
static V planet(float x, float y) {
    float cx = .52f, cy = 1.72f, R = 1.30f, dx = x - cx, dy = y - cy, r = sqrtf(dx * dx + dy * dy);
    V o = {.0015f, .002f, .004f};
    float neb = fbm(x * 1.6f + 4, y * 1.6f + 2, 6);
    o = add(o, (V){.10f, .012f, .022f}, .55f * ss(.46f, .8f, neb) * (1 - ss(.2f, 1.7f, x))); o = add(o, (V){.02f, .045f, .10f}, .5f * ss(.45f, .8f, fbm(x * 1.3f + 9, y * 1.3f, 6)) * ss(.4f, 1.6f, x));
    /* stars */
    for (int k = 0; k < 2; k++) { float s = k ? 210 : 90; int i = floorf(x * s), j = floorf(y * s); float h = hash(i + 77 * k, j + 31);
        if (h > (k ? .988f : .990f)) { float px = (i + .2f + .6f * hash(i, j + 9)) / s, py = (j + .2f + .6f * hash(i + 5, j)) / s, q = hypotf(x - px, y - py) * (k ? 1900 : 1300); float b = expf(-q * q * .5f) * (.35f + .9f * hash(j, i)); o = add(o, (V){1.f, .95f, .92f}, b); } }
    float lit = powf(cl(.42f - 1.0f * (dx / R)), 1.6f);            /* the sun is beyond the left limb */
    if (r < R) {
        float nx = dx / R, ny = dy / R, nz = sqrtf(cl(1 - nx * nx - ny * ny)), X = nx * 3.1f + 2, Y = ny * 3.1f + 6, Z = nz * 3.1f + 1;
        float land = f3(X, Y, Z, 8), q = f3(X * 1.3f + 4, Y * 1.3f, Z * 1.3f, 5), cloud = f3(X * 1.1f + 3.2f * q, Y * 2.3f + 1.2f * q, Z * 1.1f, 7);
        float shore = ss(.500f, .512f, land), rim = powf(1 - nz, 2.6f);
        V c = mixv((V){.004f, .008f, .020f}, (V){.017f, .014f, .016f}, shore); c = add(c, (V){.030f, .028f, .032f}, shore * ss(.53f, .70f, land));
        c = add(c, (V){.070f, .066f, .078f}, ss(.50f, .74f, cloud) * (.035f + 1.7f * lit));
        /* cities: thick where people would be, thin along the roads between */
        float pop = shore * ss(.50f, .72f, f3(X * 3.4f, Y * 3.4f, Z * 3.4f, 4)), sc = 46;
        int i = floorf(X * sc), j = floorf(Y * sc); float h = hash(i, j), fx = X * sc - i - .3f - .4f * hash(i, j + 7), fy = Y * sc - j - .3f - .4f * hash(i + 3, j);
        float big = h > .72f ? expf(-(fx * fx + fy * fy) * 16) * (h - .6f) * 3 : 0; int i2 = floorf(X * sc * 4), j2 = floorf(Y * sc * 4); float h2 = hash(i2 + 9, j2); float gx = X * sc * 4 - i2 - .25f - .5f * hash(i2, j2 + 7), gy = Y * sc * 4 - j2 - .25f - .5f * hash(i2 + 3, j2);
        float small = h2 > .55f ? expf(-(gx * gx + gy * gy) * 9) * (h2 - .5f) * 2 : 0;
        float road = powf(cl(1 - fabsf(2 * n3(X * 7, Y * 7, Z * 7) - 1) * 22), 1.5f) + powf(cl(1 - fabsf(2 * n3(X * 13, Y * 13 + 5, Z * 13) - 1) * 16), 1.5f) * .6f;
        float g = (big * 1.5f + small * .8f + road * (.18f + small)) * pop + pop * pop * .06f; g *= (1 - .75f * ss(.55f, .75f, cloud)) * (1 - rim);
        c = add(c, (V){1.f, .24f, .13f}, g * 1.1f); c = add(c, (V){1.f, .75f, .6f}, g * g * .8f);
        c = add(c, (V){.95f, .08f, .09f}, rim * (.05f + .95f * lit)); c = add(c, (V){1.f, .62f, .55f}, powf(rim, 5) * lit * 1.3f);
        float aa = cl((R - r) * 2160); o = mixv(o, c, aa);
    }
    { float h = (r - R) / .085f; if (h > 0) { float g = expf(-h * 1.7f); o = add(o, (V){.80f, .055f, .070f}, g * (.02f + .8f * lit)); o = add(o, (V){1.f, .55f, .50f}, expf(-h * 13) * lit); } }
    return o;
}
/* Smoke is not a formula: two million particles are let go along a line and
 * carried by a divergence-free wind, and what is drawn is where they went. */
static void curl(float x, float y, float *u, float *v) {
    float e = .004f, a = fbm(x, y + e, 3), b = fbm(x, y - e, 3), c = fbm(x + e, y, 3), d = fbm(x - e, y, 3); *u = (a - b) / (2 * e); *v = -(c - d) / (2 * e);
}
static int smoke_main(int W, int H, const char *out) {
    float *d = calloc((size_t)W * H * 3, 4); enum { N = 60000, S = 1900 };
    #pragma omp parallel for schedule(dynamic, 64)
    for (int n = 0; n < N; n++) {
        int k = n % 5; float t = (float)n / N, j = hash(n, 5) - .5f, j2 = hash(n, 6) - .5f;
        float x = 1.80f + .05f * k, y = -.10f + 1.2f * hash(n, 3) * .22f + .24f * k + .03f * j; V c = {1.f, .10f, .09f};
        if (k >= 3) { x = -.05f; y = .15f + .55f * (k - 3) + .16f * hash(n, 3); c = (V){.62f, .65f, .72f}; }
        float bx = k >= 3 ? .62f : -.66f, by = k >= 3 ? .02f : .16f, z = .35f * k + .012f * j2; (void)t;
        for (int i = 0; i < S; i++) {
            float u, v; curl(x * 1.15f + z + 2, y * 1.15f + 3 + .25f * k, &u, &v); float s = (.00125f), u2, v2; curl(x * 3.1f + 7, y * 3.1f + z * 2, &u2, &v2);
            x += (u * 1.05f + u2 * .10f + bx) * s; y += (v * 1.05f + v2 * .10f + by) * s;
            float px = x * H - .5f, py = y * H - .5f; int ix = floorf(px), iy = floorf(py); if (ix < 0 || iy < 0 || ix >= W - 1 || iy >= H - 1) continue;
            float fx = px - ix, fy = py - iy, f = (1 - (float)i / S); f *= f; float w[4] = {(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy};
            for (int q = 0; q < 4; q++) { float *p = d + (((size_t)iy + q / 2) * W + ix + q % 2) * 3, g = w[q] * f;
                #pragma omp atomic
                p[0] += c.r * g;
                #pragma omp atomic
                p[1] += c.g * g;
                #pragma omp atomic
                p[2] += c.b * g; } } }
    FILE *o = fopen(out, "wb"); fwrite(d, 4, (size_t)W * H * 3, o); fclose(o); return 0;
}
int main(int n, char **a) {
    if (!strcmp(a[1], "smoke")) return smoke_main(atoi(a[2]), atoi(a[3]), a[4]);
    int W = atoi(a[2]), H = atoi(a[3]); unsigned char *p = malloc((size_t)W * H * 3);
    V (*f)(float, float) = !strcmp(a[1], "silk") ? silk : planet;
    #pragma omp parallel for schedule(dynamic, 8)
    for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
        V c = f((i + .5f) / H, (j + .5f) / H); float v[3] = {c.r, c.g, c.b}, di = (hash(i, j) - .5f) / 255;
        for (int k = 0; k < 3; k++) { float x = v[k]; x = x * (1 + x * .25f) / (1 + x * .55f); p[(j * (size_t)W + i) * 3 + k] = 255 * cl(powf(cl(x), 1 / 1.9f) + di) + .5f; }
    }
    FILE *o = fopen(a[4], "wb"); fprintf(o, "P6\n%d %d\n255\n", W, H); fwrite(p, 3, (size_t)W * H, o); fclose(o); return 0;
}
