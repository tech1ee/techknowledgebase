"""Python 3.10+: a local, bounded, read-only tool loop with scripted model turns."""
from dataclasses import dataclass
import json
import re
from typing import Callable


class ContractError(ValueError):
    pass


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class Identity:
    tenant: str
    customer: str


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class FinalAnswer:
    text: str


ORDERS = {
    "ORD-100": {"tenant": "shop-a", "customer": "alice", "status": "delivered"},
    "ORD-200": {"tenant": "shop-a", "customer": "bob", "status": "processing"},
    "ORD-300": {"tenant": "shop-b", "customer": "alice", "status": "shipped"},
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError("duplicate JSON property")
        result[key] = value
    return result


def reject_constant(value):
    raise ContractError("non-JSON numeric constant")


def parse_order_arguments(raw: str) -> dict[str, str]:
    if not isinstance(raw, str) or len(raw.encode('utf-8')) > 2048:
        raise ContractError("arguments must be a bounded JSON string")
    try:
        value = json.loads(raw, object_pairs_hook=unique_object,
                           parse_constant=reject_constant)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ContractError("invalid JSON") from error
    if not isinstance(value, dict) or set(value) != {"order_id"}:
        raise ContractError("expected exactly order_id")
    order_id = value["order_id"]
    if not isinstance(order_id, str) or re.fullmatch(r"ORD-[0-9]{3}", order_id) is None:
        raise ContractError("order_id must match ORD followed by three digits")
    return value


def execute(call: ToolCall, identity: Identity) -> dict:
    # Model text never supplies the identity or selects an arbitrary Python function.
    if call.name != "read_order":
        return {"ok": False, "error": "unknown_tool"}
    try:
        arguments = parse_order_arguments(call.arguments)
    except ContractError:
        return {"ok": False, "error": "invalid_arguments"}
    order = ORDERS.get(arguments["order_id"])
    if order is None or (order["tenant"], order["customer"]) != (
            identity.tenant, identity.customer):
        # Do not disclose whether another customer's order exists.
        return {"ok": False, "error": "not_found_or_not_allowed"}
    return {"ok": True, "order_id": arguments["order_id"], "status": order["status"]}


def run_loop(model: Callable[[tuple[dict, ...]], ToolCall | FinalAnswer],
             identity: Identity, *, max_turns: int = 3,
             max_calls: int = 2) -> tuple[str, list[dict]]:
    if type(max_turns) is not int or max_turns < 1 or type(max_calls) is not int or max_calls < 0:
        raise ValueError("invalid loop budgets")
    transcript: list[dict] = []
    used_ids: set[str] = set()
    for _ in range(max_turns):
        # Deep copies prevent the callback from rewriting retained execution evidence.
        view = tuple(json.loads(json.dumps(transcript)))
        turn = model(view)
        if isinstance(turn, FinalAnswer):
            if not isinstance(turn.text, str) or not turn.text.strip():
                raise ContractError("final answer must be nonempty text")
            return turn.text, transcript
        if not isinstance(turn, ToolCall):
            raise ContractError("unexpected model turn")
        if not isinstance(turn.call_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", turn.call_id):
            raise ContractError("invalid call identifier")
        if turn.call_id in used_ids:
            raise ContractError("duplicate call identifier")
        if len(used_ids) >= max_calls:
            raise BudgetExceeded("tool-call budget exhausted")
        used_ids.add(turn.call_id)
        result = execute(turn, identity)
        transcript.append({"call_id": turn.call_id, "tool": turn.name, "result": result})
    raise BudgetExceeded("model-turn budget exhausted")


def scripted_model(transcript: tuple[dict, ...]) -> ToolCall | FinalAnswer:
    if not transcript:
        return ToolCall("call_1", "read_order", '{"order_id":"ORD-100"}')
    result = transcript[-1]["result"]
    if not result["ok"]:
        return FinalAnswer("I could not access that order.")
    return FinalAnswer(f"Order {result['order_id']} is {result['status']}.")


if __name__ == "__main__":
    answer, events = run_loop(scripted_model, Identity("shop-a", "alice"))
    print(answer)
    print(json.dumps(events, sort_keys=True))
