CC = avr-gcc
CFLAGS = -mmcu=attiny402 -Os -std=gnu11 -Wall -Wextra
all: sound-led.hex
sound-led.elf: main.c dsp.h link.h
	$(CC) $(CFLAGS) -o $@ main.c
	avr-size $@
sound-led.hex: sound-led.elf
	avr-objcopy -O ihex -R .eeprom $< $@
test: test.c dsp.h
	cc -O2 -Wall -o /tmp/sound-led-test test.c -lm && /tmp/sound-led-test
clean:
	rm -f *.elf *.hex
