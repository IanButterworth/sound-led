"""Sound LED hub for a Seeed XIAO ESP32-C3 running MicroPython. Settings are in config.json."""
import json
import socket
import time
import network
from machine import Pin, UART, WDT
from hub import Hub, PORT

TX, RX = (3, 4, 5, 6), (7, 21, 20, 10)
uart = UART(1, baudrate=57600, stop=2, tx=TX[0], rx=RX[0], rxbuf=512)


class Strand:
    """All strands share one UART, switched between pins. Unused outputs are held high, the idle state."""
    busy_until = 0

    def __init__(self, tx, rx):
        self.tx, self.rx = tx, rx
        Pin(tx, Pin.OUT, value=1)

    def _open(self):
        uart.init(baudrate=57600, stop=2, tx=self.tx, rx=self.rx, rxbuf=512)
        while uart.any():
            uart.read()

    def _read(self, want, ms):
        out, end = b"", time.ticks_add(time.ticks_ms(), ms)
        while len(out) < want and time.ticks_diff(end, time.ticks_ms()) > 0:
            if uart.any():
                out += uart.read()
        return out

    def send(self, f, ms):
        wait = time.ticks_diff(self.busy_until, time.ticks_ms())
        if wait > 0:
            time.sleep_ms(wait)
        self._open()
        uart.write(f)
        r = self._read(len(f), ms)
        Pin(self.tx, Pin.OUT, value=1)
        self.busy_until = time.ticks_add(time.ticks_ms(), 4)     # boards need a 3 ms gap between frames
        return r

    def listen(self, ms):
        self._open()
        r = self._read(5, ms)
        Pin(self.tx, Pin.OUT, value=1)
        return r


def main():
    with open("config.json") as f:
        cfg = json.load(f)
    strands = [Strand(t, r) for t, r in zip(TX, RX)]
    hub = Hub(cfg["name"], strands, time.ticks_us)
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.config(pm=wlan.PM_NONE)
    wlan.connect(cfg["ssid"], cfg["password"])
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", PORT))
    s.settimeout(0.5)
    dog = WDT(timeout=8000)
    last = time.ticks_ms()
    while True:
        dog.feed()
        try:
            p, who = s.recvfrom(300)
            r = hub.handle(p)
            if r:
                s.sendto(r, who)
        except OSError:
            pass
        # Boards report a broken chain if they hear nothing for 2 s, so keep talking when nobody is controlling us.
        if time.ticks_diff(time.ticks_ms(), last) > 700:
            last = time.ticks_ms()
            hub.keepalive()


main()
