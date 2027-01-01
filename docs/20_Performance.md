# Performance

How fast the engine is, beside libraries and servers you know: where it leads, where it is level and
where it is behind.

**Read this first.** Every AyMON number on this page is engine **4.4.6.998**, measured on
31 December 2026 on one laptop (Intel i7-12700H, 16 GB, Windows 11), over loopback, in the same run
as its neighbours. The numbers are good for comparing the columns of one row. They are not a promise
for your machine, and rows of different tables are not comparable. How it was measured is
[at the end](#how-it-was-measured).

**In the tables the best value of a row is bold**, whoever holds it; where a cell has two numbers,
each is marked by itself. A lead below about 20 % is not a real one ([why](#how-it-was-measured)).
In the charts blue is AyMON, grey the others; the numbers are those of the table below the chart.

---

## In short

| Subject | AyMON | Beside |
|---|---|---|
| HTTP on Windows: live values as JSON, 8 workers | **95,000 requests/s** | ASP.NET Core Kestrel 90,000, Node.js 31,000 |
| HTTP on Linux: a small file, 8 workers | 181,000 requests/s | **nginx 324,000** |
| MQTT on Linux: 16 streams at once, QoS 0 | **407,000 messages/s** | EMQX 307,000, Mosquitto 218,000, NanoMQ 55,000 |
| A gateway: 10,000 values a second from Modbus through a rule to MQTT | **0.75 ms, 16 MB** | Node-RED 2.8 ms, 245 MB |
| Sessions one engine holds, all of them answered | 250,000 on Linux, 100,000 on Windows | [where that ends](#how-many-sessions-one-engine-holds) |
| XPath: count by attribute, 11 MB document | **6.3 ms** | pugixml 7.8, libxml2 85 |
| A script rule (scale, clamp, alarm) | 0.13 µs | QuickJS-ng 0.34, CPython 0.11, **Lua 0.03** |
| The same rule on six threads of one document | **33 million turns/s, 4.6 times one thread** | CPython 12 million, 1.2 times |
| JSON, a small message: read / write | 0.83 / 0.49 µs | RapidJSON 1.17 / 0.49, nlohmann 3.4 / 1.1, **yyjson 0.19 / 0.17** |

## HTTP server

Requests per second over connections that stay open, higher is better. The number in brackets is how
many connections ask at once; "each" is a new connection for every request, from four clients.
AyMON's "1 thread" is `thr_wrk="0"` on the `<con>`, its "8 workers" `thr_wrk="8"`.

<!-- charts: http -->

![Live values as JSON, Windows, requests/s, 64 connections; higher is better: AyMON, 8 workers 95,500, Kestrel 90,200, AyMON, 1 thread 47,600, Node.js 31,000, uvicorn 8,780](img/perf/http_windows.svg)
![A 1 KB file, Linux, requests/s, 64 connections; higher is better: nginx, 8 workers 324,000, AyMON, 8 workers 181,000, nginx, 1 worker 60,600, AyMON, 1 thread 35,000](img/perf/http_linux.svg)

<!-- /charts -->

**Windows**

| Case | **AyMON, 1 thread** | **AyMON, 8 workers** | Kestrel 8.0 | Node.js 22 | uvicorn | nginx 1.30.9 ¹ |
|---|---|---|---|---|---|---|
| 1 KB file (1) | **8,400** | 7,430 | 4,270 | 1,070 | 920 | 2,460 |
| 1 KB file (64) | 17,000 | **17,400** | 9,060 | 1,830 | 1,150 | 3,250 |
| 100 KB file (16) | 6,980 | **12,500** | 5,720 | 1,750 | 980 | 2,500 |
| live values, JSON (64) | 47,600 | **95,500** | 90,200 | 31,000 | 8,780 | – |
| JSON POST (64) | 47,500 | **93,900** | 86,900 | 27,600 | 7,660 | – |
| 1 KB, TLS (64) | 11,700 | **14,700** | 8,070 | 1,930 | 1,080 | 3,010 |
| new connection each | **4,630** | 3,840 | 4,620 | 1,800 | 850 | 2,600 |
| new TLS connection each | 400 | **870** | **870** | 570 | 350 | 130 |
| memory at the end | 20 MB | 25 MB | 268 MB | 106 MB | 422 MB | **13** MB |

¹ nginx calls its Windows version a beta and does not expect high performance of it; it works with
one process there. Compare with nginx in the Linux table.

AyMON answers the live values and the POST from a script (`PRO.rest`, `pro_onreq`); the others from
a handler in their own language, out of memory. AyMON with 8 workers and Kestrel use between five and
six and a half cores in those two rows; the 1-thread column, Node.js and uvicorn use one.

**Linux** (WSL2, Ubuntu 22.04; both built from source with the same compiler and OpenSSL)

| Case | **AyMON, 1 thread** | nginx, 1 worker | **AyMON, 8 workers** | nginx, 8 workers |
|---|---|---|---|---|
| 1 KB file (1) | 18,400 | 18,700 | 11,900 | **19,500** |
| 1 KB file (64) | 35,000 | 60,600 | 181,000 | **324,000** |
| 100 KB file (16) | 20,200 | 38,700 | 45,800 | **80,000** |
| 1 KB, TLS (64) | 27,200 | 45,700 | 127,000 | **215,000** |
| new connection each | 8,660 | **29,500** | 7,320 | 23,700 |
| new TLS connection each | 490 | 950 | 1,020 | **1,160** |
| live values, JSON (64) | 29,300 | – | **159,000** | – |
| JSON POST (64) | 30,200 | – | **164,000** | – |

**Why one thread is sometimes faster than eight workers.** Workers share out requests that come at the
same time; they do not make a single one faster. With one connection there is never more than one
request, and handing it to a worker costs about 16 µs on Windows and 30 µs on Linux. New connections
are all accepted by one thread. So `thr_wrk="0"` is the better choice for a few clients, `thr_wrk="8"`
for many, or for scripts that take long.

nginx serves files about 1.7 to 1.9 times faster at 16 and 64 connections. If files are most of your
traffic, put it in front. If the page shows live values, the engine answers them itself.

## MQTT broker

<!-- charts: mqtt -->

![16 streams at once, QoS 0, Linux, messages/s; higher is better: AyMON, 8 workers 407,000, EMQX 307,000, AyMON, 1 thread 299,000, Mosquitto 218,000, NanoMQ 55,000](img/perf/mqtt_qos0.svg)
![16 streams at once, QoS 1, Linux, messages/s; higher is better: AyMON, 8 workers 164,000, Mosquitto 121,000, AyMON, 1 thread 120,000, EMQX 98,000, NanoMQ 41,000](img/perf/mqtt_qos1.svg)

<!-- /charts -->

**Linux** (WSL2; the rivals are their makers' own Docker images, as they come)

| Case | **AyMON, 1 thread** | **AyMON, 8 workers** | Mosquitto 2.1.4 | EMQX 6.3.4 | NanoMQ 0.25.7 |
|---|---|---|---|---|---|
| 16 streams at once, QoS 0, messages/s | 299,000 | **407,000** | 218,000 | 307,000 | 55,000 |
| 16 streams at once, QoS 1, messages/s | 120,000 | **164,000** | 121,000 | 98,000 | 41,000 |
| processor in the QoS 0 row, cores | **0.9** | 2.6 | **0.9** | 8.9 | 3.7 |
| one stream, QoS 0, messages/s | **449,000** | 438,000 | 285,000 | 145,000 | 16,000 |
| one stream, QoS 1, messages/s | **71,000** | 35,000 | 62,000 | 26,000 | 3,600 |
| time through the broker, QoS 0, median / 99 % | 220 / 316 µs | 152 / 328 µs | **137** / **276** µs | 271 / 391 µs | 280 / 418 µs |
| the same, QoS 1 | 183 / 291 µs | **160** / 312 µs | 184 / **286** µs | 267 / 388 µs | 230 / 391 µs |
| 1,000 clients connect, per second | 5,300 | 4,500 | **16,800** | 2,400 | 2,800 |
| memory without a client | 15 MB | 15 MB | 7 MB | 513 MB | **5** MB |
| memory with 1,000 clients connected | 22 MB | 23 MB | **13** MB | 484 MB | 14 MB |

No broker lost a message in these rows. With QoS 2, EMQX and NanoMQ were steady at 0.2 ms;
AyMON and Mosquitto went from 0.2 to 1.1 ms between rounds.

EMQX is made for clusters of servers and very many clients: on one laptop it shows its costs and
not its strength. NanoMQ was slower than we expected, so we asked a second time with EMQ's own load
program, emqtt-bench: it came last there too, with 35,000 to 49,000 messages a second.

**Windows**

| Case | **AyMON** | Mosquitto 2.1.2 |
|---|---|---|
| QoS 0, time through the broker, median / 99 % | **208** / 297 µs | 249 / **296** µs |
| QoS 1 | **172** / 288 µs | 174 / **285** µs |
| QoS 2 | 147 / **340** µs | **141** / 351 µs |
| messages per second, QoS 0 | **84,300** | 81,300 |
| messages per second, QoS 1 | **41,300** | 40,900 |
| 1,000 clients connect, per second | **3,900** | 2,290 |
| memory without a client | 15 MB | **9** MB |
| memory with 1,000 clients connected | 19 to 23 MB | **14** MB |

## How many sessions one engine holds

One engine, filled step by step with MQTT clients that stay connected. A step passes only if

- nobody was refused,
- every session, one after the other over 20 seconds (Mosquitto: 30), sent a message and got it back,
- a stream of 1,000 messages a second beside them lost nothing,
- everybody was still connected at the end.

**Linux** (WSL2 with 7.8 GB)

| Sessions | **AyMON, 10,000** | **100,000** | **200,000** | **250,000** | Mosquitto 2.0.11, 250,000 |
|---|---|---|---|---|---|
| passed | yes | yes | yes | yes | yes |
| a message there and back, median / 99 % | 0.12 / 0.36 ms | 0.06 / 0.17 ms | 0.08 / 0.15 ms | 0.08 / **0.19** ms | **0.07** / 0.30 ms |
| the slowest one | 0.6 ms | 1.9 ms | 5.1 ms | **4.1** ms | 30 ms |
| new clients a second, on the way there | 9,600 | 3,400 | 2,300 | **1,900** | 1,270 |
| memory of the broker | 65 MB | 0.37 GB | 0.71 GB | 0.88 GB | **0.25** GB |
| processor, idle / under the load | 4 / 11 % | 7 / 26 % | 10 / 55 % | 11 / 76 % | **0.6** / **31** % |

Processor time is per cent of one core. The last two columns are the ones to compare, so the best of
them is bold.

**Windows 11** (16 GB)

| Sessions | **AyMON, 10,000** | **50,000** | **100,000** |
|---|---|---|---|
| passed | yes | yes | yes |
| a message there and back, median / 99 % | 0.46 / 1.6 ms | 0.42 / 1.6 ms | 0.22 / 1.3 ms |
| the slowest one | 2.6 ms | 3.1 ms | 3.5 ms |
| new clients a second, on the way there | 5,150 | 1,200 | 390 |
| memory of the broker | 64 MB | 225 MB | 0.43 GB |
| processor, idle / under the load | 3 / 15 % | 4 / 32 % | 7 / 41 % |

**Both ladders ended at the machine, not at the engine.** On Linux the kernel's connection table is
full at 262,144; on Windows the laptop had too little memory for the next step, because the clients
ran on it too. When all of them left at once, the engine went on and took 1,000 new clients.

To plan with:

- about **3.5 KB** of memory for each session that says little on Linux, 4.2 KB on Windows. While a
  client is talking, add its read buffer (`con_rcvlen`, 8 KB here);
- one `<con>` holds at most **32,000** sessions (`con_ses`): for more, open more listeners. Here
  there was one for every 30,000;
- new clients come in more slowly as the list grows, most of all on Windows.

These sessions were quiet, unencrypted and on loopback. Expect a lower number with TLS, more
traffic or longer rules; we did not measure those.

## XML and XPath

An 11 MB plant document; milliseconds, lower is better.

<!-- charts: xml -->

![Parse an 11 MB document, milliseconds; lower is better: pugixml 25, AyMON 88, libxml2 222](img/perf/xml_parse.svg)
![Write it as text, milliseconds; lower is better: pugixml 16, libxml2 85, AyMON 99](img/perf/xml_write.svg)
![XPath: count by an attribute, milliseconds; lower is better: AyMON 6.3, pugixml 7.8, libxml2 85](img/perf/xml_xpath.svg)
![Eight threads query, one writes, queries/s; higher is better: AyMON 2,640, pugixml + lock 700, libxml2 + lock 76](img/perf/xml_threads.svg)

<!-- /charts -->

| Case | **AyMON** | pugixml 1.15 | libxml2 2.13.5 |
|---|---|---|---|
| parse | 88 | **25** | 222 |
| memory of the document | **40** MB | **40** MB | 174 MB |
| write as text | 99 | **16** | 85 |
| XPath: every element of one name | **3.8** | 5.2 | 21 |
| XPath: count by an attribute's value | **6.3** | 7.8 | 85 |
| XPath: `starts-with` | **5.8** | 9.8 | 88 |
| XPath: a predicate with `or` | 16 | **15** | 178 |

The table above is one thread. **AyMON's tree may be read, queried and written by many threads at
once**: the locks are inside it, one on each element, and a query or a script needs none of its own.
pugixml and libxml2 allow many readers of one document, but a write needs a lock that you add. Eight
threads that query while a ninth wants to write 10,000 values a second:

| | **AyMON** | pugixml + lock | libxml2 + lock |
|---|---|---|---|
| queries per second | **2,640** | 700 | 76 |
| writes per second that got through | **9,890** | 8 to 410 | 19 to 40 |

## Script

Nanoseconds for one turn of the loop, lower is better. All of them are interpreters.

<!-- charts: script -->

![One rule: scale, clamp, alarm, nanoseconds, one thread; lower is better: Lua 28, Duktape 66, CPython 105, AyMON 131, QuickJS-ng 342](img/perf/script_rule.svg)
![The same rule on more threads, million turns/s; higher is better: AyMON 7.1, 14.3, 24, 32.8; CPython 10.1, 11.5, 11.3, 11.7 with 1, 2, 4, 6 threads](img/perf/script_threads.svg)

<!-- /charts -->

| Case | **AyMON** | QuickJS-ng 0.10 | Duktape 2.7 | Lua 5.4 | CPython 3.11 |
|---|---|---|---|---|---|
| empty loop | 5.5 | 48 | 15 | **4** | 13 |
| add to a local variable | 7 | 73 | 17 | **6** | 35 |
| call a function with three arguments | 92 | 154 | 129 | **30** | 78 |
| read an object's member | 41 | 60 | 36 | **6** | 29 |
| build a string of 20,000 characters | **43** | 337 | 705 | 3,640 | 107 |
| `JSON.stringify`, the same object | **263** | 3,150 | 1,890 | – | 2,800 |
| `JSON.parse`, five fields | **670** | 3,360 | 6,180 | – | 2,120 |
| scale, clamp and alarm: one rule | 131 | 342 | 66 | **28** | 105 |

Lua is ahead in most rows. A JIT (Node.js as it normally runs) is faster than every interpreter here;
only in `JSON.parse` it is level with AyMON.

That table is one thread. **AyMON runs the scripts of one document on many threads at once**: the
functions, the document tree and the built-in functions are shared, and there is no global lock. The
other engines run one thread at a time in one interpreter; to use more cores you start one
interpreter per thread, each with its own data. (CPython has a build without its global lock; this
is the usual one.) The same function on more and more threads, millions of turns a second:

| Threads | 1 | 2 | 4 | 6 | gain with 6 |
|---|---|---|---|---|---|
| **AyMON**: the rule of the last row | 7.1 | **14.3** | **24.0** | **32.8** | **4.6** times |
| **AyMON**: the same rule, its value read from the document and its result written back | 0.58 | 1.0 | 1.7 | 2.3 | 3.9 times |
| CPython 3.11: the rule, threads of one interpreter | **10.1** | 11.5 | 11.3 | 11.7 | 1.2 times |

In the second row every thread has its own pair of elements, all in one document.

## One whole job: a gateway

The tables above take one part at a time. This one is a job as a plant has it, built twice: in AyMON
and in Node-RED. Read ten Modbus TCP devices ten times a second; take every value through a rule
(scale, round, limit, alarm level); publish every value on MQTT, one topic each. The time is from
the moment the device answered to the moment a subscriber had the value, for every single value.
Linux (WSL2), three rounds.

<!-- charts: gateway -->

![From device to subscriber, ms, median, 10,000 values/s; lower is better: AyMON alone 0.66, AyMON + Mosquitto 0.75, Node-RED + Mosquitto 2.8](img/perf/gateway_time.svg)
![Memory at 10,000 values/s, MB; lower is better: AyMON + Mosquitto 16, AyMON alone 16, Node-RED + Mosquitto 245](img/perf/gateway_memory.svg)

<!-- /charts -->

The median is drawn here; the 99 % values, 46 ms of AyMON's with Mosquitto among them, are in the table
and explained below it.

| | **AyMON** and Mosquitto | **AyMON alone**, its own broker | Node-RED 5.0.12 and Mosquitto |
|---|---|---|---|
| **1,000 values/s**: median / 99 % | 0.34 / 0.90 ms | **0.23** / **0.64** ms | 0.94 / 3.7 ms |
| processor | 3.5 % | **3.3** % | 7.4 % |
| **5,000 values/s**: median / 99 % | 0.45 / 1.7 ms ² | **0.39** / **1.4** ms | 1.6 / 44 ms ² |
| processor | **6.0** % | 8.1 % | 8.7 % |
| **10,000 values/s**: median / 99 % | 0.75 / 46 ms ² | **0.66** / **2.2** ms | 2.8 / 49 ms ² |
| processor | **8.2** % | 14 % | 11 % |
| memory at 10,000 values/s | **16** MB | **16** MB | 245 MB |
| values that arrived | 100 % | 100 % | 100 % |

Processor time is per cent of one core, without Mosquitto's (at 10,000 values 7 to 9 %).

² Not the speed of either product but a setting: the MQTT client of both lets TCP wait to put small
packets together, and on Linux that wait is 40 ms. AyMON met it in one round of three at 5,000
values/s and in all three at 10,000. With `TCP_NODELAY` switched on from outside, AyMON took
0.6 / 2.2 ms at 10,000 values/s, Node-RED 1.8 / 5.6 ms at 5,000. With its own broker AyMON does not
meet it.

Both do the job without losing a value. Node-RED ran with the node-red-contrib-modbus 5.62.1 nodes,
one function node and one `mqtt out` node; we wrote it to be fast, but we know AyMON better than
Node-RED.

## Polling devices

Ten simulated devices over loopback, on Windows. "Late" is how far a request was from its due time,
median / 99 %; processor time is per cent of one core. "With rules" means that every value also goes
to an element and runs its chain: scaling, limits, alarms. The libraries only read.

| | **AyMON, reading only** | **AyMON, with rules** | C or C++ library | Python library |
|---|---|---|---|---|
| Modbus TCP | | | libmodbus | pymodbus |
| late | **0.27** / **1.1** ms | 0.41 / 2.6 ms | 0.30 / 1.5 ms | 6.8 / 12 ms |
| processor | 3.4 % | 7.8 % | **2.3** % | 3.8 % |
| OPC UA | | | open62541 | asyncua |
| late | **0.42** / 2.4 ms | – | 0.45 / **1.6** ms | 7.7 / 24 ms |
| processor | 5.0 % | – | **2.4** % | 9.8 % |

The C programs raise the system timer to 1 ms, as a careful author would; the Python libraries run
as they come.

**SNMP, on Linux**, beside net-snmp, the usual C library. Ten agents, 20 values each, five times a
second:

| | **AyMON, reading only** | **AyMON, with rules** | net-snmp 5.9.1 |
|---|---|---|---|
| late | **0.10** / 0.92 ms | 0.14 / 1.3 ms | 0.12 / **0.50** ms |
| processor | 2.1 % | 2.5 % | **1.1** % |
| memory | 14 MB | 14 MB | **9** MB |

## Timers

A 1 ms timer on Windows, beside a 10 ms and a 100 ms one.

| | **AyMON** | C++ `sleep_until`, 1 ms system timer | libuv, Asio, Node.js, asyncio |
|---|---|---|---|
| beats that came | **99.6** % | 53 % | 6 % |
| late, median | **0.14** ms | 1.0 ms | 15 ms |
| processor, one core | 6.1 % | 0.9 % | **0.5–2.2** % |

## SQL (SQLite)

Microseconds per row, lower is better.

| Case | **AyMON** | Python `sqlite3` | pyodbc | SQLite from C |
|---|---|---|---|---|
| read rows of six columns | 2.3 | 1.1 | 3.0 | **0.2** |
| insert, prepared statement | 2.2 | 1.4 | 5.2 | **0.7** |
| one row by its key | 32 | 34 | 39 | **29** |

## JSON

A message of 153 bytes with 11 values, and a document of 14 MB with 1.25 million, each read into a
tree and written from it. The reader and the writer are new in 4.4.6.998.

<!-- charts: json -->

![Read a small message, microseconds; lower is better: yyjson 0.19, simdjson 0.59, AyMON 0.83, RapidJSON 1.17, nlohmann 3.4](img/perf/json_read.svg)
![Write a small message, microseconds; lower is better: yyjson 0.17, AyMON 0.49, RapidJSON 0.49, simdjson 1.04, nlohmann 1.07](img/perf/json_write.svg)

<!-- /charts -->

| Case | **AyMON** | RapidJSON | nlohmann | simdjson | yyjson |
|---|---|---|---|---|---|
| read the message | 0.83 µs | 1.17 µs | 3.4 µs | 0.59 µs | **0.19** µs |
| write the message | 0.49 µs | 0.49 µs | 1.07 µs | 1.04 µs | **0.17** µs |
| read the document | 81 ms | 87 ms | 304 ms | 32 ms | **25** ms |
| write the document | 61 ms | 67 ms | 103 ms | 72 ms | **21** ms |

AyMON, RapidJSON and nlohmann build a tree you can change; simdjson and yyjson one that is only
read, which is a good part of their lead. AyMON's tree can also be read and changed by many threads
at once.

## Where it is behind

- **JSON**: yyjson reads and writes it three to four times faster.
- **Reading and writing XML** take about four and six times pugixml's.
- **Files on Linux**: nginx is about 1.7 to 1.9 times faster at 16 and 64 connections, and takes about
  three times as many new plain connections.
- **Taking in new MQTT clients on Linux**: Mosquitto accepts a thousand of them three times as fast.
- **One MQTT stream with QoS 1**: more workers make it slower, 35,000 messages a second beside 71,000
  with one thread.
- **Publishing to another broker on Linux**: many small messages a second can wait 40 ms, see the note
  under [the gateway](#one-whole-job-a-gateway).
- **SNMP**: net-snmp needs half the processor time and is steadier.
- **Simple script statements**: Lua is up to ten times faster.
- **An MQTT session costs more than Mosquitto's**: about 3.5 KB beside 1 KB, and idle sessions
  take more processor time (11 % of a core for 250,000; Mosquitto 0.6 %).

## Why these

- **The best known of each kind**: nginx and Kestrel for HTTP, Mosquitto, EMQX and NanoMQ for MQTT,
  pugixml and libxml2 for XML, RapidJSON, simdjson and yyjson for JSON, Lua, QuickJS and CPython for scripts,
  libmodbus, net-snmp and open62541 for devices, Node-RED for a whole job.
- **Python libraries** are here because many plants use them, not as the ones to beat.
- **Not here**: HiveMQ, Ignition, Kepware and other commercial products. We have not measured them;
  the terms of such products often limit what may be published.

## How it was measured

- **Machine**: a laptop, Intel Core i7-12700H (6 fast and 8 slow cores), 16 GB, Windows 11, on mains
  power, the Balanced plan. Linux ran under WSL2 on the same machine (kernel 6.18).
- **In turns**: in every round each subject ran once, one after the other, never side by side. The
  tables give the median of three rounds. The session ladders were climbed once, Mosquitto's two days
  earlier; only the memory with 1,000 clients was read with both brokers running. No other engine or
  compiler ran meanwhile.
- **How steady**: rounds mostly lay within 1.4 times of each other, a few rows up to 1.9. Take a
  difference below about 20 % as no difference. These moved more: how late AyMON's requests to
  devices were (up to 2.4 times between rounds, SNMP up to 6), how fast NanoMQ took in 1,000 clients
  (2.6 times), pugixml and libxml2 behind a lock, Duktape in one round, and QoS 2 on Linux, which is
  why it has no row there.
- **Processors**: in the HTTP, MQTT and gateway tables and for SNMP on Linux the server and the load
  had separate processors, the same ones for every server (ten of twenty for a broker on Linux).
- **On Linux** Mosquitto, EMQX, NanoMQ and Node-RED ran from their makers' Docker images on the host's
  network and with their default settings; we set the address, turned off
  EMQX's listeners that the test does not use, and let Mosquitto take anonymous clients and save
  nothing to disk. NanoMQ is the `slim` image, the faster one here.
- **The load for MQTT and the gateway job** are small programs of our own as well.
- **The load for HTTP** is a small program of our own, the same source on Windows and Linux. It
  checks the length of every file it gets; there were no failed requests.
- **Everything is loopback**: no network card, no cable. Across a network the network decides more
  than these tables.
- **Loopback stands still** now and then: for about 310 ms on Windows, with every broker we tried.
  On Linux the stream beside 100,000 sessions and more came about 9 to 15 ms late in the median,
  with Mosquitto 8 to 9 ms. A message of it was allowed 400 ms on Windows and 100 ms on Linux.
- **Not measured**: WebSocket, a server machine, a Raspberry Pi, two machines with a network between.
- **Settings**: C and C++ libraries in Release mode; nginx with `sendfile` and no access log, Kestrel
  with the server garbage collector, the others as they come. AyMON ran with a licence: ten devices
  and thousands of clients are more than the FREE edition takes.
