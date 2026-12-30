# PRJEDU_rtus — a fleet of RTUs on one MQTT broker

Three pump stations dial the centre's MQTT broker. Each one says who it is, and describes its own
points when the centre asks. **Nothing in the centre's configuration names them.** An RTU nobody
knows waits in a table until an engineer **adopts** it, and its description then becomes an ordinary
`<dev>` tree in the station document, saved into the file. Later, the same engineer can **merge** a
changed description, adopt many RTUs at once (**accept**), **retire** one, and make or renew its
**login**.

> Not to be confused with [ops/PRJEDU_fleet](../../ops/PRJEDU_fleet/): that one updates a fleet of
> **engine nodes** (packages, AySVC, rings), while this one registers and runs a fleet of **field
> devices** (RTUs) behind one engine's broker.

Needs **engine 4.4.5.889 or later** with **AyLIB_fleet** beside it (`AyLIB_fleet.dll` on Windows,
`libAyLIB_fleet.so` on Linux; both are in `bin/`). Runs on this computer only (127.0.0.1), within
the FREE limits, with no licence, no hardware and no database. The RTUs are a Python 3 script
(standard library only).

```bat
run.bat                     window 1: the centre
python rtu.py               window 2: three RTUs (R01, R02, R03)
python shell.py             window 3: the maintenance shell, where you type 'fleet ...'
```

On Linux: `./run.sh`, then `python3 rtu.py` and `python3 shell.py`.

Open **http://127.0.0.1:8126/** to watch the fleet; the page reloads every two seconds.

The AyMONmini firmware speaks this same wire, so a real board can take the place of `rtu.py`.

## The files

| File | What is in it |
|---|---|
| `db\AyXDB.xml` | the root document: two child documents |
| `db\db_HUB.xml` | `PUMPS/HUB`: the broker `CN_MQ`, the RTU logins `A_RTU` (empty), the profile `PUMP`, the shell, the page, `/metrics` |
| `db\db_HUB.js` | makes the logins at every start, fills the page's data, writes audit records to the log |
| `db\db_ST1.xml` | `PUMPS/ST1`: the station document. Its classes, and **no RTU**: adopted trees are added here |
| `rtu.py` | the three RTUs |
| `shell.py` | logs in to the shell for you and runs `fleet ...` commands |
| `www\index.ayp` | the page (a server page, read only) |

## The logins: made at run time, never in a file

There is **no password in this example's files**. At every start, `main.start` gives the shell user
`eng` (role 6, Engineer) a random password and writes it to `log\shell_login.txt`. `main.tick` then
calls `FLEET.login` for R01, R02 and R03 and writes the answered passwords to `log\rtu_logins.txt`.
`shell.py` and `rtu.py` read those two files. Both are throw-away values for this one computer, and
`log\` is not committed.

On a real site a password is answered **once**, to whoever called `FLEET.login`, and it goes onto
the RTU when the RTU is installed. Only a PBKDF2 hash is kept in `<auth id="A_RTU">`. Never leave
passwords in a file beside the engine as this example does.

A restart renews every RTU's password (and `rtu.py` reads the new file). If you restart the engine,
restart `rtu.py` too. An RTU whose login was turned off (retired, or `fleet login .. off`) is left
off.

## The walk-through

Type the `fleet ...` lines in `python shell.py`, or give one as an argument:
`python shell.py "fleet list CN_MQ"`. Each answer is one JSON line; below they are shortened.

### 1. Three unknown RTUs

Start the engine, then `rtu.py`. Each RTU connects with its login, publishes its identity
(`@rtu_lnk`, `@rtu_hw`, `@rtu_fw`, `@rtu_prj`) and the summary of its description (`@rtu_dsc`).
The broker does not know the id `R01` in any served document, so it notes the RTU as **unknown**,
asks once for its description (`PUMPS/ST1/$R01/xml()/get`), checks the answer and holds it in
memory:

```
HUB.log  PRO.mqtt.unknown: 'ST1/$R01' publishes 'PUMPS/ST1/$R01/@rtu_lnk' (client 'PUMPS_ST1_R01', 127.0.0.1) -- no device of this connection has that id
rtu.py   R01: the centre asked for my description - sent (295 bytes)
```

```
PUMPS/HUB> fleet list CN_MQ
[{"key":"ST1/$R01","document":"PUMPS/ST1","id":"R01","state":"unknown","dsc":"612f6382113a52c3",
  "usr":"rtu.PUMPS.ST1.R01", ..}, {"key":"ST1/$R02", ..}, {"key":"ST1/$R03", ..}]
```

The key `ST1/$R01` is the RTU's topic after the broker's prefix `PUMPS`, up to and including its
first `$` level. The page shows the three rows in yellow.

### 2. Adopt one: first the plan, then for real

```
PUMPS/HUB> fleet adopt CN_MQ ST1/$R01 dry
{"ok":1,"dry":1,"key":"ST1/$R01","doc":"PUMPS/ST1","id":"R01","profile":"PUMP","elements":6,
 "ids":["R01","R01/AI0","R01/AI1","R01/DI0","R01/DO0","R01/IN"],
 "classes":["cls_AI","cls_BI","cls_DEV","cls_DI","cls_DO"],"missing":[],
 "dropped":["rtu_fw","rtu_hw","rtu_prj"],"refusals":[]}

