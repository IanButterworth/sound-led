// ATtiny402, 10 MHz. PA3 audio, PA7 LED PWM, PA6 supply sense, PA2 data in, PA1 data out.
#define F_CPU 10000000UL
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/eeprom.h>
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <util/atomic.h>
#include "link.h"

#define MAGIC 0xA6
#define VP(v) ((uint16_t)((v) * 1024 / 3.3 * 22 / 122))

typedef struct { uint8_t magic; config_t c; } stored_t;
static stored_t EEMEM ee;
static config_t cfg = { NOMINAL_LG94, 50, 50, 200, 0, 255 };

static volatile uint32_t block_energy;
static volatile uint8_t block_ready;
static volatile uint16_t led, supply;


static link_t lk;
static volatile uint8_t idle = 255;      // samples since the last received byte
static volatile uint8_t heard;
static volatile uint16_t arm;            // samples until a recording starts, plus one
static volatile uint8_t block_no = 255;  // blocks since the recording started
static volatile uint8_t todo, todo_arg;
static uint8_t ident;

__attribute__((optimize("O2"))) ISR(TCB0_INT_vect) {
    static uint8_t n, slow, dither, bn = 255;
    static uint16_t last = 512;
    TCB0.INTFLAGS = TCB_CAPT_bm;
    uint16_t r = ADC0.RES;
    // One sample in every 2048 reads the supply instead; audio repeats its last value.
    if (ADC0.MUXPOS == ADC_MUXPOS_AIN6_gc) { supply = r; r = last; ADC0.MUXPOS = ADC_MUXPOS_AIN3_gc; }
    else if (n == 0 && ++slow == 64) { slow = 0; ADC0.MUXPOS = ADC_MUXPOS_AIN6_gc; }
    ADC0.COMMAND = ADC_STCONV_bm;
    last = r;
    dsp_sample(r);
    // Dither the 8-bit PWM so faint levels fade smoothly.
    uint16_t drive = led;
    uint8_t lo = (uint8_t)drive, hi = (uint8_t)(drive >> 8), d = dither;
    dither += lo;
    if (dither < d && hi != 255) hi++;
    TCA0.SINGLE.CMP0BUF = hi;
    uint8_t t = idle;
    if (t != 255) idle = t + 1;
    if (arm && !--arm) { n = 0; energy = 0; bn = 0; block_ready = 0; return; }
    if (++n == BLOCK) {
        n = 0; block_energy = energy; energy = 0; block_ready = 1;
        block_no = bn;
        if (bn != 255) bn++;
    }
}

ISR(USART0_RXC_vect) {
    uint8_t st = USART0.RXDATAH, b = USART0.RXDATAL;
    int16_t out;
    if (idle > 40) link_gap(&lk);        // 2 ms
    idle = 0;
    heard = 1;
    if (st & (USART_FERR_bm | USART_BUFOVF_bm)) lk.bad = 1;
    uint8_t go = link_byte(&lk, b, &out);
    if (out >= 0) USART0.TXDATAL = (uint8_t)out;
    if (!go) return;
    uint8_t c = lk.cmd & 0x3F;
    if (c == C_SET) set_param(&cfg, lk.arg[0], lk.arg[1]);
    else if (c == C_IDENT) ident = lk.arg[0];
    else if (c == C_TRIG) {
        // Each hop delays the frame by about 3.6 samples, so boards nearer the hub wait longer.
        uint16_t w = lk.arg[1] | (uint16_t)lk.arg[2] << 8;
        if (lk.arg[0] > lk.hop) w += (uint16_t)((uint8_t)(lk.arg[0] - 1 - lk.hop) * 18U) / 5;
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { arm = w + 1; }
    } else if (c == C_SAVE || c == C_CAL) { todo_arg = lk.arg[0]; todo = c; }
}

static uint8_t this_block;
static uint32_t next_block(void) {
    uint32_t e;
    while (!block_ready) sleep_mode();
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { block_ready = 0; e = block_energy; this_block = block_no; }
    wdt_reset();
    return e;
}
static void set_led(uint16_t v) { ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { led = v; } }
static void wait_blocks(uint16_t n) { while (n--) next_block(); }

static void save(void) {
    stored_t s = { MAGIC, cfg };
    eeprom_update_block(&s, &ee, sizeof s);
    wdt_reset();
}

