# AyMON

**An industrial monitoring and automation engine, for Windows and Linux.** It
speaks the field protocols, keeps the whole plant as one live, addressable
XML-shaped tree, runs scripts and timers on that tree, raises alarms, writes
history and serves the web pages. One engine runs on a small box and on a
server; the difference is configuration, not a different build.

**Try it in your browser: [demo.aymon.ca](https://demo.aymon.ca/)** — twenty of
the examples below, running live on a small shared server. Nothing to install;
whatever you change goes back to the repository's copy every 3 hours. There is
also a [simulated ESP32 board](https://mini.demo.aymon.ca/) you can type to.

**Fast, and measured:** in most of the jobs we measured, from the MQTT broker and
the web server to XPath and device polling, it is level with the well-known
libraries and servers that do the same work, or ahead of them. The numbers, and
where it is behind: [Performance](docs/20_Performance.md).

- **One command, nothing to install.** Every example here starts with
  `run.bat` or `./run.sh` — no licence, no hardware, no database. The
  machines they talk to come with them, simulated.
- **Protocols as configuration.** Modbus, OPC UA, BACnet/IP, MQTT, SNMP, SQL,
  HTTP / REST and WebSocket, with TLS, are elements in the XML, not code to write.
- **Two engines, one job.** Replication, and a cluster that fails over: kill
  the master and the spare carries on from the same unit within a second or two.
  A third engine reads and writes that job with one line of script, and never
  learns which node has it.
- **AI assistants, inside rules.** An MCP endpoint lets Claude or any MCP
  client read the plant and change what it is allowed to — and nothing else.
- **In production.** The same engine runs data-centre monitoring (DCIM)
  systems: one of them follows more than 1 800 devices and 270 000 points on
  three nodes. See
  [In the field](docs/08_In_the_Field.md).
- **Small.** One executable and a few libraries: 4.7 MB for the core on
  Windows, 10.1 MB with every optional module. See
  [what the engine is made of](#what-the-engine-is-made-of).
- **Free to run.** The FREE edition never expires and allows production use
  within 8 connections, 8 devices and 4 logged-in users.
- **On a microcontroller: [AyMONmini](https://docs.aymon.ca/mini/)** — the same runtime and script engine on an ESP32-S2 or ESP32-S3, installed from the browser. [Try it without a board](https://mini.demo.aymon.ca/).

<table>
<tr>
<td width="50%" valign="top">
<img src="media/cluster_failover.gif" width="420" alt="Two cluster nodes side by side: the master is stopped, the spare becomes master and the count goes on"><br>
<b><a href="examples/cluster/PRJEDU_cluster/">PRJEDU_cluster</a></b> — two engines, one job. The
master is stopped; a second later the spare is master and goes on from the
same unit.
</td>
<td width="50%" valign="top">
<img src="media/vision_line.gif" width="420" alt="A filling line on camera: each bottle inspected, a bottle without a cap rejected"><br>
<b><a href="examples/ai-vision/PRJEDU_vision/">PRJEDU_vision</a></b> — a camera inspects bottles
inside the engine: a missing cap, the wrong cap, a short fill. Twenty lines of
JScript; no Python, no OpenCV.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="media/robot_mcp.gif" width="420" alt="A six-axis arm picking and placing parts, started by an AI assistant over MCP"><br>
<b><a href="examples/ai-vision/PRJEDU_robot_mcp/">PRJEDU_robot_mcp</a></b> — an AI assistant runs a
robot cell over MCP. It may load, play and pause; power, brakes and a
protective stop stay with a person.
</td>
<td width="50%" valign="top">
<img src="media/adsb_map.png" width="420" alt="Aircraft on a radar-style map around Istanbul Airport, one squawking an emergency"><br>
<b><a href="examples/hobby/PRJPER_adsb/">PRJPER_adsb</a></b> — the aircraft overhead, from an
ADS-B receiver or the simulated one around Istanbul Airport. An emergency
squawk is an alarm, set in configuration.
</td>
</tr>
</table>

Every example comes with a drawing of how it is put together, at the bottom of its page and in its
README:

<table>
<tr>
<td width="50%" valign="top">
<a href="examples/labs/PRJEDU_plc/"><img src="examples/labs/PRJEDU_plc/www/flow.svg" width="420" alt="a filling line, its remote I/O and the PLC"></a><br>
<b><a href="examples/labs/PRJEDU_plc/">PRJEDU_plc</a></b> — a filling line as a simple P&amp;ID, the remote I/O's registers and the PLC's step sequence, the HMI on two ports.
</td>
<td width="50%" valign="top">
<a href="examples/board/PRJHW_fan/"><img src="examples/board/PRJHW_fan/www/wiring.svg" width="420" alt="how the parts are wired to a Raspberry Pi"></a><br>
<b><a href="examples/board/PRJHW_fan/">PRJHW_fan</a></b> — how the parts go to a Raspberry Pi's pins: each bus in its own colour, the 3.3 V and 5 V warnings.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="examples/data/PRJEDU_mirror/"><img src="examples/data/PRJEDU_mirror/www/flow.svg" width="420" alt="a list that is a table"></a><br>
<b><a href="examples/data/PRJEDU_mirror/">PRJEDU_mirror</a></b> — a list that is a SQL table: what the mirror writes, what it loads back, and another program writing the table.
</td>
<td width="50%" valign="top">
<a href="examples/hosting/PRJEDU_sites/"><img src="examples/hosting/PRJEDU_sites/www/flow.svg" width="420" alt="one engine, one port, several projects"></a><br>
<b><a href="examples/hosting/PRJEDU_sites/">PRJEDU_sites</a></b> — one process, one port: the door hands each request to its project by the Host header; what each may see of the others.
</td>
</tr>
</table>

<details>
<summary><b>All 36 drawings</b>, in the order of <a href="#the-examples">the examples</a></summary>

<table>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/start/PRJEDU_101/"><img src="examples/start/PRJEDU_101/flow.svg" width="200" alt="first steps"></a><br><sub><a href="examples/start/PRJEDU_101/">PRJEDU_101</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/protocols/PRJEDU_modbus/"><img src="examples/protocols/PRJEDU_modbus/www/pid.svg" width="200" alt="the tank, its points and who reads them"></a><br><sub><a href="examples/protocols/PRJEDU_modbus/">PRJEDU_modbus</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/protocols/PRJEDU_mqtt/"><img src="examples/protocols/PRJEDU_mqtt/www/pid.svg" width="200" alt="the tank, its topics and who reads them"></a><br><sub><a href="examples/protocols/PRJEDU_mqtt/">PRJEDU_mqtt</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/protocols/PRJEDU_snmp/"><img src="examples/protocols/PRJEDU_snmp/www/pid.svg" width="200" alt="the tank, its OIDs and who reads them"></a><br><sub><a href="examples/protocols/PRJEDU_snmp/">PRJEDU_snmp</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/protocols/PRJEDU_opcua/"><img src="examples/protocols/PRJEDU_opcua/www/flow.svg" width="200" alt="a moulding machine over OPC UA"></a><br><sub><a href="examples/protocols/PRJEDU_opcua/">PRJEDU_opcua</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_sqlite/"><img src="examples/data/PRJEDU_sqlite/www/flow.svg" width="200" alt="three timers and the page, one file"></a><br><sub><a href="examples/data/PRJEDU_sqlite/">PRJEDU_sqlite</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_odbc/"><img src="examples/data/PRJEDU_odbc/www/flow.svg" width="200" alt="one connection string picks the database"></a><br><sub><a href="examples/data/PRJEDU_odbc/">PRJEDU_odbc</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_records/"><img src="examples/data/PRJEDU_records/www/flow.svg" width="200" alt="the engine keeps the history"></a><br><sub><a href="examples/data/PRJEDU_records/">PRJEDU_records</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_mirror/"><img src="examples/data/PRJEDU_mirror/www/flow.svg" width="200" alt="a list that is a table"></a><br><sub><a href="examples/data/PRJEDU_mirror/">PRJEDU_mirror</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_xdbsql/"><img src="examples/data/PRJEDU_xdbsql/www/flow.svg" width="200" alt="SQL on the tree"></a><br><sub><a href="examples/data/PRJEDU_xdbsql/">PRJEDU_xdbsql</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_sqlxdb/"><img src="examples/data/PRJEDU_sqlxdb/www/flow.svg" width="200" alt="names from the tree in a query"></a><br><sub><a href="examples/data/PRJEDU_sqlxdb/">PRJEDU_sqlxdb</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_durable/"><img src="examples/data/PRJEDU_durable/www/flow.svg" width="200" alt="values that come back after a crash"></a><br><sub><a href="examples/data/PRJEDU_durable/">PRJEDU_durable</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/data/PRJEDU_net/"><img src="examples/data/PRJEDU_net/www/flow.svg" width="200" alt="mail and files from the engine"></a><br><sub><a href="examples/data/PRJEDU_net/">PRJEDU_net</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/web/PRJEDU_web/"><img src="examples/web/PRJEDU_web/www/flow.svg" width="200" alt="one port, three services"></a><br><sub><a href="examples/web/PRJEDU_web/">PRJEDU_web</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/web/PRJEDU_pages/"><img src="examples/web/PRJEDU_pages/www/flow.svg" width="200" alt="a page the engine writes"></a><br><sub><a href="examples/web/PRJEDU_pages/">PRJEDU_pages</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/web/PRJEDU_telnet/"><img src="examples/web/PRJEDU_telnet/flow.svg" width="200" alt="a shell into a running engine"></a><br><sub><a href="examples/web/PRJEDU_telnet/">PRJEDU_telnet</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/web/PRJEDU_hardening/"><img src="examples/web/PRJEDU_hardening/www/flow.svg" width="200" alt="a plant delivered weak, on purpose"></a><br><sub><a href="examples/web/PRJEDU_hardening/">PRJEDU_hardening</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/cluster/PRJEDU_rep/"><img src="examples/cluster/PRJEDU_rep/www/flow.svg" width="200" alt="two engines, one plant"></a><br><sub><a href="examples/cluster/PRJEDU_rep/">PRJEDU_rep</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/cluster/PRJEDU_cluster/"><img src="examples/cluster/PRJEDU_cluster/www/flow.svg" width="200" alt="two engines, one job, and a failover"></a><br><sub><a href="examples/cluster/PRJEDU_cluster/">PRJEDU_cluster</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/cluster/PRJEDU_remote/"><img src="examples/cluster/PRJEDU_remote/www/flow.svg" width="200" alt="a document on another node"></a><br><sub><a href="examples/cluster/PRJEDU_remote/">PRJEDU_remote</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/hosting/PRJEDU_sites/"><img src="examples/hosting/PRJEDU_sites/www/flow.svg" width="200" alt="one engine, one port, several projects"></a><br><sub><a href="examples/hosting/PRJEDU_sites/">PRJEDU_sites</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/labs/PRJEDU_plc/"><img src="examples/labs/PRJEDU_plc/www/flow.svg" width="200" alt="a filling line, its remote I/O and the PLC"></a><br><sub><a href="examples/labs/PRJEDU_plc/">PRJEDU_plc</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/labs/PRJEDU_pid/"><img src="examples/labs/PRJEDU_pid/www/pid.svg" width="200" alt="the heater block and its control loop"></a><br><sub><a href="examples/labs/PRJEDU_pid/">PRJEDU_pid</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/labs/PRJEDU_oee/"><img src="examples/labs/PRJEDU_oee/www/pid.svg" width="200" alt="one machine, seven registers, and the MES that reads them"></a><br><sub><a href="examples/labs/PRJEDU_oee/">PRJEDU_oee</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/labs/PRJEDU_robotarm/"><img src="examples/labs/PRJEDU_robotarm/www/wiring.svg" width="200" alt="how a real cell is wired"></a><br><sub><a href="examples/labs/PRJEDU_robotarm/">PRJEDU_robotarm</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/ai-vision/PRJEDU_mcp/"><img src="examples/ai-vision/PRJEDU_mcp/www/flow.svg" width="200" alt="two MCP doors into a tank plant"></a><br><sub><a href="examples/ai-vision/PRJEDU_mcp/">PRJEDU_mcp</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/ai-vision/PRJEDU_robot_mcp/"><img src="examples/ai-vision/PRJEDU_robot_mcp/www/flow.svg" width="200" alt="an assistant in a robot cell, inside its rules"></a><br><sub><a href="examples/ai-vision/PRJEDU_robot_mcp/">PRJEDU_robot_mcp</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/ai-vision/PRJEDU_gauge/"><img src="examples/ai-vision/PRJEDU_gauge/www/flow.svg" width="200" alt="a dial gauge read by a camera, in Python"></a><br><sub><a href="examples/ai-vision/PRJEDU_gauge/">PRJEDU_gauge</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/ai-vision/PRJEDU_pycall/"><img src="examples/ai-vision/PRJEDU_pycall/www/flow.svg" width="200" alt="two queued calls into Python"></a><br><sub><a href="examples/ai-vision/PRJEDU_pycall/">PRJEDU_pycall</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/ai-vision/PRJEDU_vision/"><img src="examples/ai-vision/PRJEDU_vision/www/line.svg" width="200" alt="the filling line, the camera and what the engine does with its pictures"></a><br><sub><a href="examples/ai-vision/PRJEDU_vision/">PRJEDU_vision</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/hobby/PRJPER_tello/"><img src="examples/hobby/PRJPER_tello/www/flow.svg" width="200" alt="a ground station for a Tello drone"></a><br><sub><a href="examples/hobby/PRJPER_tello/">PRJPER_tello</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/hobby/PRJPER_adsb/"><img src="examples/hobby/PRJPER_adsb/www/chain.svg" width="200" alt="from the aircraft to the map"></a><br><sub><a href="examples/hobby/PRJPER_adsb/">PRJPER_adsb</a></sub></td>
</tr>
<tr>
<td width="25%" valign="top" align="center"><a href="examples/hobby/PRJPER_phone/"><img src="examples/hobby/PRJPER_phone/www/flow.svg" width="200" alt="a phone as a device of the engine"></a><br><sub><a href="examples/hobby/PRJPER_phone/">PRJPER_phone</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/board/PRJHW_fan/"><img src="examples/board/PRJHW_fan/www/wiring.svg" width="200" alt="how the parts are wired to a Raspberry Pi"></a><br><sub><a href="examples/board/PRJHW_fan/">PRJHW_fan</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/board/PRJHW_lock/"><img src="examples/board/PRJHW_lock/www/wiring.svg" width="200" alt="how the parts are wired to a Raspberry Pi"></a><br><sub><a href="examples/board/PRJHW_lock/">PRJHW_lock</a></sub></td>
<td width="25%" valign="top" align="center"><a href="examples/board/PRJHW_reverse/"><img src="examples/board/PRJHW_reverse/www/wiring.svg" width="200" alt="how the parts are wired to a Raspberry Pi"></a><br><sub><a href="examples/board/PRJHW_reverse/">PRJHW_reverse</a></sub></td>
</tr>
</table>
</details>

This repository is where you get AyMON: the engine for Windows and Linux in
`bin/`, and runnable projects for learning, teaching and hobby use. Every example starts with one
command and needs **no licence, no hardware and no database** unless its own
README says otherwise.

The same pages as a searchable site: **https://docs.aymon.ca/** — and the
examples running live: **https://demo.aymon.ca/**

```
AyMON/
  bin/win-x64/     the engine (AyXDB.exe) and its runtime, Windows x64
  bin/linux-x64/   the same engine for Linux x86-64 (AyXDB + lib*.so)
  bin/linux-arm64/ the same engine for 64-bit ARM, such as a Raspberry Pi
  bin/lic/         the education licence - one file, every PRJEDU_ example and
                   every platform
  examples/        the examples, one folder per group:
    start/           first steps (PRJEDU_101)
    protocols/       Modbus, MQTT, SNMP, OPC UA - both ends, no hardware
    data/            databases, mail and files
    web/             live pages, pages the engine writes, logins, a
                     maintenance shell, a plant to harden
    cluster/         engines together: replication, a cluster that fails over,
                     a document on another node
    hosting/         several projects in one engine, behind one port
    ops/             running it in production: Prometheus, Grafana, health probes
    labs/            course labs: a PLC program, PID, OEE, a robot arm
    ai-vision/       AI assistants over MCP, Python, machine vision
    hobby/           a drone, the aircraft overhead, your phone (PRJPER_*)
    board/           a Raspberry Pi's own pins: a fan, a lock, a parking sensor (PRJHW_*)
  docs/            short guides, the real-hardware page and the field page
  media/           the pictures in this README
  licenses/        third-party licence texts
```

## Run one

```bat
cd examples\start\PRJEDU_101
run.bat
```

`run.bat` finds the engine in `..\..\..\bin\win-x64` and hands it the licence in
`..\..\..\bin\lic` with `-lic:` — one licence per process, so projects under
different licences can run side by side on one machine. Stop it with CTRL-C.
Everything the engine did is in that project's `log\` directory and on the
console.

To point at an engine installed somewhere else:

```bat
run.bat "C:\Program Files\AyMON\bin"
```

## On Linux

Every example has a `run.sh` beside its `run.bat` (and `run_plant.sh` /
`run_centre.sh`, `shell.sh`, `try.sh` where there is a `.bat` of that name):

```bash
cd examples/start/PRJEDU_101
./run.sh
```

It does what `run.bat` does: finds the engine for the machine — `../../../bin/linux-x64`,
or `../../../bin/linux-arm64` on 64-bit ARM such as a Raspberry Pi — hands it
the licence in `../../../bin/lic` with `-lic:`, and starts it in the project
directory. Stop it with Ctrl-C (or ESC); Ctrl-X opens the maintenance prompt.
The same education licence works on both platforms.

| | |
|---|---|
| **Machine** | x86-64 with glibc 2.34 or newer and OpenSSL 3: Ubuntu 22.04+, Debian 12+, Fedora 35+, RHEL / Rocky 9, and WSL on Windows. The engine takes `libssl.so.3` from the system (`sudo apt install libssl3` if `run.sh` says it is missing); everything else ships in `bin/linux-x64`. |
| **Raspberry Pi / ARM** | 64-bit ARM (aarch64) with the same glibc and OpenSSL: Raspberry Pi 4 or 5 with **64-bit** Raspberry Pi OS (Bookworm or Trixie), or another arm64 board. `run.sh` picks `bin/linux-arm64` by itself. A 32-bit system has no engine here. The engine and the examples have run on a real Raspberry Pi 5 (Debian 13); a Pi 4 has not been tried. |
| **Helpers** | `examples/web/PRJEDU_telnet/shell.sh` and `examples/ai-vision/PRJEDU_mcp/try.sh` run small Python 3 scripts (standard library only) — the counterparts of `shell.ps1` / `try.ps1`. |
| **Python in the engine** | only `PRJEDU_gauge` and `PRJEDU_pycall` (and `PRJPER_tello`'s optional video decoder on Linux): `bin/linux-x64` (and `bin/linux-arm64`, like `bin\win-x64` on Windows) holds a Python module for **Python 3.11** (`libAyLIB_Python311.so`: Debian 12, Raspberry Pi OS Bookworm; deadsnakes on Ubuntu) and one for **Python 3.13** (`libAyLIB_Python313.so`: Debian 13, Raspberry Pi OS Trixie; it needs glibc 2.38, which Ubuntu 22.04 does not have); the engine takes the one whose Python the machine has — the gauge with numpy installed for that version, pycall with the standard library only. The engine needs Python's **shared library**, a package of its own that `python3` does not bring: `sudo apt install libpython3.11` on Bookworm, `libpython3.13` on Trixie (and `python3-numpy` for the gauge). Every other example runs without it — the module is loaded only when a document has a Python script. |
| **ODBC** | `PRJEDU_odbc` runs on its embedded SQLite out of the box. For PostgreSQL or SQL Server install unixODBC and the driver (`sudo apt install unixodbc odbc-postgresql`); on Linux the drivers are named in `/etc/odbcinst.ini` — `{PostgreSQL Unicode}`, not Windows' `{PostgreSQL Unicode(x64)}`. PostgreSQL without ODBC (`ConnStrPGNATIVE`, `DRIVER=PostgreSQLi`) needs only `sudo apt install libpq5`. |
| **Paths** | the projects write `%PRJ%` / `%DB%` paths with `/`, which both platforms read; a file database written as `Database=log\x.db` works too — on Linux the engine reads the `\` as a separator. |
| **Copied from Windows?** | a zip loses the executable bits: `chmod +x examples/*/*/*.sh bin/linux-*/AyXDB`. A `git clone` keeps them. |

## On a Mac

There is no macOS build of the engine. A Mac runs the Linux engine of this
repository in a small Linux virtual machine made with [Lima](https://lima-vm.io)
(free): on Apple silicon (M1 and later) that is `bin/linux-arm64` at native
speed, on an Intel Mac `bin/linux-x64`.

```bash
brew install lima
git clone https://github.com/akya-dev/AyMON.git
cd AyMON
tools/mac/aymon-vm.sh examples/start/PRJEDU_101
```

The first run creates a VM named `aymon` (Debian 12, whose Python 3.11 is one
of the two versions the engine's Python modules are built for), mounts this repository into it, and
installs `libssl3`, `libpython3.11` and `python3-numpy` — a few minutes and a ~300 MB download,
once. After that the script starts the example's `run.sh` inside the VM; stop it
with Ctrl-C.

| | |
|---|---|
| **Another script** | name it after the folder: `tools/mac/aymon-vm.sh examples/cluster/PRJEDU_cluster run_S02.sh` (the second engine, in a second terminal), `tools/mac/aymon-vm.sh examples/web/PRJEDU_telnet shell.sh`. |
| **Web pages** | Lima forwards the ports the engine listens on: the addresses in the READMEs (`http://127.0.0.1:<port>/`) open in the Mac's browser. |
| **The VM** | `tools/mac/aymon-vm.sh --shell` opens a shell in it, `--stop` stops it (the next run starts it again), `--delete` removes it. |
| **Devices** | examples that talk over the network work as on Linux. USB and serial devices and a USB camera are on the Mac, not in the VM: `PRJEDU_vision` runs on its recorded frames. |
| **Status** | the script has not yet been tried on a real Mac. If something goes wrong, please [open an issue](https://github.com/akya-dev/AyMON/issues/new/choose) with what it printed. |

## What the engine is made of

`bin/` holds the whole engine: one executable and a few libraries. The core,
`AyXDB`, `AyDATA` and `AyPRO`, is 4.7 MB on Windows and 7.4 MB on Linux; with
every optional module it is 10.1 MB on Windows and 15.2 MB on Linux. A module is
loaded only when a project uses it.

| File | What it is | Windows x64 | Linux x64 | Lines of code |
|---|---|---:|---:|---:|
| `AyXDB` (`.exe`) | the process: loads the engine, runs the console | 90 KB | 145 KB | 1 563 |
| `AyDATA` | values and types, the XML document tree with its XPath, JSON | 992 KB | 1.28 MB | 35 292 |
| `AyPRO` | the engine: events, threads and queues, connections and protocols, scripting, SQL, cluster and replication, several projects in one process | 3.66 MB | 5.94 MB | 141 748 |
| | shared by `AyXDB` and `AyPRO`: the log, utilities, the thread base | | | 3 666 |
| `AyLIB_net` | mail, FTP and SFTP, file and ZIP functions | 345 KB | 598 KB | 4 069 |
| `AyLIB_vision` | cameras and image functions | 487 KB | 839 KB | 9 036 |
| `AyLIB_hw` | a board's GPIO, PWM, I²C and SPI | 199 KB | 397 KB | 6 733 |
| `AyLIB_Python311` / `313` | Python scripts, one module per Python version | 322 / 327 KB | 534 / 534 KB | 2 382 |
| `AyLIB_sec` | sealed secrets: passwords and keys kept as tokens in the files, opened only where they are used | 75 KB | 99 KB | 873 |
| `AyLIB_host` | the host of several projects in one process: start, stop, add, remove, back up and update a project | 921 KB | 1.23 MB | 7 417 |
| `AyLIB_opc` | the OPC UA client | 230 KB | 288 KB | 9 035 |
| `AyLIB_bacnet` | BACnet/IP: a client for building controllers, and the engine as a BACnet device | 406 KB | 548 KB | 7 321 |
| `AyLIB_xql` | XDB SQL: the documents asked with SQL, and the statements of PostgreSQL clients | 460 KB | 638 KB | 5 716 |
| `AyLIB_mcp` | the MCP server: AI assistants read and, when allowed, write the plant over the Model Context Protocol | 145 KB | 158 KB | 3 060 |
| `AyLIB_fleet` | a fleet of RTUs: adopted into a station document, merged, retired, given logins | 322 KB | 473 KB | 2 926 |
| `AyPRO_sqlite` | the embedded SQLite database | 1.05 MB | 1.42 MB | 562 |
| `AyPRO_odbc` | other databases, over ODBC | 25 KB | 36 KB | 927 |
| `AyPRO_pgsql` | PostgreSQL without ODBC, over libpq | 33 KB | 48 KB | 1 115 |
| `AyPRO_hid` | USB HID devices | 22 KB | – | 275 |
| | the interfaces of the modules and plug-ins, and the update rules `AyLIB_host` shares with AySVC | | | 2 021 |
| **All** | | **10.10 MB** | **15.20 MB** | **245 737** |

On Windows the files are `.dll`, on Linux `lib….so`. The 64-bit ARM build is a
little smaller: 6.6 MB for the core, 14.0 MB in all.

Lines of code are AyMON's own C++, counted from the build projects of the 4.4.6
sources, without blank and comment-only lines. They leave out the third-party
code compiled into some modules (SQLite in `AyPRO_sqlite`, libssh2 and miniz in
`AyLIB_net`, stb in `AyLIB_vision`, HIDAPI in `AyPRO_hid`, libpq's headers in
`AyPRO_pgsql`; see `NOTICE`), OpenSSL, which ships beside the engine on Windows
(`libcrypto` and `libssl`, 8.5 MB) and comes from the system on Linux, and libpq,
which `AyPRO_pgsql` loads: PostgreSQL 18's `libpq` with the `libintl`, `libiconv`
and `libwinpthread` it needs beside the engine on Windows (2.4 MB), the system's
`libpq5` on Linux.

## The examples

They live in [examples/](examples/), one folder per group; each group's folder has a README of its own.
Run an example from its own folder.

### [First steps](examples/start/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_101**](examples/start/PRJEDU_101/) | the document tree, a thread and its clock, a timer-driven value, a calculated value, an alarm with limits, reading the log | nothing |

### [Field protocols](examples/protocols/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_modbus**](examples/protocols/PRJEDU_modbus/) | `<con>` / `<dev>` / `<bi>` / `<io>`, the block as the unit of communication, register and BIT addressing, scaling and alarms as configuration — and the **slave** side, so the plant and the monitoring side are two documents of one engine; a live page at http://127.0.0.1:8103/ | nothing |
| [**PRJEDU_mqtt**](examples/protocols/PRJEDU_mqtt/) | MQTT with nothing to install: AyMON as the broker that publishes its own document and takes writes on `.../set`, and as a client whose `<dev>`/`<bi>`/`<io>` are a publisher, a subscription and a topic — retain from the document, what stays local, writing back without an echo, and pointing it at mosquitto instead; a live page at http://127.0.0.1:8104/ | nothing; mosquitto to try the optional steps |
| [**PRJEDU_rtus**](examples/protocols/PRJEDU_rtus/) | a fleet of RTUs behind one MQTT broker, none of them named in the configuration: three simulated pump stations dial in with their own logins and describe themselves, wait as unknown, and are adopted (a plan first), merged when new firmware adds a point, accepted in bulk, retired; a profile picks their classes and alarm limits, a login keeps each in its own topics, a command for an RTU that is away is held until it returns, a will takes it down; `FLEET.*` from a maintenance shell, `aymon_fleet_*` in `/metrics`; a live page at http://127.0.0.1:8126/ | engine 4.4.5.889 or later with AyLIB_fleet (in `bin/`); Python 3 for the RTUs |
| [**PRJEDU_snmp**](examples/protocols/PRJEDU_snmp/) | SNMP with nothing to install: the manager side as you would write it for a real device — one request carrying every point of a block, the OID split between `<bi>` and `<io>`, types and scaling — and the device side written in script on `PRO.raw`, which is how any protocol the engine does not speak can be tried out first; a live page at http://127.0.0.1:8105/ | nothing |
| [**PRJEDU_opcua**](examples/protocols/PRJEDU_opcua/) | an OPC UA client against a machine that comes with its own server — a simulated injection moulding machine on asyncua, somebody else's stack: NodeIds by namespace URI (`nsu=`) rather than index, a poll and a subscription of the same value side by side (30 against 135 changes in 30 s), why the subscription gets a connection of its own (a Publish waits at the server and held the 1 s poll to 0.65 reads a second), one session one thread so the page's requests are carried out by a timer on the session's thread, writes and method calls (`OPC.call`) signed and encrypted as a user, the anonymous write the server refuses, certificates trusted in both directions (`OPC.cert`, the machine's rejected folder, `pro_trust`), and `OPC.browse` / `OPC.gen` for where the NodeIds come from | Python 3.10+ for the machine (`setup.bat` / `setup.sh` installs asyncua into the example's own folder) |

### [Data, history, mail and files](examples/data/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_sqlite**](examples/data/PRJEDU_sqlite/) | the SQL surface: `exec_direct` vs `prepare`/`parameter`/`execute` and why a value is never pasted into a statement, `SQL.qry` turning rows into addressable elements, what an SQL NULL is in script, and a history that survives a restart; a live page at http://127.0.0.1:8106/ | nothing |
| [**PRJEDU_odbc**](examples/data/PRJEDU_odbc/) | connection strings kept in the root document and handed to the `<con>` in `xdb_init`, the ODBC and SQLite drivers attaching themselves, one script whose SQL runs unchanged on three databases — and the traps between them (LIMIT/TOP, `round()`, a Turkish collation); a live page at http://127.0.0.1:8107/ | nothing for SQLite; SQL Server or PostgreSQL to try those |
| [**PRJEDU_records**](examples/data/PRJEDU_records/) | history no script writes: a tank makes records, three addresses on the root say who keeps each kind, and `<his>` sinks write the alarms, events and value history into SQLite through a white list of columns; `[IF.chg,HIS.val]` with `his_per` and `his_dbd` (at most two rows a period, and a deadband), `HIS.rec` for events and audit lines with the role that made them, and `rec_dir`, the journal on disk: stop the writer, kill the engine, start it again and the waiting rows arrive; a live page that reads the tables back at http://127.0.0.1:8116/ | nothing; Python for `check.py` if you want the rows checked |
| [**PRJEDU_mirror**](examples/data/PRJEDU_mirror/) | a list that is the live window of a SQL table, and no script writes SQL for it: a maintenance board's open work orders are a `<his his_wri="row">` list, the engine loads the table into it, writes back every row the list changes within a second and loads the table again (`his_ref`) to see what another program wrote; `his_load` makes the list a window (a finished order leaves it and stays in the table), `ELM.new` + `HIS.key` make a new row, and a restart brings the list back from the table; a live page that shows the list beside the table at http://127.0.0.1:8117/ (engine 4.4.1.680 or later) | nothing |
| [**PRJEDU_xdbsql**](examples/data/PRJEDU_xdbsql/) | SQL on the tree: two lines' documents queried as one table (`SELECT .. FROM "LINE/*".io WHERE val > hi`) by XDB SQL, with the role of whoever asks — a page that sends XDB SQL as a Guest, a PostgreSQL port for psql, Excel, Grafana or Python as an Engineer (15432) and one as a read-only Monitor (15433); a SQLite history table joined in by a named query (`sqlq('HIS_STATS', 10)`: the SQL is the engine's, the values are bound), raw `sql('CN_HIS', ..)` for the Engineer only, SQLite's own query taking a table of the tree in (`xdb('..') AS x`), and writes that go the point's way; a live page at http://127.0.0.1:8119/ (engine 4.4.3 or later) | nothing |
| [**PRJEDU_sqlxdb**](examples/data/PRJEDU_sqlxdb/) | a history table that holds a time, a document, a point's id and a value — no name, no unit — and queries that take those from the tree while their result is built: `/*xdb: name = doc('{doc}')/id('{rid}')/@desc */` fills a column of every row, `/*xdb-in: ..//io[contains-ci(@desc, 'temp')]/@id */` searches the names the table does not have and gives the SQL a list of ids, a rename is one write in the tree and every row follows; work orders known to the table by a 64-bit key and to the tree by an id made of it (`WO{wo_wid:010X}`, the line from `{wo_wid>>32:d}`), `title ?=` keeping a row's own value, and `~ WO{:010X}` reading the ids the tree says are open back into keys; the comments never reach the database; a live page that shows every query's text at http://127.0.0.1:8118/ | nothing; engine 4.4.2.705 or later |
| [**PRJEDU_durable**](examples/data/PRJEDU_durable/) | values that come back after a crash, with no database and no script that saves: a mixer's batch counter, running hours, a set point an operator changed and its last ten jobs carry `xdb_dur`, and the engine keeps them on disk as they change and puts them back at the next start — beside the same counter without it, back to 0 every time; `kill.bat` kills it as a crash would and `prove.py` does the whole thing by itself; every 20th batch closes a shift and waits until it is on the disk (`xdb.sync()`); the log's own state (`xdb.dur()`) and the root's health on the page; three traps of typed arithmetic, all in the script; a live page at http://127.0.0.1:8124/ | nothing; engine 4.4.1.667 or later |
| [**PRJEDU_net**](examples/data/PRJEDU_net/) | the engine writes mail and files: a tank's level alarm sends one mail when it comes and one when it is gone — a mail is a **write to a point** of a `PRO.smtp` connection and the server's answer comes back **into the same point**, the connection is made for the message and let go when quiet, sending runs on a thread of its own; a shift report is written, zipped (`FILE.zip`) and uploaded by `PRO.ftp` as `.part` then renamed, and the directory listed; the mail and file servers at the other end are written in script on `PRO.raw` — they speak first (`pro_onaccept`) and hear a connection end (`pro_onclose`, the end of an FTP upload), so nothing is installed; how to point it at a real mailbox or FTP server and the licence's 20 operations a day; a live page at http://127.0.0.1:8114/ | nothing; engine 4.3.4.568 or later and its module `AyLIB_net` (in `bin`) |

### [Web pages, access and security](examples/web/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_web**](examples/web/PRJEDU_web/) | a live page in a browser: static files over HTTP, a JSON snapshot over REST, live values and a write-back over MQTT inside a WebSocket — one port for all three, the same again over TLS (https / wss), and why the web side is configuration, not code | a browser |
| [**PRJEDU_pages**](examples/web/PRJEDU_pages/) | web pages the engine writes: a file ending in `.ayp` is a template (`<% %>`, `<%= %>` escaped, `<%- %>` raw, `include`, as in ASP / JSP / EJS) that the engine runs on every request with the same `evt.GetValue` every script uses — no JavaScript in the browser, no API to design; a tank farm's overview, a form that changes set points (checked on the server, POST then redirect), the same data as JSON for a program, a page that shows it runs with the **visitor's** rights (`xdb_acl`), and a **login**: a plain form the engine answers, a cookie per login, set points only an operator may change, a CSRF token on the form; a live page at http://127.0.0.1:8115/ | nothing; engine 4.3.4.594 or later |
| [**PRJEDU_telnet**](examples/web/PRJEDU_telnet/) | getting inside an engine that has no console: the maintenance shell over plain TCP and over TLS, the three gates in front of it (`con_acl` at accept, `con_auth` at login, `xdb_acl` per element), what four different roles see of the same plant, project verbs through `pro_oncmd`, and following the log live — with a terminal for it in the box | nothing |
| [**PRJEDU_hardening**](examples/web/PRJEDU_hardening/) | a security course's lab, the defending side: a small plant (tank, pump, high-level trip, a secret recipe) delivered with seven weaknesses in who may do what — no address filter, no login and every connection an Operator, no default deny, the safety trip open to operators, the recipe open to all, passwords in clear text, unlimited guesses — to be fixed in its XML; the plant checks its own configuration, and the page logs in as four identities and tries what each may and may not do; a solution file marks every fix; measured: without a password the tank could be made to overflow, after hardening 8 of 8 | nothing |

### [Two engines](examples/cluster/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_rep**](examples/cluster/PRJEDU_rep/) | replication between two engines on one machine: the mirror that has no file of its own, direction decided by the document and not the connection, one connection row that works out its own end, and why an unlicensed feature is a *local* feature; a live page at http://127.0.0.1:8108/ | nothing |
| [**PRJEDU_cluster**](examples/cluster/PRJEDU_cluster/) | two engines that share one job: an election (`PRO.clt`) over a link on each node, the role written into the job document's `sta` (TRANSIT, master, spare), replication (`PRO.rep`) whose direction follows the role, one set of files for both nodes told apart by `tid`, `CLT.info` for the cluster's state in a script, a write on the spare forwarded to the master, a planned hand-over — and a page that shows both nodes side by side while you kill one; measured (engine 4.3.4.622): master again 1–3 s after the kill, nothing skipped, at most the last step made again; both copies of the batch list the same, in the same order | nothing |
| [**PRJEDU_remote**](examples/cluster/PRJEDU_remote/) | a document on another node: `evt.GetValue` and `SetValue` reach it over `PRO.rpc` with the address unchanged, one script for a document here and one over there, what the far node's `xdb_acl` does to the caller's role, and a list in `rpc_con` that walks through a failover the script never sees; three engines on one machine, a live page at http://127.0.0.1:8123/ | nothing |

### [Several projects in one engine](examples/hosting/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_sites**](examples/hosting/PRJEDU_sites/) | one engine process, three projects: a host and two sites, each a complete project of its own (`xdb_roots="project"`, a `<doc xdb_root="1">` each) with its own files, page, log and time zone; one port for every page — the door hands a request to the site whose `root_host` is in its `Host` header (http://acme.localhost:8125/, http://beta.localhost:8125/); a bridge between two sites (`doc('SITE@BETA')`, `root_peers` on both sides) and what neither the host nor a site can see of the others; the host's page at http://127.0.0.1:8125/ with `HOST.list()` and buttons that stop, start, back up, add a site from a template, restore a backup as a new site and remove it, writing the process root's file as it goes; measured: a site added in 12–44 ms, a backup suspends it for about a third of a second | nothing; engine 4.4.3.761 or later |

### [Running it in production](examples/ops/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_monitor**](examples/ops/PRJEDU_monitor/) | an engine that says how it is doing to the tools operations already use: `/metrics` for Prometheus (with a key), a ready-made Grafana dashboard (`docker compose up` in `monitoring/`: the process, each root, the threads, documents, connections, MQTT and SQL), `/health/live`, `/ready`, `/primary`, `/standby` for Kubernetes probes and load balancers (a sketch in `monitoring/kubernetes/`), and an MQTT broker's `$SYS` topics with Mosquitto's names | nothing; Docker for the dashboard; engine 4.4.3.791 or later |
| [**PRJEDU_fleet**](examples/ops/PRJEDU_fleet/) | the centre of a fleet of nodes, as an ordinary project: a package repository the nodes' AySVC pulls engine packages and signed update jobs from, a door each node reports its state to with its own token, and a rollout published ring by ring — ring 2's jobs appear only once every node of ring 1 has done its own, a failed or refused job halts it; the centre holds no key (every node checks the signatures itself); try it with the sample reports and the two-ring `demo` rollout, no node needed | nothing to try it; AySVC 4.3.0.31 or later for real nodes; engine 4.4.3.806 or later |

### [Course labs](examples/labs/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_plc**](examples/labs/PRJEDU_plc/) | an automation course's lab: a bottle filling line (conveyor, photo-eyes, nozzle, level switch, supply tank, START / STOP / RESET / EMERGENCY STOP wired normally closed) whose signals are a Modbus TCP remote I/O, and a PLC program in script that scans it every 100 ms — a step sequence, edges, timers, an interlock on the valve, a watchdog on the fieldbus and a life bit the other way — with an HMI page that shows the line, the sequence and the I/O image | nothing |
| [**PRJEDU_pid**](examples/labs/PRJEDU_pid/) | a control course's lab: a simulated heater block (first order plus dead time, sensor noise, a fan as the disturbance) in one document and a PID controller in another — ISA form, derivative on the measurement with a filter, anti-windup you can switch off, bumpless AUTO/MANUAL, a trip — that measures every set-point step (rise, overshoot, settling, IAE), runs a step test, fits a model and suggests a SIMC tuning; a lab page with a trend, the three terms and a CSV for the report | nothing |
| [**PRJEDU_oee**](examples/labs/PRJEDU_oee/) | an industrial engineering course's lab: a simulated line (products in lots, breakdowns, jams, slow spells, missing material, changeovers, bad parts) that tells the world only seven Modbus registers, and a small MES that turns them into time and OEE — 16-bit counters that wrap, the ideal cycle as master data, minor stops, stops the machine cannot name and the operator names on the page, the planned break taken from the shift plan, a stop split when its reason changes; a waterfall of where the shift's time went, A × P × Q checked against fully productive time / planned time, a Pareto of downtime, every stop and shift in SQLite, a CSV, and a printable shift report written by the engine from the database (`report.ayp`, a server page) | nothing |
| [**PRJEDU_robotarm**](examples/labs/PRJEDU_robotarm/) | a robotics or automation course's lab: a six-axis collaborative arm built after a UR5e (Denavit-Hartenberg forward kinematics, joint moves with a speed ramp, programs as data) that speaks a UR's two cell interfaces — the dashboard server (text, TCP 29999) and the Modbus TCP server (joints, tool position and general purpose registers at UR's addresses) — and a cell controller that runs it: a dashboard command queue with a greeting to set aside, a part handshake over registers, a feeder, the rules in the engine; protective and safeguard stops; a page that draws the arm from its joint angles | nothing; URSim or a UR robot for a real one |

### [AI assistants, Python and vision](examples/ai-vision/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJEDU_mcp**](examples/ai-vision/PRJEDU_mcp/) | an AI assistant (Claude Code, Claude Desktop, any MCP client) on the plant: publishing a document with `mcp_pub`, a read-only and a read+write endpoint, why the endpoint's role and each element's `xdb_acl` decide everything, the four answers to a write (`OKY` / `refused` / `PARTIAL` / `dry_run`), and tools a project adds in script — with every call runnable without an AI; a live page at http://127.0.0.1:8109/ | nothing; an MCP client to try it with an assistant |
| [**PRJEDU_robot_mcp**](examples/ai-vision/PRJEDU_robot_mcp/) | the robot cell of PRJEDU_robotarm with an MCP endpoint an AI assistant (Claude Code, Claude Desktop, any MCP client) comes in through: three project tools (`cell_status`, `robot_command`, `set_speed`), a separate assistant channel kept apart from the person's by `xdb_acl` in both directions, the robot's document off the MCP whitelist, and rules the assistant cannot change — power, brakes and a protective stop stay with a person, a speed ceiling, a switch on the page that turns the assistant off; `try.bat` makes every call without an assistant | an MCP client to connect an assistant; seven connections, inside FREE |
| [**PRJEDU_gauge**](examples/ai-vision/PRJEDU_gauge/) | Python beside the engine: a `<script language="Python">` that draws what a camera would see of an old dial gauge and finds the needle in it with numpy — the dial, a ray scan, a calibration that is configuration, and a confidence that decides whether a frame is used at all — so the reading becomes an ordinary point with rounding and alarms; the frame is a blob that Python hands to the engine as a numpy array, the engine measures (`IMG.stats`) and encodes (`IMG.encode`) without copying it, and the page fetches over HTTP, while the old way, a base64 PNG on MQTT, stays one button away to compare; the true pressure is shown too, so the error can be seen | a 64-bit Python 3.11 or 3.13 with numpy (`py -3.13 -m pip install numpy`; on Linux `sudo apt install libpython3.X python3-numpy` on Debian / Raspberry Pi OS); engine 4.3.4.564 or later (4.3.4.634 for 3.13 on Windows) and its picture module `AyLIB_vision` (in `bin`) |
| [**PRJEDU_pycall**](examples/ai-vision/PRJEDU_pycall/) | calling Python from the engine without waiting for it: a function marked `@xdb_fnc` becomes a JScript wrapper, and its parameters decide the kind of call — `analyse(evt)` hung on a point as `val_fnc="[vib.analyse]"` (an event call: Python sees the value being written, the engine stores it afterwards) and `vib.forecast(4.5, now)` from JScript (an argument call: the caller gets `1`, "queued", never the result). A pump bearing's vibration, 512 samples every 2 s, analysed in plain Python (RMS, crest factor, a DFT, the bearing's band) and a forecast of when the RMS reaches its alarm limit; the results go back as points with their own rounding and alarms, and the page shows how long every call waited and ran — and what happens when Python is slower than the data; a live page at http://127.0.0.1:8112/ | a 64-bit Python 3.11 or 3.13, standard library only; engine 4.3.4.513 or later (4.3.4.634 for 3.13 on Windows) |
| [**PRJEDU_vision**](examples/ai-vision/PRJEDU_vision/) | machine vision with nothing to install: a camera that is a **connection** (`CON.cam`: `sta` on and off, redialled when lost, every frame a blob in its `frm`), here playing back a recording of a filling line, one button away from your own camera; three more views of the same camera with `link:`, each with its own rate, window, size and format, changed while they run (live `con_cam_*` fields); an inspection in twenty lines of JScript on its own thread — colour masks, labelled parts, a count and a centroid (`IMG.hsv`, `inrange`, `label`, `count`, `moments`) — that finds a missing cap, the wrong cap, a cap not pressed down and a short fill, with the colours and limits as configuration; the verdict drawn on the picture (`IMG.rect`, `line`, `text`, `encode`), the live view an MJPEG stream from the engine's memory, the last six rejects as pictures, and what happens when the inspection looks too seldom: bottles pass uninspected and are rejected; a line-speed button up to 1000 frames a second shows what the engine really keeps up with (measured: ~500 frames and ~3800 bottles a minute inspected, none missed); the same line watched **without a script** by `PRO.vision` — a camera device whose blocks the engine runs on every frame (motion, a light barrier, the light, has the camera moved), each an ordinary point with alarm limits, and a watchdog that puts the device in alarm when the camera stops; a live page at http://127.0.0.1:8113/ | nothing; engine 4.3.4.577 or later and its picture module `AyLIB_vision` (in `bin`) |

### [Hobby projects](examples/hobby/)

| Project | What it teaches | Needs |
|---|---|---|
| [**PRJPER_tello**](examples/hobby/PRJPER_tello/) | a hobby drone, both ends: the Tello SDK's text protocol spoken in script on `PRO.raw` — a simulated Tello that answers a move when it is done, and a ground station that queues commands, turns the state line into points with alarms, and keeps the safety rules (battery, height, lost link) where a page cannot reach them (`xdb_acl`); flown from a web page with a map, instruments and keyboard sticks; the drone's camera — H.264 in UDP datagrams — decoded by the engine (`udp:`, Windows) or by Python with OpenCV (Linux) and shown live on the page | nothing; a Tello to fly a real one |
| [**PRJPER_adsb**](examples/hobby/PRJPER_adsb/) | a hobby radio's data, tracked: the SBS-1 text stream a dump1090 serves on TCP 30003 — cut back into lines on `PRO.raw`, one element per aircraft created with `AddElement` and deleted with `DelElement` when it goes quiet, an emergency squawk as an `ALM.onin` alarm in configuration, the whole sky as one `json(...)` value once a second — and a simulated receiver flying a dozen aircraft around Istanbul Airport; a map page with range rings, trails and a table | nothing; an RTL-SDR stick and dump1090 or readsb for real aircraft |
| [**PRJPER_phone**](examples/hobby/PRJPER_phone/) | a phone as a device, with nothing installed on it: a page read from the engine over https reads the motion sensors and sends five lines a second - features, not samples (vibration RMS, the smallest and largest acceleration, tilt, heading) - and the engine makes each phone an element the first time it speaks, its values under classes that carry the units and the alarm limits, a link alarm when it goes quiet, a drop told from a toss by free fall followed by an impact; two doors with two roles (the phones may only report; the dashboard on the PC may move the limits for every phone at once, buzz a phone, reset a drop); the phone's banner is coloured by the engine's alarms; a simulated phone for a PC | a phone on the same Wi-Fi; nothing for the simulated one |


### [On the board](examples/board/)

A Raspberry Pi's own GPIO, I²C, SPI and PWM. Every bus can be a chip in memory, so these run on any machine with no parts; with the parts wired on a Pi, only the `con_host` lines change. Not yet tried with real parts.

| Example | What it teaches |
|---|---|
| [**PRJHW_fan**](examples/board/PRJHW_fan/) | a control loop on real buses: a thermistor and a knob through an ADC0834 and an LCD1602, both with drivers written in script, a fan on hardware PWM, a button by interrupt |
| [**PRJHW_lock**](examples/board/PRJHW_lock/) | a keypad, a card reader and a servo bolt, and a code a page cannot read (`xdb_acl`) |
| [**PRJHW_reverse**](examples/board/PRJHW_reverse/) | a parking sensor: HC-SR04 and DHT11 timed by the kernel, a buzzer, a MAX7219 matrix, an MPU6050 described in XML alone |

More examples will follow.

| Prefix | Meaning |
|---|---|
| `PRJEDU_*` | education — a classroom, a course, a workshop |
| `PRJDEV_*` | development — trying something out before it becomes a plant |
| `PRJPER_*` | personal / hobby |
| `PRJHW_*` | a Raspberry Pi's own pins, on FREE; chips in memory until the parts are wired |

The suffix names what the example is about (`_modbus`, `_snmp`); `PRJEDU_101`
keeps its number because it is the one to read first.

## Questions and help

| | |
|---|---|
| **Search** | the [site](https://docs.aymon.ca/) — every guide and every README here, searchable |
| **Ask your AI assistant** | give it [llms-full.txt](https://docs.aymon.ca/llms-full.txt) — all of these pages in one file — and ask in your own language |
| **Ask a person** | [Discussions → Q&A](https://github.com/akya-dev/AyMON/discussions/categories/q-a), English or Turkish; read about once a week |
| **Something is broken** | [Issues](https://github.com/akya-dev/AyMON/issues/new/choose) |
| **A security problem** | privately — see [SECURITY.md](SECURITY.md) |

## Copyright, notices and patents

Three files at the top of this repository, and they cover different things:

| File | What it covers |
|---|---|
| `LICENSE` | **Part A** the example projects — yours to copy and adapt. **Part B** the engine in `bin\` — run it, for the examples and for projects of your own within the FREE edition (production included); the education licence is for teaching and trying out only; do not redistribute it. |
| `NOTICE` | third-party components inside the binaries (OpenSSL, SQLite, mimalloc, …) and their attributions |
| `PATENTS` | the patent application the engine implements, and what running it does and does not license |

The section below is about something else: the engine's own **runtime licence
file**, which is what decides how big a plant it will run.

## Licence — you probably do not need one

With no licence file at all, AyMON runs the **FREE** edition:

| | FREE |
|---|---|
| documents | no limit |
| connections (`<con>`) to devices and other systems | 8 |
| devices | 8 |
| logged-in users | 4 |
| protocols | Modbus, MQTT, HTTP/REST/SOAP, SNMP, OPC UA, BACnet/IP (4 devices), RFID, bridge, SQL, telnet — and every plug-in |

FREE never expires, and it is also the edition for **personal use** — there is
no separate personal licence. Within its limits you may run the engine for
anything, commercial and production use included (`LICENSE`, Part B). Every
example here runs on it: the most any one engine uses is 6 counted connections
and 3 devices.

- **Connections** go to devices and to other systems. The engine's own web
  server, a service mounted on it and a database connection are not counted.
- **Devices** are the `<dev>` elements the engine polls or writes — however
  they are connected; eight units behind one gateway are eight devices.
- **Logged-in users** are people, not connections: one user with two browser
  tabs, a phone and the telnet shell is one user. A page you only look at
  without logging in is not counted at all.

**Cluster, replication, RPC and MCP are not in FREE — but they still work on a
LOCAL connection**: a loopback address (`127.0.0.1`) or any non-IP transport.
So you can run two engines on one machine and try replication or a cluster
fail-over end to end, with nothing installed and nothing bought. The moment the
peer is on another machine, the connection is refused.

`bin\lic\AyMON.lic` in this repository is the **education** licence. It has
FREE's numbers and one more thing: **32 logged-in users**, for a classroom that
shares one engine. `run.bat` / `run.sh` hand it to the engine with `-lic:`
when the file is there; nothing to copy, nothing to configure.

The engine looks for the licence in this order, and says in the log which one
it used:

| | Where | When |
|---|---|---|
| 1 | `-lic:<dir or file>` on the command line | one licence for one process — **what the run scripts here use** |
| 2 | `AYMON_LIC` environment variable | a machine that keeps licences elsewhere |
| 3 | `<project>\db\lic\AyMON.lic` | **the normal place** for a real installation: the licence is backed up with the project |
| 4 | `<directory of AyXDB.exe>\lic\AyMON.lic` | one binary directory shared by several projects |

That file is bound to the `PRJEDU` / `PRJDEV` directory names, so it is of no
use to a production project — and the `PRJPER_*` and `PRJHW_*` examples simply run on FREE.
It is not a production licence and does not pretend to be one — a real one
lives in `db\lic\` next to the project it was issued for.

Full details: [docs/04_Licensing.md](docs/04_Licensing.md).

## The guides

[docs/](docs/) holds short guides written for someone who has just run
the examples — not the product reference. Run the example first, then read the
guide:

| | |
|---|---|
| [01_The_Element_Tree.md](docs/01_The_Element_Tree.md) | `<con>` / `<dev>` / `<bi>` / `<io>`, addresses, `sta`, how a value reaches the tree |
| [02_Timers_and_Events.md](docs/02_Timers_and_Events.md) | threads, `evt_*`, and why a write runs a chain of functions |
| [03_Scripting.md](docs/03_Scripting.md) | where script lives, how XML calls it, the eight places the language is not JavaScript, decimals and times |
| [04_Licensing.md](docs/04_Licensing.md) | what is free, and why the replication example runs anyway |
| [05_Connections_and_Protocols.md](docs/05_Connections_and_Protocols.md) | transports and protocols, who dials and who asks, one port for several services, polled against subscribed, mail, file transfer, cameras |
| [06_Access_and_Safety.md](docs/06_Access_and_Safety.md) | the three gates — `con_acl`, the login, `xdb_acl` — TLS, what the examples leave open, and what to close before a network |
| [07_Real_Hardware.md](docs/07_Real_Hardware.md) | what each example's simulation stands for, what to get to replace it, and where its README tells how to connect it |
| [08_In_the_Field.md](docs/08_In_the_Field.md) | what the engine carries in production, what it measures in the lab, and how it is tested |
| [09_Pins_and_Buses.md](docs/09_Pins_and_Buses.md) | a board's own GPIO, PWM, I²C and SPI, and what has not been tried with real parts |
| [10_Two_Engines.md](docs/10_Two_Engines.md) | replication, the election, what a failover changes, a majority, groups, a field node, a document on another node |
| [11_Records_and_Saving.md](docs/11_Records_and_Saving.md) | alarm, event and value history written by the engine, and saving a document without losing its comments |
| [12_Keeping_It_Running.md](docs/12_Keeping_It_Running.md) | health in `sta`, why a device is in alarm, reading the load, the log |
| [13_Durable_Documents.md](docs/13_Durable_Documents.md) | values that survive a restart without a database, what a crash and a power cut cost |
| [14_SQL_Both_Ways.md](docs/14_SQL_Both_Ways.md) | the tree and a database in one query, both ways, and who may run which |
| [15_Many_Projects_One_Engine.md](docs/15_Many_Projects_One_Engine.md) | several projects in one engine process: one port for all, the host, different customers side by side, backup and moving a project |
| [16_Metrics_and_Health.md](docs/16_Metrics_and_Health.md) | `/metrics` for Prometheus, a Grafana dashboard, health probes for Kubernetes, MQTT `$SYS` |
| [17_Updates_and_the_Fleet.md](docs/17_Updates_and_the_Fleet.md) | engine versions side by side, signed packages, a dry run and a probation, a project's files merged over the site's edits, a rollout ring by ring |
| [18_A_Fleet_of_RTUs.md](docs/18_A_Fleet_of_RTUs.md) | RTUs that describe themselves over MQTT: adopted, merged, retired, one login per RTU fenced to its topics, a broker in a cluster, the measured scale and the limits |
| [19_Function_Blocks.md](docs/19_Function_Blocks.md) | delays, averages, filters, a thermostat, a PID, alarms counted up a building: in XML, with no script |
| [20_Performance.md](docs/20_Performance.md) | measured beside nginx, Kestrel, Mosquitto, pugixml, QuickJS and others, with where it is behind |

[docs/reference/](docs/reference/README.md) is the other half: **every built-in
scope, object and function** of the script language, every function you put in
an XML chain, and every connection type and protocol with the fields it reads —
each with its arguments, what it gives back and a measured example — and how
to ask the running engine itself with `help`, in the console or a telnet shell.

The longer field notes — SNMP, OPC UA, MQTT, cluster and replication, the record
pipeline, access control, the plug-in SDK, the Python module, telnet, GPIO and buses,
load metrics — come with the licensed product.
