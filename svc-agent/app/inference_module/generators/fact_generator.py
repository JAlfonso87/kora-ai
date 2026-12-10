from typing import Any
from pydantic import BaseModel

def build_fact_base(context: BaseModel) -> dict[str, Any]:

    facts: dict[str, Any] = {}

    def process(value: Any, prefix: str = "") -> None:
        if isinstance(value, BaseModel):

            for name in type(value).model_fields: 

                child = getattr(value, name)
                path = f"{prefix}.{name}" if prefix else name
                process(child, path)

        elif value is not None:
            
            facts[prefix] = value

    process(context)

    return facts
