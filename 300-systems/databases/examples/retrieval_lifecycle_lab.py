"""Single SQLite authority/index model. No embedding model, ANN, auth service, or dual write."""
from contextlib import contextmanager,closing
from dataclasses import dataclass
from hashlib import sha256
import json,math,sqlite3

@contextmanager
def connection(path):
    with closing(sqlite3.connect(path)) as db:
        with db:yield db

@dataclass(frozen=True)
class Job:
    tenant: str
    document: str
    revision: int
    content_hash: str
    space: str

class Corpus:
    def __init__(self,path):
        self.path=path
        with connection(path) as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS documents(tenant TEXT,id TEXT,revision INTEGER,text TEXT,allowed INTEGER,deleted INTEGER,PRIMARY KEY(tenant,id));
            CREATE TABLE IF NOT EXISTS spaces(id TEXT PRIMARY KEY,dimensions INTEGER,recipe TEXT);
            CREATE TABLE IF NOT EXISTS routes(tenant TEXT PRIMARY KEY,space TEXT);
            CREATE TABLE IF NOT EXISTS vectors(tenant TEXT,document TEXT,revision INTEGER,space TEXT,value TEXT,PRIMARY KEY(tenant,document,revision,space));
            ''')
    def space(self,name,dimensions,recipe):
        if type(dimensions) is not int or dimensions<=0:raise ValueError('positive dimensions required')
        with connection(self.path) as db:
            prior=db.execute('SELECT dimensions,recipe FROM spaces WHERE id=?',(name,)).fetchone()
            if prior and prior!=(dimensions,recipe):raise ValueError('immutable space recipe changed')
            db.execute('INSERT OR IGNORE INTO spaces VALUES(?,?,?)',(name,dimensions,recipe))
    def put(self,tenant,document,text,*,allowed=True,deleted=False):
        with connection(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            prior=db.execute('SELECT revision FROM documents WHERE tenant=? AND id=?',(tenant,document)).fetchone()
            revision=prior[0]+1 if prior else 1
            db.execute('INSERT INTO documents VALUES(?,?,?,?,?,?) ON CONFLICT(tenant,id) DO UPDATE SET revision=excluded.revision,text=excluded.text,allowed=excluded.allowed,deleted=excluded.deleted',(tenant,document,revision,text,int(allowed),int(deleted)))
            return revision
    def job(self,tenant,document,space):
        with connection(self.path) as db:
            if not db.execute('SELECT 1 FROM spaces WHERE id=?',(space,)).fetchone():raise KeyError(space)
            row=db.execute('SELECT revision,text,allowed,deleted FROM documents WHERE tenant=? AND id=?',(tenant,document)).fetchone()
            if row is None or not row[2] or row[3]:raise KeyError(document)
            return Job(tenant,document,row[0],sha256(row[1].encode()).hexdigest(),space)
    def _vector(self,db,space,vector):
        config=db.execute('SELECT dimensions FROM spaces WHERE id=?',(space,)).fetchone()
        if config is None:raise KeyError(space)
        if len(vector)!=config[0] or any(type(v) not in (int,float) or not math.isfinite(v) for v in vector):raise ValueError('finite vector with configured dimensions required')
        norm=math.hypot(*vector)
        if norm==0 or not math.isfinite(norm):raise ValueError('nonzero finite cosine norm required')
        return [v/norm for v in vector]
    def publish(self,job,vector):
        """Job comes from trusted ingestion. Atomically compare authority and publish locally."""
        with connection(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            value=json.dumps(self._vector(db,job.space,vector))
            row=db.execute('SELECT revision,text,allowed,deleted FROM documents WHERE tenant=? AND id=?',(job.tenant,job.document)).fetchone()
            if row is None or row[0]!=job.revision or sha256(row[1].encode()).hexdigest()!=job.content_hash or not row[2] or row[3]:return False
            key=(job.tenant,job.document,job.revision,job.space)
            prior=db.execute('SELECT value FROM vectors WHERE tenant=? AND document=? AND revision=? AND space=?',key).fetchone()
            if prior:
                if prior[0]!=value:raise ValueError('same job produced a different vector; use a new recipe/generation')
                return True
            db.execute('INSERT INTO vectors VALUES(?,?,?,?,?)',(*key,value));return True
    def activate(self,tenant,space,expected=None):
        with connection(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM spaces WHERE id=?',(space,)).fetchone():raise KeyError(space)
            current=db.execute('SELECT space FROM routes WHERE tenant=?',(tenant,)).fetchone()
            if (current[0] if current else None)!=expected:raise ValueError('route changed')
            missing=db.execute('''SELECT 1 FROM documents d WHERE d.tenant=? AND d.allowed=1 AND d.deleted=0 AND NOT EXISTS
              (SELECT 1 FROM vectors v WHERE v.tenant=d.tenant AND v.document=d.id AND v.revision=d.revision AND v.space=?) LIMIT 1''',(tenant,space)).fetchone()
            if missing:raise ValueError('current eligible document is not indexed in new space')
            db.execute('INSERT INTO routes VALUES(?,?) ON CONFLICT(tenant) DO UPDATE SET space=excluded.space',(tenant,space))
    def query(self,tenant,space,vector,k):
        if type(k) is not int or k<=0:raise ValueError('positive k required')
        with connection(self.path) as db:
            db.execute('BEGIN')
            route=db.execute('SELECT space FROM routes WHERE tenant=?',(tenant,)).fetchone()
            if route!=(space,):raise ValueError('query space is not the active tenant generation')
            q=self._vector(db,space,vector)
            rows=db.execute('''SELECT d.id,d.text,v.value FROM documents d JOIN vectors v
              ON v.tenant=d.tenant AND v.document=d.id AND v.revision=d.revision
              WHERE d.tenant=? AND d.allowed=1 AND d.deleted=0 AND v.space=?''',(tenant,space)).fetchall()
            ranked=[(document,text,sum(a*b for a,b in zip(q,json.loads(value)))) for document,text,value in rows]
            return sorted(ranked,key=lambda r:(-r[2],r[0]))[:k]

def recall_at_k(exact,approximate):
    """ID-set recall against the supplied eligible exact top-k; empty truth is undefined."""
    truth=set(exact)
    if not truth:raise ValueError('empty ground truth; report separately')
    return len(truth&set(approximate))/len(truth)

def rrf(branches,constant=60):
    if type(constant) is not int or constant<=0:raise ValueError('positive RRF constant required')
    scores={}
    for branch in branches:
        if len(branch)!=len(set(branch)):raise ValueError('duplicate ID within a ranking')
        for rank,document in enumerate(branch,1):scores[document]=scores.get(document,0)+1/(constant+rank)
    return sorted(scores,key=lambda document:(-scores[document],document))
