"""Actual TLS loopback RPCs; ephemeral generated code/certificate; no external service.

Run using the sibling grpc_requirements.txt. This executable checks the teaching
contract, not production identity, durable writes, or mobile network behavior.
"""
import asyncio
from datetime import datetime, timedelta, timezone
import importlib
import ipaddress
import json
from pathlib import Path
import sys
import tempfile

import grpc
from grpc_tools import protoc
from google.protobuf import json_format
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

HERE = Path(__file__).resolve().parent
AUTH = (("authorization", "Bearer local-teaching-fixture"),)


def certificate():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=1))
            .not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.SubjectAlternativeName([
                x509.DNSName("localhost"),
                x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
            .sign(key, hashes.SHA256()))
    return (key.private_bytes(serialization.Encoding.PEM,
                              serialization.PrivateFormat.PKCS8,
                              serialization.NoEncryption()),
            cert.public_bytes(serialization.Encoding.PEM))


async def exercise(pb, api):
    entered, cancelled = asyncio.Event(), asyncio.Event()
    effects = []

    class Ledger(api.LedgerServicer):
        async def authorize(self, context):
            # This is a deliberately fixed fixture credential, not token validation.
            if dict(context.invocation_metadata()).get("authorization") != AUTH[0][1]:
                await context.abort(grpc.StatusCode.UNAUTHENTICATED, "Fixture credential required")

        async def Read(self, request, context):
            await self.authorize(context)
            if not request.HasField("amount"):
                await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "amount must be present")
            return pb.Reply(amount=request.amount)

        async def Watch(self, request, context):
            await self.authorize(context)
            for value in range(3):
                yield pb.Reply(amount=value)

        async def Sum(self, requests, context):
            await self.authorize(context)
            total = 0
            async for request in requests:
                total += request.amount
            return pb.Reply(amount=total)

        async def Exchange(self, requests, context):
            await self.authorize(context)
            async for request in requests:
                yield pb.Reply(amount=request.amount * 2)

        async def SlowWrite(self, request, context):
            await self.authorize(context)
            effects.append(request.key)  # Intentionally before the delayed response.
            entered.set()
            try:
                await asyncio.sleep(30)
                return pb.Reply(amount=1)
            finally:
                cancelled.set()

    server = grpc.aio.server()
    api.add_LedgerServicer_to_server(Ledger(), server)
    key, cert = certificate()
    port = server.add_secure_port("127.0.0.1:0", grpc.ssl_server_credentials(((key, cert),)))
    assert port > 0
    await server.start()
    channel = grpc.aio.secure_channel(f"127.0.0.1:{port}", grpc.ssl_channel_credentials(cert))
    checks = 0

    def passed(name):
        nonlocal checks
        checks += 1
        print(f"PASS {name}")

    async def expect_status(call, status):
        try:
            await call
        except grpc.aio.AioRpcError as e:
            assert e.code() == status, (e.code(), status)
        else:
            raise AssertionError(f"Expected {status}")

    async def requests():
        for n in (2, 3, 5):
            yield pb.Request(amount=n)

    try:
        await asyncio.wait_for(channel.channel_ready(), 5)
        stub = api.LedgerStub(channel)
        result = await stub.Read(pb.Request(amount=0), metadata=AUTH, timeout=2)
        assert result.amount == 0
        passed("TLS unary call accepts explicitly present zero")
        await expect_status(stub.Read(pb.Request(amount=1), timeout=2), grpc.StatusCode.UNAUTHENTICATED)
        passed("missing authentication metadata is rejected")
        await expect_status(stub.Read(pb.Request(), metadata=AUTH, timeout=2), grpc.StatusCode.INVALID_ARGUMENT)
        passed("absent optional value is distinct from zero")
        values = [r.amount async for r in stub.Watch(pb.Request(), metadata=AUTH, timeout=2)]
        assert values == [0, 1, 2]
        passed("server stream preserves message order")
        result = await stub.Sum(requests(), metadata=AUTH, timeout=2)
        assert result.amount == 10
        passed("client stream aggregates three messages")
        values = [r.amount async for r in stub.Exchange(requests(), metadata=AUTH, timeout=2)]
        assert values == [4, 6, 10]
        passed("bidirectional stream sends and receives finite sequences")
        await expect_status(stub.SlowWrite(pb.Request(key="deadline-write"), metadata=AUTH, timeout=0.3),
                            grpc.StatusCode.DEADLINE_EXCEEDED)
        assert entered.is_set()
        await asyncio.wait_for(cancelled.wait(), 2)
        assert effects == ["deadline-write"]
        passed("deadline cancels waiting work but preserves an earlier effect")
        # Explicit cancellation uses an event barrier so it cannot precede the effect.
        entered.clear(); cancelled.clear()
        call = stub.SlowWrite(pb.Request(key="cancel-write"), metadata=AUTH, timeout=5)
        await asyncio.wait_for(entered.wait(), 2)
        assert call.cancel()
        try:
            await call
        except asyncio.CancelledError:
            pass
        else:
            raise AssertionError("Explicit cancellation was not surfaced")
        await asyncio.wait_for(cancelled.wait(), 2)
        assert effects == ["deadline-write", "cancel-write"]
        passed("explicit cancellation cleans up the handler without rollback")
        # A different valid CA must not establish trust in this server.
        _, unrelated_cert = certificate()
        wrong_channel = grpc.aio.secure_channel(
            f"127.0.0.1:{port}", grpc.ssl_channel_credentials(unrelated_cert))
        try:
            await expect_status(api.LedgerStub(wrong_channel).Read(
                pb.Request(amount=1), metadata=AUTH, timeout=2), grpc.StatusCode.UNAVAILABLE)
        finally:
            await wrong_channel.close()
        passed("TLS connection with an unrelated trust root is rejected")
    finally:
        await channel.close()
        await server.stop(0)
    return checks


