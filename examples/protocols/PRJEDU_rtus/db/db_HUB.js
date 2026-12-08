// PRJEDU_rtus - PUMPS/HUB's script.
//
//   start  the engineer's shell password, made at every start
//   tick   once: a login per RTU (FLEET.login); then every 2 s the page's data
//   rec    one audit record of a fleet operation, written to the log
//
// The passwords are THROW-AWAY values made here at every start and written in
// plain text to log/ for rtu.py and shell.py on this computer. On a real site
// a password is answered once by FLEET.login and goes onto the RTU when it is
// installed; it is never kept in a file beside the engine.

var RTUS = ["R01", "R02", "R03"];

function start(evt)
{
    // the shell's login: a random password, its hash into the <usr> element
    var pwd = "" + xdb.newUUID();
    evt.SetValue("id('A_SHELL')/usr[@usr_id='eng']/@usr_pwd", AUTH.hash(pwd, 20000));
    var f = File.open("%PRJ%/log/shell_login.txt", "w");
    if (f) {
        File.puts(f, "eng " + pwd + "\n");
        File.close(f);
    }
    evt.Log(4, "RTUS: shell login 'eng' made, its password is in log/shell_login.txt");
    return 0;
}

// a login per RTU, made (or renewed) at every start; an RTU whose login was
// turned off (FLEET.retire, FLEET.login .. off) is left as it is
function logins(evt)
{
    var f = File.open("%PRJ%/log/rtu_logins.txt", "w");
    if (!f) {
        evt.Log(2, "RTUS: log/rtu_logins.txt could not be written");
        return 0;
    }
    var i = 0;
    while (i < RTUS.length) {
        var key = "ST1/$" + RTUS[i];
        var usr = "rtu.PUMPS.ST1." + RTUS[i];
        var exp = evt.GetValue("id('A_RTU')/usr[@usr_id='" + usr + "']/@usr_exp");
        if (exp != undefined && ("" + exp) != "") {
            evt.Log(4, "RTUS: " + key + " has its login turned off - not renewed");
        }
        else {
            try {
                var l = FLEET.login("CN_MQ", key);
                File.puts(f, RTUS[i] + " " + l.usr + " " + l.pwd + "\n");
                evt.Log(4, "RTUS: login " + l.usr + " for " + key + (l.renewed ? " renewed" : " made"));
            }
            catch (e) {
                evt.Log(2, "RTUS: FLEET.login " + key + " refused -- " + e.message);
            }
        }
        i = i + 1;
    }
    File.close(f);
    return 0;
}

function tick(evt)
{
    if (("" + evt.GetValue("id('T_TICK')/@done")) != "1") {
        evt.SetValue("id('T_TICK')/@done", "1");
        logins(evt);
    }
    try {
        evt.SetValue("id('LIST')/@val", JSON.stringify(FLEET.list("CN_MQ")));
        evt.SetValue("id('STAT')/@val", JSON.stringify(FLEET.stat("CN_MQ")));
    }
    catch (e) {
        evt.Log(2, "RTUS: the page's data -- " + e.message);
    }
    return 0;
}

function rec(evt)
{
    evt.Log(4, "AUDIT " + evt.valn);
    return 0;
}
