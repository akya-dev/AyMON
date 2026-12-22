// AHT20 as a chip model (doc/85 6.16 MK3): js:models/aht20.js@0x38 on a bus, or a project module behind xbus.js.
// The datasheet's behaviour (Aosong AHT20 V1.1):
//   - status byte: bit 7 busy, bit 3 calibrated; a fresh chip reads 0x10 (not calibrated) until 0xBE 0x08 0x00;
//   - 0xAC 0x33 0x00 starts a measurement that takes busy_ms (75); a read meanwhile answers busy and the old data;
//   - a read answers status, 20 bits humidity, 20 bits temperature, CRC-8 (0x31, start 0xFF) over the six bytes;
//   - 0xBA = soft reset; 0x71 = the status (a read gives it anyway).
// A command with the wrong parameter bytes, or an unknown one, is not acknowledged and counted in 'bad'.
// set(chip, name, v): t (degrees C), h (%RH), busy_ms, crc_bad (1 = the next answer's CRC is wrong), cal (0 = forget it)

function init(chip)
{
	chip.t = 21.5;
	chip.h = 45.0;
	chip.st = 0x10;
	chip.busy_ms = 75;
	chip.t0 = -1;
	chip.d = [0, 0, 0, 0, 0];
	chip.crc_bad = 0;
	chip.raw_t = 0;
	chip.raw_h = 0;
	chip.cals = 0;
	chip.meas = 0;
	chip.resets = 0;
	chip.bad = 0;
	chip.last = [];
}

function crc8(d, n)
{
	var c = 0xFF;
	for (var i = 0; i < n; i++) {
		c = c ^ d[i];
		for (var k = 0; k < 8; k++) {
			if (c & 0x80) c = ((c << 1) ^ 0x31) & 0xFF;
			else c = (c << 1) & 0xFF;
		}
	}
	return c;
}

function rnd(f) { return 0 + Math.floor(f + 0.5); }

function lim(x, hi) { return x < 0 ? 0 : (x > hi ? hi : x); }

function busy(chip) { return chip.t0 >= 0 && Time.GetTimeMs() - chip.t0 < chip.busy_ms; }

function wr(chip, b)
{
	var n = b.length;
	if (n == 0) return 1;                                       // an address probe
	var c = b[0];
	if (c == 0x71 && n == 1) return 1;
	if (c == 0xBE && n == 3 && b[1] == 0x08 && b[2] == 0x00) {
		chip.st = chip.st | 0x08;
		chip.cals = chip.cals + 1;
		return 1;
	}
	if (c == 0xAC && n == 3 && b[1] == 0x33 && b[2] == 0x00) {
		var h = lim(rnd(1.0 * chip.h * 1048576 / 100), 1048575);
		var t = lim(rnd((1.0 * chip.t + 50) * 1048576 / 200), 1048575);
		chip.raw_h = h;
		chip.raw_t = t;
		chip.d = [h >> 12, (h >> 4) & 0xFF, ((h & 0x0F) << 4) | (t >> 16), (t >> 8) & 0xFF, t & 0xFF];
		chip.t0 = Time.GetTimeMs();
		chip.meas = chip.meas + 1;
		return 1;
	}
	if (c == 0xBA && n == 1) {
		chip.t0 = -1;
		chip.resets = chip.resets + 1;
		return 1;
	}
	chip.bad = chip.bad + 1;
	return 0;
}

function rd(chip, n)
{
	var o = [chip.st | (busy(chip) ? 0x80 : 0)];
	for (var i = 0; i < 5; i++) o.push(chip.d[i]);
	var c = crc8(o, 6);
	if (chip.crc_bad && !busy(chip)) { c = c ^ 0xFF; chip.crc_bad = 0; }
	o.push(c);
	chip.last = o;
	var r = [];
	for (var j = 0; j < n; j++) r.push(j < 7 ? o[j] : 0xFF);
	return r;
}

function set(chip, name, v)
{
	if (name == "t") chip.t = 1.0 * v;
	else if (name == "h") chip.h = 1.0 * v;
	else if (name == "busy_ms") chip.busy_ms = v;
	else if (name == "crc_bad") chip.crc_bad = v;
	else if (name == "cal") { if (v) chip.st = chip.st | 0x08; else chip.st = chip.st & 0xF7; }
	return 1;
}

function state(chip)
{
	return {t: chip.t, h: chip.h, st: chip.st, busy: busy(chip) ? 1 : 0, raw_t: chip.raw_t, raw_h: chip.raw_h,
	        cals: chip.cals, meas: chip.meas, resets: chip.resets, bad: chip.bad, last: chip.last};
}
