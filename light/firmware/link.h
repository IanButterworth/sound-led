// One-wire-in, one-wire-out data chain. No hardware access, so tests and the simulator run the same code as the chip.
//
// Frame: CMD HOP DST LEN DATA[LEN] CRC8. A gap of 3 ms or more starts a new frame.
// Every board passes each byte on as it arrives and adds one to HOP, so the HOP it receives is its own address and the HOP that
// comes back to the hub is the number of boards. Settings take effect only if the CRC is right.
#pragma once
#include <stdint.h>
#include "dsp.h"

#define LINK_BAUD 57600UL
#define F_SLOTS 0x80             // DATA holds DST bytes for each board, in order
#define F_READ 0x40              // boards overwrite their part of DATA
enum {
    C_COUNT = 0x00,              // does nothing; HOP comes back as the number of boards
    C_SET = 0x01,                // param, value
    C_SAVE = 0x02,               // keep settings through a power cut
    C_CAL = 0x03,                // dB level now playing at the board
    C_IDENT = 0x04,              // 1: flash, 0: stop
    C_TRIG = 0x05,               // boards, delay (16 bit, samples): record BURST levels, all boards starting together
    C_LOST = 0x0F,               // sent by a board that has heard nothing for 2 s
    C_BURST = F_READ | 0x01,     // read a recording
    C_SETS = F_SLOTS | 0x01,     // param, value for each board
    C_POLL = F_SLOTS | F_READ,   // level in half dB, supply in 0.1 V, flags
};
enum { P_FLOOR, P_RANGE, P_FADE, P_MAX, P_TRIM, P_COUNT };   // FADE in 4 dB/s steps, TRIM in half dB, signed
#define ALL 0xFF
#define BURST 64
#define FL_CAL 1                 // calibrated
#define FL_IDENT 2
#define FL_LOW 4                 // dimmed or dark because the supply is low

typedef struct {
    uint8_t pos, cmd, hop, dst, len, crc_in, crc_out, arg[3], bad;
    uint8_t status[3], burst[BURST];
} link_t;

static uint8_t crc8(uint8_t c, uint8_t b) {
    c ^= b;
    for (uint8_t i = 8; i; i--) c = c & 0x80 ? (uint8_t)(c << 1) ^ 7 : (uint8_t)(c << 1);
    return c;
}
static inline void link_gap(link_t *l) { l->pos = 0; l->crc_in = l->crc_out = 0; l->bad = 0; }

// Takes one received byte and gives the byte to pass on. Returns 1 when a good frame for this board has just ended.
static uint8_t link_byte(link_t *l, uint8_t in, int16_t *out) {
    uint8_t b = in, p = l->pos, done = 0;
    *out = -1;
    if (l->bad) return 0;
    if (p < 4) {
        if (p == 0) l->cmd = in;
        else if (p == 1) { l->hop = in; b = in + 1; }
        else if (p == 2) l->dst = in;
        else l->len = in;
        l->pos++;
    } else if (p - 4 < l->len) {
        uint8_t i = p - 4, mine;
        if (l->cmd & F_SLOTS) {
            uint16_t start = (uint16_t)l->hop * l->dst;
            mine = i >= start && i < start + l->dst;
            i -= (uint8_t)start;
        } else mine = l->dst == l->hop || l->dst == ALL;
        if (mine) {
            if (!(l->cmd & F_READ)) { if (i < sizeof l->arg) l->arg[i] = in; }
            else if (l->cmd == C_POLL) { if (i < sizeof l->status) b = l->status[i]; }
            else if (i < BURST) b = l->burst[i];
        }
        l->pos++;
    } else {
        // A damaged frame is passed on with a wrong CRC, so nobody further along trusts it either.
        uint8_t ok = in == l->crc_in;
        *out = ok ? l->crc_out : (uint8_t)~l->crc_out;
        l->bad = 1;              // ignore anything more until the next gap
        if (ok && !(l->cmd & F_READ))
            done = l->cmd & F_SLOTS ? ((uint16_t)l->hop + 1) * l->dst <= l->len : l->dst == l->hop || l->dst == ALL;
        return done;
    }
    l->crc_in = crc8(l->crc_in, in);
    l->crc_out = crc8(l->crc_out, b);
    *out = b;
    return 0;
}

static void set_param(config_t *c, uint8_t p, uint8_t v) {
    if (p == P_FLOOR && v >= 30 && v <= 110) c->floor_db = v;
    else if (p == P_RANGE && v >= 6 && v <= 80) c->range_db = v;
    else if (p == P_FADE && v) c->decay_db_s = (uint16_t)v * 4;
    else if (p == P_MAX) c->max = v;
    else if (p == P_TRIM) c->trim = (int8_t)v;
}
