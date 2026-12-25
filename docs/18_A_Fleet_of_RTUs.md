# A fleet of RTUs

Run **[PRJEDU_rtus](../examples/protocols/PRJEDU_rtus/README.md)** first: three pump-station RTUs
(a Python script) dial one broker, wait as unknown, and are adopted, merged, retired and given
logins from a shell.

An **RTU** here is any small field controller that speaks MQTT: a pump station, a well, a cabinet, a
meter. A site with a handful of them can name each one in XML as a `<dev>`, as
[PRJEDU_mqtt](../examples/protocols/PRJEDU_mqtt/README.md) does. A fleet of hundreds or thousands
cannot, because an RTU is installed by someone in the field, and by the time the centre hears of it
the RTU is already dialling. This guide is about that case. The RTU says who it is and what points it
has; the centre decides whether to take it, and what its points mean.

It needs **engine 4.4.5.889 or later** and the engine module **AyLIB_fleet** beside the engine
(`AyLIB_fleet.dll`, `libAyLIB_fleet.so`). The broker works without it, but nothing is adopted: the
first `FLEET.*` call, or `pro_mqtt_unk_auto` / `pro_mqtt_dsc_auto`, logs one ERROR line naming the
module.

> Not the same "fleet" as [17_Updates_and_the_Fleet.md](17_Updates_and_the_Fleet.md): that one is
> about updating a fleet of **engine nodes**; this one is about a fleet of **field devices** behind
> one engine.

---

## The model

There is no registry beside the documents. **The `<dev>` is the registry row.** An adopted RTU is a
`<dev>` in a station document, with its blocks and points below it. Its identity and history are
attributes on it (`rtu_hw`, `rtu_fw`, `rtu_prj`, `rtu_dsc_ok`, `rtu_by`, `rtu_at`, `rtu_usr`,
`rtu_prof`, and `rtu_mrg_by` / `rtu_mrg_at` after a merge), saved in the document's file like
anything else. `FLEET.list` reads the documents and the broker's table of unknown RTUs, and keeps
nothing of its own.

An RTU is in one of four states:

| State | What it means | How it gets there |
|---|---|---|
| **unknown** | it publishes, but no served document has a `<dev>` of its id | it dials in for the first time; a row in the broker's table (`pro_mqtt_unk`, at most that many rows) |
| **adopted** | a `<dev>` of its id is served by the broker | `FLEET.adopt`, `FLEET.accept`, or `pro_mqtt_unk_auto="1"` |
| **retired** | its `<dev>` is kept but stopped, marked `rtu_ret` | `FLEET.retire(.., {keep:1})`; without `keep` the tree leaves the document and the RTU is simply gone |
| **gone** | a device the last walk knew is no longer served | its document stopped, paused or was parked |

An adopted RTU whose description changed is still adopted, with `changed` set. Its tree keeps
running unchanged until it is **merged**.

## The wire

The broker is an ordinary `[CON.tcp,PRO.mqtt]` server `<con>` with **`pro_topic_ver="1"`**. A `$`
marks an element id, `@` an attribute; `pro_pfx` is the first level. With `pro_pfx="PUMPS"` and a
station document `PUMPS/ST1`:

| Topic | Who publishes | Meaning |
|---|---|---|
| `PUMPS/ST1/$R01/@rtu_lnk` | RTU | `1` after it connects; its **will** is `0` |
| `PUMPS/ST1/$R01/@rtu_hw`, `@rtu_fw`, `@rtu_prj` | RTU | its hardware, firmware and project; the profile is chosen by these |
| `PUMPS/ST1/$R01/@rtu_dsc` | RTU | the summary of its description: the first 16 hex digits of the description's SHA-256 |
| `PUMPS/ST1/$R01/xml()/get` | centre | "send me your description", once per new summary |
| `PUMPS/ST1/$R01/xml()` | RTU | the description: one `<dev>` with its `<bi>` / `<io>` / `<var>`, plain ids |
| `PUMPS/ST1/$R01/$AI0/@val` | RTU | a value, as text (`3.42`), or `{"val":3.42,"tim":<epoch ms>}` to stamp the time |
| `PUMPS/ST1/$R01/$DO0/@val/set` | centre | a command: QoS 1, never retained, sent only to the sessions subscribed to it |
| `PUMPS/ST1/$R01/$DO0/@val` | RTU | the applied value, back after a command |

The RTU subscribes to `PUMPS/ST1/$R01/#`. Its **key** is `ST1/$R01`: the topic after `pro_pfx`, up
to and including the first `$` level. Every `FLEET.*` call names an RTU by its key.

A description:

