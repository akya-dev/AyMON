// An AHT20 temperature and humidity sensor on the I2C bus, read every 2 seconds. The LED lights when it is too warm.
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Senol Ercetin
//
// aht is the driver, lib/aht20.js: the same file a real board gets.

var A = 0x38;                           // the AHT20's address (fixed)
var g_bus = null;
var g_led = null;
var v = {};                             // the driver's values: v.t (degrees C), v.h (%RH)
var g_ok = 0;                           // 1 once the chip answered aht.begin
var g_err = "";                         // the last error said: a repeated one is not logged again

function failed(evt)
{
	if (g_bus.err != g_err) evt.Log(3, "AHT20: " + g_bus.err);
	g_err = g_bus.err;
	g_bus.err = "";
	g_ok = 0;
	return 0;
}

function init(evt)
{
	BOARD.load();
	g_led = GPIO.open("LED");
	g_bus = I2C.open("BUS0");
}

// the timer T_READ of main.xml
function read(evt)
{
	if (!g_ok) g_ok = aht.begin(g_bus, A, v);
	if (!g_ok) return failed(evt);
	if (aht.read(g_bus, A, v) == 0) return failed(evt);
	g_err = "";
	evt.SetValue("id('TEMP')/@val", v.t);
	evt.SetValue("id('HUM')/@val", v.h);
	g_led.set(v.t > evt.GetValue("id('LIMIT')/@val") ? 1 : 0);
	evt.Log(5, "AHT20: " + evt.GetValue("id('TEMP')/@val") + " C, " + evt.GetValue("id('HUM')/@val") + " %RH");
	return 0;
}