def protobuf_checks(pb):
    absent, zero = pb.Request(), pb.Request(amount=0)
    assert not absent.HasField("amount") and zero.HasField("amount")
    assert absent.SerializeToString() != zero.SerializeToString()
    # field 99, varint wire type 0: tag 792 -> 98 06; value 7 -> 07.
    wire = pb.Request(amount=300).SerializeToString() + bytes.fromhex("98 06 07")
    parsed = pb.Request.FromString(wire)
    assert parsed.amount == 300
    preserved = parsed.SerializeToString()
    assert bytes.fromhex("98 06 07") in preserved
    parsed.DiscardUnknownFields()
    assert bytes.fromhex("98 06 07") not in parsed.SerializeToString()
    print("PASS binary round trip retains unknown fields until explicitly discarded")
    value = 9007199254740993  # Above the exact IEEE-754 binary64 integer range.
    document = json.loads(json_format.MessageToJson(pb.Reply(amount=value)))
    assert document["amount"] == str(value)
    print("PASS ProtoJSON represents int64 as a decimal string")
    assert pb.Request(amount=300).SerializeToString().hex() == "08ac02"
    print("PASS field tag and varint encode amount=300 as 08 ac 02")
    return 3


def main():
    with tempfile.TemporaryDirectory(prefix="tech-grpc-generated-") as directory:
        rc = protoc.main(["grpc_tools.protoc", f"-I{HERE}", f"--python_out={directory}",
                          f"--grpc_python_out={directory}", str(HERE / "grpc_contract.proto")])
        if rc:
            raise RuntimeError(f"protoc returned {rc}")
        sys.path.insert(0, directory)
        try:
            pb = importlib.import_module("grpc_contract_pb2")
            api = importlib.import_module("grpc_contract_pb2_grpc")
            count = protobuf_checks(pb) + asyncio.run(exercise(pb, api))
            print(f"{count} gRPC/Protobuf checks passed")
        finally:
            sys.path.remove(directory)


if __name__ == "__main__":
    main()