```xml
<dev id="R01" desc="pump station north" rtu_hw="pump-rtu-2" rtu_fw="1.4.0" rtu_prj="pumps-std">
  <bi id="IN" desc="inputs">
    <io id="AI0" desc="discharge pressure" val_unt="bar"/>
    <io id="AI1" desc="flow" val_unt="m3/h"/>
    <io id="DI0" desc="pump running"/>
  </bi>
  <io id="DO0" desc="pump command"/>
</dev>
```

At adoption the ids become `R01/AI0` and so on, and `pro_con` / `pro_adr` are written by the centre.
A description may **not** set a function (`*_fnc`), an ACL or any other `xdb_*` field (except
`xdb_cls` and `xdb_tim`), a connection field (`con_*`), a timer (`evt_*`), `rtu_*`, `pro_con` or
`pro_slave_con`. Those are dropped and counted (`dropped`). Each id must be letters, digits,
`_ - . :`, at most 63 characters with the prefix. A description larger than `pro_mqtt_dsc_max`
(256 KiB by default), or one whose summary does not match, is not held.

The AyMONmini firmware speaks this wire.

## The broker's fields

On the broker's `<con>`, beside the usual PRO.mqtt server fields:

| Field | Meaning |
|---|---|
| `pro_topic_ver="1"` | the marked topics above. Without it the broker serves `<dev>`s by `pro_adr` as before, and none of this applies |
| `pro_mqtt_docs="PUMPS/ST*"` | also serve the `<dev pro_con>` of every **running, unparked** document of the same tree whose name matches, under that document's own name. A station that pauses, stops or is parked drops out at the next second's walk |
| `pro_mqtt_unk="64"` | keep at most this many unknown RTUs (`MQTT.unknown`, `FLEET.list`) |
| `pro_mqtt_unk_auto="1"` | adopt an unknown RTU as soon as its valid description arrives |
| `pro_mqtt_dsc_auto="1"` | merge an adopted RTU's changed description by itself when the merge has no conflict |
| `pro_mqtt_dsc_max` | the largest description held, in bytes (262144) |
| `pro_mqtt_resend="32,300"` | hold a command for an RTU that is away: the last value per point, at most 32, sent when it subscribes again within 300 s. Absent: such a command is refused (`NOT SENT`), nothing stored |
| `pro_mqtt_spare="refuse"` | in a cluster, a spare node's broker refuses CONNECT (CONNACK 3, MQTT 5 0x88) and closes connected clients, so RTUs go to the master |
| `pro_onunk="main.onunk(exc,cid,topic,nid)"` | a script, once per new unknown id |
| `pro_ondsc="main.ondsc(key,dsc)"` | a script, once per new valid description |
| `con_auth` | the logins (below) |

The station document names the broker nowhere. It holds the **classes** an adopted tree is built
with, and its `evt_adr` receives the audit records.

## The functions

Every `FLEET.*` function needs **role 6** (Engineer) or above. The shell's `fleet` command gives the
same answers as one JSON line (`fleet help` lists them). A refusal throws inside `try` with the
reason, and outside `try` it writes one ERROR line.

| Call | Does | Answers |
|---|---|---|
| `FLEET.list(con [, {doc, state, type, fw, prof, limit, offset}])` | every RTU of the broker; `type` = `rtu_hw`; a value ending in `*` is a prefix | `[{key, document, id, state, link, fw, prj, hw, prof, dsc, dsc_ok, changed, points, usr, by, at, seen, retired}]` |
| `FLEET.stat(con)` | totals | `{adopted, unknown, gone, retired, linked, changed, waiting, held, held_bytes, acl_refused, adopt_ok, merge_ok, retire_ok, login_ok, .._refused, slots_used, slots_limit, cmd_held, cmd_resent, cmd_expired, cmd_full, by_hw, by_fw, by_prof}` |
| `FLEET.adopt(con, key [, {parent, cls_dev, cls_bi, cls_io, prof, dry}])` | builds the `<dev>` tree from the held description, adds it to the station document, saves it; `dry:1` = the plan only; `prof:'X'` names a profile, `'-'` none | `{ok, key, doc, id, elements, dropped, dsc, profile, saved}`; dry: `{.., ids, classes, missing, dropped, refusals}` |
| `FLEET.merge(con, key [, {dry}])` | merges a changed description into the adopted tree (below) | `{ok, from, to, base, dry, saved, conflicts_n, added, changed, kept, conflicts, disabled, enabled, notes}` |
| `FLEET.accept(con [, {doc, type, fw, state, prof, limit, dry}])` | adopts every matching unknown RTU and merges every changed one without a conflict (one with a conflict waits); one save per station document | `{dry, items:[{key, what, ok, why}], adopted, merged, waiting, skipped, refused, ms}` |
| `FLEET.compare(con [, {doc, type, fw, prof, keys}])` | groups RTUs by description and lists, for every group unlike the largest, what differs, point by point | `{groups:[{dsc, n, majority, keys}], diff:[{dsc, keys, points_added, points_missing, attrs:[{pt, atr, kind, majority, this}]}], majority, compared, not_held}` |
| `FLEET.retire(con, key [, {keep, usr}])` | the RTU leaves the fleet: its tree out of the document and the file (`keep:1` = kept, stopped, `rtu_ret`), its bases moved to `retired/`, its held commands dropped, its device slot freed, its login turned off | `{ok, key, doc, id, keep, saved, base_moved, cmd_dropped, usr, login[, retired]}` |
| `FLEET.login(con, key [, {usr, off}])` | makes or renews the RTU's device login with a generated password; `off:1` turns it off | `{ok, key, usr, pfx, pwd, renewed, disabled, saved}` |

