"""Typed OR-only group graph and SQL enforcement examples, not an auth service."""
from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    issuer: str
    subject: str


@dataclass(frozen=True)
class Group:
    tenant: str
    name: str


class Graph:
    def __init__(self):
        self.resources={};self.memberships=set();self.groups={};self.relations={}
    def can(self,user,tenant,resource,action,max_depth=16):
        if self.resources.get(resource)!=tenant or (user,tenant) not in self.memberships:return False
        relations={'read':('owner','editor','viewer'),'edit':('owner','editor')}.get(action,())
        def contains(ref,seen,depth):
            if isinstance(ref,User):return ref==user
            if not isinstance(ref,Group) or ref.tenant!=tenant or ref in seen or depth>=max_depth:return False
            return any(contains(member,seen|{ref},depth+1) for member in self.groups.get(ref,()))
        return any(contains(ref,set(),0) for relation in relations for ref in self.relations.get((resource,relation),()))


def read_document(db,user,tenant,document):
    return db.execute('''SELECT d.body FROM documents d WHERE d.id=? AND d.tenant=?
        AND EXISTS(SELECT 1 FROM grants g WHERE g.issuer=? AND g.subject=?
                   AND g.tenant=d.tenant AND g.role IN ('viewer','editor'))''',
        (document,tenant,user.issuer,user.subject)).fetchone()


def edit_document(db,user,tenant,document,body):
    # One SQL statement checks the grant and performs the mutation.
    return db.execute('''UPDATE documents SET body=? WHERE id=? AND tenant=?
        AND EXISTS(SELECT 1 FROM grants g WHERE g.issuer=? AND g.subject=?
                   AND g.tenant=documents.tenant AND g.role='editor')''',
        (body,document,tenant,user.issuer,user.subject)).rowcount