PUMPS/HUB> fleet adopt CN_MQ ST1/$R01
{"ok":1,"key":"ST1/$R01","doc":"PUMPS/ST1","id":"R01","elements":6,"dropped":3,"profile":"PUMP","saved":1}
```

`dry` changes nothing: it shows the tree it would build, the classes it needs (all present in
`PUMPS/ST1`) and what the description carried that a description may not set. The real adoption
adds `<dev id="R01">` and its points to `PUMPS/ST1` and saves `db\db_ST1.xml`. Open the file and
look. The RTU's ids are prefixed (`R01/AI0`), the profile `PUMP` chose the classes and gave `AI0`
its limits and alarm levels, and the `<dev>` carries `rtu_by`, `rtu_at`, `rtu_usr` and `rtu_prof`.
That `<dev>` **is** the fleet's registry row. The description is kept as
`db\db_ST1.rtu\R01.612f6382113a52c3.xml`, the base of a later merge.

An audit record goes to the station's `evt_adr`, and the example writes it to the log:

```
HUB.log  AUDIT {.."knd":"aud","rol":6,"key":"ST1/$R01","what":"adopt","result":"ok",..,"to":"612f6382113a52c3"}
```

### 3. Values arrive, and a command goes out

R01's values now land on its points (`PUMPS/ST1/$R01/$AI0/@val` → `id('R01/AI0')/@pro`); the page
shows pressure and flow. Stop R01's pump from the shell:

```
PUMPS/HUB> evt.SetValue("doc('PUMPS/ST1')/id('R01/DO0')/@pro", 0)
1
rtu.py     R01: command DO0 = 0 - applied
PUMPS/HUB> evt.GetValue("doc('PUMPS/ST1')/id('R01/DI0')/@val")
0
```

`PRO.out` published the write to `PUMPS/ST1/$R01/$DO0/@val/set`. That topic reaches only R01's own
subscription. The RTU applied the command and published the applied value back on
`.../$DO0/@val`, so `DO0` holds what the RTU really did.

### 4. The rest in one go

```
PUMPS/HUB> fleet accept CN_MQ dry
{"dry":1,"items":[{"key":"ST1/$R02","what":"adopt","ok":1},{"key":"ST1/$R03","what":"adopt","ok":1}],"adopted":2,..}
PUMPS/HUB> fleet accept CN_MQ
{"dry":0,"items":[..],"adopted":2,"merged":0,"waiting":0,"skipped":0,"refused":0,"ms":11}
```

`accept` adopts every unknown RTU and merges every changed one whose merge has no conflict. It
saves each station document once. Filters narrow it (`doc=`, `type=` = `rtu_hw`, `fw=`, `prof=`,
`state=unknown|changed`, `limit=`).

### 5. An RTU drops off: its will

In `rtu.py` type `drop R02`. R02's socket is cut without a goodbye, the broker publishes its will
(`PUMPS/ST1/$R02/@rtu_lnk` = 0), and R02 with its block and points goes to WAITING. One device
record says so:

```
ST1.log    ALM.devsta_dwn: id('R02')/@sta ! 'sta' -> sta = 0x034A
PUMPS/HUB> fleet list CN_MQ state=adopted        R02: "link":0
```

### 6. A command for an RTU that is away

`pro_mqtt_resend="32,300"` on `CN_MQ` **holds** a command for an RTU that is not there. It keeps
the last value per point (32 at most), and sends it when the RTU returns within 300 s:

```
PUMPS/HUB> evt.SetValue("doc('PUMPS/ST1')/id('R02/DO0')/@pro", 0)
PUMPS/HUB> fleet stat CN_MQ                     "cmd_held":1
rtu.py:    up R02
rtu.py     R02: connected as rtu.PUMPS.ST1.R02
rtu.py     R02: command DO0 = 0 - applied
PUMPS/HUB> fleet stat CN_MQ                     "cmd_held":0, "cmd_resent":1
```

Without `pro_mqtt_resend` such a write is refused with an ERROR line `NOT SENT`, and nothing is
stored.

### 7. New firmware, a changed description: merge

In `rtu.py` type `v2 R03`. R03 now runs firmware 1.5.0 with one more point (`AI2`, motor
temperature), and announces a new summary. The centre asks for the new description and holds it,
but R03's adopted tree **keeps running unchanged**:

```
HUB.log  'ST1/$R03' announces description 14728523da49c9a7, its adopted tree is debd0f68badcb8b8 (rtu_dsc_ok)
         -- the tree keeps running unchanged until FLEET.merge (or pro_mqtt_dsc_auto) takes it
PUMPS/HUB> fleet merge CN_MQ ST1/$R03 dry
{"ok":1,"from":"debd0f68badcb8b8","to":"14728523da49c9a7","base":1,"dry":1,"conflicts_n":0,
 "added":["R03/AI2"],"changed":[],"kept":[],"conflicts":[],"disabled":[],"enabled":[],"notes":[]}
