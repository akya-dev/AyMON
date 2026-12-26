# PRJEDU_101 — first steps

The smallest AyMON project that is still a real one. No network, no database,
no hardware: a value that moves, a value calculated from it, an alarm watching
it, and a log you can read.

```bat
run.bat
```

On Linux the same example starts with `./run.sh` (the engine in `../../../bin/linux-x64`, or `linux-arm64` on a Raspberry Pi; see
"On Linux" in the top README).

Stop with CTRL-C. Then open `log\EDU-*.log`.

![A sketch: run.bat starts the engine on the root document, which loads EDU/S00; the thread's clock fires SENSOR's timer once a second, main.read_sensor writes four values, and the write to ALARM runs ATR.rou, ATR.lmt and ALM.onlvl, which set the alarm bits in sta that main.on_alarm logs](flow.svg)

## What you should see

```
PRJEDU_101: hello. Watch SENSOR / SENSOR_F / ALARM / COUNT.
PRJEDU_101: the alarm limits are 10 / 14 / 26 / 30 degrees.
reading 0: stored 20.1 C, raw 20.1411734284627 C, 68.2541121712328 F
ALARM sta 0x0303 -> 0x034B  value 30.2 C
ALARM sta 0x034B -> 0x0347  value 29.8 C
reading 20: stored 29.9 C, raw 29.90110235669 C, 85.821984242042 F
ALARM sta 0x0347 -> 0x0343  value 21.8 C
```

Two things worth noticing in those lines:

* **`stored` and `raw` differ.** The script computed `20.1411…`; the element
  holds `20.1`, because its `val_fnc` chain rounds (`ATR.rou`, `val_rou="0.1"`)
  and clamps (`ATR.lmt`) before storing. The engine did that, not the script.
* **`sta` carries the alarm.** `0x0343` normal, `0x0347` warning, `0x034B`
  alarm. An alarm in AyMON is not a separate object — it is state on the value
  that raised it, in the same 16-bit field that carries the runtime state.

## The three files

| File | What is in it |
|---|---|
| `db\AyXDB.xml` | the **root document**: names the engine and lists the child documents |
| `db\db_EDU.xml` | the elements — a thread, four values, the alarm limits |
| `db\db_EDU.js` | the script: one function per hook the XML names |

Read them in that order; every attribute has a comment above it explaining what
it does and why.

## The shape of the thing

```
<xdb>                      a document
  <config>                 what it needs before it can work
    <script id="main">     functions callable as main.<name>
  <data>                   the elements
    <thr  id="TH_MAIN">    a thread with its own clock
    <var  id="SENSOR">     a value with a TIMER (evt_per="1")
    <var  id="SENSOR_F">   a value written by the script
    <var  id="ALARM">      a value with LIMITS (val_fnc runs on every write)
    <var  id="COUNT">      a counter
```

Nothing polls anything here. **A write runs a chain, and the chain may write
again** — that is the whole event model. `read_sensor` writes four attributes
once a second; everything else in the log is a consequence.

## Two traps this example deliberately walks into

**1. Numbers are typed: integers and doubles are kept apart.** `COUNT` is an
unsigned 32-bit attribute, so in the script `c` is an integer. From engine
4.4.6.912 an operation widens both sides first:

```js
c / 12                      // 0.5833333333333334 for c = 7: integers stay an integer only when they divide exactly
c / 2                       // 3 for c = 6
20 + 0.22                   // 20.22
Math.floor(c / 12)          // 0: write this when you mean to cut
```

Before 4.4.6.912 the **left** operand's type decided: `c / 12` was 0 while
c < 12, `20 + 0.22` was 20, and the float had to be on the left (`c / 12.0`).
That engine writes one WARN line `.. (doc/88)` wherever the new answer differs.
What did not change: a value written into an attribute is converted to its
type, which is how a control engine keeps a 16-bit register 16 bits wide.

**2. Inside a `*_fnc` chain, the attribute still holds the OLD value.** The
value being written is `evt.valn`. This example does not get bitten by it
because it produces its own values, but the first `val_fnc` you write will.

## Break it on purpose

Write `val_alm_onlhi_alrm` for `val_alm_onlhi_alm` in `db/db_EDU.xml` and start again: the
reading passes 30 and no high alarm comes. From engine 4.4.6.953 the first lines of
`log/EDU*.log` say why:

```
the engine has no attribute 'val_alm_onlhi_alrm' -- did you mean 'val_alm_onlhi_alm'?
```

`AyXDB -check` lists every such name without starting anything:
[A name the engine does not know](../../../docs/01_The_Element_Tree.md#a-name-the-engine-does-not-know).

## Where to go next

* [docs/02_Timers_and_Events.md](../../../docs/02_Timers_and_Events.md) — `evt_*`,
  threads, workers, and the bit that decides whether a chain runs at all
* [docs/19_Function_Blocks.md](../../../docs/19_Function_Blocks.md) — delays, averages,
  filters, a thermostat: more to put in a chain, tried out in this project
* [docs/03_Scripting.md](../../../docs/03_Scripting.md) — the language, its scopes
  and the six places it is not JavaScript
* [docs/01_The_Element_Tree.md](../../../docs/01_The_Element_Tree.md) — `<con>` /
  `<dev>` / `<bi>` / `<io>`: how this becomes a project that talks to real
  equipment. `PRJEDU_modbus` is that example.
