"""Restricted signed-assertion teaching profile, not a complete SAML SP.

Real XML signatures with pinned fixture certificates. No metadata fetching,
browser binding, full SAML schema conformance, logout or production IdP.
"""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from importlib.metadata import version
import json
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from lxml import etree
from signxml import XMLSigner,XMLVerifier,methods,SignatureConfiguration,SignatureMethod,DigestAlgorithm

S='urn:oasis:names:tc:SAML:2.0:assertion';P='urn:oasis:names:tc:SAML:2.0:protocol'
ns={'s':S,'p':P};issuer='https://idp.example.test';audience='https://sp.example.test/entity';acs='https://sp.example.test/acs'
now=datetime(2026,10,28,12,tzinfo=timezone.utc)

def stamp(t):return t.isoformat().replace('+00:00','Z')
def instant(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def identity():
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Fixture signing identity')])
    cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
          .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(days=1))
          .not_valid_after(now+timedelta(days=30)).sign(key,hashes.SHA256()))
    return key,cert.public_bytes(serialization.Encoding.PEM)
key,cert=identity();other_key,other_cert=identity()

def make(**changes):
    values=dict(subject='employee-42',iss=issuer,aud=audience,recipient=acs,request='_request',
                start=now-timedelta(seconds=5),end=now+timedelta(minutes=3),aid='_assertion')
    values.update(changes);v=values
    a=etree.Element('{'+S+'}Assertion',nsmap={'s':S},ID=v['aid'],Version='2.0',IssueInstant=stamp(now))
    etree.SubElement(a,'{'+S+'}Issuer').text=v['iss']
    sub=etree.SubElement(a,'{'+S+'}Subject');etree.SubElement(sub,'{'+S+'}NameID').text=v['subject']
    conf=etree.SubElement(sub,'{'+S+'}SubjectConfirmation',Method='urn:oasis:names:tc:SAML:2.0:cm:bearer')
    etree.SubElement(conf,'{'+S+'}SubjectConfirmationData',Recipient=v['recipient'],InResponseTo=v['request'],NotOnOrAfter=stamp(v['end']))
    cond=etree.SubElement(a,'{'+S+'}Conditions',NotBefore=stamp(v['start']),NotOnOrAfter=stamp(v['end']))
    etree.SubElement(etree.SubElement(cond,'{'+S+'}AudienceRestriction'),'{'+S+'}Audience').text=v['aud']
    auth=etree.SubElement(a,'{'+S+'}AuthnStatement',AuthnInstant=stamp(now))
    context=etree.SubElement(auth,'{'+S+'}AuthnContext');etree.SubElement(context,'{'+S+'}AuthnContextClassRef').text='urn:oasis:names:tc:SAML:2.0:ac:classes:PasswordProtectedTransport'
    signed=XMLSigner(method=methods.enveloped,signature_algorithm='rsa-sha256',digest_algorithm='sha256',c14n_algorithm='http://www.w3.org/2001/10/xml-exc-c14n#').sign(a,key=changes.get('signing_key',key),cert=changes.get('signing_cert',cert),reference_uri=v['aid'])
    # Signature belongs immediately after Issuer in the SAML assertion order.
    signature=signed.find('{http://www.w3.org/2000/09/xmldsig#}Signature');signed.remove(signature);signed.insert(1,signature)
    r=etree.Element('{'+P+'}Response',nsmap={'p':P},ID='_response',Version='2.0',IssueInstant=stamp(now),Destination=acs,InResponseTo='_request')
    r.append(signed);return r

