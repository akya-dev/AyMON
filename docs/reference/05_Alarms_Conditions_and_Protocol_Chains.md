# Alarms, conditions and protocol chains

The functions on this page are written in XML, in a `*_fnc` chain, and run when the
attribute is written: alarms (`ALM`), conditions that skip part of a chain (`IF`), the
function blocks (`TMR`, `CALC`, `FILTER`, `CTRL`), and the `PRO` functions every protocol
shares — the ones that poll a block, cut it into points and send a write. Why a write runs
a chain is [02_Timers_and_Events](../02_Timers_and_Events.md); how the blocks are used is
[19_Function_Blocks](../19_Function_Blocks.md); the `<con>`/`<dev>`/`<bi>`/`<io>` tree is
[01_The_Element_Tree](../01_The_Element_Tree.md); the health bits and device alarms are
[12_Keeping_It_Running](../12_Keeping_It_Running.md).

* [How these functions run](#how-these-functions-run)
* [ALM: alarms](#alm-alarms)
* [IF: conditions](#if-conditions)
* [TMR: timers](#tmr-timers)
* [CALC: one value from many](#calc-one-value-from-many)
* [FILTER: filters](#filter-filters)
* [CTRL: controllers](#ctrl-controllers)
* [PRO: the protocol chain functions](#pro-the-protocol-chain-functions)
* [Functions that are gone](#functions-that-are-gone)

## How these functions run

A chain runs left to right **before** the value is stored. A function can let it go on,
stop it, or make it skip:

| What the function does | The rest of the chain | The value |
|---|---|---|
| goes on | runs | stored |
| stops it (`PRO.out`, `PRO.set`, `PRO.req`, a `TMR` whose output stays as it is, a held `FILTER.deb` …) | does not run | **not stored** |
| a failed `IF.*` | skipped until `IF.else` / `IF.end` | stored |

An alarm function does not write `sta` itself. It changes the level in the event
(`evt.stan`, which a script later in the chain can read); the engine writes `sta` when the
chain is over, and that write runs the element's `sta_fnc` — which is where `ALM.put`,
`ALM.up` and `ALM.tim` sit.

!!! warning "Before 4.4.2.703 a chain was at most 63 characters"
    Since 4.4.2.703 a chain may be as long as it needs (an 88-character `val_fnc` runs
    whole). Before it, `val_fnc`, `pro_fnc`, `sta_fnc` and `xdb_fnc` kept 63 characters:
    a longer list was cut, lost its closing `]`, and **nothing in it ran** — no error, no
    line. With an older engine put a long tail into one script function.

## ALM: alarms

An alarm is not an object. It is the level in the element's own `sta`, and how it is
handled:

| `sta` bits | Meaning |
|---|---|
| `0x000C` | level: `0x0004` WARNING, `0x0008` ALARM, `0x000C` EMERGENCY, `0` normal |
| `0x00C0` | handling: `0x0040` NEW (not acknowledged), `0x0080` SUP (suppressed), `0x00C0` INH (out of service) |

The value functions (`onlvl`, `onequ`, `onand`, `onin`) share these rules, measured on
`ALM.onlvl`:

* **Only a running value is judged.** With the run state WAITING (`0x0302`) nothing is
  raised; when `sta` goes back to `0x0303` nothing is judged either until the value next
  changes.
* **Only a change is judged.** Writing the same value again does nothing. The value in
  the file at start is not judged: `val="96"` with a limit of 90 starts as `0x0303`.
* **A rise sets NEW.** `0x0303` → `0x034B` for an alarm. A return to normal keeps NEW
  until someone acknowledges: `0x0343`.
* **To acknowledge**, write `sta` with NEW cleared: `sta &= ~0x0040` gives `0x030B`
  (engine 4.4.6.912 writes one `(doc/88)` WARN line where this runs, because `~` is 64 bits
  wide now; the result is the same). A later change at the same level leaves it
  acknowledged; a new level sets NEW again.
  An acknowledged alarm that clears goes straight to `0x0303`.
* **Writing `0x0303`** clears the level of a value alarm until the value next changes:
  `0x034F` → `0x0303`, then 97 → `0x034F` again. (The health bits of `<xdb>`, `<con>` and
  `<thr>` behave differently: [12_Keeping_It_Running](../12_Keeping_It_Running.md).)
* **SUP** (`0x0080`) shows the level and does not announce it, **INH** (`0x00C0`) holds it at 0
  whatever the value: [below](#alm-alarms), *Suppressing an alarm*.

Every change of the level writes one `WARN` line and, when the document has an
`alm_adr`, one record:

```
ALM.onlhi: id('LVL')/@val ! 'alm_onlhi_alm' -> sta = 0x034B
```

```
{"tim":1794389499975,"uid":111263334298192,"src":"S01","knd":"alm","doc":"XDB","rid":"LVL",
 "atr":"val","valp":"85","valn":"90","stap":839,"stan":843,"fnc":"onlhi","valr":"90",
 "pri":0,"desc":"tank level"}
```

`fnc` is the function (`onlhi` above the high limits, `onllo` below the low ones, `onlvl`
for a return to normal, `onequ`, `onand`, `onin`, `onsta`, `devsta_<why>`, the name
given to `ALM.send`, `sup_<why>` for a suppression, `bacnet_<state>` for an alarm a
[BACnet device](09_Connection_and_Protocol_Types.md#probacnet) found itself), `valr` the
limit that decided, `pri` the element's `<atr>_alm_pri`, `desc` its `desc`, `stap`/`stan` the `sta` before and after as numbers. Where the record goes —
a history table, the journal, another node — is
[11_Records_and_Saving](../11_Records_and_Saving.md). Without `alm_adr` the level is set
and logged all the same.

**A delay.** Two attributes on the element (not per attribute) hold a change back:

| Attribute | Unit | Effect |
|---|---|---|
| `alm_dly_set` | s | a rise is applied this long after the crossing, if the value is still beyond the limit then |
| `alm_dly_rst` | s | a return to normal is applied this long after |

Measured with `alm_dly_set="2" alm_dly_rst="1"`: a write of 91 left `sta` at `0x0303` for 2 s,
then `0x034B`, and the record's `tim` was the moment of the crossing. A value back
below the limit within the 2 s recorded nothing at all. The engine also keeps `alm_tim`
(ms) on the element: the time of the last change. A write made in `xdb_start`, before the
document runs, is applied at once.

A delay looks at the time. For a value that wanders around a limit use the deadband of
[ALM.onlvl](#almonlvl), `<atr>_alm_dbd`, which looks at the value; the two work together.

**Suppressing an alarm.** Two ways to silence one, both bits of `sta` (engine 4.4.6.993; before it the
next alarm removed SUP):

| | SUP, `0x0080` | INH, `0x00C0` |
|---|---|---|
| for | an alarm that is known: the operator puts it aside for a while, or its cause is elsewhere | a point under maintenance, whose value means nothing |
| the level | found, shown and recorded: `0x0383` → `0x038B` at 35 with a limit of 30 | none: `0x03C3` stays |
| NEW | never set | — |
| when it ends and the value is still beyond the limit | `0x034B`: NEW, also when it had been acknowledged before | `0x034B`: found again |

The bits stay until somebody takes them away; the engine keeps no time for them. `ALM.put` goes on
following the level under SUP, so an interlock is not switched off by silencing its alarm. All alarm
functions keep to this; a roll-up node ([ALM.sum](#almsum)) has its own rule for NEW.

Set and end it with a masked write, which leaves the rest of `sta` alone, and give the reason in
`alm_sup`, on the element or its class:

```js
evt.SetValue("id('S1')/@alm_sup", "shl");             // the reason first
evt.MskValue("id('S1')/@sta", 0x0080, 0xFF3F);        // SUP on;  0x00C0 = INH
evt.MskValue("id('S1')/@sta", 0, 0xFF3F);             // off: sta first,
evt.SetValue("id('S1')/@alm_sup", "");                // then the reason
```

Every write that sets, changes or ends SUP or INH on a `<var>`, `<io>` or `<dev>` is a `WARN` line and,
with an `alm_adr`, a record:

| Field | Holds |
|---|---|
| `fnc` | `sup_` and the text of `alm_sup`: `sup_shl` shelved, `sup_dsn` by design, `sup_oos` out of service (any text up to 7 characters is taken). Without a reason `sup_on` (SUP) or `sup_inh` (INH). `sup_end` when it is over |
| `valr` | the reason, or `on` / `inh` |
| `stap`, `stan` | `sta` before and after |
| `rol` | the number of the role that wrote it; only these records have it |

```
{.., "knd":"alm","rid":"S1","atr":"sta","valp":"0x0303","valn":"0x0383","stap":771,"stan":899,
 "fnc":"sup_shl","valr":"shl","pri":0,"desc":"","rol":9}
```

* **It is not an alarm.** A program that lists the active alarms from `alm_adr` has to leave the `sup_`
  records out.
* What the file holds at the start (`sta="0x03C3"`) makes no record, and neither does a spare or a hub.
* **Acknowledge only what is NEW**: `(sta & 0x00C0) == 0x0040`. Clearing `0x0040` on a point that is
  INH leaves `0x0080`: out of service has become suppressed (measured: `0x03C3` → `0x038B`).

### ALM.onlvl

**In:** `val_fnc` (any `<atr>_fnc`). **Reads:** `<atr>_alm_onlhi_wrn`, `_onlhi_alm`,
`_onlhi_emr`, `<atr>_alm_onllo_wrn`, `_onllo_alm`, `_onllo_emr`, `<atr>_alm_dbd`, `<atr>_alm_pri`,
`alm_dly_set`, `alm_dly_rst`. **Changes:** the level in `sta`.

Six limits, any of them left out. A high limit is reached **at or above** it, a low limit
**at or below** it; EMERGENCY is tested first, then ALARM, then WARNING. The chain goes on.

```xml
<var id="LVL" desc="tank level" val="50" val_typ="0x1308" sta="0x0303" sta_typ="0x1142"
     val_fnc="[ALM.onlvl]"
     val_alm_onlhi_wrn="80" val_alm_onlhi_alm="90" val_alm_onlhi_emr="95"
     val_alm_onllo_wrn="20" val_alm_onllo_alm="10" val_alm_onllo_emr="5"/>
```

| Written | `sta` | Record `fnc` |
|---|---|---|
| 80 | `0x0347` | `onlhi` (`valr` 80) |
| 85 | `0x0347` | — (same level) |
| 90 | `0x034B` | `onlhi` |
| 95 | `0x034F` | `onlhi` |
| 92 | `0x034B` | `onlhi` (`valr` 90) |
| 50 | `0x0343` | `onlvl` (cleared, NEW kept) |
| 20 / 10 / 5 | `0x0347` / `0x034B` / `0x034F` | `onllo` |
| `NaN` | `0x034F` | `onlhi`: NaN is above every high limit |
| `Infinity` / `-Infinity` | `0x034F` | `onlhi` / `onllo` |

**The deadband**, `<atr>_alm_dbd` (engine 4.4.6.993), in the value's own unit: a level that was reached
is kept until the value is that far back inside its limit. A rise is judged at the limit, as ever.

```xml
<var id="T1" val="0" val_typ="0x1308" val_fnc="[ALM.onlvl]" sta="0x0303" sta_typ="0x1142"
     val_alm_onlhi_wrn="20" val_alm_onlhi_alm="30" val_alm_dbd="2"/>
```

| Written | `sta` | Why |
|---|---|---|
| 30 | `0x034B` | the limit is reached |
| 28 | `0x034B` | not below 30 − 2 |
| 27.9 | `0x0347` | ALARM is over; the WARNING limit has a band of its own |
| 18 | `0x0347` | not below 20 − 2 |
| 17.9 | `0x0343` | cleared, NEW kept |

Low limits are the mirror image: an alarm at 10 with a deadband of 1 still stands at 11 and ends at
11.1. Absent, 0 or negative is no deadband. Keep it well below the gap between the high and the low
limits: when high − deadband is not above low + deadband, no value is left at which the alarm ends.

The limits compare as the **value** compares: a text value (`val_typ="0x1401"`) is
compared as text, so `"100"` is below `"90"` and raises nothing. Give a value that is a
number a number type. Used in [PRJEDU_modbus](../../examples/protocols/PRJEDU_modbus/) and
[PRJEDU_records](../../examples/data/PRJEDU_records/).

### ALM.onequ

**In:** `val_fnc`. **Reads:** `<atr>_alm_onequ_wrn`, `_alm`, `_emr`. **Changes:** the level.

The level of the first of EMERGENCY, ALARM, WARNING whose value equals the value written.
Numbers and text both work.

```xml
<var id="MODE" val="0" val_typ="0x1104" sta="0x0303" sta_typ="0x1142" val_fnc="[ALM.onequ]"
     val_alm_onequ_alm="3" val_alm_onequ_wrn="2"/>
<var id="STATE" val="OK" val_typ="0x1401" sta="0x0303" sta_typ="0x1142" val_fnc="[ALM.onequ]"
     val_alm_onequ_emr="FAULT"/>
```

`MODE` 2 → `0x0347`, 3 → `0x034B`, 4 → `0x0343`. `STATE` `"FAULT"` → `0x034F`, `"OK"` → `0x0343`.

### ALM.onand

**In:** `val_fnc`. **Reads:** `<atr>_alm_onand_wrn`, `_alm`, `_emr`, `_wai` — each a bit
mask **with a number type** (`_typ`). **Changes:** the level, and the run state.

A level is raised when the value AND its mask is not 0. `_wai` is different: a match puts
the element into WAITING.

```xml
<var id="FLAGS" val="0" val_typ="0x1104" sta="0x0303" sta_typ="0x1142" val_fnc="[ALM.onand]"
     val_alm_onand_alm="0x0004" val_alm_onand_alm_typ="0x0144"
     val_alm_onand_wrn="1"      val_alm_onand_wrn_typ="0x0104"/>
```

1 → `0x0347`, 5 → `0x034B`. Two traps, both measured: a mask with no `_typ` is text, and
text AND a number is never true — `val_alm_onand_alm="0x0004"` alone raises nothing,
ever. And `_wai`: 0x80 against `_wai="0x0080"` gave `0x0342`, and from then on nothing,
because WAITING is not judged; only a write of `sta` brings it back.

### ALM.onin

**In:** `val_fnc`. **Reads:** `<atr>_alm_onin_wrn`, `_alm`, `_emr`: a list of integers in
brackets, `"[3,5,7]"`. **Changes:** the level.

```xml
<var id="LINK" val="1" val_typ="0x1104" sta="0x0303" sta_typ="0x1142" val_fnc="[ALM.onin]"
     val_alm_onin_alm="[0]"/>
```

The usual use: a 1/0 point that is an alarm at 0 ([PRJPER_tello](../../examples/hobby/PRJPER_tello/)).
Measured with `_alm="[3,5,7]" _wrn="[1]"`: 1 → `0x0347`, 5 → `0x034B`, 4 → `0x0343`.
Only whole numbers.

### ALM.onsta

**In:** `sta_fnc`. **Reads:** `sta_alm_onsta_wrn`, `_alm`, `_emr` — a `sta` value whose run
nibble is compared. **Changes:** the level.

Raises the level when the run state equals the one named:

```xml
<var id="PUMP" val="0" sta="0x0303" sta_typ="0x142" sta_fnc="[ALM.onsta]" sta_alm_onsta_alm="0x0002"/>
```

`sta` 0x0302 → `0x034A`, 0x0303 → `0x0343`. An element that passes through WAITING while
the document starts records that alarm and its clear at start.

### ALM.put

**In:** `sta_fnc`. **Reads:** `sta_alm_put_cfg`, `sta_alm_put_<state>`,
`sta_alm_put_lnk_<state>`, `sta_alm_put_lnk` — always these `sta_` names. **Changes:** the
addresses named.

When the level (or the run state) changes, writes the value given for the new state to an
address: the state's own `_lnk_<state>`, else the common `_lnk`.

| `sta_alm_put_cfg` bit | State | | bit | State |
|---|---|---|---|---|
| `0x80` | emergency (`emr`) | | `0x08` | running (`run`) |
| `0x40` | alarm (`alm`) | | `0x04` | waiting (`wai`) |
| `0x20` | warning (`wrn`) | | `0x02` | stopped (`man`) |
| `0x10` | normal (`nrm`) | | `0x01` | off (`dis`) |

```xml
<var id="TANK" val="50" val_typ="0x1308" sta="0x0303" sta_typ="0x1142" val_fnc="[ALM.onlvl]"
     val_alm_onlhi_alm="90" val_alm_onlhi_wrn="80"
     sta_fnc="[ALM.put]" sta_alm_put_cfg="0x0070" sta_alm_put_alm="2" sta_alm_put_wrn="1" sta_alm_put_nrm="0"
     sta_alm_put_lnk="id('LAMP')/@val" sta_alm_put_lnk_alm="id('HORN')/@val"/>
```

85 → `LAMP.val` 1; 91 → `HORN.val` 2 (its own link); 50 → `LAMP.val` 0.

### ALM.up

**In:** `sta_fnc`, behind the functions that change `sta`. **Reads:** `sta_up`, the parents:
one address, or several separated by commas. **Changes:** the parents, through their
[ALM.sum](#almsum); `sta_up_err`.

Reports the element's level, NEW, run state and INH to its parents: at the document's start and
whenever one of them changes. Without `sta_up` the parent is the XML element around, when
that one has `sum_fnc="[ALM.sum]"`.

```xml
<var id="ROOM" sum_typ="0x1401" sum_fnc="[ALM.sum]" sta="0x0303" sta_typ="0x1142" sta_fnc="[ALM.up]"/>
<var id="T1" val="20" val_typ="0x1308" sta="0x0303" sta_typ="0x1142" val_fnc="[ALM.onlvl]"
     val_alm_onlhi_wrn="28" val_alm_onlhi_alm="35" sta_fnc="[ALM.up]" sta_up="id('ROOM')"/>
<var id="T2" val="20" val_typ="0x1308" sta="0x0303" sta_typ="0x1142" val_fnc="[ALM.onlvl]"
     val_alm_onlhi_wrn="28" val_alm_onlhi_alm="35" sta_fnc="[ALM.up]" sta_up="id('ROOM')"/>
```

| Written | `ROOM` `sta` | `sum_wrn` | `sum_alm` | `sum_new` |
|---|---|---|---|---|
| `T1.val` 30 | `0x0347` | 1 | 0 | 1 |
| `T2.val` 40 | `0x034B` | 1 | 1 | 2 |
| `ROOM.sta` `0x030B`: acknowledged | `0x030B` | 1 | 1 | 0 (`T1` `0x0307`, `T2` `0x030B`) |
| both 20 | `0x0303` | 0 | 0 | 0 |

A parent may be in another document, `doc('SITE/S01')/id('ALL')`. A report that document did
not take, because it starts later, is sent again by itself. An element with no `sta_up` and
no parent that counts writes one line:

```
ALM.up: id('LONE')/@sta: no sta_up, and the parent element does not count (no sum_fnc="[ALM.sum]") -- not reported
```

### ALM.sum

**In:** the `sum_fnc` of a node, with `sum_typ="0x1401"`. **Reads:** what [ALM.up](#almup)
of its children reports. **Changes:** the counts, and the level in `sta`.

| Field | Signals below the node, at any depth |
|---|---|
| `sum_n` | all of them |
| `sum_wrn`, `sum_alm`, `sum_emr` | at that level |
| `sum_new` | not acknowledged |
| `sum_off` | not running: DISABLED, STOPPED or WAITING, such as a point whose device does not answer |
| `sum_inh` | inhibited; they count here and in `sum_n` only |
| `sum_last` | the address of the one that raised last: `doc('APP/S00')/id('T2')` |

`sta` takes the highest level below. With `sta_fnc="[ALM.up]"` the node reports on to its own
parent. A node writes no alarm record: the signals write theirs.

**Acknowledging.** Clearing NEW on a node clears it on every signal below, in other documents
too; `sum_ack="0"` keeps that from the signals.

**Maintenance.** With INH set (`sta | 0x00C0`) a node goes on counting, and its parents see its
signals as `sum_inh`. `sta & 0xFF3F` ends that and clears the node's own NEW too, and an
acknowledgement from above does not pass a node that has none: a signal raised during the
maintenance is acknowledged on the signal.

### ALM.tim

**In:** `sta_fnc`, or after an alarm function in `val_fnc`. **Reads:** the level change.
**Changes:** `<atr>_alm_tim`.

On a rise of the level (not on a fall) writes the time in ms since 1970:
`sta_alm_tim` in `sta_fnc`, `val_alm_tim` in `[ALM.onlvl,ALM.tim]`. Measured both:
`1794389499998`; unchanged when the alarm cleared.

### ALM.timstr

As `ALM.tim`, into `<atr>_alm_tim_str`, as local time text with its offset:
`2026-11-11T02:31:39-0700`.

### ALM.devsta

**In:** a `<dev>`'s `sta_fnc` — in a plain document `PRO.sta` runs it for every device by
itself. **Reads:** the device's `sta`, its blocks' `sta`, its `<con>`. **Changes:** the
device's level and run state.

ALARM when no block communicates or the device stopped answering, WARNING when some do and
some do not. The record's `fnc` names why (`devsta_nbi`, `_pbi`, `_emp`, `_dwn`, `_con`,
`_stp`, `_nrm`) and `why` says it in words; the table and what is *not* an alarm are in
[12_Keeping_It_Running](../12_Keeping_It_Running.md#why-a-device-is-in-alarm). Measured:

```
"fnc":"devsta_nbi","why":"none of 1 blocks communicating, waiting: "
"fnc":"devsta_pbi","why":"1 of 3 blocks not communicating: BLKW"
```

**A device that answers nothing** is in WARNING while its blocks fall one after another and in ALARM,
`devsta_nbi`, when the last one has. Every failed poll looks at the device again until it is in ALARM,
and a slow block is asked at its own firing, so with a block of 30 s the ALARM may come that much later
than the WARNING. Before engine 4.4.6.993 such a device could stay in WARNING (`devsta_pbi`) for good:
whoever sends messages for ALARM only never heard of it.

The second record above is a trap: `BLKW` was a block of write points with no timer. A block that
is never polled stays WAITING after its device starts, and the device reads WARNING for
ever. Put write points under a polled block. Name `ALM.devsta` yourself only in an edge or
hub document (`sta_fnc="[IF.edge,PRO.sta,IF.hub,ALM.devsta]"`); there `PRO.sta` does not.

### ALM.xdbsta

**In:** the `sta_fnc` of an `<xdb>`, in an edge or hub document; a plain document runs it by
itself. **Reads:** the health bits. **Changes:** nothing — it only records.

Records every change of the health level of the document as `xdbsta_<why>`. Measured
(a licence for another project wrote a PANIC line at start):

```
"rid":"XDB","atr":"sta","fnc":"xdbsta_pnc","valr":"0x004C","why":"log PANIC +1"
```

### ALM.consta

The same for a `<con>`: `consta_<why>` (`consta_lnk`, `consta_wdt` …). See
[12_Keeping_It_Running](../12_Keeping_It_Running.md).

### ALM.thrsta

The same for a `<thr>`. Measured with `thr_alm_wdt="0,1,60"` and a callback that slept
2.5 s:

```
"rid":"TH_SLOW","atr":"sta","fnc":"thrsta_wdt","valr":"0x0048","why":"worker 0 running one node for 1 s"
```

### ALM.send

`ALM.send(evt, stan, fnc, valr)` → result code

Raises or clears an alarm from a script function in a chain: the level of `stan` goes into
the element's `sta` when the chain ends (NEW set when it is not 0), with the `WARN` line and
the record `fnc` names.

| Argument | Meaning |
|---|---|
| `evt` | the chain's event; the alarm is on its element and attribute |
| `stan` | a `sta` value; only its level bits are used: `0x0308` = ALARM, `0x0300` = normal |
| `fnc` | the record's `fnc` |
| `valr` | the record's `valr` |

Returns `0x00000000` when the record was written, `0x80000002` when the document has no
`alm_adr` (the level is set anyway), `0x80000008` with other than four arguments.

```js
function check(evt)           // val_fnc="[main.check]"
{
    var r = ALM.send(evt, 0x0308, "custom", 42);
    evt.Log(4, "" + r + " " + evt.stan);    // 0x00000000 0x034B
    return 0;
}
```

After the call `evt.stan` already shows the new level, as it does after any alarm
function in the chain.

## IF: conditions

An `IF.*` function compares the value being written with an attribute. When it fails,
every following function of the chain is **skipped** until `IF.else` or `IF.end`; the
value itself is still stored. Measured with `[IF.grt,ATR.rou]` and `val_if_grt="10"`:
5.555 stored as 5.555, 15.555 as 15.6.

| Pattern | Means |
|---|---|
| `[IF.x,A,IF.end,B]` | A if x; B always |
| `[IF.x,A,IF.else,B,IF.end,C]` | A if x, else B; C always |
| `[IF.x,IF.y,A,IF.else,B,IF.end,IF.end,C]` | A if x **and** y, else B; C always |

Several `IF` in a row are an AND, and `IF.else` is the else of the whole row. **Close a row
with one `IF.end` for each `IF` in it.** One `IF.end` is not always enough, because an `IF`
that is skipped is not counted: measured on `[IF.grt,IF.les,main.a,IF.end,main.b]` with
limits 10 and 20, `main.b` ran for 5 and 15 and **not for 25**. With two `IF.end` it ran for
all three. `IF.else` with no `IF` before it does nothing and both sides run.

The limit is `<atr>_if_<name>`: `val_if_grt` in a `val_fnc`, `sta_if_and` in a `sta_fnc`.
No limit is 0. Every comparison is skipped while the element's run state is DISABLED.

Measured, each with `[IF.x,main.hit]`:

| Function | Limit | Written → `main.hit` ran |
|---|---|---|
| `IF.grt` | 10 | 5 no · 10 no · 15 yes |
| `IF.gre` | 10 | 5 no · 10 yes · 15 yes |
| `IF.les` | 10 | 5 yes · 10 no |
| `IF.lse` | 10 | 10 yes · 15 no |
| `IF.equ` | 10 | 10 yes, and 10 again yes |
| `IF.equ` | `ON` | `"ON"` yes · `"on"` no |
| `IF.grt` | none | 0 no · 1 yes |
| `IF.set` | — | 0→1 yes · 1→1 no · 1→2 no · 0→2 yes; text `""`→`"x"` yes, `"x"`→`"y"` no |
| `IF.rst` | — | 1→0 yes · 0→0 no · 2→0 yes |
| `IF.chg` | — | 0→1 yes · 1→1 no |
| `IF.and` | 2 | 4 yes · 2 yes · 0 no |
| `IF.nand` | 2 | 4 no · 2 no · 0 yes |
| `IF.in` | `[2,4,6]` | 2 yes · 3 no |

### IF.equ

**In:** any `<atr>_fnc`. **Reads:** `<atr>_if_equ`. Goes on when the value equals it — on
every such write, not only a change (add `IF.chg` for that).

### IF.neq

**Reads:** `<atr>_if_neq`. Goes on when the value differs from it. `val_if_neq="5"`
`val_fnc="[IF.neq,main.f]"`: writes of 3, 5, 6 ran `main.f` for 3 and 6.

Before 4.4.2.703 the name was not registered: a chain with it wrote `function 'IF.neq'
not found` and skipped it; use `[IF.equ,IF.else,..]` there.

### IF.grt

**Reads:** `<atr>_if_grt`. Goes on when the value is above it.

### IF.gre

**Reads:** `<atr>_if_gre`. Goes on when the value is at or above it.

### IF.les

**Reads:** `<atr>_if_les`. Goes on when the value is below it.

### IF.lse

**Reads:** `<atr>_if_lse`. Goes on when the value is at or below it.

### IF.set

**Reads:** the previous value. Goes on only when the value goes **from 0** to something
else (for text: from empty to not empty).

### IF.rst

Goes on only when the value goes from something else **to 0** (text: to empty).

### IF.chg

Goes on when the value differs from the stored one. The usual guard before history or a
script: `[ATR.rou,ALM.onlvl,IF.chg,HIS.val]` ([PRJEDU_records](../../examples/data/PRJEDU_records/)).

### IF.and

**Reads:** `<atr>_if_and`. Goes on when **both** the value and the limit are not 0. It is a
logical AND, **not a bit test**: 4 with a limit of 2 goes on. To act on one bit, address the
bit itself (`pro_adr="2.1"`, [PRO.inp](#proinp)) or test it in a script.

### IF.nand

**Reads:** `<atr>_if_nand`. The opposite: goes on when the value (or the limit) is 0.

### IF.in

**Reads:** `<atr>_if_in`, a list of whole numbers in brackets: `"[2,4,6]"`.

### IF.else

Turns the current answer round: what was skipped runs, what ran is skipped. Inside a role
section (`IF.edge` …) it turns the **section** round instead — do not mix the two.

### IF.end

Ends one `IF`. When every `IF` of the row is ended, the chain runs again whatever the
answer was. It does not end a role section.

### IF.alone

**Role marks** say which kind of document runs the part of the chain after them. The kind
is the role class in the document's `sta` ([10_Two_Engines](../10_Two_Engines.md)): plain,
edge (`<doc sta="0x4300">`) or hub (`<doc sta="0x8300">`). A section lasts until the next
mark; `IF.end` does not close it, `IF.any` does.

`IF.alone`: what follows runs in a plain document.

### IF.edge

What follows runs in an edge document.

### IF.hub

What follows runs in a hub document.

### IF.any

What follows runs in every kind.

**An unmarked chain does not run in a hub document**, with one `WARN` line the first time:
`HUB -- unmarked chain skipped ('[ELM.sta]'); write IF.hub / IF.any to run it at the centre`.
Measured with the same elements in three documents:

| Chain | plain | edge | hub |
|---|---|---|---|
| `[main.a]` | a | a | — |
| `[ATR.rou]` (1.23456) | 1.2 | 1.2 | 1.23456 |
| `[IF.any,ATR.rou]` | 1.2 | 1.2 | 1.2 |
| `[IF.alone,main.a,IF.edge,main.b,IF.hub,main.c,IF.any,main.d]` | a d | b d | c d |
| `[IF.edge,main.a,IF.else,main.b]` | b | a | b |
| `[IF.edge,main.a,IF.end,main.b]` | — | a b | — |

A chain that must run on both sides starts with `IF.any`.

## TMR: timers

From release 4.4.5.889. The attribute **is** the timer: what is written to it is the input
(the number 0 and an empty text are off, anything else is on), what it stores is the output, 1
or 0. The functions behind the block run only when the output changes, also when the time runs
out and nothing was written. The times are in ms. A running timer does not survive a restart,
and an update is no input (*skips updates*:
[three traps](04_Attribute_and_Element_Functions.md#three-traps-that-silence-a-function)).

**One timer per attribute.** A second one in the chain shares the time and the state of the
first and does nothing: measured on `[TMR.ton,TMR.tp]`. Hand the output on to another element
with `XDB.put` and let that one pulse.

```xml
<var id="FAN" val="0" val_typ="0x1104" val_fnc="[TMR.tof,main.hit]" val_tmr_ms="500" sta="0x0303" sta_typ="0x142"/>
```

Measured with 500 ms, and 200 / 300 ms for the blinker:

| Input | `TMR.ton` | `TMR.tof` | `TMR.tp` | `TMR.blk` |
|---|---|---|---|---|
| 1 from 0 to 0.2 s | stays 0 | 1 until 0.7 s | 1 until 0.5 s | 1 until 0.2 s |
| 1 from 1 to 1.8 s | 1 from 1.5 to 1.8 s | 1 from 1 to 2.3 s | 1 from 1 to 1.5 s | 1 from 1 to 1.2 and 1.5 to 1.7 s |

### TMR.ton

On-delay. **Reads:** `<atr>_tmr_ms`. The output is 1 once the input has been on for that
long, and 0 as soon as it is off.

### TMR.tof

Off-delay. **Reads:** `<atr>_tmr_ms`. The output is 1 while the input is on and for that long
after. The input coming back within the time keeps it at 1.

### TMR.tp

A pulse. **Reads:** `<atr>_tmr_ms`. The output is 1 for that long after the input went on,
whatever the input does meanwhile.

### TMR.blk

A blinker. **Reads:** `<atr>_blk_on`, `<atr>_blk_off` (the same as `_blk_on` when absent).
While the input is on, the output is 1 and 0 in turn, beginning with 1.

## CALC: one value from many

From release 4.4.5.889.

**In:** the `evt_fnc` of a timer, or a value's chain. **Changes:** the field named in
`<atr>_calc`, or the value in the chain; `<atr>_calc_err`.

| Field | Meaning |
|---|---|
| `<atr>_calc_in` | the inputs in order, separated by commas, 32 at most |
| `<atr>_calc` | the attribute of this element that takes the result; its own chain runs |
| `<atr>_calc_err` | the last problem, empty while it computes |

An input is an address, a number, or `.` for the value the chain has reached. `{=...}`
[variables](04_Attribute_and_Element_Functions.md#xdb-functions-on-an-address) in it are
replaced first. A timer needs `<atr>_calc`: `evt_calc="val"`. In a value's chain the result
replaces the value when it is absent.

```xml
<var id="T_AVG" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="1" evt_dly="0" evt_syn="0"
     evt_fnc="[CALC.avg]" evt_calc_in="id('T1')/@val, id('T2')/@val" evt_calc="val" val="0" val_typ="0x0308"/>
<var id="FORCED" sta="0x0303" sta_typ="0x142" val="0" val_typ="0x1308" val_fnc="[CALC.max]" val_calc_in=". , 20"/>
```

`FORCED`: 5 written stores 20, 50 stores 50. With `T1` 20 and `T2` 23, in this order:

| | Result | | | Result |
|---|---|---|---|---|
| `CALC.sum` | 43 | | `CALC.sub` | −3 |
| `CALC.avg` | 21.5 | | `CALC.mul` | 460 |
| `CALC.min` | 20 | | `CALC.div` | 0.869565217391304 |
| `CALC.max` | 23 | | | |

**Every input must be a number**, or a text that is one. If one is not, or cannot be read,
nothing is written, and in a value's chain the value is not stored. One `WARN` line says so,
and one when it works again:

```
CALC.avg: id('T_AVG')/@evt: input 2 'id('NOBODY')/@val' cannot be read -- nothing written
CALC.avg: id('T_AVG')/@evt computes again
```

An address that finds several elements gives the first one's value. For a whole list write an
address function as the input: `sum(id('METERS')/item/@kw)`
([address functions](03_Events_Documents_and_Addresses.md#address-functions)).

### CALC.sum

The sum of the inputs.

### CALC.avg

Their mean.

### CALC.min

The smallest.

### CALC.max

The largest.

### CALC.sub

The first minus all the others.

### CALC.mul

The product.

### CALC.div

The first divided by all the others. A divisor 0 gives 0.

### CALC.and

1 when every input is not 0, else 0. The logic is per value, not per bit
([ATR.and](04_Attribute_and_Element_Functions.md#atrand) is per bit).

### CALC.or

1 when an input is not 0.

### CALC.xor

1 when an odd number of inputs is not 0.

## FILTER: filters

From release 4.4.5.889; an older engine has [other ones](#functions-that-are-gone).

**In:** a value's chain. A write is a sample; the attribute stores the filtered value and the
functions behind the filter see it. An update is no sample. What a filter remembers is kept in
attributes of the element (`<atr>_flt_lpf`, `<atr>_flt_win` ..). `FILTER.avg` and `FILTER.med`
share `<atr>_flt_win`: only one of the two in a chain. A sample that is no number, in a text
attribute, is not stored: one `WARN` line and `<atr>_flt_err` say so.

### FILTER.lpf

A first-order low-pass: new = old + weight × (sample − old). **Reads:** `<atr>_flt_lpf_k`, the
weight (0 to 1), or `<atr>_flt_lpf_ms`, a time constant in ms, from which the weight follows for
the time since the last sample. With neither the value passes as it is.

```xml
<var id="P1" val="0" val_typ="0x1308" val_fnc="[FILTER.lpf]" val_flt_lpf_k="0.5" sta="0x0303" sta_typ="0x142"/>
```

10, 20, 20, 20 written → 10, 15, 17.5, 18.75: the first sample is taken as it is. With
`val_flt_lpf_ms="1000"` a step from 0 to 100, written every 100 ms, reached 63 after 1 s, 86
after 2 s and 95 after 3 s.

### FILTER.avg

The mean of the last `<atr>_flt_avg_n` samples, 1 to 32. With 3: 10, 20, 30, 40 → 10, 15,
20, 30.

### FILTER.med

The median of the last `<atr>_flt_med_n` samples, 1 to 32; of an even number the mean of the
two in the middle. With 3: 10, 11, 99, 12, 13 → 10, 10.5, 11, 12, 13. The spike never shows.

### FILTER.deb

**Reads:** `<atr>_flt_deb_on`, `<atr>_flt_deb_off`, counts of writes. A change from 0 is
stored at its `_on`-th write in a row, a change to 0 at its `_off`-th. A write of the stored
value in between starts the count again; any other change passes at once.

```xml
<var id="DOOR" val="0" val_typ="0x1104" val_fnc="[FILTER.deb,main.hit]" val_flt_deb_on="3" val_flt_deb_off="2"
     sta="0x0303" sta_typ="0x142"/>
```

1, 1, 0, 1, 1, 1, 0, 0 written: 1 is stored at the sixth, 0 at the eighth. For a contact read
at every poll.

### FILTER.rpt

**Reads:** `<atr>_flt_rpt_ms`. A change always passes. The same value written again passes once
per that many ms; the other repeats stop the chain.

## CTRL: controllers

From release 4.4.5.889.

**In:** the `evt_fnc` of a timer; one step per period. The measurement and the set point are
an address or a number. Something that cannot be read **holds the output**, and one `WARN` line
and the `_err` field say what:

```
CTRL.onoff: id('HEAT')/@evt: evt_onoff_sp 'id('NOBODY')/@val' cannot be read -- the output is held
CTRL.onoff: id('HEAT')/@evt computes again
```

### CTRL.onoff

An on / off controller, a thermostat.

| Field | Meaning |
|---|---|
| `<atr>_onoff` | **required**: the attribute of this element that holds the state, `0` off, `1` heating, `2` cooling |
| `<atr>_onoff_pv`, `<atr>_onoff_sp` | the measurement, the set point |
| `<atr>_onoff_his` | the band, 0 when absent |
| `<atr>_onoff_mod` | `heat` (the default), `cool` or `mix` |
| `<atr>_onoff_heat`, `<atr>_onoff_cool` | addresses that get 1 while the state is 1, or 2, and 0 otherwise |
| `<atr>_onoff_man` | `1`: manual. Nothing is computed; write the state yourself, the outputs follow |
| `<atr>_onoff_err` | the last problem |

```xml
<var id="HEAT" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="5" evt_dly="0" evt_syn="0"
     evt_fnc="[CTRL.onoff]" evt_onoff="out" evt_onoff_pv="id('TEMP')/@val" evt_onoff_sp="21"
     evt_onoff_his="0.5" evt_onoff_mod="heat" evt_onoff_heat="id('RELAY')/@pro" out="0" out_typ="0x0101"/>
```

| `_mod` | Comes on | Goes off | Measured, set point 21, band 0.5 |
|---|---|---|---|
| `heat` | at or below set point − band | above the set point | on at 20.5, still on at 21, off at 21.05 |
| `cool` | at or above set point + band | below the set point | on at 21.5, still on at 21, off at 20.95 |
| `mix` | both | each at the set point | as the two above |

An output is written only when it holds something else, so one that was changed by hand is set
again at the next step.

### CTRL.pid

| Field | Meaning |
|---|---|
| `<atr>_pid` | **required**: the attribute of this element that takes the output; its own chain runs |
| `<atr>_pid_pv`, `<atr>_pid_sp` | the measurement, the set point |
| `<atr>_pid_kp`, `_ki`, `_kd` | the gains, 0 when absent; `ki` per second, `kd` in seconds |
| `<atr>_pid_min`, `_max` | the limits of the output. The integral does not grow beyond them |
| `<atr>_pid_rev` | `1`: the output rises when the measurement is above the set point |
| `<atr>_pid_man` | `1`: manual. The output attribute is yours to write; the integral follows it, so that automatic goes on from there |
| `<atr>_pid_dt` | the period in seconds, `evt_per` when absent |
| `<atr>_pid_i` | the integral part of the output, written at every step. Given in the file it is the starting output |
| `<atr>_pid_err` | the last problem |

Every period, with e = set point − measurement (`_rev`: the other way round):

```
P    =  kp * e
I    =  I + ki * e * dt
D    = -kd * (measurement - the one before) / dt
out  =  P + I + D, kept between min and max
```

Measured with kp 3, ki 1, a period of 0.5 s, 10 against 12: 7, 8, 9 .. With kd 1 alone a
measurement going from 10 to 12 gave −4 for one step; a new set point gives no D.

```xml
<var id="PID" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="0.5" evt_dly="0" evt_syn="0"
     evt_fnc="[CTRL.pid]" evt_pid="val" evt_pid_pv="id('TEMP')/@val" evt_pid_sp="60"
     evt_pid_kp="4" evt_pid_ki="0.05" evt_pid_min="0" evt_pid_max="100"
     val="0" val_typ="0x1308" val_fnc="[XDB.put]" val_xdb_put_lnk="id('VALVE')/@pro"/>
```

## PRO: the protocol chain functions

These are the same for every protocol; what a protocol adds is in
[09_Connection_and_Protocol_Types](09_Connection_and_Protocol_Types.md#promodbus). Where
each one goes:

| Element | Attribute | Chain |
|---|---|---|
| `<con>`, `<dev>`, `<bi>`, `<io>` | `sta_fnc` | `[PRO.sta]` (the engine runs it when `sta_fnc` is absent) |
| `<bi>` | `evt_fnc` | `[PRO.pol]` — the timer asks the device |
| `<bi>` | `pro_fnc` | `[PRO.inp]` — the answer into the points |
| `<io>` | `pro_fnc` | `[VAL.put]` to read; `[PRO.out,VAL.put]` to read and write |
| `<io>` | `val_fnc` | `[PRO.put]`, `[PRO.cnvr,VAL.cnv]` … to write from `val` |

A whole polled point that can also be written, from the measured loopback (one engine,
a Modbus slave on 127.0.0.1 answering a master in the same document, as
[PRJEDU_modbus](../../examples/protocols/PRJEDU_modbus/) does with two):

```xml
<dev id="D1" pro_adr="1" pro_con="CN_MB" con_host="127.0.0.1" con_port="1502"
     sta="0x0303" sta_typ="0x1142" sta_fnc="[PRO.sta]">
  <bi id="BLK" xdb_fnc="[XDB.evt]" sta="0x0302" sta_typ="0x1142" sta_fnc="[EVT.sta,PRO.sta]"
      evt="0" evt_typ="0x1204" evt_fnc="[PRO.pol]" evt_cfg="0x0002" evt_per="1"
      pro_typ="0xD412" pro="" pro_fnc="[PRO.inp]" pro_adr="0" pro_len="10" pro_fni="3" pro_fno="6">
    <io id="LEVEL" pro="0" pro_typ="0x1102" pro_adr="0" pro_fnc="[VAL.put]" sta="0x0302" sta_typ="0x1142"
        val="0" val_typ="0x1308" val_fnc="[VAL.cnv,ATR.rou,ALM.onlvl]" val_cnv_dlt="0.1" val_rou="0.1"
        val_alm_onlhi_alm="70"/>
    <io id="SP" pro="0" pro_typ="0x1102" pro_adr="6" pro_fnc="[PRO.out,VAL.put]"
        sta="0x0302" sta_typ="0x1142" val="0" val_typ="0x1104"/>
  </bi>
</dev>
```

Register 0 = 724 gave `LEVEL` `pro=724 val=72.4 sta=0x034B`. Writing `SP.pro` 150 left
`SP` at 100 until the next poll brought 150 back into `pro`, and through
[VAL.put](04_Attribute_and_Element_Functions.md#valput) into `val`. The device counters on
`<dev>` are `pro_pol_snd`, `pro_pol_rcv`, `pro_pol_dur` (ms), `pro_out_snd`, `pro_out_rcv`,
`pro_out_dur`.

### PRO.cre

**In:** `xdb_fnc`. **Changes:** `sta_fnc`.

Puts `PRO.sta` at the head of the element's `sta_fnc`: none → `[PRO.sta]`; `[main.x]` →
`[PRO.sta,main.x]` (measured). The protocol named in a `<con>`'s `xdb_fnc` does the same
for its `<con>`.

### PRO.sta

**In:** `sta_fnc` of `<con>`, `<dev>`, `<bi>`, `<io>`. **Reads:** the command and run
nibbles. **Changes:** `sta` of the element and of the ones below it.

Turns a command into a run state and carries it down the tree:

| Written | `<con>` | `<dev>` / `<bi>` / `<io>` |
|---|---|---|
| START (`0x03xx`) from below START | the connection starts | WAITING, and the ones below WAITING; a point is RUNNING only when an answer lands |
| STOP (`0x01xx`) | the connection stops | RESTING (run nibble 1) |
| DISABLE (`0x00xx`) | off | run nibble 0 (a `<dev>` written `0x0000` left its blocks and points at `0x0300`); a `<dev>` closes its own session (`device left STARTED, closing CLISES(1)`) |
| INH on an `<io>` | | the alarm level cleared |

In a plain document it also runs [ALM.devsta](#almdevsta) for each `<dev>`. On a `<con>`
it also takes an acknowledgement of the health bits
([12_Keeping_It_Running](../12_Keeping_It_Running.md)).

### PRO.open

**In:** `pro_fnc` of a `<con>`. **Reads:** the value written to the `<con>`'s `pro`.
**Changes:** the connection.

`pro` = 0 closes the connection (`PRO.open: connection cut`); measured, the `<con>` then
reads `sta=0x0000`, its devices `0x0340`, its points `0x0301`. Writing 1 afterwards does
nothing: the connection is off. Writing its `sta` `0x0303` brought it back and the polls
went on.

### PRO.pol

**In:** `evt_fnc` of a `<bi>`. **Reads:** `pro_con` and `pro_adr` of the `<dev>`; `pro_fni`,
`pro_adr`, `pro_len` of the `<bi>`; the timing fields below. **Changes:** the `<bi>`'s
`pro`, its `sta`, the `<dev>`'s counters.

Builds one request from the block, sends it, and writes the answer into the block's `pro`,
which runs its `pro_fnc` (`PRO.inp`). The timer lives on the `<con>`'s thread unless
`evt_thr` says otherwise. No poll is made while the `<dev>` is commanded STOP or below.

**If no answer comes, nothing is distributed:** the points keep their last value, and only
the **last** failed attempt takes the block and its points to WAITING. Measured with a peer
that accepts the connection and never answers (`pro_tmo="0.5" pro_try="2"
pro_faildly="1.5"` on the `<dev>`):

```
SBLK:PRO.modbus(2).pro.pol: @pro : Error(ERR_RECEIVE_TIMEOUT)
SBLK:PRO.modbus(2).pro.pol: @pro : retry 1/2 queued in 1500 ms (ERR_RECEIVE_TIMEOUT)
...
SBLK:PRO.modbus(2).pro.pol: @pro : retry budget exhausted, 3 attempts (requests in a row without an answer)
SBLK:PRO.modbus(2).pro.pol: no answer to 3 request(s) in a row -- the device is asked less often until it answers (next in 500 ms, then up to con_rct 5000 ms)
ALM.devsta_nbi: id('DSLOW')/@sta ! 'sta' -> sta = 0x034A
```

After that the polls (`evt_per="2"`, `con_rct="5"`) came 2.5, 2, 4, 6, 6 s apart; the
first answer ends the pause.

| Field | On | Unit | Meaning |
|---|---|---|---|
| `pro_tmo` | `<con>` or `<dev>` | s | how long to wait for the answer |
| `pro_try` | `<con>` or `<dev>` | count | retries after a failed request: `2` = 3 attempts (log: `pro_try = 2 retries (3 attempts)`) |
| `pro_faildly` | `<con>` or `<dev>` | s | the gap before a retry; nothing waits on it |
| `pro_refreshdly` | `<con>` or `<dev>` | s | after a write that succeeded, read the block back this much later |
| `pro_senddly`, `pro_readdly` | `<con>` or `<dev>` | s, at most 1 | pauses inside one exchange (a shared RS-485 line) |
| `con_rct` | `<con>` | s | the longest pause for a device that does not answer, and the redial wait |

A retry is made only after a time-out, a checksum error or a wrong answer, never after a
failed connection. Measured `pro_refreshdly="0.3"` with `evt_per="10"`: a write came back
into `pro` within the second, not ten seconds later.

### PRO.inp

**In:** `pro_fnc` of a `<bi>`. **Reads:** the block's `pro`, each child's `pro_typ`,
`pro_adr`, `pro_len`, `pro_swp`. **Changes:** the `pro` and `sta` of every child.

Cuts the block into its points. Leave it out and every poll succeeds and no `<io>` moves.

* **`pro_typ` of the `<bi>`** is a buffer, and its element is the unit of everything else:
  `0xD412` 16-bit, `0xD411` bytes. **`pro_len`** counts those elements.
* **`pro_adr` of an `<io>`** is the element it starts at. `"N.b"` is bit *b* of element *N*;
  the bit may run past the element (`0.19` is bit 3 of element 1).
* **`pro_typ` of the `<io>`** says how much it takes: `0x1102` one 16-bit element, `0x1111`
  one bit, `0x1104` / `0x1304` two elements (U32 / F32).
* **`pro_swp`**: `1` swaps the bytes of each 16-bit word, `2` the 16-bit words of each
  32-bit, `4` the 32-bit halves of each 64-bit. It is for numbers only.
* A point outside the block stays WAITING, without a line.

Measured on registers 724, 8, 1, 2, then 12.5 as a float in registers 4–5:

| `<io>` | `pro_typ` | `pro_adr` | `pro_swp` | `pro` |
|---|---|---|---|---|
| A | `0x1102` | `0` | | 724 |
| B | `0x1111` | `1.3` | | 1 (bit 3 of 8) |
| B2 | `0x1111` | `1.2` | | 0 |
| B19 | `0x1111` | `0.19` | | 1 |
| C | `0x1104` | `2` | | 131073 (`0x00020001`: the first register is the low word) |
| C2 | `0x1104` | `2` | `2` | 65538 (`0x00010002`: high word first, as most Modbus devices send) |
| C3 | `0x1102` | `2` | `1` | 256 |
| F | `0x1304` | `4` | | 12.5 |
| S1 | `0x1401`, `pro_len="4"` | `0` | `1` or none | `"BADC"` from `0x4142 0x4344`: text keeps each register's bytes swapped |
| OOR | `0x1102` | `12` | | 0, `sta=0x0302` |

### PRO.vrec

**In:** an `<atr>_fnc` of a `<bi>`. Distributes the block like `PRO.inp`, into the
children's attribute of the same name, by `<atr>_adr`. It does not apply `pro_swp`
(measured: the point that read 65538 under `PRO.inp` read 131073). On `pro`, use `PRO.inp`.

### PRO.out

**In:** `pro_fnc` of an `<io>`. **Reads:** `pro_fno` (of the `<io>`, else of its `<bi>`),
`pro_ado` (else `pro_adr`) of the `<io>` and the `<bi>`, `pro_swp`, the `<dev>`'s `pro_adr`.
**Changes:** the device; `pro_out_snd` / `pro_out_rcv`.

Sends what was written to `pro` and **ends the chain without storing it**. The device's
answer comes back into the same `pro` with the next read and runs the functions after
`PRO.out` — so `[PRO.out,VAL.put]` is read and write in one point. A value that came
**from** the device passes `PRO.out` to the next function.

| Situation | Measured |
|---|---|
| sent | `SP:PRO.modbus(1).pro.out: [150] -> @pro : OK`; `pro` 100 until the next poll, then 150 |
| a point nothing reads back | `pro` stays at its old value for good: use `PRO.outc` |
| the protocol cannot write, no link | one `ERROR` line `NOT SENT`, nothing stored |
| the device refused | one `ERROR` line, not repeated |
| **the `<dev>` is switched off** | **stored in `pro`, not sent, no line**; the next poll after the device comes back overwrites it |

### PRO.outc

As `PRO.out`, but after a successful send the chain goes on with the value written, and
it is stored. For a point that is never read back: an output nothing polls, a
publish-only topic ([PRJHW_fan](../../examples/board/PRJHW_fan/)). Measured
`[PRO.outc,main.after]`: `pro` 33 at once, `main.after` saw 33.

### PRO.outf

Sends **every** value written to `pro`, also one that came from the device, and ends the
chain. Measured in a polled block: every poll wrote the reading straight back to the device
(`pro_out_snd` up by one a second) and `pro` was never stored. Use `PRO.out`.

### PRO.put

**In:** `val_fnc` of an `<io>`. **Reads:** `<atr>_put` (else the value written).
**Changes:** the `<io>`'s `pro`.

Writes the value (or a fixed `val_put`) into `pro` as an outgoing value, so its `pro_fnc`
(`PRO.out`) sends it; the chain goes on and `val` is stored. A value that came from the
device passes.

```xml
<io id="SV" pro="0" pro_typ="0x1102" pro_adr="7" pro_fnc="[PRO.out,VAL.put]"
    sta="0x0302" sta_typ="0x1142" val="0" val_typ="0x1104" val_fnc="[PRO.put]"/>
```

`val` = 77: `val` 77 at once, `[77] -> @pro : OK`, and the next poll's value in both.

!!! warning "It writes the stored value at every start of the device"
    A point with `VAL.put` in `pro_fnc` and `PRO.put` (or `PRO.cnvr`, `PRO.set`) in
    `val_fnc` writes its stored `pro` to the device whenever the device's session starts,
    and its `val` becomes that `pro`. Measured: the register was 66 on the device, the
    point held 0; switching the `<dev>` off and on wrote `[0] -> @pro : OK` and the
    register became 0. Keep the write path (`PRO.out` in `pro_fnc`) and write `pro`, or
    accept that a restart restores the last value.

### PRO.set

**In:** `val_fnc`. Writes 1 into `pro` (as `ATR.set`) to be sent, and **ends the chain**:
`val` is not stored; it follows the device. Measured: `val` = 5 sent `[1]` and left `val` 1.

### PRO.rst

As `PRO.set` with 0. Measured: `val` = 9 on a point with `pro` 7 → `pro` 0, `val` kept 5.

### PRO.cnv

**In:** `val_fnc`. **Reads:** `<atr>_cnv_dlt`, `<atr>_cnv_ofs`. Writes `val × dlt + ofs` into
`pro` and ends the chain. Measured `val_cnv_dlt="0.1"`: `val` = 50 → `pro` 5, `val` kept.

### PRO.cnvr

The reverse: `pro = (val − ofs) / dlt`, then ends the chain. The pair for an engineering
value that is written:

```xml
<io id="CV" pro="0" pro_typ="0x1102" pro_adr="8" pro_fnc="[PRO.out,VAL.put]"
    sta="0x0302" sta_typ="0x1142" val="0" val_typ="0x1308"
    val_fnc="[PRO.cnvr,VAL.cnv]" val_cnv_dlt="0.1"/>
```

`val` = 7.7 sent `[77] -> @pro : OK` and left `val` as it was; the device's value then came
back through `VAL.put` and `VAL.cnv` (`PRO.cnvr` lets a reading pass).

### PRO.map

**In:** `val_fnc`. Runs [ATR.map](04_Attribute_and_Element_Functions.md#atrmap) on the value
and ends the chain: the value is not stored and nothing is written to `pro`.

### PRO.mapr

As `PRO.map` with `ATR.mapr`.

### PRO.req

Does nothing useful: it ends the chain, so the value is not stored. On a `<con>` it also
writes a `PANIC` line, `CN_MB:PRO.inp: connection not found`, which puts the document in
EMERGENCY. Do not use it.

### PRO.upd

Does nothing; the chain goes on.

## Functions that are gone

Release 4.4.4.821 was the last with these. A newer engine logs
`function 'ALM.lnk' not found`, runs nothing behind the name and stores the value as written.
`AyXDB -check` names what took the place of each.

| Gone | Now |
|---|---|
| `ALM.lnk`, `ALM.msk`, `ALM.onalmlnk`, `ALM.onstalnk`, `STA.onstalnk` | [ALM.up](#almup) and [ALM.sum](#almsum): no positions in a word, any number of children, counts beside the level |
| `FILTER.setcnt`, `FILTER.rstcnt` | [FILTER.deb](#filterdeb). The old count was the writes held, the new one includes the write that passes: `_flt_setcnt_cfg="3"` is `_flt_deb_on="4"` |
| `FILTER.rpttim` | [FILTER.rpt](#filterrpt), in ms instead of seconds |
| `CTRL.inpOOC`, `CTRL.outOOC` | [CTRL.onoff](#ctrlonoff) |
| `ATR.tmr` | [TMR.tp](#tmrtp) |
| `FILTER.chgtim`, `ATR.tim`, `ATR.tot` | nothing: a few lines of script |
