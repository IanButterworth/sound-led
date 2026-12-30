// A strand of simulated boards running the real link code, for control/sim.py.
#include <stdlib.h>
#include <string.h>
#include "link.h"
typedef struct { link_t l; config_t c, saved; uint8_t ident, cal; int arm; } board_t;

board_t *chain_new(int n) {
    board_t *b = calloc(n, sizeof *b);
    for (int i = 0; i < n; i++) b[i].c = b[i].saved = (config_t){ NOMINAL_LG94, 50, 50, 200, 0, 255 };
    return b;
}
// cut: board that receives nothing, or -1. hit: byte damaged on its way into board 1, or -1. Returns the bytes that come back.
int chain_send(board_t *b, int n, const uint8_t *in, int len, uint8_t *out, int cut, int hit) {
    for (int i = 0; i < n; i++) link_gap(&b[i].l);
    int got = 0;
    for (int k = 0; k < len; k++) {
        int16_t v = in[k];
        for (int i = 0; i < n && v >= 0; i++) {
            if (i == cut) { v = -1; break; }
            if (i == 1 && k == hit) v ^= 0x10;
            int16_t o;
            link_t *l = &b[i].l;
            if (link_byte(l, (uint8_t)v, &o)) {
                uint8_t c = l->cmd & 0x3F;
                if (c == C_SET) set_param(&b[i].c, l->arg[0], l->arg[1]);
                else if (c == C_IDENT) b[i].ident = l->arg[0];
                else if (c == C_SAVE) b[i].saved = b[i].c;
                else if (c == C_CAL) b[i].cal = l->arg[0];
                else if (c == C_TRIG) b[i].arm = (l->arg[1] | l->arg[2] << 8) + (l->arg[0] > l->hop ? (l->arg[0] - 1 - l->hop) * 18 / 5 : 0) + 1;
            }
            v = o;
        }
        if (v >= 0) out[got++] = (uint8_t)v;
    }
    return got;
}
void chain_status(board_t *b, int i, uint8_t level, uint8_t supply) {
    b[i].l.status[0] = level; b[i].l.status[1] = supply;
    b[i].l.status[2] = (b[i].cal ? FL_CAL : 0) | (b[i].ident ? FL_IDENT : 0);
}
void chain_burst(board_t *b, int i, const uint8_t *v) { memcpy(b[i].l.burst, v, BURST); }
int chain_arm(board_t *b, int i) { int a = b[i].arm; b[i].arm = 0; return a; }
int chain_get(board_t *b, int i, int p) {
    config_t *c = &b[i].c;
    return p == P_FLOOR ? c->floor_db : p == P_RANGE ? c->range_db : p == P_FADE ? c->decay_db_s : p == P_MAX ? c->max : c->trim;
}
