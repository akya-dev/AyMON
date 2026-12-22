// The LED blinks. Each press of the BOOT button takes the next speed.
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Senol Ercetin

var SPEEDS = [5, 2, 10];                // tenths of a second on, then off
var g_led = null;
var g_key = null;
var g_was = 1;                          // the button's last level: 1 = not pressed
var g_i = 0;                            // which speed
var g_n = 0;                            // turns since the LED last changed
var g_on = 0;

function init(evt)
{
	BOARD.load();
	g_led = GPIO.open("LED");
	g_key = GPIO.open("KEY");
	evt.Log(5, "blink: press the button, or type  evt.SetValue(\"id('SPEED')/@val\", 1)");
}

// the timer T_TURN of main.xml, every 0.1 s
function turn(evt)
{
	var k = g_key.get();
	if (k == 0 && g_was == 1) {
		g_i = (g_i + 1) % SPEEDS.length;
		evt.SetValue("id('SPEED')/@val", SPEEDS[g_i]);
		evt.Log(5, "blink: the button, now " + SPEEDS[g_i] + " tenths of a second");
	}
	g_was = k;
	g_n++;
	if (g_n >= evt.GetValue("id('SPEED')/@val")) {
		g_n = 0;
		g_on = 1 - g_on;
		g_led.set(g_on);
	}
	return 0;
}
