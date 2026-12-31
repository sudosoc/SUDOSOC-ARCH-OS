#version 440
layout(location = 0) in vec4 qt_Vertex;
layout(location = 1) in vec2 qt_MultiTexCoord0;
layout(location = 0) out vec2 uv;
layout(location = 1) out vec2 there;            // where on the screen, 0 to 1
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix; float qt_Opacity;
    float radius; vec2 size; vec4 tint; vec4 hot;
    float press; float warm; float down; float rim;
};
out gl_PerVertex { vec4 gl_Position; };
void main() {
    uv = qt_MultiTexCoord0;
    gl_Position = qt_Matrix * qt_Vertex;
    vec2 n = gl_Position.xy / gl_Position.w * .5;
    there = vec2(.5 + n.x, down > .5 ? .5 + n.y : .5 - n.y);
}