PUMPS/HUB> fleet merge CN_MQ ST1/$R03
{"ok":1, .. "saved":1, .. "added":["R03/AI2"], ..}
```

The merge is three-way. The base is the description adopted last, the second side is the centre's
tree as it stands now, and the third is the new description. A field the centre never changed takes
the RTU's new value. A field the RTU did not change keeps the centre's. When both changed it, `pro_*`
fields take the RTU's value and the others keep the centre's. A point the RTU no longer has is
DISABLED (`rtu_gone`), never deleted. All or nothing, one save.

### 8. A login keeps an RTU in its own topics

In `rtu.py` type `stray R01`. R01 publishes a value under **R02's** topic; its login's prefix
(`usr_mqtt_pfx="PUMPS/ST1/$R01"`) does not allow that, and the broker drops it:

```
HUB.log  PRO.mqtt(3).acl: 'rtu.PUMPS.ST1.R01'@127.0.0.1 (prefix 'PUMPS/ST1/$R01') -- PUBLISH 'PUMPS/ST1/$R02/$AI0/@val'
         refused: outside its topic prefix (1 since the last such line)
PUMPS/HUB> fleet stat CN_MQ                     "acl_refused":1
```

A device login may also never publish a command (`.../set`) or a description request
(`xml()/get`), so one RTU cannot drive another.

### 9. A login for an RTU still on the bench, then off

```
PUMPS/HUB> fleet login CN_MQ ST1/$R04
{"ok":1,"key":"ST1/$R04","usr":"rtu.PUMPS.ST1.R04","pfx":"PUMPS/ST1/$R04","pwd":"<24 characters>","renewed":0,"disabled":0,"saved":1}
PUMPS/HUB> fleet login CN_MQ ST1/$R04 off
{"ok":1,"key":"ST1/$R04",..,"renewed":1,"disabled":1,"saved":1}
```

A login can be made before the RTU is ever seen. The password is in that answer and nowhere else.
Calling `fleet login` again renews it (the login's running sessions end), and `off` turns it off.

### 10. Retire one

In `rtu.py` type `drop R03` (the station is taken out of service), then:

```
PUMPS/HUB> fleet retire CN_MQ ST1/$R03
{"ok":1,"key":"ST1/$R03","doc":"PUMPS/ST1","id":"R03","keep":0,"saved":1,"base_moved":1,"cmd_dropped":0,
 "usr":"rtu.PUMPS.ST1.R03","login":"disabled"}
```

R03's tree leaves `PUMPS/ST1` and the file, its base files move to `db\db_ST1.rtu\retired\`, held
commands for it are dropped, its device slot is freed and its login is turned off. With `keep` the
tree stays in the document, marked `rtu_ret`, and the row's state is `retired`.

### 11. What /metrics says

```
curl -s http://127.0.0.1:9465/metrics | findstr aymon_fleet         (Linux: grep)
aymon_fleet_rtus{root="XDB",doc="PUMPS/HUB",con="CN_MQ",state="adopted"} 2
aymon_fleet_rtus_linked{..} 2
aymon_fleet_adopt_total{..,result="ok"} 3
aymon_fleet_merge_total{..,result="ok"} 1
aymon_fleet_commands_total{..,outcome="resent"} 1
aymon_fleet_acl_refused_total{..} 1
..
```

`fleet stat CN_MQ` gives the same totals, plus counts by hardware, firmware and profile.

## What it teaches

* **The RTU describes itself; the centre decides what that means.** A description names points and
  their text (description, unit). A class in the station document decides what a point does, and a
  profile in the hub decides its limits and alarms. A function, an ACL or a connection field in a
  description is dropped.
* **No second registry.** The adopted `<dev>` is the registry row, saved in the station document
  like anything else. `FLEET.list` reads the documents and the broker's unknown table, and keeps no
  table of its own.
* **One broker, many stations.** `pro_mqtt_docs="PUMPS/ST*"` serves every running station document
  whose name matches. A second station is one more `<doc>` line in `AyXDB.xml` and one more file
  like `db_ST1.xml`.
* **A login is a fence.** `usr_kind="dev"` + `usr_mqtt_pfx` keeps each RTU in its own topics, and a
  device login takes no user slot of the licence. Every served `<dev>` takes a device slot (the page
  shows `device slots 3 / 8`).
* **Engineer only.** Every `FLEET.*` call needs role 6. The page runs as a Guest and only reads what
  the hub's timer copies for it.

The guide: [docs/18_A_Fleet_of_RTUs.md](../../../docs/18_A_Fleet_of_RTUs.md).

## Starting over

The engine edits the example's files: adoptions go into `db\db_ST1.xml`, logins into
`db\db_HUB.xml`, descriptions into `db\db_ST1.rtu\`. To start from nothing, stop the engine, then:

```bat
git checkout -- db
rmdir /s /q db\db_ST1.rtu
```

(Linux: `git checkout -- db && rm -rf db/db_ST1.rtu`.)

## Licence

No licence is needed. The example uses 3 connections (broker, shell, metrics; the page is not
counted), 3 devices and 1 user; FREE allows 8, 8 and 4. The RTUs' device logins take no user slot.
