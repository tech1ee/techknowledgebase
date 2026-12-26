"""CPU-only PEFT integration: synthetic rank-two regression, no model downloads.

Pins: torch==2.14.1 peft==0.21.2 transformers==5.21.0, Python 3.12.
This verifies adapter mechanics, not language quality or GPU training capacity.
"""
import json
import tempfile

import torch
from torch import nn
from peft import LoraConfig, PeftModel, get_peft_model


class TinyLinear(nn.Module):
    def __init__(self):
        super().__init__()
        self.linear = nn.Linear(4, 6, bias=False)

    def forward(self, x):
        return self.linear(x)


def main():
    torch.set_num_threads(1)
    torch.manual_seed(19)
    base = TinyLinear()
    base_state = {key: value.detach().clone() for key, value in base.state_dict().items()}
    x = torch.randn(64, 4)
    baseline = base(x).detach().clone()
    target_a, target_b = torch.randn(2, 4), torch.randn(6, 2)
    target = baseline + x @ (target_b @ target_a).T
    model = get_peft_model(base, LoraConfig(
        r=2, lora_alpha=4, target_modules=["linear"],
        lora_dropout=0.0, bias="none",
    ))
    torch.testing.assert_close(model(x), baseline)
    params = dict(model.named_parameters())
    trainable = {key: value for key, value in params.items() if value.requires_grad}
    assert sum(p.numel() for p in trainable.values()) == 2 * (4 + 6) == 20
    initial_loss = nn.functional.mse_loss(model(x), target)
    initial_loss.backward()
    a = next(p for name, p in trainable.items() if "lora_A" in name)
    b = next(p for name, p in trainable.items() if "lora_B" in name)
    assert torch.count_nonzero(a.grad).item() == 0
    assert torch.count_nonzero(b.grad).item() > 0
    optimizer = torch.optim.Adam(trainable.values(), lr=0.05)
    for _ in range(300):
        optimizer.zero_grad()
        loss = nn.functional.mse_loss(model(x), target)
        loss.backward()
        optimizer.step()
    model.eval()
    adapted = model(x).detach().clone()
    final_loss = nn.functional.mse_loss(adapted, target).item()
    assert final_loss < initial_loss.item() * 1e-4
    frozen = model.base_model.model.linear.base_layer.weight
    assert torch.equal(frozen, base_state["linear.weight"])
    with tempfile.TemporaryDirectory(prefix="tech-lora-") as folder:
        model.save_pretrained(folder)
        fresh_base = TinyLinear()
        fresh_base.load_state_dict(base_state)
        restored = PeftModel.from_pretrained(fresh_base, folder)
        restored.eval()
        torch.testing.assert_close(restored(x), adapted, rtol=1e-5, atol=1e-5)
        merged = restored.merge_and_unload()
        torch.testing.assert_close(merged(x), adapted, rtol=1e-5, atol=1e-5)
    print(json.dumps({"base_parameters": 24, "adapter_parameters": 20,
                      "initial_mse": initial_loss.item(), "final_mse": final_loss,
                      "frozen_base_unchanged": True, "adapter_reload_and_merge": "passed"}, indent=2))


if __name__ == "__main__":
    main()
