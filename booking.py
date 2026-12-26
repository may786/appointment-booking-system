"""Local appointment domain: UTC slots, conflict prevention, cancellation ownership."""
import sqlite3
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

SERVICES={"consult":("Consultation",30),"review":("Design review",60),"support":("Technical support",30)}
RESOURCES={"R1":"Studio One","R2":"Studio Two"}

class BookingError(ValueError):
    pass

def utc(value):
    if not isinstance(value,str): raise BookingError("Start must be an ISO UTC timestamp")
    try: when=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError as exc: raise BookingError("Invalid timestamp") from exc
    if when.tzinfo is None: raise BookingError("Timestamp needs timezone")
    return when.astimezone(timezone.utc)

def stamp(value): return value.isoformat(timespec="seconds")
def digest(value): return hashlib.sha256(value.encode()).hexdigest()

class BookingStore:
    def __init__(self,path="bookings.sqlite",now=None):
        self.db=sqlite3.connect(path,timeout=5)
        self.db.row_factory=sqlite3.Row
        self.now=now or (lambda:datetime.now(timezone.utc))
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS appointments(
          id INTEGER PRIMARY KEY, resource TEXT NOT NULL, service TEXT NOT NULL,
          customer TEXT NOT NULL, starts TEXT NOT NULL, ends TEXT NOT NULL,
          cancel_hash TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'booked'
          CHECK(status IN ('booked','cancelled')), CHECK(starts < ends));
        CREATE INDEX IF NOT EXISTS active_slots ON appointments(resource,status,starts,ends);
        """)
    def _interval(self,resource,service,start):
        if resource not in RESOURCES or service not in SERVICES: raise BookingError("Unknown service or room")
        starts=utc(start)
        if starts.second or starts.microsecond or starts.minute%30: raise BookingError("Choose a half-hour slot")
        if starts<self.now() or starts>self.now()+timedelta(days=60): raise BookingError("Bookings must be within the next 60 days")
        ends=starts+timedelta(minutes=SERVICES[service][1])
        if starts.hour<9 or starts.hour>=17 or ends.date()!=starts.date() or ends.hour>17 or (ends.hour==17 and ends.minute): raise BookingError("Hours are 09:00–17:00 UTC")
        return starts,ends
    def _overlap(self,resource,starts,ends):
        return self.db.execute("SELECT 1 FROM appointments WHERE resource=? AND status='booked' AND starts<? AND ends>? LIMIT 1",(resource,stamp(ends),stamp(starts))).fetchone()
    def availability(self,resource,service,day):
        try: start=datetime.fromisoformat(day).replace(tzinfo=timezone.utc,hour=9,minute=0,second=0,microsecond=0)
        except (ValueError,TypeError) as exc: raise BookingError("Date must be YYYY-MM-DD") from exc
        if resource not in RESOURCES or service not in SERVICES: raise BookingError("Unknown resource or service")
        if len(day)!=10: raise BookingError("Date must be YYYY-MM-DD")
        slots=[]
        for i in range(16):
            slot=start+timedelta(minutes=i*30)
            try:
                a,b=self._interval(resource,service,stamp(slot))
                if not self._overlap(resource,a,b): slots.append(stamp(a))
            except BookingError: pass
        return slots
    def book(self,resource,service,start,customer):
        if not isinstance(customer,str) or not customer.strip() or len(customer)>80: raise BookingError("Display name required")
        starts,ends=self._interval(resource,service,start)
        token=secrets.token_urlsafe(24)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if self._overlap(resource,starts,ends): raise BookingError("Slot no longer available")
            cur=self.db.execute("INSERT INTO appointments(resource,service,customer,starts,ends,cancel_hash) VALUES(?,?,?,?,?,?)",(resource,service,customer.strip(),stamp(starts),stamp(ends),digest(token)))
            self.db.commit()
        except Exception:
            self.db.rollback(); raise
        return {"id":cur.lastrowid,"resource":resource,"service":service,"starts":stamp(starts),"ends":stamp(ends),"cancel_token":token}
    def cancel(self,appointment_id,token):
        if not isinstance(token,str) or len(token)>80: raise BookingError("Invalid cancellation")
        with self.db:
            cur=self.db.execute("UPDATE appointments SET status='cancelled' WHERE id=? AND cancel_hash=? AND status='booked'",(appointment_id,digest(token)))
            if cur.rowcount!=1: raise BookingError("Invalid or already cancelled appointment")
        return {"cancelled":True}
    def close(self): self.db.close()
