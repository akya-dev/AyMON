# Performance

How fast the engine is, beside libraries and servers you know: where it leads, where it is level and
where it is behind.

**Read this first.** Every AyMON number on this page is engine **4.4.6.993**, measured on 29 December
2026 on one laptop (Intel i7-12700H, 16 GB, Windows 11), over loopback. The numbers are good for
comparing the columns of one row. They are not a promise for your machine, and rows of different
tables are not comparable. How it was measured is [at the end](#how-it-was-measured).
**Bold** marks AyMON, not the winner.

---

## In short

| Subject | AyMON | Beside |
|---|---|---|
| HTTP on Windows: live values as JSON, 8 workers | **90,000 requests/s** | ASP.NET Core Kestrel 85,000, Node.js 30,000 |
| HTTP on Linux: a small file, 8 workers | **171,000 requests/s** | nginx 300,000 |
| MQTT broker, QoS 0 throughput | **79,000 messages/s** | Mosquitto 75,000 |
| Sessions one engine holds, all of them answered | **250,000 on Linux, 100,000 on Windows** | [where that ends](#how-many-sessions-one-engine-holds) |
| XPath: count by attribute, 11 MB document | **5.0 ms** | pugixml 5.7, libxml2 66 |
| A script rule (scale, clamp, alarm) | **0.15 µs** | QuickJS-ng 0.28, CPython 0.10, Lua 0.03 |
| The same rule on six threads of one document | **29 million turns/s, 4.3 times one thread** | CPython 11 million, 1.1 times |
| JSON writing, a small message | **4.0 µs** | nlohmann 1.1, RapidJSON 0.5 |

## HTTP server

Requests per second over connections that stay open, higher is better. The number in brackets is how
many connections ask at once; "each" is a new connection for every request, from four clients.
AyMON's "1 thread" is `thr_wrk="0"` on the `<con>`, its "8 workers" `thr_wrk="8"`.

**Windows**

| Case | **AyMON, 1 thread** | **AyMON, 8 workers** | Kestrel 8.0 | Node.js 22 | uvicorn | nginx 1.30.9 ¹ |
|---|---|---|---|---|---|---|
| 1 KB file (1) | **8,880** | **7,540** | 3,850 | 1,030 | 840 | 2,410 |
| 1 KB file (64) | **16,000** | **17,800** | 8,790 | 1,690 | 1,080 | 3,120 |
| 100 KB file (16) | **6,660** | **12,100** | 5,520 | 1,580 | 950 | 2,420 |
| live values, JSON (64) | **41,800** | **90,300** | 85,400 | 29,900 | 8,650 | – |
| JSON POST (64) | **41,500** | **86,400** | 81,900 | 26,300 | 7,680 | – |
| 1 KB, TLS (64) | **11,300** | **14,100** | 7,900 | 1,890 | 1,030 | 2,800 |
| new connection each | **4,410** | **3,560** | 4,290 | 1,750 | 800 | 2,450 |
| new TLS connection each | **390** | **820** | 860 | 540 | 350 | 130 |
| memory at the end | **20 MB** | **26 MB** | 269 MB | 93 MB | 418 MB | 13 MB |

¹ nginx calls its Windows version a beta and does not expect high performance of it; it works with
one process there. Compare with nginx in the Linux table.

AyMON answers the live values and the POST from a script (`PRO.rest`, `pro_onreq`); the others from
a handler in their own language, out of memory. AyMON with 8 workers and Kestrel use between five and
six cores in those two rows; the 1-thread column, Node.js and uvicorn use one.

**Linux** (WSL2, Ubuntu 22.04; both built from source with the same compiler and OpenSSL)

| Case | **AyMON, 1 thread** | nginx, 1 worker | **AyMON, 8 workers** | nginx, 8 workers |
|---|---|---|---|---|
| 1 KB file (1) | **17,200** | 18,600 | **11,200** | 18,600 |
| 1 KB file (64) | **32,800** | 59,800 | **171,000** | 300,000 |
| 100 KB file (16) | **18,500** | 37,800 | **42,600** | 78,100 |
| 1 KB, TLS (64) | **25,600** | 45,100 | **121,000** | 207,000 |
| new connection each | **8,310** | 28,400 | **7,130** | 22,600 |
| new TLS connection each | **470** | 900 | **990** | 1,120 |
| live values, JSON (64) | **25,400** | – | **144,000** | – |
| JSON POST (64) | **27,300** | – | **148,000** | – |

nginx serves files about 1.7 to 2 times faster at 16 and 64 connections. If files are most of your
traffic, put it in front. If the page shows live values, the engine answers them itself.

## MQTT broker

| Case | **AyMON** | Mosquitto 2.1.2 |
|---|---|---|
| QoS 0, time through the broker, median / 99 % | **183 / 313 µs** | 209 / 314 µs |
| QoS 1 | **167 / 281 µs** | 179 / 278 µs |
| QoS 2 | **158 / 344 µs** | 150 / 339 µs |
| messages per second, QoS 0 | **79,000** | 75,000 |
| messages per second, QoS 1 | **35,200** | 36,000 |
| 1,000 clients connect, per second | **4,250** | 2,170 |
| memory without a client | **15 MB** | 9 MB |
| memory with 1,000 clients connected | **20 to 22 MB** | 14 MB |

## How many sessions one engine holds

One engine, filled step by step with MQTT clients that stay connected. A step passes only if

- nobody was refused,
- every session, one after the other over 20 seconds (Mosquitto: 30), sent a message and got it back,
- a stream of 1,000 messages a second beside them lost nothing,
- everybody was still connected at the end.

**Linux** (WSL2 with 7.8 GB)

| Sessions | **10,000** | **100,000** | **200,000** | **250,000** | Mosquitto 2.0.11, 250,000 |
|---|---|---|---|---|---|
| passed | **yes** | **yes** | **yes** | **yes** | yes |
| a message there and back, median / 99 % | **0.12 / 0.40 ms** | **0.07 / 0.17 ms** | **0.08 / 0.17 ms** | **0.09 / 0.22 ms** | 0.07 / 0.30 ms |
| the slowest one | **1.4 ms** | **2.0 ms** | **3.6 ms** | **4.1 ms** | 30 ms |
| new clients a second, on the way there | **7,700** | **3,250** | **2,580** | **2,120** | 1,270 |
| memory of the broker | **87 MB** | **0.37 GB** | **0.71 GB** | **0.88 GB** | 0.25 GB |
| processor, idle / under the load | **4 / 11 %** | **7 / 28 %** | **8 / 61 %** | **9 / 79 %** | 0.6 / 31 % |

Processor time is per cent of one core.

**Windows 11** (16 GB)

| Sessions | **10,000** | **50,000** | **100,000** |
|---|---|---|---|
| passed | **yes** | **yes** | **yes** |
| a message there and back, median / 99 % | **0.39 / 1.4 ms** | **0.33 / 1.3 ms** | **0.24 / 1.2 ms** |
| the slowest one | **3.4 ms** | **3.6 ms** | **4.7 ms** |
| new clients a second, on the way there | **6,200** | **1,250** | **310** |
| memory of the broker | **86 MB** | **224 MB** | **0.43 GB** |
| processor, idle / under the load | **2 / 11 %** | **3 / 24 %** | **5 / 39 %** |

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

| Case | **AyMON** | pugixml 1.15 | libxml2 2.13.5 |
|---|---|---|---|
| parse | **82** | 19 | 195 |
| memory of the document | **40 MB** | 40 MB | 174 MB |
| write as text | **96** | 14 | 83 |
| XPath: every element of one name | **3.0** | 4.0 | 21 |
| XPath: count by an attribute's value | **5.0** | 5.7 | 66 |
| XPath: `starts-with` | **4.6** | 6.9 | 79 |
| XPath: a predicate with `or` | **15** | 12 | 168 |

The table above is one thread. **AyMON's tree may be read, queried and written by many threads at
once**: the locks are inside it, one on each element, and a query or a script needs none of its own.
pugixml and libxml2 allow many readers of one document, but a write needs a lock that you add. Eight
threads that query while a ninth wants to write 10,000 values a second:

| | **AyMON** | pugixml + lock | libxml2 + lock |
|---|---|---|---|
| queries per second | **2,660** | 780 | 145 |
| writes per second that got through | **9,920** | 2 to 410 | 20 to 35 |

## Script

Nanoseconds for one turn of the loop, lower is better. All of them are interpreters.

| Case | **AyMON** | QuickJS-ng 0.10 | Duktape 2.7 | Lua 5.4 | CPython 3.11 |
|---|---|---|---|---|---|
| empty loop | **6** | 42 | 14 | 4 | 13 |
| add to a local variable | **8** | 65 | 17 | 5 | 36 |
| call a function with three arguments | **108** | 135 | 129 | 31 | 79 |
| read an object's member | **50** | 56 | 37 | 6 | 30 |
| build a string of 20,000 characters | **50** | 366 | 642 | 3,170 | 104 |
| `JSON.parse`, five fields | **1,780** | 3,400 | 5,960 | – | 2,030 |
| scale, clamp and alarm: one rule | **154** | 281 | 65 | 29 | 102 |

Lua is ahead in most rows; a JIT (Node.js as it normally runs) is faster than every interpreter here.

That table is one thread. **AyMON runs the scripts of one document on many threads at once**: the
functions, the document tree and the built-in functions are shared, and there is no global lock. The
other engines run one thread at a time in one interpreter; to use more cores you start one
interpreter per thread, each with its own data. (CPython has a build without its global lock; this
is the usual one.) The same function on more and more threads, millions of turns a second:

| Threads | 1 | 2 | 4 | 6 | gain with 6 |
|---|---|---|---|---|---|
| **AyMON**: the rule of the last row | **6.7** | **13.2** | **21.8** | **29.0** | **4.3 times** |
| **AyMON**: the same rule, its value read from the document and its result written back | **0.55** | **1.0** | **1.6** | **2.0** | **3.6 times** |
| CPython 3.11: the rule, threads of one interpreter | 9.7 | 10.9 | 10.7 | 10.9 | 1.1 times |

In the second row every thread has its own pair of elements, all in one document.

## Polling devices

Ten simulated devices over loopback. "Late" is how far a request was from its due time, median /
99 %; processor time is per cent of one core. "With rules" means that every value also goes to an
element and runs its chain: scaling, limits, alarms. The libraries only read.

| | **AyMON, reading only** | **AyMON, with rules** | C or C++ library | Python library |
|---|---|---|---|---|
| Modbus TCP | | | libmodbus | pymodbus |
| late | **0.44 / 2.3 ms** | **0.73 / 5.0 ms** | 0.38 / 1.5 ms | 7.2 / 21 ms |
| processor | **3.0 %** | **7.8 %** | 2.2 % | 4.2 % |
| SNMP | | | our own C++ client | pysnmp |
| late | **0.36 / 1.7 ms** | **0.20 / 1.0 ms** | 0.37 / 1.4 ms | 8.9 / 32 ms |
| processor | **2.3 %** | **3.2 %** | 1.2 % | 20 % |
| OPC UA | | | open62541 | asyncua |
| late | **0.35 / 2.4 ms** | – | 0.40 / 1.6 ms | 7.7 / 24 ms |
| processor | **4.8 %** | – | 2.5 % | 10 % |

The C programs raise the system timer to 1 ms, as a careful author would; the Python libraries run
as they come.

## Timers

A 1 ms timer on Windows, beside a 10 ms and a 100 ms one.

| | **AyMON** | C++ `sleep_until`, 1 ms system timer | libuv, Asio, Node.js, asyncio |
|---|---|---|---|
| beats that came | **99.6 %** | 53 % | 6 % |
| late, median | **0.12 ms** | 1.0 ms | 14–15 ms |
| processor, one core | **6.0 %** | 0.9 % | 0.5–2.3 % |

## SQL (SQLite)

Microseconds per row, lower is better.

| Case | **AyMON** | Python `sqlite3` | pyodbc | SQLite from C |
|---|---|---|---|---|
| read rows of six columns | **2.7** | 1.3 | 3.1 | 0.2 |
| insert, prepared statement | **2.7** | 1.6 | 5.5 | 0.7 |
| one row by its key | **37** | 37 | 42 | 32 |

## JSON

| Case | **AyMON** | nlohmann | RapidJSON | yyjson |
|---|---|---|---|---|
| read a 200-byte message | **2.3 µs** | 3.3 µs | 1.2 µs | 0.17 µs |
| write a 200-byte message | **4.0 µs** | 1.1 µs | 0.5 µs | 0.16 µs |
| read a 14 MB document | **46 MB/s** | 50 MB/s | 178 MB/s | 704 MB/s |

## Where it is behind

- **Writing JSON** takes eight times RapidJSON's time.
- **Reading and writing XML** take four and seven times pugixml's.
- **Files on Linux**: nginx is about 1.7 to 2 times faster at 16 and 64 connections, and takes about
  three times as many new plain connections.
- **Simple script statements**: Lua is up to eight times faster.
- **An MQTT session costs more than Mosquitto's**: about 3.5 KB beside 1 KB, and idle sessions
  take more processor time (9 % of a core for 250,000; Mosquitto 0.6 %).

## How it was measured

- **Machine**: a laptop, Intel Core i7-12700H (6 fast and 8 slow cores), 16 GB, Windows 11, on mains
  power, the Balanced plan. Linux ran under WSL2 on the same machine (kernel 6.18).
- **In turns**: in every round each subject ran once, one after the other, never side by side. The
  tables give the median of three rounds. The session ladders were climbed once, Mosquitto's a day
  earlier; only the memory with 1,000 clients was read with both brokers running. No other engine or
  compiler ran meanwhile.
- **How steady**: rounds mostly lay within 1.3 times of each other, a few rows up to 1.6. Take a
  difference below about 20 % as no difference.
- **Processors**: in the HTTP and MQTT tables the server and the load had separate processors, the
  same ones for every server.
- **The load for HTTP** is a small program of our own, the same source on Windows and Linux. It
  checks the length of every file it gets; there were no failed requests.
- **Everything is loopback**: no network card, no cable. Across a network the network decides more
  than these tables.
- **Loopback stands still** now and then: for about 310 ms on Windows, with every broker we tried.
  On Linux the stream beside 100,000 sessions and more came about 10 to 15 ms late in the median,
  with Mosquitto 8 to 9 ms. A message of it was allowed 400 ms on Windows and 100 ms on Linux.
- **Not measured**: WebSocket, a server machine, a Raspberry Pi, two machines with a network between.
- **Settings**: C and C++ libraries in Release mode; nginx with `sendfile` and no access log, Kestrel
  with the server garbage collector, the others as they come. AyMON ran with a licence: ten devices
  and thousands of clients are more than the FREE edition takes.