`FLEET.accept` is refused on the broker connection's own thread, because that thread would stop
serving its sessions for the whole run. Call it from the shell, or from a `<thr>`'s timer.

`MQTT.unknown(con)` lists the unknown table as the broker sees it. `MQTT.dsc(con, key)` gives a held
description. `MQTT.rescan(con)` walks the served devices now instead of within the next second or
two.

Every adopt, merge, retire and login writes one **audit record** (`knd` `aud`, `what`, `result`,
`key`, the caller's role) to the station document's `evt_adr`, the
[record pipeline](11_Records_and_Saving.md)'s usual place.

### Merging three ways

The **base** is the description accepted last, kept beside the station document as
`<stem>.rtu/<rid>.<summary>.xml` (for `db_ST1.xml`: `db_ST1.rtu/R01.612f6382113a52c3.xml`). For
each field the merge compares the base, the centre's tree as it stands, and the new description:

* the centre did not change it → it takes the new value;
* the RTU did not change it → the centre's value stays;
* both changed it → a **conflict**: a `pro_*` field takes the RTU's value, any other keeps the
  centre's. `FLEET.accept` and `pro_mqtt_dsc_auto` leave such an RTU waiting; `FLEET.merge` does it
  and lists what it decided.

A new point is added, with the profile's rule applied to it. A point the RTU no longer has is
**DISABLED** and marked `rtu_gone`, never deleted, so its history and the links to it stay. All of a
merge goes in, or none of it, with one save. Without a base (an RTU adopted by an older engine, or a
node that never saw the adoption) the centre keeps its values and says so in one WARN line.

## Profiles

A profile says how an RTU of a kind is set up when it is adopted. It sits below `/*/config` of the
broker's document; a station's own profile of the same id replaces it for that station.

```xml
<rtuprof id="PUMP" rtu_hw="pump-rtu*" cls_dev="cls_DEV" cls_bi="cls_BI">
  <rtupt pt="AI0" cls="cls_AI" val_min="0" val_max="10" val_alm_onlhi_wrn="6" val_alm_onlhi_alm="8"/>
  <rtupt pt="AI*" cls="cls_AI" val_min="0" val_max="100"/>
  <rtupt pt="DO*" cls="cls_DO"/>
</rtuprof>
```

* **Picked by identity.** `rtu_hw`, `rtu_prj` and `rtu_fw` are compared with the RTU's description:
  an exact match scores 2, a `*` prefix scores 1. The highest sum wins. A tie at the top is refused,
  naming both. `ver="2"` is written into `rtu_prof` as `PUMP@2`.
* **A rule per point.** `pt` is matched against the point's own id (a block's too), and the first
  rule that matches wins. Its `cls` beats the description's `xdb_cls`, which beats the call's
  `cls_*`, which beats the profile's.
* **Operating values only.** `desc`, `val_min`, `val_max`, `his_per`, `evt_per`, `evt_dly`,
  `val_alm_*`, `alm_dly_*`, `val_cnv_*`. A profile with a function, an ACL or a `pro_*` field is
  refused, naming the field: what a point **does** is its class's business.
* Applied at adoption, and to points a merge adds. Nothing already there is re-applied.

## Logins and topics

Give every RTU a login of its own on the broker's `con_auth`:

```xml
<usr usr_id="rtu.PUMPS.ST1.R01" usr_kind="dev" usr_mqtt_pfx="PUMPS/ST1/$R01" usr_pwd="$pbkdf2-sha256$.."/>
```

* **Confined to its prefix.** Such a login may PUBLISH only below `usr_mqtt_pfx`, and never a command
  (`.../set`) or a description request (`xml()/get`); a PUBLISH outside it is dropped (MQTT 5:
  0x87). It may SUBSCRIBE only to filters below the prefix (0x80 / 0x87). One WARN line a minute per
  session, `acl_refused` in `FLEET.stat` and `/metrics`. A login without a prefix is unchanged.