static void calibrate(uint8_t db) {
    set_led(0);
    wait_blocks(300);
    int32_t sum = 0;
    for (uint16_t i = 0; i < 1024; i++) sum += lg2_x256(next_block());
    int16_t lg94 = (int16_t)(sum / 1024) + (int16_t)(94 - db) * LG_PER_DB_X256;
    int16_t off = lg94 - NOMINAL_LG94;
    uint8_t ok = off > -10 * LG_PER_DB_X256 && off < 10 * LG_PER_DB_X256;
    if (ok) { cfg.lg94 = lg94; lk.status[2] |= FL_CAL; save(); }
    // Two slow blinks: saved. Eight fast ones: level was too far off, nothing changed.
    for (uint8_t i = ok ? 2 : 8; i; i--) { set_led(20000); wait_blocks(ok ? 300 : 60); set_led(0); wait_blocks(ok ? 300 : 60); }
}

// Tells the hub that the chain is cut just before this board. HOP then counts the boards after the cut.
static void send_lost(void) {
    uint8_t f[5] = { C_LOST, 1, 0xFE, 0, 0 };
    for (uint8_t i = 0; i < 5; i++) {
        while (!(USART0.STATUS & USART_DREIF_bm)) {}
        USART0.TXDATAL = f[i];
        if (i < 4) f[4] = crc8(f[4], f[i]);
    }
}

int main(void) {
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB, CLKCTRL_PDIV_2X_gc | CLKCTRL_PEN_bm);
    wdt_enable(WDTO_250MS);
    PORTA.OUTSET = PIN1_bm;
    PORTA.DIRSET = PIN7_bm | PIN1_bm;
    PORTA.PIN2CTRL = PORT_PULLUPEN_bm;
    PORTA.PIN3CTRL = PORTA.PIN6CTRL = PORT_ISC_INPUT_DISABLE_gc;

    stored_t s;
    eeprom_read_block(&s, &ee, sizeof s);
    if (s.magic == MAGIC && s.c.range_db) { cfg = s.c; if (cfg.lg94 != NOMINAL_LG94) lk.status[2] = FL_CAL; }

    // Correct the baud rate with the oscillator error measured at the factory.
    int32_t baud = (int32_t)(4 * F_CPU / LINK_BAUD);
    PORTMUX.CTRLB = PORTMUX_USART0_ALTERNATE_gc;
    USART0.BAUD = (uint16_t)(baud + baud * (int8_t)SIGROW.OSC20ERR3V / 1024);
    USART0.CTRLA = USART_RXCIE_bm;
    USART0.CTRLB = USART_RXEN_bm | USART_TXEN_bm;

    PORTMUX.CTRLC = PORTMUX_TCA00_ALTERNATE_gc;
    TCA0.SINGLE.PER = 254;       // a compare value of 255 is then fully on
    TCA0.SINGLE.CTRLB = TCA_SINGLE_CMP0EN_bm | TCA_SINGLE_WGMODE_SINGLESLOPE_gc;
    TCA0.SINGLE.CTRLA = TCA_SINGLE_ENABLE_bm;

    ADC0.CTRLB = ADC_SAMPNUM_ACC1_gc;
    ADC0.CTRLC = ADC_SAMPCAP_bm | ADC_REFSEL_VDDREF_gc | ADC_PRESC_DIV8_gc;
    ADC0.MUXPOS = ADC_MUXPOS_AIN3_gc;
    ADC0.CTRLA = ADC_ENABLE_bm;

    // Two PWM periods per sample, so PWM ripple lands at a constant offset.
    TCB0.CCMP = 509;
    TCB0.INTCTRL = TCB_CAPT_bm;
    TCB0.CTRLA = TCB_ENABLE_bm;
    CPUINT.LVL1VEC = TCB0_INT_vect_num;  // sampling interrupts the data link, so traffic adds no noise
    set_sleep_mode(SLEEP_MODE_IDLE);
    sei();

    wait_blocks(900);            // stay dark while the bus and the amplifier settle
    uint16_t limit = 65535, hold = 0, quiet = 0, tick = 0;
    for (;;) {
        uint16_t v = dsp_block(next_block(), &cfg), sup;
        if (this_block < BURST) lk.burst[this_block] = level;
        // Shed load if the bus sags, and wait about 2 s before trying again.
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { sup = supply; }
        if (sup < VP(6.0)) { limit = 0; hold = 1200; }
        else if (sup < VP(7.0) && limit) { limit = 16384; hold = 1200; }
        else if (hold && !--hold) limit = 65535;
        if (ident) v = ++tick & 128 ? 65535 : 0;
        set_led(v < limit ? v : limit);
        lk.status[0] = level;
        lk.status[1] = (uint8_t)(((uint32_t)sup * 183) >> 10);
        lk.status[2] = (lk.status[2] & FL_CAL) | (ident ? FL_IDENT : 0) | (limit != 65535 ? FL_LOW : 0);
        if (heard) { heard = 0; quiet = 0; }
        else if (++quiet == 1200) { quiet = 0; send_lost(); }
        uint8_t t = todo;
        if (t) { todo = 0; if (t == C_CAL) calibrate(todo_arg); else save(); }
    }
}
