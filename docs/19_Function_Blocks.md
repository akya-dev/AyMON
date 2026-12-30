# Function blocks

Delays, sums, filters, a thermostat, a PID: the engine has these as chain functions, so a
project can do them in XML with no script. Run
**[PRJEDU_101](../examples/start/PRJEDU_101/)** first. Every example on this page can be
pasted into the `<data>` of its `db/db_EDU.xml`.

The blocks came with release 4.4.5.889; the results below were measured on 4.4.6.953.
[AyMONmini](https://docs.aymon.ca/mini/docs/11_function_blocks/) has the same blocks with
the same fields on a small board.

---

## How a block works

A block is a name in an attribute's chain
([what a chain is](02_Timers_and_Events.md#the-chain-what-_fnc-actually-is)). Its settings
are attributes of the same element, named after the chain: in a `val_fnc` they begin with
`val_`, in an `evt_fnc` with `evt_`. The tables below write `x_` for that part.

| The block sits in | Blocks | What happens |
|---|---|---|
| a `val_fnc` | `TMR`, `FILTER`, `CALC`, `ATR.crv` | the value written is the input, the value stored is the output |
| the `evt_fnc` of a timer | `CTRL`, `CALC` | one step per period; a setting names the field that takes the result |

Blocks may follow one another, `[FILTER.med,FILTER.lpf]`. **Two timers in one chain may not**,
nor `FILTER.avg` with `FILTER.med`: they would share the same fields. Give the second one
another attribute or another element.

A block adds about a microsecond to a write (0.4 to 1.5 on a PC), and every address `CALC`
reads another 0.7.

## Two examples

**A thermostat.** Every 5 seconds the block compares the temperature with the set point
and switches a relay:

```xml
<var id="SP" sta="0x0303" sta_typ="0x142" val="21" val_typ="0x0308"/>
<var id="RELAY" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="HEAT" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="5" evt_dly="0" evt_syn="0"
     evt_fnc="[CTRL.onoff]" evt_onoff="out" evt_onoff_pv="id('SENSOR')/@val"
     evt_onoff_sp="id('SP')/@val" evt_onoff_his="0.5" evt_onoff_mod="heat"
     evt_onoff_heat="id('RELAY')/@pro" out="0" out_typ="0x0101"/>
```

It switches on at 20.5 and off just above 21. `SENSOR` is the example's own reading.
`RELAY` stands for an output. In a plant it is an `<io>` with `pro_fnc="[PRO.out]"`, such as
[a pin](09_Pins_and_Buses.md#outputs-pwm-servos), and the address stays the same.

**A light that stays on.** The light is on while `MOVE` is 1, and for 30 s after:

```xml
<var id="LIGHT" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="MOVE" sta="0x0303" sta_typ="0x142" val="0" val_typ="0x1104"
     val_fnc="[TMR.tof,XDB.put]" val_tmr_ms="30000" val_xdb_put_lnk="id('LIGHT')/@pro"/>
```

A write to `MOVE` is the timer's input and what `MOVE` stores is its output, so what
stands after the block runs only when the output changes. `XDB.put` writes it on to
another element.

Try it at the engine's prompt: CTRL-X in its window
([more on it](reference/README.md#in-the-console-window)). `help TMR` there lists the
settings, as it does for `CALC`, `FILTER`, `CTRL`, `ATR` and `ALM`.

```
XDB>cd EDU/S00
EDU/S00>evt.SetValue("id('MOVE')/@val", 1)
1
EDU/S00>evt.GetValue("id('LIGHT')/@pro")
1
```

!!! warning "When the input is a device's point"
    A value that came from a device carries a mark, so that no chain sends it back. A
    chain on that point passes the mark on to the output it writes: the output's `pro`
    shows 1 and the device is never told. Put
    [`EVT.flgclrdir`](reference/04_Attribute_and_Element_Functions.md#evtflgclrdir) first:
    `val_fnc="[EVT.flgclrdir,TMR.tof,XDB.put]"`.

## Timers

| Block | The output is 1 | Settings |
|---|---|---|
| `TMR.ton` | once the input has been 1 for the time | `x_tmr_ms` |
| `TMR.tof` | while the input is 1, and for the time after it fell | `x_tmr_ms` |
| `TMR.tp` | for the time after the input rose: one pulse | `x_tmr_ms` |
| `TMR.blk` | and 0 in turn while the input is 1: a blinker | `x_blk_on`, `x_blk_off` |

The times are in **milliseconds**; `evt_per` is in seconds. A timer that is running when
the engine stops is not carried over. So do not name its value in
[`xdb_dur`](13_Durable_Documents.md): a 1 would come back and nothing would end it.

## Computing

| Block | The result |
|---|---|
| `CALC.sum`, `CALC.avg`, `CALC.min`, `CALC.max` | over all inputs |
| `CALC.sub`, `CALC.div` | the first input minus, or divided by, the others (a divisor 0 gives 0) |
| `CALC.mul` | the product |
| `CALC.and`, `CALC.or`, `CALC.xor` | logic: an input is true when it is not 0; the result is 1 or 0 |
| `ATR.crv` | the value read off a curve, `x_crv="0:30, 2:30, 10:100"`: up to 32 points, straight lines between them, level outside them |

`x_calc_in` lists the inputs, separated by commas: an address, a number, or `.` for the
value the chain has reached. On a timer `evt_calc` names the field that takes the result,
and that field's own chain runs. Here the distance from the set point becomes a fan speed,
30 % up to 2 degrees above it and 100 % from 10 degrees on:

```xml
<var id="FAN" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="1" evt_dly="0" evt_syn="0"
     evt_fnc="[CALC.sub]" evt_calc_in="id('SENSOR')/@val, id('SP')/@val" evt_calc="val"
     val="0" val_typ="0x1308" val_fnc="[ATR.crv,ATR.rou]" val_crv="0:30, 2:30, 10:100" val_rou="1"/>
```

An input that cannot be read or is no number means that nothing is written: an average
with a missing part is not an average.

## Filters

A write is a sample; what the attribute stores is the filtered value, and the functions
after the filter see that.

| Block | Settings |
|---|---|
| `FILTER.lpf`: a low-pass. 63 % of a step after its time constant, 95 % after three | `x_flt_lpf_ms`, the time constant, or `x_flt_lpf_k`, the weight of a sample, 0 to 1 |
| `FILTER.avg`: the mean of the last samples | `x_flt_avg_n`, 1 to 32 |
| `FILTER.med`: the median of the last samples. Takes out single spikes | `x_flt_med_n`, 1 to 32 |
| `FILTER.deb`: a change from 0, or to 0, only at its *n*-th write in a row | `x_flt_deb_on`, `x_flt_deb_off` |
| `FILTER.rpt`: every change, but the same value again only once per window | `x_flt_rpt_ms` |

```xml
<var id="LEVEL" sta="0x0303" sta_typ="0x142" val="0" val_typ="0x1308"
     val_fnc="[FILTER.med,FILTER.lpf]" val_flt_med_n="5" val_flt_lpf_ms="5000"/>
```

`FILTER.deb` counts writes: it is for a contact that is polled. For one that reports only
its changes use `TMR.ton`, which counts time.

## Controllers

Both run in the `evt_fnc` of a timer, one step per period.

**`CTRL.onoff`** is the thermostat above.

| Setting | |
|---|---|
| `x_onoff` | the element's field that holds the state: `0` off, `1` heating, `2` cooling (required) |
| `x_onoff_pv`, `x_onoff_sp` | the measurement and the set point: an address or a number |
| `x_onoff_his` | the band, in the measurement's unit |
| `x_onoff_mod` | `heat`, `cool`, or `mix` (heats below the band, cools above it) |
| `x_onoff_heat`, `x_onoff_cool` | the outputs' addresses |
| `x_onoff_man` | `1` = manual: the state field is yours to write |

An output somebody else changed is set right at the next step.

**`CTRL.pid`** gives a number. This loop needs no hardware: `ROOM` stands for a room that is
15 degrees with the heater off, one more for every kilowatt, and slow.

```xml
<var id="HEATER" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0308"/>
<var id="ROOM" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="0.5" evt_dly="0" evt_syn="0"
     evt_fnc="[CALC.sum]" evt_calc_in="id('HEATER')/@pro, 15" evt_calc="val"
     val="15" val_typ="0x1308" val_fnc="[FILTER.lpf]" val_flt_lpf_ms="20000"/>
<var id="PID" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="1" evt_dly="0" evt_syn="0"
     evt_fnc="[CTRL.pid]" evt_pid="val" evt_pid_pv="id('ROOM')/@val" evt_pid_sp="id('SP')/@val"
     evt_pid_kp="4" evt_pid_ki="0.4" evt_pid_kd="0" evt_pid_min="0" evt_pid_max="20"
     val="0" val_typ="0x1308" val_fnc="[XDB.put]" val_xdb_put_lnk="id('HEATER')/@pro"/>
```

The room is at 21 degrees after 15 seconds and stays there on 6 kW. Write 25 to `SP` at the
prompt and it ends on 10.

| Setting | |
|---|---|
| `x_pid` | the element's field that takes the output (required) |
| `x_pid_pv`, `x_pid_sp` | the measurement and the set point: an address or a number |
| `x_pid_kp`, `x_pid_ki`, `x_pid_kd` | the gains; `ki` per second, `kd` in seconds |
| `x_pid_min`, `x_pid_max` | the output's limits. Give them: the integral stops growing at a limit |
| `x_pid_rev` | `1` = the output rises when the measurement is above the set point (cooling) |
| `x_pid_man` | `1` = manual: the output field is yours to write; back to `0` it goes on from there with no jump |

[PRJEDU_pid](../examples/labs/PRJEDU_pid/) is a controller written in script, with a page to
tune it from.

## A row of lights

```xml
<var id="L0" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="L1" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="L2" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="L3" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="BAR" sta="0x0303" sta_typ="0x142" val="0" val_typ="0x1308" val_fnc="[ATR.bar]"
     val_bar_min="0" val_bar_max="100"
     val_bar_lnk="id('L0')/@pro, id('L1')/@pro, id('L2')/@pro, id('L3')/@pro"/>
```

50 lights the first two. `x_bar_mod` is `bar` (as many as the value), `dot` (one light at
its place) or `bit` (the value's bits). Only a light that changes is written. For a driver
that takes all its lights as one number, write `x_bar_n="8"` instead of the list: the value
becomes the pattern, and 50 gives 15.

## Alarms up a building

`ALM.up` reports an element's alarm to its parent, `ALM.sum` counts what the children
report. One element then shows whether anything below it is in alarm:

```xml
<tio id="cls_NODE" sum_typ="0x1401" sum_fnc="[ALM.sum]" sta_typ="0x1142" sta_fnc="[ALM.up]"/>
<tio id="cls_TEMP" val_typ="0x1308" val_fnc="[ALM.onlvl]" val_alm_onlhi_wrn="28"
     val_alm_onlhi_alm="35" sta_typ="0x1142" sta_fnc="[ALM.up]"/>

<var id="BUILDING" xdb_cls="cls_NODE" sta="0x0303"/>
<var id="FLOOR1" xdb_cls="cls_NODE" sta="0x0303" sta_up="id('BUILDING')"/>
<var id="R101_T" xdb_cls="cls_TEMP" sta="0x0303" val="20" sta_up="id('FLOOR1')"/>
<var id="R102_T" xdb_cls="cls_TEMP" sta="0x0303" val="20" sta_up="id('FLOOR1')"/>
```

A value that wanders around its limit raises the alarm again and again:
[`val_alm_dbd`](reference/05_Alarms_Conditions_and_Protocol_Chains.md#almonlvl) gives the limits a
deadband.

40 written to `R101_T` puts `FLOOR1` and `BUILDING` into alarm (`sta` `0x034B`). The counts
are attributes of every node:

| Field | Signals below that are |
|---|---|
| `sum_n` | there at all |
| `sum_wrn`, `sum_alm`, `sum_emr` | in warning, alarm, emergency |
| `sum_new` | not acknowledged |
| `sum_off` | not running: a device that does not answer |
| `sum_inh` | inhibited |
| `sum_last` | the address of the one that raised last |

* `sta_up` may name several parents: a floor and a fire tree. Without it the parent is the
  XML element around, when that one counts.
* **Acknowledge a node** ([how](12_Keeping_It_Running.md#health-is-in-sta)) and every signal
  below it is acknowledged.
* **For maintenance** inhibit it: `sta | 0x00C0`. It goes on counting, and nothing above it
  is raised. `sta & 0xFF3F` ends that.

## Lists, documents, classes

A board takes the address of one attribute. On an engine a setting may hold
[any address](reference/03_Events_Documents_and_Addresses.md#addresses).

**A whole list as one input.** `sum()`, `count()`, `min()` and `max()` read every row, also
the ones added while the engine runs. An average is the one divided by the other:

```xml
<list id="METERS" sta="0x0303">
  <item id="M1" grp="A" kw="1.5" kw_typ="0x0308"/>
  <item id="M2" grp="B" kw="2.5" kw_typ="0x0308"/>
</list>
<var id="KW_AVG" xdb_fnc="[XDB.evt]" sta="0x0303" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="1" evt_dly="0" evt_syn="0"
     evt_fnc="[CALC.div]" evt_calc_in="sum(id('METERS')/item/@kw), count(id('METERS')/item)"
     evt_calc="val" val="0" val_typ="0x0308"/>
```

`sum(id('METERS')/item[@grp='A']/@kw)` takes one group, `sum(id('METERS')//item/@kw)` the
lists inside the list too.

**Another document.** `doc('SITE/S01')/id('T9')/@val` is an input, an output or a parent
like any other. With a function `doc()` comes first: `doc('SITE/S01')/sum(//var/@val)`. The
other way round gives a wrong number and no error.

**One class for many rooms.** `{=evt.obj.NAME}` in a setting is the element's own attribute
`NAME`. The thermostat is written once, and a room is one line:

```xml
<tio id="cls_HEAT" xdb_fnc="[XDB.evt]" sta_typ="0x142" sta_fnc="[EVT.sta]"
     evt="" evt_typ="0x1201" evt_cfg="0x0002" evt_per="5" evt_dly="0" evt_syn="0"
     evt_fnc="[CTRL.onoff]" evt_onoff="out" evt_onoff_pv="id('{=evt.obj.room}_T')/@val"
     evt_onoff_sp="id('SP')/@val" evt_onoff_his="0.5" evt_onoff_mod="heat"
     evt_onoff_heat="id('{=evt.obj.room}_V')/@pro" out="0" out_typ="0x0101"/>

<var id="R101_V" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="R102_V" sta="0x0303" sta_typ="0x142" pro="0" pro_typ="0x0104"/>
<var id="R101_H" xdb_cls="cls_HEAT" room="R101" sta="0x0303"/>
<var id="R102_H" xdb_cls="cls_HEAT" room="R102" sta="0x0303"/>
```

## When a block does nothing

A block that cannot work writes nothing, says why in one log line and keeps the reason in a
field of the element until it works again: `x_calc_err`, `x_onoff_err`, `x_pid_err`,
`x_flt_err`, `x_bar_err`, `sta_up_err`.

```
CTRL.onoff: id('HEAT')/@evt: evt_onoff_sp 'id('NOBODY')/@val' cannot be read -- the output is held
CTRL.onoff: id('HEAT')/@evt computes again
```

A misspelt block or setting is named by `AyXDB -check` before you start
([how](01_The_Element_Tree.md#a-name-the-engine-does-not-know)). So is a block of an older
engine that is gone (`CTRL.inpOOC`, `FILTER.setcnt`, `ATR.tmr`, `ALM.lnk` ..), with the one
that took its place. What says nothing:

| You see | Look at |
|---|---|
| the value is stored as it was written, the chain never runs | `val_typ`: it needs the run bit, `0x1308` and not `0x0308` |
| the block passes the value on unchanged | the element's `sta`: without `sta="0x0303"` it does not run |
| the first value is not filtered, or starts no timer | a write made in `xdb_start` is an update, and `TMR`, `FILTER`, `ATR.crv` and `ATR.bar` leave it alone. Write from a timer |
| the block works, its output does not move | the output's address: an id that is not in the document is not reported |
| more than one output moves | an output address that finds several elements writes them all; an input reads the first |
| a curve does nothing | `x_crv`: its x values must rise |
| the second of two timers in a chain does nothing | one timer per attribute |

## Checklist

1. Every `val` with a block has the run bit in its `val_typ`, and its element `sta="0x0303"`.
2. `TMR` and `FILTER` times are in ms, `evt_per` in seconds.
3. A device's point that switches an output has `EVT.flgclrdir` first in its chain.
4. A PID has its `x_pid_min` and `x_pid_max`.
5. `AyXDB -check` exits with 0, and the log has no `cannot be read` line.

## See also

* The reference, with every field: [`TMR`](reference/05_Alarms_Conditions_and_Protocol_Chains.md#tmr-timers),
  [`CALC`](reference/05_Alarms_Conditions_and_Protocol_Chains.md#calc-one-value-from-many),
  [`FILTER`](reference/05_Alarms_Conditions_and_Protocol_Chains.md#filter-filters),
  [`CTRL`](reference/05_Alarms_Conditions_and_Protocol_Chains.md#ctrl-controllers),
  [`ALM.up`](reference/05_Alarms_Conditions_and_Protocol_Chains.md#almup),
  [`ATR.crv`](reference/04_Attribute_and_Element_Functions.md#atrcrv),
  [`ATR.bar`](reference/04_Attribute_and_Element_Functions.md#atrbar).
* [02_Timers_and_Events](02_Timers_and_Events.md): timers, chains, the run bit.
* [12_Keeping_It_Running](12_Keeping_It_Running.md): what else shows in `sta`.
