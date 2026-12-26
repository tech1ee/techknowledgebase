"""Real Pydantic AI runtime, procedural TestModel; no provider requests.

Tested with pydantic-ai-slim==2.62.0. Run separately from stdlib tests.
"""
from pydantic import BaseModel, ConfigDict, Field
from pydantic_ai import Agent, models
from pydantic_ai.exceptions import UnexpectedModelBehavior
from pydantic_ai.models.test import TestModel


class PolicyAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opened_days: int = Field(ge=0, le=365)


def run_fixture(days):
    agent = Agent(
        model=TestModel(custom_output_args={"opened_days": days}),
        output_type=PolicyAnswer,
        retries=0,
    )
    return agent.run_sync("Return the opened-item deadline from the supplied policy.").output


def main():
    models.ALLOW_MODEL_REQUESTS = False
    assert run_fixture(7).opened_days == 7
    # Schema-valid is not factually correct under this fixture's seven-day policy.
    incorrect = run_fixture(99)
    assert incorrect.opened_days != 7
    try:
        run_fixture(-1)
    except UnexpectedModelBehavior:
        print("Invalid output rejected by runtime validation.")
    else:
        raise AssertionError("negative deadline accepted")
    print("Valid output accepted; schema-valid wrong fact still needs an evaluator.")


if __name__ == "__main__":
    main()
