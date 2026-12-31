#version 440
// One direction of a soft blur; it is run across and then down, twice.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 o;
layout(std140, binding = 0) uniform buf { mat4 qt_Matrix; float qt_Opacity; vec2 way; };
layout(binding = 1) uniform sampler2D source;
void main() {
    vec4 c = texture(source, qt_TexCoord0) * .1330;
    float w[6] = float[](.1240, .1014, .0744, .0476, .0268, .0133);
    for (int i = 0; i < 6; ++i) {
        vec2 d = way * (float(i) * 1.6 + 1.3);
        c += (texture(source, qt_TexCoord0 + d) + texture(source, qt_TexCoord0 - d)) * w[i] * 1.119;
    }
    o = c * qt_Opacity;
}
