"""Offline, narrow cellular timer/AT models and a real SQLite receipt exercise.

No modem, subscription, operator selection or radio access occurs. Timer units
follow TS24.008 v19.5.0 sections10.5.7.3/10.5.7.4/10.5.7.4a. A requested timer is not a grant.
"""
import csv
import io
import json
import sqlite3


def timer_seconds(bits, kind, *, extended_320_hours=False):
    """Decode timer value octets;None denotes deactivated,zero is retained.

    For timer2,unit codes 3..6 have the specified default one-minute multiplier.
    Timer3 code6 depends on protected-message/S1-mode and timer-IE context.
    Caller must establish TS24.008 note1 applicability to opt into320hours;
    otherwise this model selects its specified one-hour fallback. Code7 returns
    the raw deactivated marker,not timer-specific applicability (T3412 differs).
    """
    if not isinstance(bits,str) or len(bits)!=8 or set(bits)-set('01'):
        raise ValueError('exactly eight binary digits required')
    units={'timer2':(2,60,360,60,60,60,60,None),
           'timer3':(600,3600,36000,2,30,60,1152000,None)}
    if kind not in units:raise ValueError('timer2 or timer3 required')
    if type(extended_320_hours) is not bool:raise ValueError('explicit boolean context required')
    unit=units[kind][int(bits[:3],2)]
    if kind=='timer3' and bits[:3]=='110' and not extended_320_hours:unit=3600
    return None if unit is None else unit*int(bits[3:],2)


def cereg_query(line):
    """Parse only the n,stat prefix of AT+CEREG?;never guess URC context.

    Optional fields remain untyped strings. This parser does not implement the
    command/URC dispatcher or prove IP connectivity. Limit input before parsing.
    """
    if not isinstance(line,str) or len(line)>1024 or '\n' in line or '\r' in line:
        raise ValueError('one bounded response line required')
    if not line.startswith('+CEREG:'):raise ValueError('CEREG query response required')
    try:
        fields=next(csv.reader(io.StringIO(line[7:].strip()),skipinitialspace=True,strict=True))
        if len(fields)<2 or not fields[0].isdigit() or not fields[1].isdigit():
            raise ValueError('n,stat prefix required')
        n,stat=map(int,fields[:2])
        if n not in range(8) or stat not in range(14):raise ValueError('outside TS27.007 v19.6.0 n/stat ranges')
    except (csv.Error,StopIteration) as error:raise ValueError('malformed CSV') from error
    return {'mode':n,'status':stat,'registered_home_or_roaming':stat in (1,5),'optional':tuple(fields[2:])}


def upload_bytes(payload, application_overhead, attempts):
    """Caller-supplied application-byte model,not a carrier billing estimator."""
    if any(type(x) is not int or x<0 for x in (payload,application_overhead,attempts)):
        raise ValueError('nonnegative integers required')
    return (payload+application_overhead)*attempts


class ReceiptStore:
    """One-process SQLite exercise:effect and receipt commit in one transaction.

    Real services also scope identities/authorization,concurrency,retention and
    external effects. A local transaction cannot make an external actuator atomic.
    """
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS readings (intent TEXT PRIMARY KEY, body TEXT NOT NULL)')
    def commit(self,intent,body):
        if not isinstance(intent,str) or not 1<=len(intent)<=128:raise ValueError('bounded intent required')
        encoded=json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False)
        with self.db:
            old=self.db.execute('SELECT body FROM readings WHERE intent=?',(intent,)).fetchone()
            if old:
                if old[0]!=encoded:raise ValueError('intent reused with different data')
                return 'already committed'
            self.db.execute('INSERT INTO readings VALUES (?,?)',(intent,encoded))
        return 'committed'
    def count(self):return self.db.execute('SELECT count(*) FROM readings').fetchone()[0]
    def close(self):self.db.close()