* **`FLEET.login` makes it.** The password is 24 characters, answered once in `pwd`. Only its PBKDF2
  hash is stored (`auth_iter` rounds), and the file is saved. Calling it again renews the password,
  and the login's running sessions end. `off:1` turns it off (`usr_exp`). The default name is
  `rtu.<document with . for />.<id>`. A login can be made before the RTU is ever seen.
* **The licence.** A device login (`usr_kind="dev"` with a prefix) takes **no user slot**
  (`max_cli`). On a `pro_topic_ver="1"` broker **every served `<dev>` takes a device slot**: FREE has
  8, and the 9th RTU's values are refused. Unknown RTUs take none. `FLEET.stat` shows `slots_used` /
  `slots_limit`.

## Commands for an RTU that is away

A write to a point under an RTU's `<dev>` (`PRO.out` on `pro`) goes out as
`<document>/$R01/$DO0/@val/set` to the sessions whose subscription matches. If nobody is subscribed,
the write is refused with an ERROR line (`NOT SENT`) and nothing is stored. With
`pro_mqtt_resend="<max>[,<s>]"` the command is **held** instead. Only the last value per point is
kept, at most `<max>` of them (300 s if `<s>` is absent). It is sent when the RTU subscribes again,
and dropped when the time runs out or the RTU is retired. `FLEET.stat` counts `cmd_held`,
`cmd_resent`, `cmd_expired` and `cmd_full`.

Each command is still a value the RTU applies. The RTU publishes what it did on `@val`, and that
comes back into the same `pro`, so the point shows the field's state, not the request.

## A broker in a cluster

The station documents can be cluster documents like any other (see [10_Two_Engines.md](10_Two_Engines.md)).

* **The spare refuses CONNECT** with `pro_mqtt_spare="refuse"`. RTUs given both nodes' addresses
  (or a load balancer asking `/health/primary`, see [16_Metrics_and_Health.md](16_Metrics_and_Health.md))
  find the master on their own.
* **`pro_mqtt_docs`** serves only running, unparked documents, so on the spare nothing is served and
  nothing is adopted.
* **An adoption or a merge reaches the spare** through replication, as one subtree, in memory. When
  the spare is promoted it **saves the adopted trees into its own file**. If it holds no merge base
  for an adopted RTU, it asks that RTU once for its adopted description and writes it as the base,
  so the next merge has one.

### A plant cluster mirrored to a centre

A plant's two-node cluster can be mirrored to a central engine by PRO.rep, dialled out from the plant
side. The centre then sees every station document and its RTUs as values.
A promotion at the plant gives the centre's subscription a full copy, and the centre subscribes
every plant node that dials in, so the mirror keeps going after a plant failover. **The fleet
operations themselves (adopt, merge, retire, login) run at the plant.** Running them from the centre
on the mirror is not there yet.

## What it costs

Measured on one node (a laptop-class x64 machine):

| | |
|---|---|
| RTUs behind one broker | **10 000**, in **500** station documents |
| a PUBLISH while the RTUs link | **28 µs** (was 128 µs before a document was found by a name index) |
| 5000 PUBLISH a second | **39 %** of one core |
| `FLEET.accept` of **1000** RTUs | **1.8 s** (one save per station document) |
| idle, 550 documents | 7.7 % of one core, from the documents' own threads |
| last start walk after starting | 2.8 s |

A description held in memory is released once it is adopted or merged. `FLEET.list` with a `limit`
reads only its page in full.

## Limits

Stated plainly:

* **A cluster group holds at most 32 cluster documents** per node. The 33rd gets no role; one ERROR
  line names the documents past the limit. PRO.rep likewise replicates at most 32 `pro_rep_doc`
  entries per connection. A larger fleet uses more station documents **outside** the group, or
  several groups.
* **MQTT 5** paths of this feature (reason codes beyond those above, properties) and **TLS on a
  board** are not covered by the measurements; the rigs ran MQTT 3.1.1 over plain TCP on one machine.
* **A real board.** One ESP32-S3 board with AyMONmini 4.4.6.953 has run against this centre over
  Wi-Fi: login, will, description, adopt, merge, values both ways, a broker restart. The numbers
  above were measured with simulated RTUs.
* The centre-side fleet operations on a mirror (above).

## See also

* [PRJEDU_rtus](../examples/protocols/PRJEDU_rtus/README.md), the walk-through.
* [05_Connections_and_Protocols.md](05_Connections_and_Protocols.md): MQTT in general.
* [06_Access_and_Safety.md](06_Access_and_Safety.md): `con_auth`, roles, `xdb_acl`.
* [16_Metrics_and_Health.md](16_Metrics_and_Health.md): `/metrics`, where `aymon_fleet_*` appear.
* The reference: [`FLEET`](reference/08_Engine_Modules.md#fleet) and
  [PRO.mqtt](reference/09_Connection_and_Protocol_Types.md#promqtt).
