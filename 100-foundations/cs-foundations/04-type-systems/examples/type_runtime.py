"""Dynamic checks and annotation boundaries; no static checker execution claim."""
import json
import sys
from typing import Protocol, runtime_checkable

labels = []
def verify(condition, label):
    assert condition, label
    labels.append(label)
def refuses(kind, action, label):
    try:
        action()
    except kind:
        labels.append(label)
    else:
        raise AssertionError(label)

def add(left: int, right: int) -> int:
    return left + right
class Duck:
    def speak(self):
        return "quack"
class Robot:
    def speak(self):
        return "beep"
def speak(value):
    return value.speak()
@runtime_checkable
class Named(Protocol):
    name: str
class WrongName:
    name = 42

def main():
    verify(add(2, 3) == 5, "annotated function accepts integers and computes result")
    verify(add("a", "b") == "ab", "annotations alone do not enforce arguments or return type at runtime")
    refuses(TypeError, lambda: add("5", 3), "Python addition rejects unsupported string/integer combination")
    verify(add(int("5"), 3) == 8, "explicit numeric conversion selects integer arithmetic")
    verify(speak(Duck()) == "quack" and speak(Robot()) == "beep", "duck protocol works without declared inheritance")
    refuses(AttributeError, lambda: speak(object()), "unsupported duck operation fails on executed path")
    verify(isinstance(WrongName(), Named), "runtime-checkable Protocol finds attribute despite wrong annotated value type")
    refuses(AttributeError, lambda: WrongName().name.upper(), "runtime protocol membership did not prove string operation safe")
    print(json.dumps({'python':sys.version,'checks':len(labels),'assertions':labels,'scope':'Actual runtime behavior. No mypy, pyright, annotation-based static analysis or deep protocol signature checking executed.'},indent=2))
if __name__ == '__main__':
    main()