class Profile:
    def __init__(self):self.used=set();self.request='_request'
    def accept(self,raw):
        if len(raw)>65536 or b'<!DOCTYPE' in raw.upper():raise ValueError('document')
        root=etree.fromstring(raw,parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
        if root.tag!='{'+P+'}Response' or root.get('Destination')!=acs or root.get('InResponseTo')!=self.request:raise ValueError('response binding')
        assertions=root.findall('./s:Assertion',ns)
        if len(assertions)!=1 or len(root.findall('.//s:Assertion',ns))!=1:raise ValueError('one direct assertion required')
        ids=root.xpath('//@ID');
        if len(ids)!=len(set(ids)):raise ValueError('duplicate IDs')
        # Trust certificate is configured, never selected from untrusted KeyInfo.
        signed=XMLVerifier().verify(assertions[0],x509_cert=cert,
            expect_config=SignatureConfiguration(location='./',expect_references=1,signature_methods=frozenset({SignatureMethod.RSA_SHA256}),digest_algorithms=frozenset({DigestAlgorithm.SHA256}))).signed_xml
        # Read claims only from verified signed_xml, not a second arbitrary XPath.
        aid=signed.get('ID');conditions=signed.find('./s:Conditions',ns)
        if signed.findtext('./s:Issuer',namespaces=ns)!=issuer:raise ValueError('issuer')
        if not instant(conditions.get('NotBefore'))<=now<instant(conditions.get('NotOnOrAfter')):raise ValueError('time')
        audiences=signed.findall('./s:Conditions/s:AudienceRestriction',ns)
        if not audiences or any(audience not in [a.text for a in ar.findall('./s:Audience',ns)] for ar in audiences):raise ValueError('audience')
        sc=signed.find('./s:Subject/s:SubjectConfirmation',ns);d=sc.find('./s:SubjectConfirmationData',ns)
        if sc.get('Method')!='urn:oasis:names:tc:SAML:2.0:cm:bearer' or d.get('Recipient')!=acs or d.get('InResponseTo')!=self.request or now>=instant(d.get('NotOnOrAfter')):raise ValueError('bearer binding')
        subject=signed.findtext('./s:Subject/s:NameID',namespaces=ns)
        if not subject or aid in self.used:raise ValueError('subject/replay')
        self.used.add(aid)
        return issuer,subject

passed=[]
def check(name,fn):fn();passed.append(name);print('PASS',name)
def accepted(doc):assert Profile().accept(etree.tostring(doc))==(issuer,'employee-42')
def refused(doc):
    try:Profile().accept(etree.tostring(doc))
    except Exception:return
    raise AssertionError('accepted')
check('pinned certificate verifies signed subject',lambda:accepted(make()))
for name,kw in [('wrong issuer',{'iss':'https://other.test'}),('wrong audience',{'aud':'other'}),('wrong recipient',{'recipient':'https://evil.test'}),('wrong request',{'request':'_other'}),('expired boundary',{'end':now}),('not yet valid',{'start':now+timedelta(seconds=1)}),('untrusted signing certificate',{'signing_key':other_key,'signing_cert':other_cert})]:
    check(name,lambda kw=kw:refused(make(**kw)))
def tampered():
    r=make();r.find('.//s:NameID',ns).text='administrator';refused(r)
check('signed subject tampering refused',tampered)
def wrapping():
    r=make();r.append(deepcopy(r.find('./s:Assertion',ns)));r[-1].find('./s:Subject/s:NameID',ns).text='administrator';refused(r)
check('second assertion wrapping shape refused',wrapping)
def duplicate_id():
    r=make();r.set('ID','_assertion');refused(r)
check('duplicate document IDs refused',duplicate_id)
def response_target():
    r=make();r.set('Destination','https://evil.test');refused(r)
check('unsigned envelope destination still checked',response_target)
def replay():
    p=Profile();raw=etree.tostring(make());assert p.accept(raw)==(issuer,'employee-42')
    try:p.accept(raw)
    except ValueError:return
    raise AssertionError('replay')
check('same assertion refused in one profile instance',replay)
def cache_limit():
    raw=etree.tostring(make());assert Profile().accept(raw)==Profile().accept(raw)
check('independent profile caches do not prevent cross-worker replay',cache_limit)
print(json.dumps({'checks':len(passed),'passed':passed,'signxml':version('signxml'),'cryptography':version('cryptography'),'lxml':version('lxml'),'scope':'Restricted signed-assertion fixture with explicit bindings and zero skew; none of metadata, full SAML schema/status/profile, HTTP binding, encrypted assertion, durable replay or production IdP is implemented.'},indent=2))
