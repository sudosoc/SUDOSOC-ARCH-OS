#!/usr/bin/env bash
# The shaders as Qt wants them. Run after changing one; the results are kept in
# the repository, so that nothing has to be compiled on a machine.
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
q="$(command -v qsb || echo /usr/lib/qt6/bin/qsb)"
for f in *.frag *.vert; do
    b=(); [[ $f == *.vert ]] && b=(-b)
    "$q" --glsl "100 es,120,150" --hlsl 50 --msl 12 "${b[@]}" -o "$f.qsb" "$f" || exit 1
done
