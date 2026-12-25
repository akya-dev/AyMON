// AHT20 (Aosong): temperature and relative humidity, on I2C at 0x38 (fixed).
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Senol Ercetin
//
// Connection: VDD 2.2..5.5 V, GND, SDA, SCL; pull-ups 4.7..10 kOhm to VDD on SDA and SCL (most modules carry them).
//   100 kHz or 400 kHz.
// Use: a generic driver -- every function takes the bus first and the chip's address second, so the same file serves
//   - main.js on an AyMONmini board or on AyMON (a Pi):  var b = I2C.open(..); aht.read(b, 0x38, v)
//   - a PRO.raw hook, on a board or on AyMON:             aht.read(exc, exc.unit, v)
// XML: main.xml loads it as a module, <script id="aht" xdb_fnc="[SCR.prs]" src="%DB%/lib/aht20.js" language="JScript"/>.
//   A PRO.raw hook feeds points by itself: <con xdb_fnc="[CON.i2c,PRO.raw]" con_host="sda=8,scl=9"> on a board
//   (con_host="/dev/i2c-1" on a Pi) <dev pro_adr="0x38">
//   <bi pro_onpol="main.aht_pol(evt, exc);" pro_typ="0xD418"> + <io pro_adr="0"> (t) <io pro_adr="1"> (h); the hook
//   calls aht.begin once, then aht.read(exc, exc.unit, v) and exc.result([v.t, v.h]).
// Source: AHT20 datasheet (Aosong, V1.1): status bits, commands 0xBE / 0xAC / 0xBA, the conversion, CRC-8 0x31.
// Status:  tested-on-model
// Tested:  2026-12-25, AyMONmini 4.4.6.953, chip model in AyMONmini's PC simulator
//
//   aht.begin(b, a, v)       reads the status; sends the calibration command when the chip asks for it -> 1, or 0 (b.err)
//   aht.read(b, a, v[, ms])  one measurement, waits up to ms (150) -> 1 with v.t (degrees C) and v.h (%RH), or 0 (b.err)
// v is an object the caller keeps ({}); read writes into it and allocates nothing of its own.
// A bus call that fails answers null and keeps its reason in b.err; every later call answers null until b.err = "".
// This driver writes b.err itself when the chip answers but is wrong (busy too long, a CRC that does not match).

var S_BUSY = 0x80;      // status: a measurement runs
var S_CAL = 0x08;       // status: calibrated (CAL enable)

function hx(a) { return "0x" + (a < 16 ? "0" : "") + a.toString(16).toUpperCase(); }

function who(a) { return "AHT20 " + hx(a); }

// CRC-8: polynomial 0x31, start 0xFF, over d[0] .. d[n - 1]
function crc8(d, n)
{
	var c = 0xFF;
	for (var i = 0; i < n; i++) {
		c = c ^ d[i];
		for (var k = 0; k < 8; k++) c = (c & 0x80) ? ((c << 1) ^ 0x31) & 0xFF : (c << 1) & 0xFF;
	}
	return c;
}

function status(b, a)
{
	var r = b.wrrd(a, [0x71], 1);
	return r == null ? -1 : r[0];
}

function begin(b, a, v)
{
	var s = status(b, a);
	if (s < 0) return 0;
	if ((s & S_CAL) == 0) {
		if (b.wr(a, [0xBE, 0x08, 0x00]) == null) return 0;     // calibrate
		Time.SleepMs(10);
		s = status(b, a);
		if (s < 0) return 0;
		if ((s & S_CAL) == 0) { b.err = who(a) + ": still not calibrated after 0xBE (status " + hx(s) + ")"; return 0; }
	}
	v.t = 0.0;
	v.h = 0.0;
	return 1;
}

function read(b, a, v, ms)
{
	if (ms == null) ms = 150;
	if (b.wr(a, [0xAC, 0x33, 0x00]) == null) return 0;         // trigger a measurement
	Time.SleepMs(80);                                           // the datasheet's 80 ms
	var n = 80;
	var d = null;
	while (true) {
		d = b.rd(a, 7);                                         // status, 20 bits humidity, 20 bits temperature, CRC
		if (d == null) return 0;
		if ((d[0] & S_BUSY) == 0) break;
		if (n >= ms) { b.err = who(a) + ": still busy after " + n + " ms"; return 0; }
		Time.SleepMs(5);
		n = n + 5;
	}
	var c = crc8(d, 6);
	if (c != d[6]) { b.err = who(a) + ": CRC " + hx(d[6]) + ", computed " + hx(c); return 0; }
	var h = (d[1] << 12) | (d[2] << 4) | (d[3] >> 4);
	var t = ((d[3] & 0x0F) << 16) | (d[4] << 8) | d[5];
	v.h = 100.0 * h / 1048576;                                  // a float on the left: the division is not an integer one
	v.t = 200.0 * t / 1048576 - 50;
	return 1;
}
