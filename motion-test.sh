pacman -Syu --noconfirm --needed kwin mesa spectacle kwrite python dbus ttf-dejavu >/dev/null 2>&1; pacman -Q kwin mesa
useradd -m t; mkdir -p /w/out; chmod 777 /w/out; python /w/branding/motion/gen.py /usr/share/kwin/effects
# controls: KWin's own shader, and one that only copies
for v in own copy; do cp -r /usr/share/kwin/effects/sudosoc_slash /usr/share/kwin/effects/c_$v; sed -i "s/sudosoc_slash/c_$v/" /usr/share/kwin/effects/c_$v/metadata.json; done
sed -i 's/addFragmentShader(Effect.MapTexture, "motion.frag")/addFragmentShader(Effect.MapTexture | Effect.Modulate, "")/;s/if (this.shader) effect.setUniform.*//;s/if (this.back) effect.setUniform.*//' /usr/share/kwin/effects/c_own/contents/code/main.js
printf '#version 140\nuniform sampler2D sampler;\nin vec2 texcoord0;\nout vec4 fragColor;\nuniform float animationProgress;\nuniform float leaving;\nvoid main() { fragColor = texture(sampler, texcoord0) * (.5 + .5 * animationProgress + leaving * .001); }\n' > /usr/share/kwin/effects/c_copy/contents/shaders/motion_core.frag
cat > /tmp/s.sh <<'S'
export XDG_RUNTIME_DIR=/tmp/r XDG_CURRENT_DESKTOP=KDE KWIN_WAYLAND_NO_PERMISSION_CHECKS=1 KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 KWIN_EFFECTS_FORCE_ANIMATIONS=1 LIBGL_ALWAYS_SOFTWARE=1 QT_FORCE_STDERR_LOGGING=1 QT_LOGGING_RULES="kwin_opengl.debug=true;kwin_core.debug=true;kwin_scripting.debug=true;kwin*.debug=true"
mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
kwin_wayland --virtual --width 1280 --height 720 --socket w-t --no-lockscreen >/w/out/kwin.log 2>&1 &
sleep 5; export WAYLAND_DISPLAY=w-t QT_QPA_PLATFORM=wayland
fx() { busctl --user call org.kde.KWin /Effects org.kde.kwin.Effects "$@"; }
busctl --user call org.kde.KWin /KWin org.kde.KWin supportInformation | sed 's/\\n/\n/g' | grep -iE "opengl|compos|driver|gpu" | head -20
fx unloadEffect s scale
for k in c_own c_copy sudosoc_slash sudosoc_ember sudosoc_signal sudosoc_pixels sudosoc_focus; do
  kwriteconfig6 --file kwinrc --group Effect-$k --key Duration 9000
  echo "== $k" >>/w/out/kwin.log; echo "$k $(fx loadEffect s $k)"
  kwrite >/dev/null 2>&1 & sleep 5; spectacle -b -n -f -o /w/out/$k.png >/dev/null 2>&1; sleep 1.5; pkill kwrite; sleep .6; fx unloadEffect s $k >/dev/null; sleep 1
done
pkill kwin_wayland
S
runuser -u t -- dbus-run-session -- bash /tmp/s.sh
