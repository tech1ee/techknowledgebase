import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from api_contract_lab import Orders,Scope,ContractError,b64


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"orders.db";self.now=1000
        self.store=Orders(self.path,b"x"*32,lambda:self.now)
        self.alice=Scope("a","alice");self.bob=Scope("b","bob")
        self.payload={"sku":"BOOK","quantity":1}

    def create(self,key="one",scope=None):
        return self.store.create(scope or self.alice,key,self.payload)

    def error(self,status,call):
        with self.assertRaises(ContractError) as caught:call()
        self.assertEqual(caught.exception.status,status)

    def test_reordered_fields_replay_original_response(self):
        a=self.create();b=self.store.create(self.alice,"one",{"quantity":1,"sku":"BOOK"})
        self.assertEqual(a,b)
        self.assertEqual(len(self.store.page(self.alice)["data"]),1)

    def test_changed_payload_with_same_key_is_conflict(self):
        self.create()
        self.error(409,lambda:self.store.create(self.alice,"one",{"sku":"BOOK","quantity":2}))

    def test_new_key_means_new_intent(self):
        self.assertNotEqual(self.create("one")["body"]["id"],self.create("two")["body"]["id"])

    def test_key_scope_includes_tenant_and_subject(self):
        ids=[self.create(scope=s)["body"]["id"] for s in
             [self.alice,self.bob,Scope("a","carol")]]
        self.assertEqual(len(set(ids)),3)

    def test_invalid_body_does_not_consume_key(self):
        for payload in [{"sku":"BOOK","quantity":True},{"sku":"BOOK","quantity":0},
                        {"sku":"BOOK","quantity":1,"admin":True}]:
            self.error(422,lambda:self.store.create(self.alice,"one",payload))
        self.assertEqual(self.create()["status"],201)

    def test_precommit_failure_rolls_back_effect_and_receipt(self):
        with self.assertRaises(RuntimeError):
            self.store.create(self.alice,"one",self.payload,fail_before_commit=True)
        self.assertEqual(self.store.page(self.alice)["data"],[])
        self.assertEqual(self.create()["status"],201)

    def test_lost_reply_replays_after_store_reopened(self):
        a=self.create()
        reopened=Orders(self.path,b"x"*32,lambda:self.now)
        self.assertEqual(a,reopened.create(self.alice,"one",self.payload))

    def test_concurrent_duplicate_creates_one_order(self):
        gate=Barrier(2)
        def worker():gate.wait();return self.create()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(worker) for _ in range(2)]
            results=[f.result(timeout=6) for f in futures]
        self.assertEqual(results[0],results[1])
        self.assertEqual(len(self.store.page(self.alice)["data"]),1)

    def test_stale_editor_rejected_and_latest_note_preserved(self):
        a=self.create();tag=a["headers"]["ETag"];oid=a["body"]["id"]
        self.store.replace_note(self.alice,oid,"first edit",tag)
        self.error(412,lambda:self.store.replace_note(self.alice,oid,"stale",tag))
        self.assertEqual(self.store.get(self.alice,oid)["note"],"first edit")

    def test_precondition_missing_or_weak_is_not_accepted(self):
        a=self.create();oid=a["body"]["id"]
        self.error(428,lambda:self.store.replace_note(self.alice,oid,"edit",None))
        self.error(412,lambda:self.store.replace_note(self.alice,oid,"edit","W/"+a["headers"]["ETag"]))

    def test_other_tenant_cannot_read_or_update(self):
        a=self.create();oid=a["body"]["id"]
        self.error(404,lambda:self.store.get(self.bob,oid))
        self.error(404,lambda:self.store.replace_note(self.bob,oid,"bad",a["headers"]["ETag"]))

    def test_receipt_is_historical_not_current_representation(self):
        a=self.create();self.store.replace_note(self.alice,a["body"]["id"],"new",a["headers"]["ETag"])
        self.assertEqual(self.create(),a)
        self.assertEqual(self.store.get(self.alice,a["body"]["id"])["note"],"new")

    def test_equal_timestamps_have_deterministic_keyset_order(self):
        ids=[self.create(str(i))["body"]["id"] for i in range(5)]
        collected=[];cursor=None
        while True:
            page=self.store.page(self.alice,limit=2,cursor=cursor)
            collected.extend(x["id"] for x in page["data"]);cursor=page["next_cursor"]
            if cursor is None:break
        self.assertEqual(collected,list(reversed(ids)))

    def test_new_backdated_insert_is_outside_watermark(self):
        old=[self.create(str(i))["body"]["id"] for i in range(3)]
        first=self.store.page(self.alice,limit=1)
        self.now=900;new=self.create("later")["body"]["id"];self.now=1000
        second=self.store.page(self.alice,limit=100,cursor=first["next_cursor"])
        self.assertEqual([x["id"] for x in second["data"]],list(reversed(old[:-1])))
        self.assertNotIn(new,[x["id"] for x in second["data"]])

    def test_cursor_binds_tenant_and_filter(self):
        self.create("one");self.create("two");token=self.store.page(self.alice,limit=1)["next_cursor"]
        self.error(400,lambda:self.store.page(self.bob,cursor=token))
        self.error(400,lambda:self.store.page(self.alice,status="submitted",cursor=token))

    def test_cursor_tamper_and_expiry_rejected(self):
        self.create("one");self.create("two");token=self.store.page(self.alice,limit=1)["next_cursor"]
        payload,sig=token.split(".")
        tampered=b64(b'{"tenant":"b"}')+"."+sig
        self.error(400,lambda:self.store.page(self.alice,cursor=tampered))
        self.now=1300
        self.error(400,lambda:self.store.page(self.alice,cursor=token))

    def test_limits_and_malformed_cursor(self):
        for limit in [0,101,True,"2"]:
            self.error(400,lambda:self.store.page(self.alice,limit=limit))
        for token in ["","..","%%%","x"*2049]:
            self.error(400,lambda:self.store.page(self.alice,cursor=token))

    def test_watermark_does_not_freeze_updates(self):
        a=self.create("one");self.create("two")
        token=self.store.page(self.alice,limit=1)["next_cursor"]
        self.store.replace_note(self.alice,a["body"]["id"],"edited after page one",a["headers"]["ETag"])
        self.assertEqual(self.store.page(self.alice,cursor=token)["data"][0]["note"],"edited after page one")


if __name__=="__main__":unittest.main()
