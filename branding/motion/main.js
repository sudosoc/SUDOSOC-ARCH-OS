// SUDOSOC OS: how windows come and go. One file for every style: gen.py puts the
// style in the first line of each copy and its shader beside it.
"use strict";

const STYLE = "@STYLE@";
const HOW = {
    glass: { ms: 220, curve: QEasingCurve.OutCubic, in: [{ type: Effect.Scale, from: .94 }, { type: Effect.Opacity, from: 0 }], out: [{ type: Effect.Scale, to: .96 }, { type: Effect.Opacity, to: 0 }] },
    rise: { ms: 300, curve: QEasingCurve.OutExpo, in: [{ type: Effect.Translation, from: { value1: 0, value2: 60 } }, { type: Effect.Opacity, from: 0 }], out: [{ type: Effect.Translation, to: { value1: 0, value2: 60 } }, { type: Effect.Opacity, to: 0 }] },
    drop: { ms: 420, curve: QEasingCurve.OutBack, in: [{ type: Effect.Translation, from: { value1: 0, value2: -90 } }, { type: Effect.Opacity, from: 0, curve: QEasingCurve.OutCubic }], out: [{ type: Effect.Translation, to: { value1: 0, value2: -60 } }, { type: Effect.Opacity, to: 0 }] },
    unfold: { ms: 280, curve: QEasingCurve.OutCubic, in: [{ type: Effect.Scale, from: { value1: 1, value2: .02 } }, { type: Effect.Opacity, from: .2 }], out: [{ type: Effect.Scale, to: { value1: 1, value2: .02 } }, { type: Effect.Opacity, to: .2 }] },
    // The rest are drawn: a shader is told how far it is.
    slash: { ms: 380, drawn: true }, ember: { ms: 620, drawn: true }, signal: { ms: 420, drawn: true }, pixels: { ms: 420, drawn: true }, focus: { ms: 320, drawn: true }
}[STYLE];

// These have animations of their own, or none for a reason.
const NEVER = ["ksmserver ksmserver", "ksmserver-logout-greeter ksmserver-logout-greeter", "ksplashqml ksplashqml", "kscreenlocker_greet kscreenlocker_greet"];

function ours(w) {
    if (w.windowClass === "plasmashell plasmashell" || w.windowClass === "plasmashell org.kde.plasmashell") return w.hasDecoration;
    if (NEVER.includes(w.windowClass) || w.windowClass.startsWith("spectacle ") && !w.hasDecoration) return false;
    if (w.hasDecoration) return true;
    return !(w.popupWindow || w.lockScreen || w.outline || !w.managed) && (w.normalWindow || w.dialog);
}

class Motion {
    constructor() {
        // One for each way: a window may come while another goes.
        this.shader = HOW.drawn ? effect.addFragmentShader(Effect.MapTexture, "motion.frag") : 0;
        this.back = HOW.drawn ? effect.addFragmentShader(Effect.MapTexture, "motion.frag") : 0;
        if (this.shader) effect.setUniform(this.shader, "leaving", 0.0);
        if (this.back) effect.setUniform(this.back, "leaving", 1.0);
        effect.configChanged.connect(() => this.load());
        effect.animationEnded.connect(w => this.glass(w, null));
        effects.windowAdded.connect(w => this.come(w));
        effects.windowClosed.connect(w => this.go(w));
        effects.windowDataChanged.connect((w, role) => this.taken(w, role));
        this.load();
    }
    load() { this.ms = animationTime(effect.readConfig("Duration", HOW.ms) || HOW.ms) }
    // What is see-through stays blurred while it moves.
    glass(w, on) { w.setData(Effect.WindowForceBlurRole, on); w.setData(Effect.WindowForceBackgroundContrastRole, on) }
    parts(come) {
        if (!HOW.drawn) return come ? HOW.in : HOW.out;
        if (!this.shader || !this.back) return [{ type: Effect.Opacity, [come ? "from" : "to"]: 0 }];      // no graphics card: it fades
        return [{ type: Effect.Shader, fragmentShader: come ? this.shader : this.back }];
    }
    come(w) {
        if (effects.hasActiveFullScreenEffect || !ours(w) || !w.visible || effect.isGrabbed(w, Effect.WindowAddedGrabRole)) return;
        if (!HOW.drawn) this.glass(w, true);
        w.sudosocIn = animate({ window: w, duration: this.ms, curve: HOW.drawn ? QEasingCurve.Linear : HOW.curve, animations: this.parts(true) });
    }
    go(w) {
        if (effects.hasActiveFullScreenEffect || !ours(w) || !w.visible || w.skipsCloseAnimation || effect.isGrabbed(w, Effect.WindowClosedGrabRole)) return;
        if (w.sudosocIn) { cancel(w.sudosocIn); delete w.sudosocIn }
        if (!HOW.drawn) this.glass(w, true);
        w.sudosocOut = animate({ window: w, duration: Math.round(this.ms * .8), curve: HOW.drawn ? QEasingCurve.Linear : QEasingCurve.InCubic, animations: this.parts(false) });
    }
    // Another effect wants the window for itself.
    taken(w, role) {
        if (role === Effect.WindowAddedGrabRole && w.sudosocIn && effect.isGrabbed(w, role)) { cancel(w.sudosocIn); delete w.sudosocIn; this.glass(w, null) }
        else if (role === Effect.WindowClosedGrabRole && w.sudosocOut && effect.isGrabbed(w, role)) { cancel(w.sudosocOut); delete w.sudosocOut; this.glass(w, null) }
    }
}
new Motion();
