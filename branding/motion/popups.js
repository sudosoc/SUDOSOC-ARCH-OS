// SUDOSOC OS: menus, hints and the panes of the bar, as they come and go.
"use strict";
const NEVER = ["ksmserver ksmserver", "ksmserver-logout-greeter ksmserver-logout-greeter", "ksplashqml ksplashqml", "kscreenlocker_greet kscreenlocker_greet"];
const HOW = [
    { from: [{ type: Effect.Scale, from: .95 }, { type: Effect.Opacity, from: 0 }], to: [{ type: Effect.Scale, to: .97 }, { type: Effect.Opacity, to: 0 }] },
    { from: [{ type: Effect.Translation, from: { value1: 0, value2: -14 } }, { type: Effect.Opacity, from: 0 }], to: [{ type: Effect.Translation, to: { value1: 0, value2: -10 } }, { type: Effect.Opacity, to: 0 }] },
    { from: [{ type: Effect.Opacity, from: 0 }], to: [{ type: Effect.Opacity, to: 0 }] }
];
function popup(w) {
    if (NEVER.includes(w.windowClass)) return false;
    if (w.popupWindow || w.outline || w.splash || w.onScreenDisplay || w.appletPopup || w.notification || w.criticalNotification) return true;
    return !w.managed && !w.utility;
}
class Popups {
    constructor() {
        effect.configChanged.connect(() => this.load());
        effect.animationEnded.connect(w => this.glass(w, null));
        effects.windowAdded.connect(w => this.turn(w, true));
        effects.windowClosed.connect(w => this.turn(w, false));
        effects.windowShown && effects.windowShown.connect(w => this.turn(w, true));
        effects.windowHidden && effects.windowHidden.connect(w => this.turn(w, false));
        effects.windowDataChanged.connect((w, role) => {
            if ((role === Effect.WindowAddedGrabRole || role === Effect.WindowClosedGrabRole) && w.sudosocPop && effect.isGrabbed(w, role)) { cancel(w.sudosocPop); delete w.sudosocPop; this.glass(w, null) }
        });
        this.load();
    }
    load() { this.ms = animationTime(effect.readConfig("Duration", 140) || 140); this.how = HOW[effect.readConfig("Kind", 0)] || HOW[0] }
    glass(w, on) { w.setData(Effect.WindowForceBlurRole, on); w.setData(Effect.WindowForceBackgroundContrastRole, on) }
    turn(w, come) {
        if (effects.hasActiveFullScreenEffect || !popup(w) || !come && w.skipsCloseAnimation || effect.isGrabbed(w, come ? Effect.WindowAddedGrabRole : Effect.WindowClosedGrabRole)) return;
        if (w.sudosocPop) cancel(w.sudosocPop);
        this.glass(w, true);
        w.sudosocPop = animate({ window: w, duration: come ? this.ms : Math.round(this.ms * .7), curve: come ? QEasingCurve.OutCubic : QEasingCurve.InCubic, animations: come ? this.how.from : this.how.to });
    }
}
new Popups();
