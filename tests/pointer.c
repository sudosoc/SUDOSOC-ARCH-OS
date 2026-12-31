/* Moves the pointer the way a hand would, and presses keys:
     pointer X Y [X Y ...] [click|down|up] [wait MS] [push DX DY] [keys 125+53]
   keys are the numbers of linux/input-event-codes.h, held together. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <wayland-client.h>
#include "fake-input.h"

static struct org_kde_kwin_fake_input *in;

static void add(void *d, struct wl_registry *r, uint32_t name, const char *i, uint32_t v)
{
    if (!strcmp(i, "org_kde_kwin_fake_input"))
        in = wl_registry_bind(r, name, &org_kde_kwin_fake_input_interface, v < 4 ? v : 4);
}
static void gone(void *d, struct wl_registry *r, uint32_t n) {}
static const struct wl_registry_listener l = { add, gone };

int main(int c, char **a)
{
    struct wl_display *d = wl_display_connect(NULL);
    if (!d) return 2;
    wl_registry_add_listener(wl_display_get_registry(d), &l, NULL);
    wl_display_roundtrip(d);
    if (!in) { fprintf(stderr, "no fake input\n"); return 3; }
    org_kde_kwin_fake_input_authenticate(in, "tests", "move the pointer");
    double px = -1, py = 0;
    for (int i = 1; i < c; i++) {
        if (!strcmp(a[i], "click")) {
            usleep(300000);
            org_kde_kwin_fake_input_button(in, 0x110, 1); wl_display_roundtrip(d); usleep(60000);
            org_kde_kwin_fake_input_button(in, 0x110, 0); wl_display_roundtrip(d);
            continue;
        }
        if (!strcmp(a[i], "down") || !strcmp(a[i], "up")) {
            org_kde_kwin_fake_input_button(in, 0x110, a[i][0] == 'd'); wl_display_roundtrip(d); usleep(60000);
            continue;
        }
        if (!strcmp(a[i], "wait") && i + 1 < c) { usleep(1000 * atoi(a[++i])); continue; }
        if (!strcmp(a[i], "push") && i + 2 < c) {           /* against an edge, as a hand does that wants something of it */
            double dx = atof(a[i + 1]), dy = atof(a[i + 2]); i += 2;
            for (int s = 0; s < 40; s++) { org_kde_kwin_fake_input_pointer_motion(in, wl_fixed_from_double(dx), wl_fixed_from_double(dy)); wl_display_roundtrip(d); usleep(15000); }
            continue;
        }
        if (!strcmp(a[i], "keys") && i + 1 < c) {
            int k[4], n = 0;
            for (char *t = strtok(a[++i], "+"); t && n < 4; t = strtok(NULL, "+")) k[n++] = atoi(t);
            for (int s = 0; s < n; s++) { org_kde_kwin_fake_input_keyboard_key(in, k[s], 1); wl_display_roundtrip(d); usleep(40000); }
            for (int s = n; s--;) { org_kde_kwin_fake_input_keyboard_key(in, k[s], 0); wl_display_roundtrip(d); usleep(40000); }
            continue;
        }
        double x = atof(a[i]), y = atof(a[++i]);
        for (int s = px < 0 ? 12 : 1; s <= 12; s++) {
            double f = s / 12.0;
            org_kde_kwin_fake_input_pointer_motion_absolute(in, wl_fixed_from_double(px < 0 ? x : px + (x - px) * f), wl_fixed_from_double(px < 0 ? y : py + (y - py) * f));
            wl_display_roundtrip(d); usleep(14000);
        }
        px = x; py = y;
    }
    wl_display_disconnect(d);
    return 0;
}
